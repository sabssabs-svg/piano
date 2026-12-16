#!/usr/bin/env python3
"""Convert a score (MusicXML/MXL, MIDI, Humdrum **kern, ABC, or LilyPond) into the
sight-reading app JSON format.

Usage example:
  python3 -I score_to_json.py INPUT -o OUT.json --id bach-prelude-c-bwv846 \
      --title "Prelude in C major, BWV 846" --composer "Johann Sebastian Bach" \
      --year 1722 --source-url URL --edition "Mutopia ..." --license CC0-1.0

Output schema (per entry):
  {"measure": int, "offset": float (quarters from start of measure),
   "duration": float (quarters), "rest": bool, "voice": int,
   "notes": [{"pitch": "Bb3", "midi": 58, "tie": "start|continue|stop"?}]}
Ties are kept as notated (a note crossing a barline is split into two entries,
linked by "tie"); a consumer that wants sounding notes merges start..stop.
Notes in the same voice with the same onset form one entry (a chord).

LilyPond input is compiled to MIDI with `lilypond -dsafe` (Scheme sandbox) in a
temporary directory; the lilypond binary comes from the `lilypond` pip package.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from music21 import chord, converter, key as m21key, meter, note, stream, tempo


def pitch_name(p):
    acc = ""
    if p.accidental is not None and p.accidental.alter != 0:
        alter = int(p.accidental.alter)
        acc = "#" * alter if alter > 0 else "b" * (-alter)
    return f"{p.step}{acc}{p.octave}"


def lilypond_exe():
    try:
        import lilypond  # pip package "lilypond"
        return lilypond.executable()
    except Exception:
        return shutil.which("lilypond")


SAFE_SCHEME = re.compile(
    r"^[#$]\((set-paper-size|set-global-staff-size|ly:set-option 'point-and-click"
    r"|set-default-paper-size|define-public|ly:make-moment|make-moment)\b")


def check_ly(path, seen=None):
    """LilyPond >= 2.23.12 has no safe mode and .ly files may embed arbitrary
    Scheme. Refuse files with Scheme expressions beyond a small whitelist, and
    includes outside the file's own directory tree. Returns list of problems."""
    seen = seen or set()
    path = os.path.realpath(path)
    if path in seen:
        return []
    seen.add(path)
    root = os.path.dirname(path)
    problems = []
    text = open(path, encoding="utf-8", errors="replace").read()
    for ln, line in enumerate(text.splitlines(), 1):
        code = line.split("%", 1)[0]
        for mt in re.finditer(r"[#$]\(", code):
            frag = code[mt.start():]
            if not SAFE_SCHEME.match(frag):
                problems.append(f"{path}:{ln}: Scheme expression: {frag[:60]}")
        for mt in re.finditer(r'\\include\s+"([^"]+)"', code):
            inc = mt.group(1)
            if inc in ("english.ly", "deutsch.ly", "italiano.ly", "nederlands.ly",
                       "articulate.ly", "gregorian.ly"):
                continue
            ip = os.path.realpath(os.path.join(root, inc))
            if not os.path.exists(ip):
                problems.append(f"{path}:{ln}: unresolved include {inc}")
            else:
                problems += check_ly(ip, seen)
    return problems


def ly_to_midi(path, workdir, allow_scheme=False, unfold=False):
    exe = lilypond_exe()
    if not exe:
        sys.exit("LilyPond not found (pip install lilypond)")
    problems = check_ly(path)
    if problems and not allow_scheme:
        sys.exit("Refusing to compile .ly with unreviewed Scheme/includes:\n  "
                 + "\n  ".join(problems[:20])
                 + "\nReview the file, then rerun with --allow-scheme.")
    out = os.path.join(workdir, "out")
    src = os.path.abspath(path)
    if unfold:
        # Performance order: insert \unfoldRepeats before each \score's music.
        text = open(src, encoding="utf-8").read()
        text, n = re.subn(r"(\\score\s*\{)", r"\1 \\unfoldRepeats ", text)
        if not n:
            sys.exit("--unfold-repeats: no \\score block found")
        src = os.path.join(workdir, "unfolded.ly")
        open(src, "w", encoding="utf-8").write(text)
    cmd = [exe, "-dno-print-pages", "-dmidi-extension=mid", "-o", out,
           "-I", os.path.dirname(os.path.abspath(path)), src]
    # No network, scratch HOME, when unshare is usable.
    if shutil.which("unshare") and subprocess.run(
            ["unshare", "-rn", "true"], capture_output=True).returncode == 0:
        cmd = ["unshare", "-rn"] + cmd
    env = {"PATH": os.environ.get("PATH", ""), "HOME": workdir}
    r = subprocess.run(cmd, cwd=os.path.dirname(os.path.abspath(path)), env=env,
                       capture_output=True, text=True, timeout=300)
    mids = sorted(f for f in os.listdir(workdir) if f.endswith(".mid"))
    if not mids:
        sys.exit("LilyPond produced no MIDI:\n" + r.stderr[-3000:])
    return os.path.join(workdir, mids[0])


QDIV = (8, 6)  # MIDI quantisation grid: 32nds and 16th-triplets (override: --quantize)


def load(path, keep_midi=None, allow_scheme=False, unfold=False):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".ly":
        tmp = tempfile.mkdtemp(prefix="ly2mid_")
        mid = ly_to_midi(path, tmp, allow_scheme, unfold)
        if keep_midi:
            shutil.copy(mid, keep_midi)
        return converter.parse(mid, quantizePost=True, quarterLengthDivisors=QDIV), mid
    if ext in (".mid", ".midi"):
        return converter.parse(path, quantizePost=True, quarterLengthDivisors=QDIV), path
    return converter.parse(path), None


def staff_parts(score):
    """Return list of Part-like streams in score order (one per staff)."""
    parts = list(score.parts) if hasattr(score, "parts") else [score]
    return [p for p in parts if p.recurse().notes]


def mean_midi(part):
    ps = [p.midi for n in part.recurse().notes for p in n.pitches]
    return sum(ps) / len(ps) if ps else 60


def split_by_pitch(part, split=60):
    """Split a single staff/track into upper (>= split) and lower parts."""
    upper, lower = part.__deepcopy__(), part.__deepcopy__()
    for s, keep in ((upper, lambda m: m >= split), (lower, lambda m: m < split)):
        for n in list(s.recurse().notes):
            ps = [p for p in n.pitches if keep(p.midi)]
            site = n.activeSite
            if not ps:
                r = note.Rest(quarterLength=n.quarterLength)
                site.replace(n, r)
            elif isinstance(n, chord.Chord) and len(ps) < len(n.pitches):
                n.pitches = ps
    return upper, lower


def rebar_with_pickup(part, pickup, ts_str):
    """MIDI has no anacrusis: re-bar a part so that measure 0 is a pickup of
    `pickup` quarters and measure 1 starts after it."""
    ts = meter.TimeSignature(ts_str)
    bl = ts.barDuration.quarterLength
    flat = part.flatten().notesAndRests.stream()
    out = stream.Part()
    for el in flat:
        if el.isRest:
            continue
        out.insert(el.offset + (bl - pickup), el)
    out.insert(0, ts)
    out.makeRests(fillGaps=True, inPlace=True)
    out = out.makeMeasures()
    out.makeTies(inPlace=True)
    ms = list(out.getElementsByClass(stream.Measure))
    for i, m in enumerate(ms):
        m.number = i
    m0 = ms[0]
    for el in list(m0.recurse().notesAndRests):
        site = el.activeSite
        if el.offset < bl - pickup:
            if el.isRest:
                site.remove(el)
        else:
            el.offset -= (bl - pickup)
    for el in list(m0.recurse().notesAndRests):
        el.activeSite.coreElementsChanged()
    if not m0.recurse().notesAndRests:
        m0.insert(0, note.Rest(quarterLength=pickup))
    m0.paddingLeft = 0
    return out


FIFTHS = {"F": -1, "C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5}


def respell_for_key(part, sharps, minor):
    """MIDI carries no spelling. Respell black keys by line-of-fifths distance
    to the key (centre biased sharpward in minor for raised 6th/7th)."""
    centre = sharps + (4 if minor else 2)
    for n in part.recurse().notes:
        for p in n.pitches:
            if p.pitchClass not in (1, 3, 6, 8, 10):
                continue
            opts = []
            for c in {(q.step, int(q.accidental.alter) if q.accidental else 0): q
                      for q in [p, p.getHigherEnharmonic(), p.getLowerEnharmonic()]}.values():
                alt = int(c.accidental.alter) if c.accidental else 0
                if abs(alt) != 1:
                    continue
                pos = FIFTHS[c.step] + 7 * alt
                tie_pref = (0 if alt < 0 else 1) if minor else (0 if alt > 0 else 1)
                opts.append((abs(pos - centre), tie_pref, c))
            if opts:
                best = min(opts, key=lambda t: (t[0], t[1]))[2]
                oct_ = best.octave
                p.step, p.accidental, p.octave = best.step, best.accidental, oct_


def tie_type(n):
    return n.tie.type if n.tie is not None else None


def part_entries(part):
    entries = []
    measures = list(part.getElementsByClass(stream.Measure))
    if not measures:
        part = part.makeMeasures()
        measures = list(part.getElementsByClass(stream.Measure))
    for m in measures:
        voices = list(m.voices) or [m]
        multi = len(voices) > 1
        for vi, v in enumerate(voices, start=1):
            by_onset = {}
            for el in v.notesAndRests:
                if el.duration.isGrace or el.quarterLength == 0:
                    continue
                if el.isRest and (el.style.hideObjectOnPrint or (multi and vi > 1)):
                    continue  # hidden / secondary-voice spacer rests
                off = round(float(el.offset), 4)
                ent = by_onset.setdefault(off, {
                    "measure": int(m.number), "offset": off,
                    "duration": round(float(el.quarterLength), 4),
                    "rest": True, "voice": vi, "notes": []})
                if el.isRest:
                    continue
                ent["rest"] = False
                ent["duration"] = round(float(el.quarterLength), 4) if not ent["notes"] \
                    else max(ent["duration"], round(float(el.quarterLength), 4))
                nl = el.notes if isinstance(el, chord.Chord) else [el]
                for n in nl:
                    d = {"pitch": pitch_name(n.pitch), "midi": int(n.pitch.midi)}
                    t = tie_type(n) or tie_type(el)
                    if t:
                        d["tie"] = t
                    ent["notes"].append(d)
            for e in by_onset.values():
                if not e["rest"]:
                    e["notes"].sort(key=lambda d: d["midi"])
                entries.append(e)
    entries = split_overlaps(entries)
    entries.sort(key=lambda e: (e["measure"], e["offset"], e["voice"]))
    return entries


def split_overlaps(entries):
    """Within a measure+voice, entries must not overlap (MIDI imports often put
    a held bass note and moving notes in one voice). Move overlapping entries
    to new voices (greedy interval packing)."""
    groups = {}
    for e in entries:
        groups.setdefault((e["measure"], e["voice"]), []).append(e)
    used = {}
    for (m, _), es in groups.items():
        used.setdefault(m, set()).update(e["voice"] for e in es)
    out = []
    for (m, v), es in sorted(groups.items()):
        es.sort(key=lambda e: (e["offset"], -e["duration"]))
        lanes = []  # [voice, end]
        for e in es:
            for lane in lanes:
                if e["offset"] >= lane[1] - 1e-6:
                    lane[1] = e["offset"] + e["duration"]
                    e["voice"] = lane[0]
                    break
            else:
                if lanes:
                    nv = max(used[m]) + 1
                    used[m].add(nv)
                else:
                    nv = v
                if lanes and e["rest"]:
                    continue  # drop overlapping rests
                lanes.append([nv, e["offset"] + e["duration"]])
                e["voice"] = nv
            out.append(e)
    return out


def first(score, cls):
    for el in score.recurse().getElementsByClass(cls):
        return el
    return None


def convert(args):
    global QDIV
    if args.quantize:
        QDIV = tuple(int(x) for x in args.quantize.split(","))
    score, midi_used = load(args.input, args.keep_midi, args.allow_scheme,
                            args.unfold_repeats)
    parts = staff_parts(score)
    if args.parts:
        idx = [int(i) for i in args.parts.split(",")]
        right, left = parts[idx[0]], parts[idx[1]]
    elif len(parts) >= 2:
        # pick highest and lowest staves by mean pitch
        ordered = sorted(parts, key=mean_midi, reverse=True)
        right, left = ordered[0], ordered[-1]
        if len(parts) > 2:
            print(f"warning: {len(parts)} staves; using highest and lowest", file=sys.stderr)
    elif len(parts) == 1:
        right, left = split_by_pitch(parts[0], args.split)
    else:
        sys.exit("no notes found")

    if args.pickup:
        ts_str = args.time_sig or first(score, meter.TimeSignature).ratioString
        right = rebar_with_pickup(right, args.pickup, ts_str)
        left = rebar_with_pickup(left, args.pickup, ts_str)

    ks = first(score, m21key.KeySignature)
    if args.key:
        key_name = args.key
    else:
        k = score.analyze("key")
        key_name = f"{k.tonic.name.replace('-', 'b')} {k.mode}"
    if midi_used:
        tonic, mode = key_name.split()[0], key_name.split()[-1].lower()
        k = m21key.Key(tonic.replace("b", "-") if len(tonic) > 1 else tonic, mode)
        for prt in (right, left):
            respell_for_key(prt, k.sharps, mode == "minor")

    ts = first(score, meter.TimeSignature)
    mm = first(score, tempo.MetronomeMark)
    bpm = args.tempo if args.tempo is not None else (
        round(mm.number) if mm is not None and mm.number else 0)

    data = {
        "id": args.id,
        "title": args.title,
        "composer": args.composer,
        "year": args.year,
        "source": {"url": args.source_url, "edition": args.edition, "license": args.license},
        "key": key_name,
        "keySignatureSharps": ks.sharps if ks is not None else 0,
        "timeSignature": args.time_sig or (ts.ratioString if ts is not None else "4/4"),
        "tempoBpm": bpm,
        "parts": {"right": part_entries(right), "left": part_entries(left)},
    }
    nm = max([e["measure"] for p in data["parts"].values() for e in p] or [0])
    data["measureCount"] = nm
    with open(args.output, "w") as f:
        json.dump(data, f, indent=1)
    print(f"wrote {args.output}: {nm} measures, "
          f"{sum(len(e['notes']) for e in data['parts']['right'])} RH notes, "
          f"{sum(len(e['notes']) for e in data['parts']['left'])} LH notes"
          + (f" (via MIDI {midi_used})" if midi_used else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--id", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--composer", required=True)
    ap.add_argument("--year", type=int)
    ap.add_argument("--source-url", default="")
    ap.add_argument("--edition", default="")
    ap.add_argument("--license", default="")
    ap.add_argument("--key", help='override, e.g. "G minor"')
    ap.add_argument("--time-sig", help='override, e.g. "3/4"')
    ap.add_argument("--tempo", type=int, help="suggested BPM")
    ap.add_argument("--parts", help="indices of right,left staves, e.g. 0,1")
    ap.add_argument("--split", type=int, default=60,
                    help="MIDI split point when the source has a single staff")
    ap.add_argument("--pickup", type=float,
                    help="MIDI/LilyPond input: anacrusis length in quarters (measure 0)")
    ap.add_argument("--unfold-repeats", action="store_true",
                    help=".ly input: write repeats out in playing order (needed when volta "
                         "endings create partial bars that MIDI cannot represent)")
    ap.add_argument("--quantize", help="MIDI quantisation divisors per quarter, default 8,6")
    ap.add_argument("--keep-midi", help="for .ly input: save the generated MIDI here")
    ap.add_argument("--allow-scheme", action="store_true",
                    help=".ly input: compile even if embedded Scheme was found (review first!)")
    convert(ap.parse_args())


if __name__ == "__main__":
    main()

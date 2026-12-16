#!/usr/bin/env python3
"""Validate a sight-reading JSON file.

  python3 -I validate_json.py PIECE.json [--source-midi SRC.mid] [--measures N]
      [--expect-right "G4 Bb4 ..."] [--expect-left "..."] [--render out.png --render-bars 8]

Checks:
  * schema sanity (fields, pitch name <-> midi agreement, measure fill)
  * regenerates MIDI from the JSON (ties merged) and compares the multiset of
    (onset, pitch) and note count against the source MIDI
  * expected opening pitches per hand (optional)
  * renders the first bars (JSON -> music21 -> MusicXML -> Verovio SVG -> PNG)
"""
import argparse
import collections
import json
import sys
from fractions import Fraction

import mido
from music21 import (chord, clef, duration, key, meter, note, pitch as m21pitch,
                     stream, tempo, tie)

PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def name_to_midi(n):
    step, rest = n[0], n[1:]
    alt = 0
    while rest and rest[0] in "#b":
        alt += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return (int(rest) + 1) * 12 + PC[step] + alt


def bar_len(ts):
    a, b = ts.split("/")
    return Fraction(int(a)) * Fraction(4, int(b))


def measure_starts(d):
    """Absolute start (quarters) per measure number. A measure 0 is a pickup."""
    bl = bar_len(d["timeSignature"])
    nums = sorted({e["measure"] for p in d["parts"].values() for e in p})
    starts, t = {}, Fraction(0)
    for m in nums:
        starts[m] = t
        if m == 0:
            end = max(Fraction(e["offset"]).limit_denominator(48)
                      + Fraction(e["duration"]).limit_denominator(48)
                      for p in d["parts"].values() for e in p if e["measure"] == 0)
            t += end
        else:
            t += bl
    return starts


def sounding_notes(d, hand):
    """Merge ties; return list of (onset, midi, dur) in quarters (Fractions)."""
    starts = measure_starts(d)
    out, open_ties = [], {}
    for e in d["parts"][hand]:
        on = starts[e["measure"]] + Fraction(e["offset"]).limit_denominator(48)
        du = Fraction(e["duration"]).limit_denominator(48)
        for n in e["notes"]:
            t = n.get("tie")
            key_ = (n["midi"], e.get("voice", 1))
            if t in ("stop", "continue") and key_ in open_ties:
                i = open_ties[key_]
                o, m, dd = out[i]
                out[i] = (o, m, on + du - o)
                if t == "stop":
                    del open_ties[key_]
                continue
            out.append((on, n["midi"], du))
            if t == "start":
                open_ties[key_] = len(out) - 1
    return out


def check_schema(d):
    errs = []
    for k in ("id", "title", "composer", "source", "key", "timeSignature", "tempoBpm", "parts"):
        if k not in d:
            errs.append(f"missing {k}")
    bl = bar_len(d["timeSignature"])
    for hand in ("right", "left"):
        fill = collections.defaultdict(Fraction)
        for e in d["parts"][hand]:
            if e["rest"] != (len(e["notes"]) == 0):
                errs.append(f"{hand} m{e['measure']}@{e['offset']}: rest flag mismatch")
            for n in e["notes"]:
                if name_to_midi(n["pitch"]) != n["midi"]:
                    errs.append(f"{hand} m{e['measure']}: {n['pitch']} != midi {n['midi']}")
            if e.get("voice", 1) == 1:
                end = Fraction(e["offset"]).limit_denominator(48) + Fraction(e["duration"]).limit_denominator(48)
                fill[e["measure"]] = max(fill[e["measure"]], end)
        for m, f in fill.items():
            if m != 0 and f > bl + Fraction(1, 1000):
                errs.append(f"{hand} m{m}: voice-1 content ends at {float(f)} > bar {float(bl)}")
    return errs


def write_midi(d, path, tpq=480):
    mf = mido.MidiFile(ticks_per_beat=tpq)
    for hand, ch in (("right", 0), ("left", 1)):
        tr = mido.MidiTrack()
        mf.tracks.append(tr)
        ev = []
        for on, m, du in sounding_notes(d, hand):
            ev.append((int(on * tpq), 1, m))
            ev.append((int((on + du) * tpq), 0, m))
        ev.sort()
        last = 0
        for t, typ, m in ev:
            tr.append(mido.Message("note_on" if typ else "note_off", channel=ch,
                                   note=m, velocity=64 if typ else 0, time=t - last))
            last = t
    mf.save(path)


def midi_onsets(path):
    """(onset in quarters rounded to 1/48, pitch) multiset from any MIDI file."""
    mf = mido.MidiFile(path)
    tpq = mf.ticks_per_beat
    res = collections.Counter()
    for tr in mf.tracks:
        t = 0
        for msg in tr:
            t += msg.time
            if msg.type == "note_on" and msg.velocity > 0 and getattr(msg, "channel", 0) != 9:
                res[(round(t / tpq * 48) / 48, msg.note)] += 1
    return res


def to_music21(d, max_bars=None):
    sc = stream.Score()
    ts = d["timeSignature"]
    tonic, mode = d["key"].split()
    for hand, cl in (("right", clef.TrebleClef()), ("left", clef.BassClef())):
        p = stream.Part(id=hand)
        measures = {}
        for e in d["parts"][hand]:
            if max_bars and e["measure"] > max_bars:
                continue
            m = measures.get(e["measure"])
            if m is None:
                m = measures[e["measure"]] = stream.Measure(number=e["measure"])
            v = m.getElementById(str(e.get("voice", 1)))
            if v is None:
                v = stream.Voice(id=str(e.get("voice", 1)))
                m.insert(0, v)
            if e["rest"]:
                el = note.Rest(quarterLength=e["duration"])
            else:
                ns = []
                for n in e["notes"]:
                    nn = note.Note(n["pitch"].replace("b", "-") if len(n["pitch"]) > 2 and n["pitch"][1] == "b" else n["pitch"])
                    if "tie" in n:
                        nn.tie = tie.Tie(n["tie"])
                    ns.append(nn)
                el = ns[0] if len(ns) == 1 else chord.Chord(ns)
                el.quarterLength = e["duration"]
            v.insert(e["offset"], el)
        first = True
        for num in sorted(measures):
            m = measures[num]
            if first:
                m.insert(0, cl)
                m.insert(0, key.Key(tonic.replace("b", "-") if len(tonic) > 1 else tonic, mode))
                m.insert(0, meter.TimeSignature(ts))
                first = False
            for v in m.voices:
                if str(v.id) != "1":
                    v.makeRests(fillGaps=True, hideRests=True, inPlace=True,
                                refStreamOrTimeRange=[0, float(bar_len(ts))])
            if len(m.voices) == 1:
                m.flattenUnnecessaryVoices(force=True, inPlace=True)
            p.append(m)
        sc.insert(0, p)
    return sc


def render(d, out_png, bars):
    import cairosvg
    import tempfile
    import verovio
    sc = to_music21(d, bars)
    tmp = tempfile.mkdtemp()
    xml = sc.write("musicxml", fp=f"{tmp}/excerpt.musicxml")
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": 2100, "pageHeight": 2970, "scale": 45, "adjustPageHeight": True,
                   "footer": "none", "header": "none"})
    tk.loadFile(str(xml))
    svg = tk.renderToSVG(1)
    cairosvg.svg2png(bytestring=svg.encode(), write_to=out_png, background_color="white")
    return out_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json")
    ap.add_argument("--source-midi")
    ap.add_argument("--measures", type=int, help="expected measure count")
    ap.add_argument("--expect-right", help="space-separated opening pitches (onset order, chord tones low->high)")
    ap.add_argument("--expect-left")
    ap.add_argument("--tolerance", type=float, default=0.0625,
                    help="onset tolerance in quarters for the MIDI comparison")
    ap.add_argument("--regen-midi", help="where to write the regenerated MIDI")
    ap.add_argument("--render")
    ap.add_argument("--render-bars", type=int, default=8)
    a = ap.parse_args()
    d = json.load(open(a.json))
    ok = True

    errs = check_schema(d)
    print(f"schema: {'OK' if not errs else str(len(errs)) + ' problems'}")
    for e in errs[:20]:
        print("   ", e)
    ok &= not errs

    nm = max(e["measure"] for p in d["parts"].values() for e in p)
    print(f"measures: {nm}" + (f" (expected {a.measures})" if a.measures else ""))
    if a.measures and nm != a.measures:
        ok = False

    for hand, exp in (("right", a.expect_right), ("left", a.expect_left)):
        if not exp:
            continue
        exp = exp.split()
        got = [n["pitch"] for e in d["parts"][hand] for n in e["notes"] if n.get("tie") not in ("stop", "continue")][:len(exp)]
        good = [name_to_midi(x) for x in got] == [name_to_midi(x) for x in exp]
        print(f"opening {hand}: {'OK' if good else 'MISMATCH'}\n    got      {' '.join(got)}\n    expected {' '.join(exp)}")
        ok &= good

    if a.source_midi:
        regen = a.regen_midi or a.json.replace(".json", ".regen.mid").replace("/music/", "/music/build/") if "/music/" in a.json else a.json.replace(".json", ".regen.mid")
        write_midi(d, regen)
        src, new = midi_onsets(a.source_midi), midi_onsets(regen)
        # align: shift so first onsets coincide (MIDI files may start with silence/pickup)
        s0, n0 = min(k[0] for k in src), min(k[0] for k in new)
        src = collections.Counter({(k[0] - s0, k[1]): v for k, v in src.items()})
        new = collections.Counter({(k[0] - n0, k[1]): v for k, v in new.items()})
        miss, extra = src - new, new - src
        # tolerate small onset shifts (grace notes/ornaments quantised onto the beat)
        exact = sum(miss.values()) == 0 and sum(extra.values()) == 0
        for k in list(miss.elements()):
            cand = [e for e in extra if e[1] == k[1] and abs(e[0] - k[0]) <= a.tolerance and extra[e] > 0]
            if cand:
                e = min(cand, key=lambda e: abs(e[0] - k[0]))
                extra[e] -= 1
                miss[k] -= 1
                print(f"    within tolerance: pitch {k[1]} at {k[0]:.4f} -> {e[0]:.4f}")
        miss, extra = +miss, +extra
        print(f"round-trip MIDI: source {sum(src.values())} notes, regenerated {sum(new.values())} notes; "
              f"missing {sum(miss.values())}, extra {sum(extra.values())}")
        for k in list(miss)[:10]:
            print("    missing", k)
        for k in list(extra)[:10]:
            print("    extra", k)
        pcs = lambda c: collections.Counter({k[1]: 0 for k in c}) + collections.Counter([k[1] for k in c.elements()])
        print(f"    pitch histogram identical: {pcs(src) == pcs(new)}")
        ok &= not miss and not extra

    if a.render:
        render(d, a.render, a.render_bars)
        print(f"rendered first {a.render_bars} bars -> {a.render}")
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

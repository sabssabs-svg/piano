#!/usr/bin/env python3
"""Convert music/*.json (score_to_json schema) into compact app files for drawing.

Per measure and hand, all voices are merged into onset groups (one chord per
onset). Each group's duration runs to the next onset (or its longest note),
split into notatable values joined by ties. Output: app/pieces/<id>.json and
app/pieces/catalog.json.
"""
import json, sys, os
from fractions import Fraction as F

# quarter-length -> (vexflow duration, dots, tuplet)
VALUES = [
    (F(4), 'w', 0, 0), (F(3), 'h', 1, 0), (F(2), 'h', 0, 0), (F(3, 2), 'q', 1, 0),
    (F(1), 'q', 0, 0), (F(3, 4), '8', 1, 0), (F(2, 3), 'q', 0, 3), (F(1, 2), '8', 0, 0),
    (F(3, 8), '16', 1, 0), (F(1, 3), '8', 0, 3), (F(1, 4), '16', 0, 0), (F(1, 6), '16', 0, 3),
    (F(1, 8), '32', 0, 0), (F(1, 12), '32', 0, 3), (F(1, 16), '64', 0, 0),
]


def q(x):
    return F(x).limit_denominator(48)


def split(dur):
    """Greedy split of a duration into notatable values."""
    out = []
    while dur > 0:
        for v, d, dots, t in VALUES:
            if v <= dur:
                out.append((v, d, dots, t))
                dur -= v
                break
        else:
            break  # remainder below 1/16 quarter: drop
    return out


def vf_key(pitch):
    # "C#5" -> "c#/5", "Bb3" -> "bb/3"
    i = len(pitch) - 1
    while pitch[i - 1].isdigit() or pitch[i - 1] == '-':
        i -= 1
    return pitch[:i].lower() + '/' + pitch[i:]


def hand_measure(entries, mlen, legato=F(0)):
    groups = {}
    for e in entries:
        if e.get('rest') or not e['notes']:
            continue
        on = q(e['offset'])
        g = groups.setdefault(on, {})
        for n in e['notes']:
            attacked = n.get('tie') not in ('stop', 'continue')
            cur = g.get(n['midi'])
            dur = q(e['duration'])
            if cur is None or dur > cur[1]:
                g[n['midi']] = (n['pitch'], dur, attacked or (cur[2] if cur else False))
    ons = sorted(groups)
    events = []

    def rest(at, dur):
        for v, d, dots, t in split(dur):
            events.append({'o': float(at), 'd': d, 'x': dots, 't': t, 'r': 1})
            at += v

    pos = F(0)
    if not ons:
        rest(F(0), mlen)
        return events
    if ons[0] > 0:
        rest(F(0), ons[0])
    for i, on in enumerate(ons):
        end = ons[i + 1] if i + 1 < len(ons) else max(mlen, on)
        gap = end - on
        g = groups[on]
        longest = max(v[1] for v in g.values())
        dur = min(gap, longest) if longest > 0 else gap
        if gap - dur <= legato:  # performance-MIDI articulation gaps: don't notate as rests
            dur = gap
        if dur <= 0:
            continue
        notes = sorted(g.items())
        pieces = split(dur)
        at = on
        for j, (v, d, dots, t) in enumerate(pieces):
            events.append({
                'o': float(at), 'd': d, 'x': dots, 't': t,
                'k': [vf_key(p[0]) for _, p in notes],
                'm': [m for m, _ in notes],
                # only the first piece is played; later pieces are tied continuations
                'a': [1 if (j == 0 and p[2]) else 0 for _, p in notes],
                'tie': 1 if j + 1 < len(pieces) else 0,
            })
            at += v
        if dur < gap:
            rest(on + dur, gap - dur)
    return events


def convert(path, outdir, legato=F(0)):
    d = json.load(open(path))
    num, den = (int(x) for x in d['timeSignature'].split('/'))
    tslen = F(num * 4, den)
    by = {'right': {}, 'left': {}}
    for h in by:
        for e in d['parts'][h]:
            by[h].setdefault(e['measure'], []).append(e)
    nums = sorted(set(by['right']) | set(by['left']))
    measures, start = [], F(0)
    for n in nums:
        ents = by['right'].get(n, []) + by['left'].get(n, [])
        content = max((q(e['offset']) + q(e['duration']) for e in ents), default=tslen)
        mlen = content if n == 0 else tslen
        if n != 0 and content > tslen:
            mlen = content  # irregular bar: keep everything
        measures.append({'n': n, 's': float(start), 'len': float(mlen),
                         'r': hand_measure(by['right'].get(n, []), mlen, legato),
                         'l': hand_measure(by['left'].get(n, []), mlen, legato)})
        start += mlen
    meta = {k: d.get(k) for k in ('id', 'title', 'composer', 'year', 'key', 'timeSignature', 'tempoBpm')}
    meta['sharps'] = d.get('keySignatureSharps', 0)
    meta['source'] = d['source']
    out = dict(meta, measures=measures)
    os.makedirs(outdir, exist_ok=True)
    json.dump(out, open(os.path.join(outdir, d['id'] + '.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
    return meta, len(measures)


if __name__ == '__main__':
    args = sys.argv[1:]
    legato = F(0)
    if args[0] == '--legato':
        legato = F(args[1]); args = args[2:]
    outdir = args[0]
    cat = []
    for p in args[1:]:
        meta, n = convert(p, outdir, legato)
        cat.append({'id': meta['id'], 'title': meta['title'], 'composer': meta['composer'], 'bars': n})
        print(meta['id'], n)
    json.dump(cat, open(os.path.join(outdir, 'catalog.json'), 'w'), ensure_ascii=False, indent=0)

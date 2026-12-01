"""Measure a melody against what real, loved melodies tend to do.

A melody is a list of notes (midi, duration_in_beats); midi None is a rest. Use it like this:

    from melody_score import measure, report
    print(report(measure([(72, 1), (76, 1), (79, 1), (81, 1.5), (79, .5), (77, 2)], tonic=0, mode='major')))

Run it as a script with notes in text form:

    ../../../.venv/bin/python melody_score.py "C5:1 E5:1 G5:1 A5:1.5 G5:.5 F5:2" --tonic C --mode major

The target ranges in TARGETS come from corpus_study.py: real melodies measured in music21's corpus
(Bach chorale sopranos, Essen European folk songs, Irish tunes). See reference.md.
"""
import sys, math, re
from collections import Counter

NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
# Krumhansl–Kessler key profiles: how well each scale degree fits a key, as listeners rate it
KK_MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KK_MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]


def parse(text):
    """'C5:1 E5:.5 r:1 F#4:2' -> [(72, 1.0), (76, .5), (None, 1.0), (66, 2.0)]"""
    out = []
    for tok in text.split():
        p, d = tok.split(':')
        if p.lower() == 'r':
            out.append((None, float(d))); continue
        m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', p)
        pc = NAMES[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]]
        out.append((12 * (int(m[3]) + 1) + pc, float(d)))
    return out


def _corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else 0.0


def measure(notes, tonic=None, mode=None):
    """Returns a dict of measures. tonic: pitch class 0..11 (None = detect), mode: 'major' / 'minor' / None."""
    ps = [p for p, _ in notes if p is not None]
    ds = [d for p, d in notes if p is not None]
    if len(ps) < 4:
        raise ValueError('need at least 4 pitched notes')
    iv = [b - a for a, b in zip(ps, ps[1:])]
    n = len(iv)
    m = {}
    # --- pitch ---
    m['notes'] = len(ps)
    m['range'] = max(ps) - min(ps)
    m['steps'] = sum(1 for x in iv if 1 <= abs(x) <= 2) / n          # moves by a half or whole step
    m['repeats'] = sum(1 for x in iv if x == 0) / n
    m['leaps'] = sum(1 for x in iv if abs(x) >= 5) / n                # a fourth or more
    m['mean_interval'] = sum(abs(x) for x in iv) / n
    m['big_leaps'] = sum(1 for x in iv if abs(x) > 12)                # beyond an octave: almost never
    # after a leap of a fourth or more, does the line turn back?
    after = [(a, b) for a, b in zip(iv, iv[1:]) if abs(a) >= 5 and b != 0]
    m['leap_turns_back'] = (sum(1 for a, b in after if a * b < 0) / len(after)) if after else None
    # big leaps go up, small steps go down (the usual tilt)
    up_leaps = sum(1 for x in iv if x >= 5); dn_leaps = sum(1 for x in iv if x <= -5)
    m['leaps_up_share'] = up_leaps / (up_leaps + dn_leaps) if up_leaps + dn_leaps else None
    up_steps = sum(1 for x in iv if 1 <= x <= 2); dn_steps = sum(1 for x in iv if -2 <= x <= -1)
    m['steps_down_share'] = dn_steps / (up_steps + dn_steps) if up_steps + dn_steps else None
    # contour: where is the high point, and does it happen only once?
    top = max(ps)
    m['peak_position'] = ps.index(top) / (len(ps) - 1)
    m['peak_count'] = ps.count(top)
    # how often the same direction continues 4+ moves in a row (long runs feel like scales, not tunes)
    run, longest = 1, 1
    for a, b in zip(iv, iv[1:]):
        run = run + 1 if a * b > 0 else 1; longest = max(longest, run)
    m['longest_run'] = longest
    # --- key ---
    w = [0.0] * 12
    for p, d in zip(ps, ds): w[p % 12] += d
    best = None
    for t in range(12):
        for name, prof in (('major', KK_MAJOR), ('minor', KK_MINOR)):
            r = _corr(w, prof[-t:] + prof[:-t])
            if best is None or r > best[0]: best = (r, t, name)
    m['key_detected'] = f"{['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B'][best[1]]} {best[2]}"
    if tonic is None: tonic, mode = best[1], best[2]
    prof = KK_MAJOR if (mode or 'major') == 'major' else KK_MINOR
    m['key_fit'] = _corr(w, prof[-tonic:] + prof[:-tonic])
    m['ends_on_tonic'] = ps[-1] % 12 == tonic
    m['ends_on_chord'] = (ps[-1] - tonic) % 12 in ((0, 4, 7) if (mode or 'major') == 'major' else (0, 3, 7))
    m['final_approach'] = iv[-1]
    # --- repetition: memorable tunes reuse their own ideas ---
    grams = [tuple(iv[i:i + 3]) for i in range(n - 2)]
    c = Counter(grams)
    m['motif_reuse'] = (sum(v for v in c.values() if v > 1) / len(grams)) if grams else 0
    rg = [tuple(ds[i:i + 3]) for i in range(len(ds) - 2)]
    cr = Counter(rg)
    m['rhythm_reuse'] = (sum(v for v in cr.values() if v > 1) / len(rg)) if rg else 0
    # --- rhythm ---
    cd = Counter(ds)
    m['distinct_durations'] = len(cd)
    m['top2_duration_share'] = sum(v for _, v in cd.most_common(2)) / len(ds)
    # nPVI: how much each duration differs from the next (0 = all equal; speech-like rhythms ~ 40-60)
    pairs = [(a, b) for a, b in zip(ds, ds[1:])]
    m['npvi'] = 100 * sum(abs(a - b) / ((a + b) / 2) for a, b in pairs) / len(pairs)
    m['final_longest'] = ds[-1] >= max(ds[:-1])
    m['rests'] = sum(1 for p, _ in notes if p is None)
    return m


# The middle 80% (10th..90th percentile) of Bach chorale sopranos and Essen folk songs, from corpus_study.py.
# A value outside is not wrong; it is unusual and should be on purpose.
TARGETS = {
    'steps':              (0.42, 0.82),
    'repeats':            (0.03, 0.30),
    'leaps':              (0.02, 0.20),
    'mean_interval':      (1.4, 2.9),
    'range':              (8, 19),
    'leap_turns_back':    (0.50, 1.00),
    'peak_position':      (0.05, 0.85),
    'peak_count':         (1, 6),
    'longest_run':        (3, 6),
    'key_fit':            (0.55, 0.95),
    'motif_reuse':        (0.10, 0.80),
    'rhythm_reuse':       (0.75, 1.00),
    'distinct_durations': (2, 5),
    'top2_duration_share': (0.76, 1.00),
    'npvi':               (10, 60),
}


def report(m):
    lines = []
    for k, v in m.items():
        flag = ''
        if k in TARGETS and v is not None:
            lo, hi = TARGETS[k]
            flag = '  ok' if lo <= v <= hi else f'  <- unusual (real melodies: {lo}..{hi})'
        vs = f'{v:.2f}' if isinstance(v, float) else str(v)
        lines.append(f'{k:22s} {vs:>12s}{flag}')
    return '\n'.join(lines)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('notes'); ap.add_argument('--tonic'); ap.add_argument('--mode')
    a = ap.parse_args()
    t = None
    if a.tonic:
        t = NAMES[a.tonic[0]] + {'#': 1, 'b': -1}.get(a.tonic[1:2], 0)
    print(report(measure(parse(a.notes), t % 12 if t is not None else None, a.mode)))

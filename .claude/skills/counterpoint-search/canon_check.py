"""Does a line work against a copy of itself? Tries every delay (and transposition) for a canon, an inversion
or a mirror, counts the clashes where both voices sound, and prints the best.

  ../../.venv/bin/python ../../.claude/skills/counterpoint-search/canon_check.py "C5:1 E5:1 G5:1 ..." --kind canon --grid .5

kinds:
  canon   the copy enters later, moved by --trans semitones (default: tries 0, -12, -7, -5, -24)
  invert  the copy is upside down around --axis (MIDI), x -> 2*axis - x
  mirror  the copy is the line reflected so the white keys stay white: x -> 136 - x (axis A-flat 4), or --axis
Consonant intervals (mod 12): unison, 3rds, 5th, 6ths, octave; the 4th counts as a clash between two voices,
as in species counterpoint. Delays tried: every multiple of --grid up to --max-delay beats; --prime-delays only
tries delays that are a prime number of grid steps. Overlaps shorter than --min-overlap of the line are skipped,
so a copy that barely meets the line cannot win."""
import argparse, sys
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'piano-sketch'))
from sketch import voice

CONS = {0, 3, 4, 7, 8, 9}

def sounding(notes, grid):
    g = {}
    for b, d, m, c in notes:
        k = round(b / grid)
        for j in range(max(1, round(d / grid))): g[k + j] = m
    return g

def score(a, b):
    both = [k for k in a if k in b]
    bad = [k for k in both if abs(a[k] - b[k]) % 12 not in CONS]
    cross = sum(1 for k in both if b[k] > a[k])
    return len(bad), len(both), cross, bad

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('line')
    ap.add_argument('--kind', choices=['canon', 'invert', 'mirror'], default='canon')
    ap.add_argument('--trans', type=int, nargs='*')
    ap.add_argument('--axis', type=float)
    ap.add_argument('--grid', type=float, default=0.5)
    ap.add_argument('--max-delay', type=float, default=8)
    ap.add_argument('--prime-delays', action='store_true')
    ap.add_argument('--top', type=int, default=5)
    ap.add_argument('--min-overlap', type=float, default=0.5, help='share of the line both voices must sound together')
    a = ap.parse_args()
    notes, _ = voice(a.line)
    base = sounding(notes, a.grid)
    if a.kind == 'canon':
        maps = [(f'trans {t:+d}', lambda m, t=t: m + t) for t in (a.trans if a.trans else [0, -12, -7, -5, -24])]
    else:
        S = 2 * a.axis if a.axis is not None else (136 if a.kind == 'mirror' else 2 * notes[0][2])
        maps = [(f'x -> {S:g} - x', lambda m, S=S: int(S - m))]
    steps = range(0 if a.kind != 'canon' else 1, int(a.max_delay / a.grid) + 1)
    if a.prime_delays: steps = [s for s in steps if s > 1 and all(s % q for q in range(2, int(s ** .5) + 1))]
    res = []
    for name, f in maps:
        for s in steps:
            other = {k + s: f(m) for k, m in base.items()}
            bad, n, cross, where = score(base, other)
            if n >= a.min_overlap * len(base): res.append((bad / n, bad, n, s * a.grid, name, cross, where))
    res.sort(key=lambda r: (r[0], -r[2]))
    for r in res[:a.top]:
        print(f'delay {r[3]:g} beats, {r[4]}: {r[1]} clashes in {r[2]} shared {a.grid:g}-beat slots'
              + (f', voices cross {r[5]}x' if r[5] else '') + (f'; clashes at beats {[k * a.grid for k in r[6][:8]]}' if r[6] else ''))

if __name__ == '__main__':
    main()

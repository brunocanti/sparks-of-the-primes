"""Measure real melodies with melody_score.measure and print percentiles per measure.
Needs music21 (pip install music21). Run: ../../../.venv/bin/python corpus_study.py
Corpora (all shipped with music21): Bach chorale sopranos, Essen European folk songs, Ryan's Mammoth (Irish tunes)."""
import sys, os, json, random, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from music21 import corpus, note, chord
from melody_score import measure

random.seed(7)


def melody_of(part):
    out = []
    for el in part.flatten().notesAndRests:
        d = float(el.quarterLength)
        if d <= 0: continue
        if isinstance(el, note.Note): out.append((el.pitch.midi, d))
        elif isinstance(el, chord.Chord): out.append((max(p.midi for p in el.pitches), d))
        else: out.append((None, d))
    while out and out[0][0] is None: out.pop(0)
    while out and out[-1][0] is None: out.pop()
    return out


def key_of(s):
    try:
        k = s.analyze('key'); return k.tonic.pitchClass, k.mode
    except Exception:
        return None, None


def collect(name, scores, limit):
    rows = []
    for s in scores:
        if len(rows) >= limit: break
        try:
            parts = s.parts if hasattr(s, 'parts') and len(s.parts) else [s]
            mel = melody_of(parts[0])
            if sum(1 for p, _ in mel if p) < 12: continue
            t, mo = key_of(s)
            rows.append(measure(mel, t, mo))
        except Exception:
            continue
    print(f'{name}: {len(rows)} melodies', file=sys.stderr)
    return rows


def chorales():
    for c in corpus.chorales.Iterator(): yield c

def essen():
    for path in sorted(corpus.getComposer('essenFolksong'))[:6]:
        op = corpus.parse(path)
        for s in getattr(op, 'scores', [op]): yield s

def irish():
    paths = list(corpus.getComposer('ryansMammoth')); random.shuffle(paths)
    for p in paths:
        try: yield corpus.parse(p)
        except Exception: continue


sets = {'bach_chorales': collect('bach_chorales', chorales(), 300),
        'essen_folk': collect('essen_folk', essen(), 600),
        'irish_tunes': collect('irish_tunes', irish(), 300)}

KEYS = ['steps', 'repeats', 'leaps', 'mean_interval', 'range', 'leap_turns_back', 'leaps_up_share', 'steps_down_share',
        'peak_position', 'peak_count', 'longest_run', 'key_fit', 'motif_reuse', 'rhythm_reuse',
        'distinct_durations', 'top2_duration_share', 'npvi']
def pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(q * len(xs)))]
table = {}
for name, rows in sets.items():
    table[name] = {}
    for k in KEYS:
        xs = [r[k] for r in rows if r.get(k) is not None]
        table[name][k] = [round(pct(xs, q), 2) for q in (0.1, 0.5, 0.9)]
    for k in ('ends_on_tonic', 'ends_on_chord', 'final_longest'):
        table[name][k] = round(sum(1 for r in rows if r[k]) / len(rows), 2)
    table[name]['final_approach_step_down'] = round(sum(1 for r in rows if r['final_approach'] in (-1, -2)) / len(rows), 2)
json.dump(table, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corpus_stats.json'), 'w'), indent=1)
print(f"{'measure':22s}" + ''.join(f'{n:>26s}' for n in sets))
for k in KEYS + ['ends_on_tonic', 'ends_on_chord', 'final_longest', 'final_approach_step_down']:
    print(f'{k:22s}' + ''.join(f'{str(table[n][k]):>26s}' for n in sets))

"""Hear an idea in a minute: one or more voices in, Salamander piano wav + m4a out.

  ../../.venv/bin/python ../../.claude/skills/piano-sketch/sketch.py "C5:1 E5:1 G5:2" "C3:4" --bpm 80 --out sketches/out/idea

Each argument is a voice: notes as Name+octave:beats (r:1 is a rest), an optional ~cents to retune a note
(E5~-14:1 is a pure major third above C). Voices start together. --pedal holds the pedal over each bar."""
import argparse, os, re, subprocess, sys
import numpy as np
from scipy.io import wavfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'keys', '_template'))
import sampler

NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def voice(text):
    """'C5:1 E5~-14:.5 r:1' -> [(beat, beats, midi|None, cents)]"""
    out, t = [], 0.0
    for tok in text.split():
        p, d = tok.rsplit(':', 1)
        cents = 0.0
        if '~' in p: p, c = p.split('~'); cents = float(c)
        if p.lower() != 'r':
            m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', p)
            if not m: sys.exit(f'bad note: {tok}')
            out.append((t, float(d), 12 * (int(m[3]) + 1) + NAMES[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]], cents))
        t += float(d)
    return out, t

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('voices', nargs='+')
    ap.add_argument('--bpm', type=float, default=72)
    ap.add_argument('--beats-per-bar', type=int, default=4)
    ap.add_argument('--pedal', action='store_true')
    ap.add_argument('--vel', type=int, default=58)
    ap.add_argument('--out', default='sketch')
    a = ap.parse_args()
    q = 60.0 / a.bpm
    ev, total = [], 0.0
    for i, v in enumerate(a.voices):
        notes, end = voice(v)
        total = max(total, end)
        for b, d, m, c in notes:
            ev.append((b * q, d * q * 0.97, m, a.vel - 8 * i, c))   # lower voices a little softer
    ped = []
    if a.pedal:
        bar = a.beats_per_bar
        ped = [(k * bar * q + 0.02, (k + 1) * bar * q - 0.03) for k in range(int(np.ceil(total / bar)))]
    x = sampler.render_events(ev, ped, total * q + 3.0)
    x = x / (np.abs(x).max() + 1e-9) * 0.89
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wavfile.write(a.out + '.wav', sampler.SR, (x * 32767).astype(np.int16))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a.out + '.wav', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                    '-c:a', 'aac', '-b:a', '192k', a.out + '.m4a'], check=True)
    print(f'{a.out}.wav and {a.out}.m4a, {total * q + 3.0:.1f} s')

if __name__ == '__main__':
    main()

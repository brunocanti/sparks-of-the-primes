"""A starter sketch: the first primes as a melody, so the folder makes sound on day one.

Pitch: each prime p plays degree p mod 7 of the major scale (2 -> D, 3 -> E, 5 -> G, 7 -> C, ...).
Rhythm: each note lasts until the next prime, one eighth note per unit of the gap (3 -> 5 is two eighths).
Change TONIC, the rule or the rhythm, run again, listen to out/primes.m4a."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
from scipy.io import wavfile
import sampler

TONIC = 60                                  # C4; use 61 for C#/Db, 62 for D, ...
SCALE = [0, 2, 4, 5, 7, 9, 11]              # major; [0, 2, 3, 5, 7, 8, 10] for natural minor
EIGHTH = 0.28                               # seconds
PRIMES = [p for p in range(2, 80) if all(p % q for q in range(2, int(p ** .5) + 1))]

ev, ped, t = [], [], 0.0
for p, nxt in zip(PRIMES, PRIMES[1:] + [PRIMES[-1] + 6]):
    gap = nxt - p
    midi = TONIC + 12 + SCALE[p % 7]
    ev.append((t, gap * EIGHTH * 0.97, midi, 58))
    ev.append((t, gap * EIGHTH * 0.97, TONIC - 12 + SCALE[p % 7], 40))   # the same note, two octaves down
    ped.append((t + 0.02, t + gap * EIGHTH - 0.03))
    t += gap * EIGHTH

os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
x = sampler.render_events(ev, ped, t + 3.0)
x = x / (np.abs(x).max() + 1e-9) * 0.89
wav, m4a = (os.path.join(HERE, 'out', 'primes' + e) for e in ('.wav', '.m4a'))
wavfile.write(wav, sampler.SR, (x * 32767).astype(np.int16))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                '-c:a', 'aac', '-b:a', '192k', m4a], check=True)
print(m4a)

"""English subtitles (.srt) and YouTube chapter times for the long film, from the scenes' own CAPS.

Each caption's authored window (a, b) goes through the same clock as the picture (G inverted), then the scene's
place in the film, then the opening. Run: python make_srt.py  ->  out/The_Music_of_the_Primes_long.en.srt
"""
import os, sys
os.environ.setdefault('PREVIEW', '0')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scenes
from scenes import CUES, WARP, cap_lines, SECTIONS
from opening import OPEN


def real(cls, g):
    """Scene-local real seconds at authored time g (inverse of Timed.G)."""
    M0 = CUES['mix0'][cls.__name__]; W0 = WARP.W(M0)
    t = WARP.W(M0 + (g - cls.START) * cls.SC) - W0
    return min(max(t, 0.0), CUES['scene_real'][cls.__name__])


def stamp(s):
    ms = int(round(s * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s_, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s_:02d},{ms:03d}'


rows, starts, t0 = [], {}, OPEN
for name in CUES['order']:
    cls = getattr(scenes, name)
    starts[name] = t0
    for text, a, b in cls.CAPS:
        rows.append((t0 + real(cls, a), t0 + real(cls, b), '\n'.join(cap_lines(text))))
    t0 += CUES['scene_real'][name]
rows.sort()
for (a, b, _), (a2, _, _) in zip(rows, rows[1:]):
    assert b <= a2 + 0.05, f'captions overlap at {a:.1f}s'
out = os.path.join(HERE, 'out', 'The_Music_of_the_Primes_long.en.srt')
with open(out, 'w') as f:
    for i, (a, b, text) in enumerate(rows, 1):
        f.write(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n')
print(f'{len(rows)} captions, film {t0:.1f} s -> {out}')
for name, s in starts.items():
    print(f'{int(s) // 60}:{int(s) % 60:02d}  {name}  {SECTIONS.get(name, "")}')

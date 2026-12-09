"""English subtitles (.srt) for the C# minor film, read off the picture itself.

The film draws its words in four ways (CAPS, the nocturne, the fugue, the way back); rather than redo each one's clock,
this samples frame_film every STEP seconds and records which captions are on screen, then merges the runs.
Run: python make_srt.py [--jobs N]  ->  out/the-music-of-the-primes-c-sharp-minor.en.srt
"""
import os, sys
import multiprocessing as mp
from PIL import ImageDraw

STEP = 0.2
_seen = []


def _patch(film):
    words0 = film.words
    def words(d, txt, age, al, *a, **k):
        if age >= 0 and al > 0.05: _seen.append(txt)
        return words0(d, txt, age, al, *a, **k)
    film.words = words
    mt0 = ImageDraw.ImageDraw.multiline_text
    def mt(self, xy, text, *a, **k):
        if text.strip(): _seen.append(text)
        return mt0(self, xy, text, *a, **k)
    ImageDraw.ImageDraw.multiline_text = mt


def _init():
    global film
    sys.argv = [sys.argv[0]]
    import film as f
    film = f; _patch(film)


def _at(i):
    _seen.clear(); film.frame_film(i * STEP)
    return i, tuple(dict.fromkeys(_seen))


def _span(ij):
    """A run of frames in order. Some scenes cache their last picture, so the run starts one frame early."""
    i, j = ij
    if i: _at(i - 1)
    return [_at(k) for k in range(i, j)]


MAXC = 47


def wrap(text):
    toks, depth = [''], 0                  # a space inside brackets does not break: ζ(½ + it) stays whole
    for ch in text:
        depth += (ch == '(') - (ch == ')')
        if ch == ' ' and depth == 0: toks.append('')
        else: toks[-1] += ch
    out, line = [], ''
    for w in toks:
        if line and len(line) + 1 + len(w) > MAXC: out.append(line); line = w
        else: line = (line + ' ' + w).strip()
    return out + [line]


def lines(caps):
    """At most two lines of at most 47 characters, as on screen; a formula keeps its own line."""
    paras = [' '.join(p.split()) for c in caps for p in c.split('\n\n')]
    keep = [l for c in caps for l in c.replace('\n\n', '\n').split('\n')]
    if len(keep) <= 2 and all(len(l) <= MAXC for l in keep): return '\n'.join(keep)
    if len(paras) == 2 and all(len(p) <= MAXC for p in paras): return '\n'.join(paras)
    out = wrap(' '.join(paras))
    if len(out) > 2 and len(keep) <= 2: out = keep          # no two lines of 47 fit: keep the lines as on screen
    assert len(out) <= 2, out
    return '\n'.join(out)


def stamp(s):
    ms = int(round(s * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s_, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s_:02d},{ms:03d}'


if __name__ == '__main__':
    jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 1
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    _init(); n = int(film.GRAND / STEP)
    with mp.get_context('fork').Pool(jobs) as pool:
        cuts = list(range(0, n, 50)) + [n]
        res = dict(r for part in pool.imap_unordered(_span, zip(cuts, cuts[1:])) for r in part)
    runs, cur, t0 = [], (), 0.0
    for i in range(n + 1):
        s = res.get(i, ())
        if s != cur:
            if cur: runs.append([t0, i * STEP, cur])
            cur, t0 = s, i * STEP
    # one cue per thought: the same words after a blink (< GAP s) continue the cue, and words that grow by another
    # caption (the 30,030 lines arrive one by one) join it, so the reader gets the whole sentence at once
    GAP, merged = 0.7, []
    for a, b, s in runs:
        if merged and a - merged[-1][1] <= GAP and (s == merged[-1][2] or s[:len(merged[-1][2])] == merged[-1][2]):
            merged[-1][1], merged[-1][2] = b, s
        else:
            merged.append([a, b, s])
    cues = [(a, b, lines(s)) for a, b, s in merged if b - a >= 0.5]
    short = [f'{stamp(a)} on for {b - a:.1f} s, needs {len(t.replace(chr(10), "")) / 14 + .5:.1f} s: {t!r}'
             for a, b, t in cues if b - a < len(t.replace('\n', '')) / 14 + .5 - .05]
    assert not short, '\n'.join(short)                 # series rule: time to read, ≥ chars/14 + 0.5 s (from the F♯ film)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'the-music-of-the-primes-c-sharp-minor.en.srt')
    with open(out, 'w') as f:
        for k, (a, b, txt) in enumerate(cues, 1):
            f.write(f'{k}\n{stamp(a)} --> {stamp(b)}\n{txt}\n\n')
    print(f'{len(cues)} cues over {film.GRAND:.1f} s -> {out}')

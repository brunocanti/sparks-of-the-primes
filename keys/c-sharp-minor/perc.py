"""Recorded orchestral percussion for the drummers: timpani (tuned to any pitch, cents included), bass drum and gong.
Samples: VSCO 2 Community Edition (Versilian Studios, CC0), in samples/vsco2-perc (git-ignored).
A timpano's pitch is its principal mode; each drum below was measured (partials near 1 : 1.5 : 2 above it), and a note is
the nearest drum read faster or slower, so a drummer's harmonic (7: 31 cents flat, 11: 49 flat, 13: 41 sharp) is simply
how that drum is tuned, as timpanists tune by ear. Events: (t, kind, midi, vel), kind in 'timp', 'roll', 'bd', 'gong'."""
import functools, os
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve

SR = 44100
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'samples', 'vsco2-perc')
TD = os.path.join(D, 'Percussion', 'Timpani')
PRINCIPAL = {1: 92.0, 2: 122.0, 3: 142.0, 4: 169.0, 5: 184.0}          # Hz, measured on the v3 hits
HIT_V = {1: (3,), 2: (1, 3, 4), 3: (1, 3, 4), 4: (1, 3, 4), 5: (3, 4)}   # drums 1 and 5 lose v1: peaks of .001-.002, their hiss -58 dB once raised
ROLL_V = {1: (3, 5), 2: (3, 5), 3: (3, 5), 4: (3, 5), 5: (3, 4)}


@functools.lru_cache(maxsize=None)
def load(path):
    x, sr = sf.read(path, dtype='float32', always_2d=True)
    assert sr == SR, path
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    return x / (np.abs(x).max() + 1e-9)                                  # every sample to peak 1; loudness comes from vel


def hz(m): return 440 * 2 ** ((m - 69) / 12)


def layer(vel, have):
    want = 1 if vel < 34 else 3 if vel < 62 else 5
    return min(have, key=lambda v: abs(v - want))


def timp(m, vel, rr, roll=False):
    f = hz(m); dr = min(PRINCIPAL, key=lambda k: abs(np.log(f / PRINCIPAL[k])))
    if roll:
        v = layer(vel, ROLL_V[dr]); x = load(os.path.join(TD, 'Rolls', f'Timpani{dr}_Roll_v{v}_rr1_Sum.wav'))
    else:
        v = layer(vel, HIT_V[dr]); x = load(os.path.join(TD, f'Timpani{dr}_Hit_v{v}_rr{1 + rr % 2}_Sum.wav'))
    step = f / PRINCIPAL[dr]                                             # read faster to tune up, slower to tune down
    n = int((len(x) - 2) / step); idx = np.arange(n) * step; i0 = idx.astype(np.int64); fr = (idx - i0)[:, None]
    return x[i0] * (1 - fr) + x[i0 + 1] * fr


def bd(vel, rr):
    v = max(1, min(7, int(round(1 + 6 * (vel - 10) / 110))))
    return load(os.path.join(D, 'Percussion', f'BDrumNewhit_v{v}_rr{1 + rr % 2}_Sum.wav'))


def gong(vel):                                                           # the full hit only (the light ones are noisy), from its onset
    x = load(os.path.join(D, 'VSCO 1 Percussion', 'varMetal', 'Gong', 'gong', 'hit_full1.mp3'))
    on = int(np.argmax(np.abs(x).max(1) > .02)); return x[max(0, on - int(.004 * SR)):]


DAMP = False
GAIN = {'timp': .48, 'roll': .46, 'bd': .40, 'gong': .24}


def render(events, total, rev=.32, env=False):
    out = np.zeros((int(total * SR) + 30 * SR, 2), np.float32); gongs = np.zeros_like(out); rr = 0
    for e in sorted(events, key=lambda e: e[0]):
        t, kind, m, vel = e[:4]; rr += 1
        if kind == 'timp':
            x = timp(m, vel, rr)
            k0, k1 = int(3.5 * SR), int(6.5 * SR)                         # past 3.5 s only the room's noise is left: fade it by 6.5 s
            if len(x) > k0:
                x = x[:k1].copy(); f_ = np.ones(len(x)); f_[k0:] = np.cos(np.linspace(0, np.pi / 2, len(x) - k0)) ** 2; x *= f_[:, None]
            if len(e) > 4 and DAMP:                                      # damped by the hand after its length (off: it hiccuped)
                k = int(e[4] * SR)
                if k < len(x): x = x[:k + int(.6 * SR)].copy(); x[k:] *= np.exp(-np.arange(len(x) - k) / (.12 * SR))[:, None]
        elif kind == 'roll':                                             # a roll that swells into time t over `dur` seconds
            dur = e[4]; x = timp(m, vel, rr, roll=True)[:int(dur * SR)]
            u = np.linspace(0, 1, len(x)); x = x * (.08 + .92 * u ** 2.2)[:, None]; t = t - dur
            q = int(.03 * SR); x[-q:] *= np.linspace(1, 0, q)[:, None]       # the roll lets go under the stroke, without a click
        elif kind == 'bd': x = bd(vel, rr)
        else: x = gong(vel)
        g = GAIN[kind] * (vel / 100) ** 1.15
        a = int(max(0, t) * SR); b = min(len(out), a + len(x))
        (gongs if kind == 'gong' else out)[a:b] += g * x[:b - a]
    from scipy.signal import butter, sosfiltfilt                         # drums keep their body and mallet; the recordings' hiss above 5 kHz goes
    out = sosfiltfilt(butter(4, 5000, 'lp', fs=SR, output='sos'), out, axis=0).astype(np.float32) + gongs
    L = int(3.2 * SR); rng = np.random.default_rng(11)                  # a larger hall than the piano's: the drums sit behind it
    ir = rng.standard_normal((L, 2)).astype(np.float32) * np.exp(-np.arange(L) / (.8 * SR))[:, None]
    ir[:int(.02 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
    wet = np.stack([fftconvolve(out[:, c], ir[:, c])[:len(out)] for c in range(2)], 1)
    mix = (out + rev * wet)[:int(total * SR)]
    if not env: return mix
    # how present the drums are, moment to moment: a fast rise, a slow fall (to duck the piano under them)
    from scipy.signal import lfilter
    a = np.abs(out[:int(total * SR)]).max(1); a = np.pad(a, (0, -len(a) % 441)).reshape(-1, 441).max(1)   # 10 ms blocks
    rel = np.exp(-1 / 45.0)                                              # 0.45 s fall
    e_ = np.zeros_like(a); cur = 0.0
    for i, v in enumerate(a): cur = v if v > cur else cur * rel; e_[i] = cur
    e_ = lfilter([.25], [1, -.75], e_)                                   # and a 40 ms rise, so nothing clicks
    return mix, np.repeat(e_, 441)[:len(mix)]

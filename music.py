import numpy as np
from scipy.io import wavfile

SR = 44100
g = np.load('data/zeros.npy')
BASE = 220.0 / g[0]          # first zero -> A3 (220 Hz)

def t(sec):
    return np.arange(int(sec * SR)) / SR

def bell(freq, dur, decay=1.6, partials=((1, 1.0), (2.0, 0.25), (3.0, 0.08))):
    x = t(dur)
    s = sum(a * np.sin(2 * np.pi * freq * m * x) * np.exp(-decay * m * x) for m, a in partials)
    att = np.minimum(1, x / 0.005)
    return s * att

def pad(freqs, dur, amps=None):
    x = t(dur)
    amps = np.ones(len(freqs)) if amps is None else amps
    s = sum(a * np.sin(2 * np.pi * f * x + np.random.rand() * 6.28) for f, a in zip(freqs, amps))
    env = np.minimum(1, x / 1.5) * np.minimum(1, (dur - x) / 1.5)
    return s * env

def place(buf, sig, at):
    i = int(at * SR)
    buf[i:i + len(sig)] += sig

def norm(x, peak=0.8):
    return x / np.max(np.abs(x)) * peak

sections = []

# 1. The integers: harmonic series of 110 Hz (1..8), arpeggio then chord
s = np.zeros(int(9 * SR))
for k in range(1, 9):
    place(s, bell(110 * k, 2.5) / k ** 0.5, 0.45 * (k - 1))
place(s, pad([110 * k for k in range(1, 9)], 5.0, 1 / np.arange(1, 9)) * 0.5, 4.0)
sections.append(norm(s))

# 2. Melody: first 10 zeros, one by one (tonic 220 Hz)
s = np.zeros(int(10.0 * SR))
for i in range(10):
    place(s, bell(g[i] * BASE, 3.0), 0.75 * i)
sections.append(norm(s))

# 3. Chord: first 10 zeros together (equal volume = the RH)
s = pad(g[:10] * BASE, 7.0)
sections.append(norm(s))

# 4. Cluster: first 100 zeros swelling in
s = pad(g[:100] * BASE, 8.0, 1 / np.sqrt(np.arange(1, 101)))
sections.append(norm(s))

# 5. Hearing the primes: sum of 600 zeros (in log-time) -> pings at primes / prime powers
dur = 22.0
x = t(dur)
u = 0.55 + (4.1 - 0.55) * x / dur            # log x from ~1.7 to ~60
w = np.exp(-3 * (g / g[-1]) ** 2)             # smooth taper on the zeros
f = np.zeros_like(u)
for gi, wi in zip(g, w):
    f -= wi * np.cos(gi * u)
f = np.clip(f / (4 * f.std()), 0, None) ** 2   # keep the positive spikes only
f = np.convolve(f, np.ones(200) / 200, 'same')
f /= f.max()
# envelope comes purely from the zeros; it modulates a bell-like carrier
carrier = np.sin(2 * np.pi * 660 * x) + 0.3 * np.sin(2 * np.pi * 1320 * x)
# ring each spike a little (one-pole decay) so it sounds like a ping
env = np.zeros_like(f); a = np.exp(-1 / (0.12 * SR)); acc = 0.0
for i in range(len(f)):
    acc = max(f[i], acc * a); env[i] = acc
drone = 0.06 * pad(g[:6] * BASE / 2, dur)
sections.append(norm(env * carrier + drone))

gap = np.zeros(int(0.8 * SR))
out = np.concatenate(sum([[sec, gap] for sec in sections], [])[:-1])
out = np.tanh(out * 1.1) * 0.9
wavfile.write('musica_dos_primos.wav', SR, (out * 32767).astype(np.int16))
print(len(out) / SR)

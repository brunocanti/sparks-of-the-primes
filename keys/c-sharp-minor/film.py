"""Line and wheel: one continuous timeline (C# minor sketch).

One playhead walks the numbers from 1 to past 30,030. Top: the number line around the playhead.
Bottom left: the same line wound into a wheel of P steps (P = product of the band), with a hand that
points at the same number. Drummers join one by one (2 3, then 5, 7, 11, 13); the tempo slows at
every tutti (a multiple of P) and fast-forwards between them. Every on-screen claim is checked below.
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from math import prod, pi, cos, sin, gcd, log, ceil
from scipy.io import wavfile
from PIL import Image, ImageDraw, ImageFont, ImageChops

W, H, FPS = 1280, 720, 30
BG, IVORY, DIM, OUT_COL = (13, 14, 18), (239, 230, 210), (60, 62, 70), (212, 82, 74)
COL = {2: (92, 108, 140), 3: (79, 138, 131), 5: (176, 138, 74), 7: (163, 93, 74), 11: (125, 90, 134),
       13: (127, 132, 80), 17: (168, 118, 146)}
DRUM_PITCH = {2: 25, 3: 32, 5: 37, 7: 40, 11: 44, 13: 47, 17: 49}
F = lambda sz: ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc', sz)
fmt = lambda n: f'{n:,}'                                     # English thousands separator
isprime = lambda n: n > 1 and all(n % d for d in range(2, int(n ** .5) + 1))

# ---------------- the band, stage by stage ----------------
STAGES = [((2, 3), 1), ((2, 3, 5), 37), ((2, 3, 5, 7), 97), ((2, 3, 5, 7, 11), 241), ((2, 3, 5, 7, 11, 13), 2341),
          ((2, 3, 5, 7, 11, 13, 17), 30051)]
END_N = 30072
def stage_of(n):
    i = 0
    while i + 1 < len(STAGES) and n >= STAGES[i + 1][1]: i += 1
    return i
free = lambda n, band: all(n % p for p in band)

# ---------------- facts, checked ----------------
for band, _ in STAGES:
    P = prod(band)
    fr = [r for r in range(1, P) if free(r, band)]
    assert len(fr) == prod(p - 1 for p in band)                          # free per turn = 1*2*4*6*...
    assert all(free(P - r, band) for r in fr)                            # mirror: r free <=> P - r free
    assert all(free(P + d, band) == free(P - d, band) for d in range(1, P))   # around the tutti, same backwards
    assert free(P - 1, band) and free(P + 1, band)
    assert not any(free(P + s * d, band) for d in range(2, max(band) + 1) for s in (1, -1))
c30 = [r for r in range(1, 32) if free(r, (2, 3, 5))]
assert [b - a for a, b in zip(c30, c30[1:])] == [6, 4, 2, 4, 2, 4, 6, 2]
assert all(p % 6 in (1, 5) for p in range(5, 400) if isprime(p))
assert 209 == 11 * 19 and 30031 == 59 * 509 and isprime(59) and isprime(509)
assert isprime(211) and isprime(2309) and isprime(2311) and isprime(30029)
assert 49 == 7 * 7 and free(49, (2, 3, 5))
# twins and the two sides of the bar line, counted to END_N
_sv = np.ones(END_N + 3, bool); _sv[:2] = False
for _i in range(2, int((END_N + 3) ** .5) + 1):
    if _sv[_i]: _sv[_i * _i::_i] = False
PRIME = _sv
TWIN_UP = np.zeros(END_N + 3, bool); TWIN_UP[5:] = PRIME[5:] & PRIME[3:-2]      # n is the upper twin of (n-2, n)
TW_CUM = np.cumsum(TWIN_UP)
LO_CUM = np.cumsum(PRIME & (np.arange(END_N + 3) % 6 == 5) & (np.arange(END_N + 3) >= 5))
HI_CUM = np.cumsum(PRIME & (np.arange(END_N + 3) % 6 == 1))
assert TW_CUM[END_N] == 468 and LO_CUM[END_N] == 1638 and HI_CUM[END_N] == 1611
assert all(LO_CUM[x] >= HI_CUM[x] for x in range(5, END_N + 1))      # the upper side never leads, to 30,072
assert 510509 == 61 * 8369 and 510511 == 19 * 97 * 277
assert TWIN_UP[2311] and not PRIME[209] and PRIME[211] and PRIME[30029] and not PRIME[30031]
assert all(q * q % 6 == 1 for q in range(5, 2000) if PRIME[q])         # every square of a prime > 3 is 6k + 1
TWIN = (236, 196, 120)

# ---------------- tempo: seconds per step, log-linear between keypoints ----------------
KEYS = [(1, .33), (36, .33), (37, .27), (96, .27), (97, .22), (150, .16), (185, .07), (200, .30), (219, .30),
        (240, .05), (241, .05), (270, .012), (520, .0042), (2180, .0042), (2285, .05), (2300, .28), (2320, .28),
        (2340, .05), (2400, .006), (3200, .00036), (14700, .00036), (14990, .02), (15006, .30), (15024, .30), (15040, .02),
        (15330, .00036), (29400, .00036), (29950, .012), (30014, .15), (30046, .15),
        (30056, .32), (END_N, .5)]                  # a first glance at 30,030: the interlude comes back to it
kn, kd = np.array([k[0] for k in KEYS], float), np.log([k[1] for k in KEYS])
N = np.arange(1, END_N + 1)
DT = np.exp(np.interp(N, kn, kd))
T0 = 1.2                                                            # a breath before step 1
T = T0 + np.concatenate([[0], np.cumsum(DT)[:-1]])                   # T[n-1] = time of step n
T_END = T[-1] + DT[-1]
HOLD = 6.0
TOTAL = T_END + HOLD
def n_at(t):                                                         # playhead position, fractional
    if t <= T[0]: return 1.0
    i = int(np.searchsorted(T, t, 'right')) - 1
    i = min(i, len(T) - 1)
    return N[i] + min(1.0, (t - T[i]) / DT[i])
tn = lambda n: T[int(n) - 1]
dt_at = lambda n: DT[int(min(max(n, 1), END_N)) - 1]

# ---------------- captions (English), keyed to steps ----------------
CAPS = [(1, 18, "Count.\nEvery prime keeps its own time."),
        (19, 36, "2 and 3 meet every 6. Past 3, every prime\nwaits beside a meeting."),
        (37, 66, "5 joins. The free steps find a rhythm\nand keep it forever: 6 4 2 4 2 4 6 2."),
        (67, 96, "Stand at any meeting and look both ways.\nYou see the same thing."),
        (97, 172, "7 joins. 210 steps to a turn.\nOnly 48 are left free."),
        (173, 208, "All meet at 210. Seven steps either side,\nonly 209 and 211 get through."),
        (209, 240, "209 got through, yet 209 = 11 × 19:\ngetting through is not being prime."),
        (241, 2240, "11 joins. 2,310 steps to a turn. We hurry.\nEach low note is another 210 going by."),
        (2241, 2340, "All meet at 2,310. Eleven steps either side,\nonly 2,309 and 2,311 get through. Twins."),
        (2341, 14990, "13 joins. 30,030 steps to a turn. Hurry again.\nEach low note is another 2,310 going by."),
        (14991, 15040, "Halfway round. All meet here but 2.\n15,013 and 15,017: a prime on each side."),
        (15041, 29800, "The second half reads the first backwards.\nThe free steps do. The primes do not."),
        (29801, 30050, "All meet at 30,030. Thirteen steps either side,\nonly 30,029 and 30,031 get through."),
        (30051, 30061, "17 joins: 510,510 steps, 92,160 free."),
        (30062, END_N + 999, "Every meeting is a mirror.\nOn the wheel, it is the vertical line.")]
def _free(n, ps): return all(n % p for p in ps)
_isp = lambda n: n > 1 and all(n % q for q in range(2, int(n ** .5) + 1))
assert all(p % 6 in (1, 5) for p in range(5, 30072) if _isp(p))            # past 3, beside a multiple of 6
assert [r for r in range(1, 31) if _free(r, (2, 3, 5))] == [1, 7, 11, 13, 17, 19, 23, 29]
assert [n for n in range(210 - 7, 210 + 8) if _free(n, (2, 3, 5, 7))] == [209, 211] and 209 == 11 * 19 and not _isp(209)
assert [n for n in range(2310 - 11, 2310 + 12) if _free(n, (2, 3, 5, 7, 11))] == [2309, 2311] and _isp(2309) and _isp(2311)
assert [n for n in range(30030 - 13, 30030 + 14) if _free(n, (2, 3, 5, 7, 11, 13))] == [30029, 30031] and 30031 == 59 * 509
HALF = 30030 // 2; _hw = [n for n in range(HALF - 13, HALF + 14) if _free(n, (2, 3, 5, 7, 11, 13))]
assert HALF == 3 * 5 * 7 * 11 * 13 and HALF % 2 and _hw == [15007, 15011, 15013, 15017, 15019, 15023]   # all but 2 meet at the half turn
assert all(_free(HALF + d, (2, 3, 5, 7, 11, 13)) == _free(HALF - d, (2, 3, 5, 7, 11, 13)) for d in range(1, HALF))   # the second half mirrors the first
assert [n for n in _hw if _isp(n)] == [15013, 15017]                                                                  # the two primes beside it
assert any(_isp(HALF + d) != _isp(HALF - d) for d in range(1, HALF) if _free(HALF + d, (2, 3, 5, 7, 11, 13)))       # the primes do not mirror
assert 2 * 3 * 5 * 7 == 210 and 1 * 2 * 4 * 6 == 48 and 210 * 11 == 2310 and 2310 * 13 == 30030 and 30030 * 17 == 510510
assert 1 * 2 * 4 * 6 * 10 * 12 * 16 == 92160
assert all(len(t.split("\n")) <= 2 for *_, t in CAPS)
assert max(F(26).getbbox(l)[2] for *_, t in CAPS for l in t.split("\n")) <= W - 600 - 20   # every line fits
MVY = 10                                                             # the movement name's line, top right; stats below it
CAPX, CAPF = 600, 26                                                 # captions: where, how big
REVEAL = {209: '209 = 11 × 19', 30031: '30,031 = 59 × 509'}

# ---------------- sound ----------------
import sampler
HIGH = [73, 72, 69, 68, 66, 64, 63, 61, 60, 57, 56]                   # C# harmonic minor, falling from C#5
BELL_VEL = {6: 58, 30: 74, 210: 98, 2310: 110, 30030: 122}
ev, ped = [], []
EVC, EVAT = [], []                                                   # colour of each note, and the point on screen it comes from
DRUMSND = os.environ.get('DRUMS', 'timp')     # 'piano': the first cut (drummers as low piano notes); 'timp': recorded timpani, bass drum, gong
TIMP = DRUMSND == 'timp'
PERC, SILENT = [], set()                    # percussion events (perc.py); notes kept for the picture but not played on the piano
# drummer p's timpano, tuned in the key: the notes of the band's own bell (C#m7: C# G# C# E G# B E), one per drummer.
# The first cut tuned them to harmonic p (5: E#, 7: B -31 c, 11: a quarter tone, 13: A +41 c, 17: D): 39% of the strokes
# fell off the key and 204 struck a semitone against the piano. The piano's own drummer notes keep the harmonics.
TPITCH = {2: 37, 3: 44, 5: 49, 7: 52, 11: 56, 13: 47, 17: 40}
assert all(m % 12 in (1, 4, 8, 11) for m in TPITCH.values()) and len(set(TPITCH.values())) == 7
tp = lambda p: TPITCH[p]
DUCK = float(os.environ.get('DUCK', 6))      # dB the piano steps back under the drums
FLAM = .008                                  # drummers on one number strike a hair apart, smallest prime first (35 ms sounded like a hiccup)
def note(t, d, m, v, c=None, at=None, silent=False):
    """m may be fractional: a note between the piano's keys (the sampler bends it by m - round(m) semitones)."""
    if silent: SILENT.add(len(ev))
    mi = int(round(m)); ev.append((float(t), float(d), mi, int(max(1, min(127, v))), round((m - mi) * 100, 2)))
    EVC.append(c or (196, 188, 170)); EVAT.append(at)
# Every number sings its own harmonic: n is the n-th overtone of a low C# (MIDI 25), folded into one octave.
# Multiplying numbers adds their intervals, so a number's note is built from its drummers' notes.
lg = lambda x: log(x, 2)
HARM = lambda n, base: base + 12 * (lg(n) % 1)                       # harmonic n, folded into [base, base + 12)
_w = [1200 * lg((m + 1) / (m - 1)) for m in (6, 12, 30, 60, 102, 1020)]
assert all(x > y for x, y in zip(_w, _w[1:])) and abs(_w[2] - 115.4) < .5   # the twin hug narrows toward unison
assert abs(HARM(3, 0) - 7.02) < .01 and abs(HARM(5, 0) - 3.86) < .01 and abs(HARM(7, 0) - 9.69) < .01   # 3: a pure fifth; 5: a third 14 cents flat; 7: 31 cents flat
LY = 175                                                             # number line height
PH, PB_AT = (640, LY), (640, LY - 70)                                # the playhead on the line, the tutti bar
PR_CUM = np.cumsum(PRIME)
def factors(n):
    f, q = [], 2
    while q * q <= n:
        while n % q == 0: f.append(q); n //= q
        q += 1
    return f + ([n] if n > 1 else [])
MIDS = [m for m in range(6, END_N) if PRIME[m - 1] and PRIME[m + 1]]
assert len(MIDS) == 467 and all(m % 6 == 0 for m in MIDS) and all(m % 30 in (0, 12, 18) for m in MIDS if m > 6)   # every twin middle is a bar line, 0/12/18 on the wheel of 30
rank_cache = {}
def rank(d, band):
    P = prod(band)
    if P not in rank_cache:
        rank_cache[P] = {x: i for i, x in enumerate(r for r in range(1, P // 2 + 1) if free(r, band))}
    return rank_cache[P][d]
THEME_B = [68, 64, 66, 68, 66, 69, 69, 68, 72, 68, 69, 72, 73, 69, 66, 61]   # the theme: one note on each free house of two turns
HOUSES60 = [r for r in range(1, 60) if gcd(r, 30) == 1]
assert len(HOUSES60) == 16 and HOUSES60[:8] == [1, 7, 11, 13, 17, 19, 23, 29]
HOUSE_NOTE = dict(zip(HOUSES60, THEME_B))                            # a prime past 5 sits on one house, and sings that house's note
_PS = [n for n in range(2, END_N + 1) if PRIME[n]]                  # each prime bends its note by its gap: wider than the usual ln n -> sharp, tighter -> flat
GAPR = {q: (q - p) / log(q) for p, q in zip(_PS, _PS[1:])}           # the gap back to the last prime, over ln n (the usual gap, by the prime number theorem)
BEND = {q: 50 * max(-1, min(1, r - 1)) for q, r in GAPR.items()}     # cents, at most half a semitone either way
RAIN_TOP = 85                                                        # C#6: the fast-forward primes fall from here
def rain(n):                                                         # Shepard fall: pitch drops one octave each time n doubles
    f = lg(n) % 1; x = RAIN_TOP - 12 * f
    return ((x, f), (x - 12, 1 - f))                                 # (pitch, weight): upper fades in, lower fades out
_a, _b = rain(2047.999), rain(2048)
_a, _b = [v for v in _a if v[1] > .01], [v for v in _b if v[1] > .01]
assert len(_a) == len(_b) == 1 and abs(_a[0][0] - _b[0][0]) < .01 and abs(_a[0][1] - _b[0][1]) < .01   # no jump when n doubles
assert rain(1024)[0][0] - rain(2047)[0][0] > 11.9 and rain(1500)[0][0] < rain(1100)[0][0]                 # it keeps falling
last_low, last_shimmer, last_ped = -9, -9, T0; RAIN_N = set()
FAST_RUNS, _pf = [], -9                                              # each fast-forward stretch, as [first time, last time]
for n in N:
    if DT[n - 1] < .03:
        if n == _pf + 1: FAST_RUNS[-1][1] = T[n - 1]
        else: FAST_RUNS.append([T[n - 1], T[n - 1]])
        _pf = n
def swell(t):                                                        # crescendo then diminuendo over each stretch: peak a bit past the middle
    for a, b in FAST_RUNS:
        if a <= t <= b: return sin(pi * ((t - a) / max(1e-9, b - a)) ** 1.3)
    return 0.0
assert len(FAST_RUNS) == 3 and all(swell(a) < .01 and swell(b) < .01 and max(swell(a + (b - a) * k / 50) for k in range(51)) > .99 for a, b in FAST_RUNS)
def bass_root(n):                                                    # bar n: which of its neighbours n-1, n+1 are prime picks the chord
    lo, hi = PRIME[n - 1], PRIME[n + 1]
    return 37 if lo and hi else 33 if lo else 32 if hi else 30       # twins: C# (home); below only: A; above only: G#; none: F#
_br = [bass_root(n) for n in range(6, 30001, 6)]
assert [bass_root(n) for n in range(6, 61, 6)] == [37, 37, 37, 33, 37, 32, 37, 33, 33, 37]
assert _br[:200].count(30) < _br[-200:].count(30) and _br[:200].count(37) > _br[-200:].count(37)   # primes thin out: fewer twins, more empty bars
# The theme, hidden at 210: counting up through 210's neighbours that 2, 3 and 5 miss (181 ... 239) visits the 16 houses of
# the wheel of 60 in order, so the passacaglia plays the nocturne's theme from first note to last, slowing into 210 and away.
# The primes sing it (11 of 16); the others only murmur it, low. At 30,030 the same walk is born again, as a mirror.
# At 2,310, the next primorial, the same: its neighbours 2,281 ... 2,339 walk the same houses, and fewer of them are prime.
ECHO_W = {N_: [n for n in range(N_ - 29, N_ + 30) if gcd(n, 30) == 1] for N_ in (210, 2310)}
assert all([HOUSE_NOTE[n % 60] for n in w] == THEME_B for w in ECHO_W.values())
assert [sum(PRIME[n] for n in w) for w in ECHO_W.values()] == [11, 8]
ECHO_N = set(ECHO_W[210]) | set(ECHO_W[2310])
ECHO_COL = (224, 169, 109)
for n in N:
    t, dt = T[n - 1], DT[n - 1]
    si = stage_of(n); band = STAGES[si][0]; P = prod(band)
    echo = n in ECHO_N
    Pprev = prod(STAGES[si - 1][0]) if si else 6
    if n % P == 0:                                                   # the tutti: the bell
        v = BELL_VEL[P]
        for p in band: note(t, 5.0, DRUM_PITCH[p], v * .8, COL[p], PB_AT, TIMP); note(t, 5.0, DRUM_PITCH[p] + 12, v * .7, COL[p], PB_AT, TIMP)
        if TIMP:                                                     # the drummers roll into the meeting, all strike, the bass drum under; a gong from 2,310
            PERC.append((t, 'roll', 37, v * .75, min(2.4, t)))
            PERC.extend((t + FLAM * j, 'timp', tp(p), v * .85) for j, p in enumerate(band)); PERC.append((t, 'bd', 0, v))
            if P >= 2310: PERC.append((t, 'gong', 0, v * .8))
        note(t, 5.0, 61, v * .55, None, PB_AT); note(t, 5.0, 73, v * .45, None, PB_AT)
        ped.append((last_ped, t - 0.02)); last_ped = t + 0.01
        continue
    if P == 30030 and n == HALF:                                     # the half turn: every drummer but 2, a hollow bell
        v = BELL_VEL[P] * .75
        for p in band:
            if p != 2: note(t, 5.0, DRUM_PITCH[p], v * .8, COL[p], PB_AT, TIMP); note(t, 5.0, DRUM_PITCH[p] + 12, v * .6, COL[p], PB_AT, TIMP)
            if p != 2 and TIMP: PERC.append((t + FLAM * band.index(p), 'timp', tp(p), v * .8))
        if TIMP: PERC.append((t, 'gong', 0, 55))                    # hollow: no 2, so no bass drum; a soft gong
        note(t, 5.0, 73, v * .4, None, PB_AT)
        ped.append((last_ped, t - 0.02)); last_ped = t + 0.01
        continue
    if dt >= .03:
        if free(n, band) or n in band:                                                # a drummer's own number is a prime, not a hit: 2 and 3 sing
            r = n % P; d = min(r, P - r); lv = 0 if n in band else min(rank(d, band), len(HIGH) - 1)
            slow = dt >= .12
            m0 = HIGH[lv] if r < P / 2 else HIGH[lv] - 12
            if P == 30030 and abs(n - HALF) <= 13:                                       # by the half turn: the mirror, same note both sides, an octave apart
                lv = sorted({abs(x - HALF) for x in _hw}).index(abs(n - HALF)); m0 = HIGH[lv] if n > HALF else HIGH[lv] - 12                                # on the scale, by distance to the tutti; after it high, before it low
            if echo: m0 = HOUSE_NOTE[n % 60]                                             # the hidden theme: the house's note
            if PRIME[n]:                                                                 # a prime: accented, doubled an octave up
                note(t, max(.3, dt * 3), m0, 70 if slow else 48, ECHO_COL if echo else None, PH)
                if slow: note(t + .01, max(.3, dt * 3), m0 + 12, 44, ECHO_COL if echo else None, PH)
            else:                                                                        # escaped the band, but not prime: muted, low
                note(t, max(.3, dt * 3), m0 - 24, 30 if slow else 22, OUT_COL, PH)
            if TWIN_UP[n]:                                                               # twins: the hug, both harmonics around their middle
                ref = HARM(n - 1, 73)
                for x_, v_ in ((n - 2, 46), (n, 42)):
                    note(t, max(.7, dt * 4), ref + 12 * lg(x_ / (n - 1)), v_ if slow else v_ - 16, TWIN, PH)
        elif dt >= .12:                                                                  # a hit: the drummers that hit n play it
            hitp = [p for p in band if n % p == 0]
            bar = n % 6 == 0; tw = bar and PRIME[n - 1] and PRIME[n + 1]                 # 2 and 3 meet; twins hug this bar
            for j, p in enumerate(hitp):
                at = (640, LY - 16 - 13 * j)                                             # the drummer's dot above the line
                if bar:
                    note(t, dt * 6, HARM(p, 25), 46 if tw else 32, COL[p], at, TIMP); note(t + .01, dt * 6, HARM(p, 37), 38 if tw else 25, COL[p], at, TIMP)
                    if tw: note(t + .02, dt * 6, HARM(p, 49), 30, COL[p], at, TIMP)
                    if TIMP:
                        PERC.append((t + FLAM * j, 'timp', tp(p), 62 if tw else 46, max(.6, dt * 6)))
                        if p == 2: PERC.append((t, 'bd', 0, 58 if tw else 40))           # where 2 and 3 meet, the bass drum
                else:
                    note(t, dt * 2, HARM(p, 49), 24 - 3 * j, COL[p], at, TIMP)                 # drummer p sings harmonic p
                    if TIMP: PERC.append((t + FLAM * j, 'timp', tp(p), 34 - 3 * j, max(.25, dt * 2)))
            if bar:                                                                      # the bass: the bar's prime neighbours choose it
                b = bass_root(n); note(t, dt * 6, b, 40); note(t, dt * 6, b - 12, 32)
            if echo:                                                                     # 203, 217 (and 7's and 11's at 2,310): struck, the theme only murmurs
                note(t, max(.3, dt * 3), HOUSE_NOTE[n % 60] - 24, 26, OUT_COL, PH)
        elif 163 <= n <= 190 and n % 6 == 0:                                             # the fastest run before 210: where 2 and 3 meet,
            for e, (m_, v_) in enumerate(((85, 18), (92, 13))):                          # a faint open fifth, the nocturne's bell, far off:
                note(t + .015 * e, .9, m_, v_, (224, 169, 109), (640, LY - 16))          # the drums' bar line goes on under the hurry
    else:                                                            # fast forward: old tuttis go by
        if PRIME[n]:                                                 # every prime we rush past is a drop of the whirlwind below: none skipped
            g = swell(t)                                             # the swell shapes loudness and light, never which primes fall
            RAIN_N.add(n)                                            # it sounds below, in the whirlwind (after the passacaglia's chords)
        if n % Pprev == 0 and t - last_low > .25:
            note(t, 1.2, 37, 46, None, PB_AT, TIMP); note(t, 1.2, 25, 40, None, PB_AT, TIMP); last_low = t
            if TIMP: PERC.extend([(t, 'timp', 37, 50, 1.2), (t, 'bd', 0, 38)])
    if (dt >= .12 and n % 6 == 0 and t - last_ped > .7) or t - last_ped > 1.5:
        ped.append((last_ped, t - 0.02)); last_ped = t + 0.01
assert RAIN_N == {n for n in N if PRIME[n] and DT[n - 1] < .03 and n % prod(STAGES[stage_of(n)][0])}   # the rain is every fast prime, exactly
_hc = [sum(1 for n in RAIN_N if n % 60 == r) for r in HOUSES60]
_gr = [GAPR[n] for n in RAIN_N]
assert .95 < sum(_gr) / len(_gr) < 1.05   # prime number theorem: gaps average ln n (mean 1.007 here)
assert min(_hc) > .9 * len(RAIN_N) / 16 and max(_hc) < 1.1 * len(RAIN_N) / 16   # Dirichlet: the rain fills the 16 houses evenly (186 to 206 each)
for i in range(1, len(STAGES)):
    pn = STAGES[i][0][-1]; ts = T[STAGES[i][1] - 1] + 3.4; WA = (330, 348)                     # the wheel, top inside
    note(ts, 2.5, DRUM_PITCH[pn], 70, COL[pn], WA, TIMP); note(ts, 2.5, DRUM_PITCH[pn] + 12, 56, COL[pn], WA, TIMP); note(ts, 2.5, DRUM_PITCH[pn] + 24, 40, COL[pn], WA, TIMP)
    if TIMP: PERC.extend([(ts, 'timp', tp(pn), 84, 2.5), (ts, 'bd', 0, 50)])   # a new drummer: its timpano, loud, once
# coda: the low C# and the empty fifth ring under the last steps
note(T_END, 4.0, 25, 40); note(T_END, 4.0, 37, 36); note(T_END, 4.0, 44, 28)
ped.append((last_ped, T_END + 1.2))

# ---------------- pictures ----------------
WC, WR = (330, 466), 158                                             # wheel center, radius
def ang(r, P): return 2 * pi * r / P                                 # clockwise from the top
def wpos(r, P, rad): a = ang(r, P); return (WC[0] + rad * sin(a), WC[1] - rad * cos(a))

def wheel_base(band):
    P = prod(band)
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.line([(WC[0], WC[1] - WR - 22), (WC[0], WC[1] + WR + 22)], fill=(48, 50, 58), width=1)   # mirror axis
    d.ellipse([WC[0] - WR, WC[1] - WR, WC[0] + WR, WC[1] + WR], outline=DIM, width=2)
    fr = [r for r in range(1, P) if free(r, band)]
    if P <= 210:
        for r in fr:
            if r < P / 2:
                a, b = wpos(r, P, WR), wpos(P - r, P, WR)
                d.line([a, b], fill=(70, 66, 60) if P > 30 else (110, 102, 88), width=1)
    if P <= 30:
        for r in range(P):
            hit = [p for p in band if r % p == 0]
            for k, p in enumerate(hit):
                x, y = wpos(r, P, WR - 16 - 11 * k); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=COL[p])
            if not hit:
                x, y = wpos(r, P, WR); d.polygon([(x, y - 7), (x + 7, y), (x, y + 7), (x - 7, y)], fill=IVORY)
            else:
                x, y = wpos(r, P, WR); d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=DIM)
    else:
        rad = 3 if P <= 210 else (1.6 if P <= 2310 else 0.9)
        for r in fr:
            x, y = wpos(r, P, WR); d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=IVORY if P <= 210 else (150, 142, 126))
    x, y = wpos(0, P, WR)                                            # the tutti mark at the top
    d.rectangle([x - 2, y - 14, x + 2, y + 14], fill=IVORY)
    d.text((WC[0], WC[1] - WR - 38), f'0 = {fmt(P)} = {fmt(2 * P)} = …', font=F(15), fill=(150, 145, 135), anchor='mm')
    d.text((WC[0], WC[1] + WR + 34), f'one turn = {fmt(P)} steps', font=F(19), fill=IVORY, anchor='mm')
    d.text((WC[0], WC[1] + WR + 58), f'free per turn: {fmt(len(fr))} = ' + ' × '.join(str(p - 1) for p in band),
           font=F(15), fill=(150, 145, 135), anchor='mm')
    return im
BASES = [wheel_base(b) for b, _ in STAGES]
TRD = 6.0                                                            # seconds the wheel takes to grow
RINGS = []
for b, _ in STAGES:                                                  # the new wheel, empty, for the growth
    im = wheel_base(b); d = ImageDraw.Draw(im)
    d.ellipse([WC[0] - WR - 16, WC[1] - WR - 16, WC[0] + WR + 16, WC[1] + WR + 16], fill=BG)   # clears the old wheel only, not the words under it
    d.line([(WC[0], WC[1] - WR - 22), (WC[0], WC[1] + WR + 22)], fill=(48, 50, 58), width=1)
    d.ellipse([WC[0] - WR, WC[1] - WR, WC[0] + WR, WC[1] + WR], outline=DIM, width=2)
    RINGS.append(im)
GROW = [None]
for i in range(1, len(STAGES)):                                      # old free r, copy j -> new step q = r + j*P
    ob, nb = STAGES[i - 1][0], STAGES[i][0]; P0 = prod(ob); pn = nb[-1]
    fr0 = np.array([r for r in range(1, P0) if free(r, ob)])
    q = (fr0[None, :] + P0 * np.arange(pn)[:, None]).ravel(); j = np.repeat(np.arange(pn), len(fr0))
    hit = q % pn == 0
    assert hit.sum() == len(fr0)                                     # drummer p hits exactly one copy of each free step
    assert sorted(q[~hit]) == [r for r in range(1, P0 * pn) if free(r, nb)]
    GROW.append((np.tile(fr0, pn) / P0, q / (P0 * pn), j / pn, hit, len(fr0), pn, P0))
def grow(im, i, k):
    a0, a1, jj, hit, nf0, pn, P0 = GROW[i]; Pn = P0 * pn
    e = lambda x: x * x * (3 - 2 * x)
    u = e(np.clip((k / 2.2 - jj * .35) / .65, 0, 1))                 # copies fan out one after another
    ang_ = 2 * pi * (a0 + (a1 - a0) * u)
    s = np.clip((k - 3.4) / 1.0, 0, 1)                                 # then the new drummer strikes
    c = e(np.clip((k - 5.0) / .6, 0, 1))                            # last, the copies close into one wheel
    base_r = WR - 72 * (1 - jj * pn / max(1, pn - 1)) * (u if k < 2.2 else 1) * (1 - c)   # copy j on its own ring
    rad = np.where(hit, base_r - 30 * s, base_r); keep = ~hit | (s < 1)
    x = WC[0] + rad * np.sin(ang_); y = WC[1] - rad * np.cos(ang_)
    d = ImageDraw.Draw(im)
    cnew = COL[pn]
    if len(x) <= 2000:
        rr = 3.5 if Pn <= 30 else (3 if Pn <= 210 else 1.8)
        for xi, yi, h, kp in zip(x, y, hit, keep):
            if not kp: continue
            c = mix(cnew, 1 - s * .9) if (h and s > 0) else IVORY
            d.ellipse([xi - rr, yi - rr, xi + rr, yi + rr], fill=c)
    else:                                                            # tens of thousands of steps: one pixel each
        arr = np.array(im); xi, yi = x.astype(int), y.astype(int)
        cols = np.where(hit[:, None] & (s > 0), np.array(mix(cnew, 1 - s * .9)), np.array((170, 160, 140)))
        for dx in (0, 1):
            for dy in (0, 1):
                arr[yi[keep] + dy, xi[keep] + dx] = cols[keep]
        im.paste(Image.fromarray(arr)); d = ImageDraw.Draw(im)
    t1 = f'{fmt(nf0)} free steps × {pn} copies = {fmt(nf0 * pn)}'
    t2 = f'drummer {pn} hits one copy of each: {fmt(nf0 * (pn - 1))} left'
    d.text((WC[0], WC[1] - 52), t1, font=F(15), fill=mix(IVORY, min(1, k / .4)), anchor='mm')
    if k > 3.4: d.text((WC[0], WC[1] - 32), t2, font=F(15), fill=mix(cnew, min(1, (k - 3.4) / .4)), anchor='mm')
    return im
STAGE_T = [tn(s) for _, s in STAGES]

def caption_at(t):
    out = []
    for a, b, txt in CAPS:
        ta, tb = tn(a) - (0.5 if a == 1 else 0), (tn(min(b, END_N)) + DT[min(b, END_N) - 1]) if b <= END_N else TOTAL
        if ta <= t < tb:
            al = min(1, (t - ta) / .4, (tb - t) / .4 if b <= END_N else 1)
            nw = len(txt.split()); step = DT[0] if nw * DT[0] + 1.5 <= tb - ta else DT[0] / 2   # a word a pulse, or two
            out.append((txt, al, t - ta, step))
    return out
def words(d, txt, age, al, step=None, x0=None, y0=318, sz=CAPF):
    """A caption is played, not shown: one word per pulse, each rising 8 px with a flash that settles."""
    fc = F(sz); sp = fc.getlength(' '); x0 = CAPX if x0 is None else x0; k = 0
    for li, line in enumerate(txt.split('\n')):
        x = x0
        for w in line.split(' '):
            a = age - k * (step or DT[0]); k += 1
            if a >= 0:
                u = min(1, a / .22); u = u * u * (3 - 2 * u)
                d.text((x, y0 + li * (sz + 11) + 8 * (1 - u)), w, font=fc, fill=mix(IVORY, min(1, al * u * (.95 + .5 * max(0, 1 - a / .5)))))
            x += fc.getlength(w) + sp
def mix(c, a, bg=BG): return tuple(int(bg[i] + (c[i] - bg[i]) * a) for i in range(3))
def spread(labs, gap=54):                                          # labels on one row: neighbours too close push each other apart
    xs = [x for x, *_ in labs]
    for _ in range(4):
        for i in range(1, len(xs)):
            o = gap - (xs[i] - xs[i - 1])
            if o > 0: xs[i - 1] -= o / 2; xs[i] += o / 2
    return [(x,) + tuple(r[1:]) for x, r in zip(xs, labs)]

def frame(t, caps=True, ages=None):
    nf = n_at(t); si = stage_of(int(nf)); band = STAGES[si][0]; P = prod(band)
    k = t - STAGE_T[si]
    if si and k < TRD:
        im = grow(RINGS[si].copy(), si, k)
        if k < .3: im = dip(BASES[si - 1], im, k / .3)
        if k > TRD - .3: im = Image.blend(im, BASES[si], (k - TRD + .3) / .3)
    else: im = BASES[si].copy()
    d = ImageDraw.Draw(im)
    # --- the line ---
    K = float(np.clip(1.7 / dt_at(nf), 14, 60)); sp = 600 / K
    d.line([(20, LY), (W - 20, LY)], fill=DIM, width=1)
    BIG = []                                                         # a landing prime's big number: drawn last, over bars and playhead
    for m in range(int(nf - K) - 1, int(nf + K) + 2):
        if m < 1: continue
        x = 640 + (m - nf) * sp
        if x < 14 or x > W - 14: continue
        fut = m > nf + 1e-6; a = .38 if fut else 1.0
        if m >= 6 and m + 1 <= END_N and PRIME[m - 1] and PRIME[m + 1] and sp >= 20:   # the twin middle: who hits it
            age = t - T[m - 1]
            if 0 <= age < 2.2:
                d.text((x, LY + 70), f'{fmt(m)} = ' + ' × '.join(map(str, factors(m))), font=F(19), fill=mix(TWIN, min(1, (2.2 - age) / .6)), anchor='mm')
        if P == 30030 and m == HALF:                                                     # the half turn: a hollow bar, 2 is missing
            d.rectangle([x - 2, LY - 70, x + 2, LY + 26], outline=mix(IVORY, a), width=1)
            d.text((x, LY - 84), fmt(m), font=F(17), fill=mix(IVORY, a), anchor='mm')
        if m % P == 0:
            d.rectangle([x - 2, LY - 70, x + 2, LY + 26], fill=mix(IVORY, a))
            d.text((x, LY - 84), fmt(m), font=F(17), fill=mix(IVORY, a), anchor='mm'); continue
        hit = [p for p in band if m % p == 0 and m != p]                          # a drummer never hits its own number: that one is prime
        for j, p in enumerate(hit):
            r = 4 if sp > 12 else 2.5
            d.ellipse([x - r, LY - 16 - 13 * j - r, x + r, LY - 16 - 13 * j + r], fill=mix(COL[p], a))
        if not hit:
            c = OUT_COL if (m in REVEAL and m <= nf and band[-1] >= 7) else IVORY
            s = 7 if sp > 12 else 4; pr = m < len(PRIME) and PRIME[m]
            dia = [(x, LY - s), (x + s, LY), (x, LY + s), (x - s, LY)]
            if pr: d.polygon(dia, fill=mix(c, a))                                   # 1 escapes too, but is not prime: hollow
            else: d.polygon(dia, outline=mix(c, a), width=2)                        # escaped the band, but not prime
            age = (ages.get(m, -1) if ages is not None else t - T[m - 1]) if m <= END_N else -1
            if pr and 0 <= age < 1.1 and sp >= 9:                                   # a prime lands: it rings
                q = age / 1.1; rr = s + 4 + 26 * q
                d.ellipse([x - rr, LY - rr, x + rr, LY + rr], outline=mix(IVORY, (1 - q) ** 1.5), width=2)
                if sp >= 20 and not (P == 30030 and abs(m - 30030) == 1): BIG.append((x, fmt(m), mix(IVORY, (1 - q) ** .7)))   # by 30,030 the line's own labels say it
            if sp >= 7.5 * len(fmt(m)) or ((abs((m + P / 2) % P - P / 2) <= 1 or (P == 30030 and abs(m - HALF) <= 13)) and sp >= 9):
                d.text((x, LY + 22), fmt(m), font=F(14 if sp >= 30 else 12), fill=mix(c, a), anchor='mm')
        elif sp >= 9 * len(fmt(m)):
            d.text((x, LY + 22), fmt(m), font=F(12), fill=mix(DIM, a), anchor='mm')
        if m in REVEAL and m <= nf and band[-1] >= 7:
            hw = F(19).getlength(REVEAL[m]) / 2; ea = max(0, min(1, (x - hw - 20) / 40, (W - 20 - x - hw) / 40))   # leaves before the edge
            if ea > 0: d.text((x, LY + 50), REVEAL[m], font=F(19), fill=mix(OUT_COL, ea), anchor='mm')
        if m >= 3 and m + 2 <= END_N and TWIN_UP[m + 2] and sp >= 9:                 # twins: an arc under the bar line
            x2 = x + 2 * sp; d.arc([x, LY + 30 - sp * .35, x2, LY + 30 + sp * .35], 10, 170, fill=mix(TWIN, a), width=2)
    d.line([(640, LY - 100), (640, LY + 34)], fill=IVORY, width=2)              # the playhead
    for x, t_, c in spread(BIG, gap=88): d.text((x, LY - 34), t_, font=F(26), fill=c, anchor='mm', stroke_width=4, stroke_fill=BG)
    d.text((640, 40), fmt(int(nf)), font=F(20), fill=mix(IVORY, .6), anchor='mm')
    ni = int(nf)
    if ni >= 7:
        tw = f'twin pairs so far: {fmt(int(TW_CUM[ni]))}'
        d.text((W - 24, MVY + 27), tw, font=F(14), fill=mix(TWIN, .6), anchor='ra')   # the counts: small and dim, the picture carries it
        d.text((W - 40 - d.textlength(tw, font=F(14)), MVY + 27), f'primes so far: {fmt(int(PR_CUM[ni]))}', font=F(14), fill=mix(IVORY, .6), anchor='ra')
    for j, p in enumerate(band):
        d.ellipse([28 + 22 * j, 52, 40 + 22 * j, 64], fill=COL[p])
    # --- the wheel: same number, wound up ---
    r = nf % P
    a0 = -90; a1 = -90 + 360 * r / P
    if a1 > a0 + .2: d.arc([WC[0] - WR - 6, WC[1] - WR - 6, WC[0] + WR + 6, WC[1] + WR + 6], a0, a1, fill=(150, 140, 120), width=3)
    if P == 30030 and abs(t - tn(HALF)) < 4:                                         # crossing the half: the mirror line lights up
        g_ = 1 - abs(t - tn(HALF)) / 4
        d.line([(WC[0], WC[1] - WR - 14), (WC[0], WC[1] + WR + 14)], fill=mix(IVORY, .55 * g_ * g_), width=1)
    hx, hy = wpos(r, P, WR + 10)
    d.line([WC, (hx, hy)], fill=IVORY, width=2); d.ellipse([WC[0] - 4, WC[1] - 4, WC[0] + 4, WC[1] + 4], fill=IVORY)
    d.text((WC[0], WC[1] + 18), f'{fmt(int(nf))}', font=F(22), fill=IVORY, anchor='mm')
    d.text((WC[0], WC[1] + 42), f'step {fmt(int(nf) % P)} of turn {int(nf) // P + 1}', font=F(13), fill=(150, 145, 135), anchor='mm')
    # --- captions ---
    if caps:
        for txt, al, age, step in caption_at(t): words(d, txt, age, al, step)
    return im

# =====================================================================================================
# Part 2. The silences: every number at once. The same playhead now walks the height t on the line 1/2.
# =====================================================================================================
import json, mpmath as mp
Z0 = np.array(json.load(open(os.path.join(os.path.dirname(HERE), 'a-flat-minor', 'data', 'zeros.json'))), float)
TG = np.arange(0, 360.0001, 0.02)                                # on to t = 360: the toccata keeps the hand turning
_zl = lambda ts: np.array([float(mp.siegelz(x)) * np.exp(-1j * float(mp.siegeltheta(x))) for x in ts])
_zc, _zc2 = os.path.join(HERE, 'data', 'zeta_line_0_242.npy'), os.path.join(HERE, 'data', 'zeta_line_242_360.npy')
if os.path.exists(_zc): ZT = np.load(_zc)
else: ZT = _zl(TG[:12101]); np.save(_zc, ZT)
if os.path.exists(_zc2): ZT2 = np.load(_zc2)
else: ZT2 = _zl(TG[12101:]); np.save(_zc2, ZT2)
ZT = np.r_[ZT, ZT2]; assert len(ZT) == len(TG)
for x in (14.0, 99.9, 241.0, 242.02, 301.3, 359.9):
    i = int(round(x / .02)); assert abs(complex(mp.zeta(.5 + 1j * TG[i])) - ZT[i]) < 1e-8
BAND6 = (2, 3, 5, 7, 11, 13, 17)
PB = 1 / np.prod([1 - p ** (-(0.5 + 1j * TG)) for p in BAND6], axis=0)
BOUND = prod(1 / (1 + p ** -.5) for p in BAND6)            # |1 - p^-s| <= 1 + p^-1/2 on the line 1/2
assert BOUND > 0.09 and np.abs(PB).min() > BOUND            # the band alone is never silent (proved bound)
ZS = Z0[Z0 < TG[-1] - 2]; assert len(Z0[Z0 < 236.6]) == 100
for g in ZS: assert np.abs(ZT[int(round(g / .02))]) < 0.06  # the silences are where zeta vanishes
zeta_at = lambda t: complex(np.interp(t, TG, ZT.real) + 1j * np.interp(t, TG, ZT.imag))
band_at = lambda t: complex(np.interp(t, TG, PB.real) + 1j * np.interp(t, TG, PB.imag))

# the staircase rebuilt from the first K silences (explicit formula, cos^2 taper)
XS = np.linspace(2, 50, 700)
def psi(v): return sum(np.log(p) * int(np.floor(np.log(v) / np.log(p) + 1e-12)) for p in range(2, int(v) + 1) if isprime(p))
PSI = np.array([psi(v) for v in XS])
def rebuild(K):
    base = XS - np.log(2 * np.pi) - 0.5 * np.log(1 - XS ** -2.0)
    if K == 0: return base
    g = Z0[:K]; w = np.cos(np.pi * g / (2 * (Z0[99] + 1))) ** 2; r = 0.5 + 1j * g   # one fixed taper: each silence adds its own wave, the old ones stay
    return base - (w[None, :] * 2 * np.real(np.exp(np.outer(np.log(XS), r)) / r[None, :])).sum(1)
REB = [rebuild(K) for K in range(101)]
_mid = np.abs(XS - np.round(XS)) > 0.3
assert np.max(np.abs(REB[100] - PSI)[_mid]) < 1.2
PPOW = sorted((p ** k, p) for p in range(2, 51) if isprime(p) for k in range(1, 7) if p ** k <= 50)
SC_UP = [61, 63, 64, 66, 68, 69, 72, 73, 75, 76, 78, 80, 81, 84, 85]
PRIMES50 = [p for p in range(2, 51) if isprime(p)]

# tempo in t: speed (t per second), log-linear between keypoints
KEYS2 = [(0, .8212), (9, .8212), (9.4, .8047), (26, .8047), (26.4, 1.1403), (50, 1.1403), (60, 2.0),   # the nocturne's sections land on bar lines
         (90, 8), (225, 12), (235.8, 1.0), (236.6, .08), (237.2, .08), (238.6, 2.6), (TG[-1] + 1, 2.6)]   # then the toccata: about 3 pulses per silence
TEND2 = 237.2; assert Z0[99] < 236.6 and Z0[100] > TEND2   # part 2 stops between the 100th and 101st silence
SPD = np.exp(np.interp(TG, [k[0] for k in KEYS2], np.log([k[1] for k in KEYS2])))
# ---------------- interlude: back past 30,030, forward onto it, and a theme born from 30,029 and 30,031 = 59 × 509 ----------------
PUL = 0.22
RW_LOW, RWS = 30016, .075                                     # the line reads back past the 13-step wall, then walks forward and stops
RW0 = T_END + 1.0
RW_M = RW0 + (END_N - RW_LOW) * RWS
FWD = np.geomspace(.09, .5, 30030 - RW_LOW)                   # forward again, braking step by step onto 30,030
RW_KT = np.r_[RW0, RW_M, RW_M + np.cumsum(FWD)]
RW_KN = np.r_[END_N, RW_LOW, np.arange(RW_LOW + 1, 30031)]
RW1 = RW_KT[-1]
assert RW_KN[-1] == 30030 and len(RW_KT) == len(RW_KN) and np.all(np.diff(RW_KT) > 0)
assert 30017 == 13 * 2309 and all(any(n % p == 0 for p in (2, 3, 5, 7, 11, 13)) for n in range(30017, 30044) if n not in (30029, 30031))
TI = RW1
SP0 = 600 / float(np.clip(1.7 / dt_at(30030), 14, 60))          # the line's spacing where the way back lands, so the close-up starts the same
TI_A, TI_B, TI_S, TI_C = (TI + k * PUL for k in (6, 10, 16, 22))  # 30,029 rings, 30,031 rings, it cracks, the factors land
D_PAIRS = [d for d in range(1, 30) if gcd(d, 30) == 1]        # the steps from 30,030 that 2, 3 and 5 never land on
TU = TI + 26 * PUL                                            # the theme unfolds: step d sounds 2d pulses after TU
T_D = {d: TU + 2 * d * PUL for d in D_PAIRS}
TCAD = TU + 60 * PUL                                          # the two hands meet at the top of the wheel
TIE = TCAD + 14 * PUL
assert PRIME[30029] and not PRIME[30031] and 30031 == 59 * 509 and PRIME[59] and PRIME[509]
assert D_PAIRS == [1, 7, 11, 13, 17, 19, 23, 29]
GAPS = [b - a for a, b in zip(D_PAIRS, D_PAIRS[1:])]
assert GAPS == GAPS[::-1] == [6, 4, 2, 4, 2, 4, 6]            # the rhythm of the steps reads the same both ways
assert all(gcd(30030 + e, 30) == 1 for d in D_PAIRS for e in (-d, d))
assert all(gcd(30030 + e, 30) > 1 for e in range(-29, 30) if abs(e) not in D_PAIRS)
assert sorted([30 - d for d in D_PAIRS] + [30 + d for d in D_PAIRS]) == HOUSES60 == [r for r in range(60) if gcd(r, 30) == 1]
assert 30030 % 60 == 30 and 30029 % 60 == 29 and 30031 % 60 == 31
LEFT = [HOUSE_NOTE[30 - d] for d in D_PAIRS]; RIGHT = [HOUSE_NOTE[30 + d] for d in D_PAIRS]
assert LEFT == THEME_B[7::-1] and RIGHT == THEME_B[8:]         # walking down from 30 reads the theme's first half backwards; up, its second half
assert (30029, 30031) == (30030 - D_PAIRS[0], 30030 + D_PAIRS[0])
assert 509 % 60 == 30 - D_PAIRS[0] and 59 % 60 == 30 + D_PAIRS[-1] and 509 % 60 in HOUSES60 and 59 in HOUSES60
assert (LEFT[0], RIGHT[-1]) == (68, 61)                       # it begins on 509's G# and ends on 59's C#
# the theme is the same from every primorial: 30, 210, 2,310 and 30,030 are all 30 more than a multiple of 60, so N -+ d sits in
# the same house for each. Four voices, one per primorial, small ones high: each sings its note only where N -+ d is prime
PRIMORIALS = (30, 210, 2310, 30030)
assert PRIMORIALS == tuple(prod(PRIMES50[:k]) for k in (3, 4, 5, 6)) and all(N % 60 == 30 for N in PRIMORIALS)
assert all(gcd(N + e, 30) == 1 for N in PRIMORIALS for d in D_PAIRS for e in (-d, d))
LAYER_UP = {30: 24, 210: 12, 2310: 0, 30030: -12}             # register of each voice
QL = {N: [bool(PRIME[N - d]) for d in D_PAIRS] for N in PRIMORIALS}; QR = {N: [bool(PRIME[N + d]) for d in D_PAIRS] for N in PRIMORIALS}
assert [sum(QL[N]) + sum(QR[N]) for N in PRIMORIALS] == [14, 11, 8, 5]   # the primes thin out as N grows: about 1 in ln N
# The bridge: the wheel breaks. The theme was born of 59 and 509, primes that never joined the drummers 2 ... 13: Euclid's
# argument, multiply the wheel's primes, add 1, and primes that are not among them appear. So the wheel tries to take them in, 17, 19, 23, ...,
# its turn growing as their product, in silence, until it would need an endless turn, and it shatters.
# With 2, 3 and 5 alone every 60 steps the same, so the numbers close into a wheel. With
# every prime, each prime's own factor of zeta, 1 / (1 - p^-(1/2 + it)), is a circle of its own, turning at speed log p.
# They line up at t = 0, and never again: log 2, log 3, log 5 ... share no common measure (unique factorization). So the
# ring cracks into seven wheels, one per drummer, on the rim of the circle the hand of zeta will walk; they line up for
# the last tutti at t = 0, the first instant of the nocturne, and never line up exactly again (they come back
# arbitrarily close, Kronecker, but never all at once).
BR = 12.0                                                     # the bridge, from the interlude's end to the nocturne's t = 0
GW = 8.5                                                      # the seven wheels keep turning into the nocturne, then fade
T2 = TIE + BR
TAU2 = T2 + np.concatenate([[0], np.cumsum(.02 / SPD[:-1])])
_m = TG <= TEND2 + 1e-9
T2E = TAU2[_m][-1]; DDESC = 11.0; TDE = T2E + DDESC
DW = 4.5                                                         # the walk down; as it walks, the stair splits by side; then the sides subtract and zoom out
SUB0, SUBD, ZM0, ZMD = 5.2, 1.8, 7.1, 2.3                        # (seconds after T2E) the subtraction, then the zoom out into the race
TR = T2E; DTOC = 40.0; T3 = T2E + DTOC                          # the toccata: the moon drum
DESC_V = lambda tau: 50 * (2 / 50) ** min(1, max(0, (tau - T2E - .5) / DW))   # down the stair, equal time per ratio: it brakes near 2
DESC_T = lambda v: T2E + .5 + DW * log(50 / v) / log(25)
t_of = lambda tau: float(np.interp(tau, TAU2, TG))
tau_of = lambda t: float(np.interp(t, TG, TAU2))
ZTAU = [(g, tau_of(g)) for g in ZS if g <= TEND2]
PULSE_D = .9                                                     # a silence's pulse takes this long to fall into the stair
LAND = tau_of(236.6)
# ---------------- the toccata: the moon drum ----------------
# A drum's notes are its shape's own frequencies. A round drum's notes are Bessel zeros squared; a drum whose rim carries
# the primes' wobble psi(x) - x is solved on a grid (moon_drum.py). Spread to an average spacing of 1, the round drum's
# notes fall anywhere, some almost together; the primes drum's notes keep apart, as zeta's silences do.
import moon_drum as MD
from scipy.special import jn_zeros, jv
_nd = np.load(os.path.join(HERE, 'data', 'moon_drum.npz'))
DEV, DV, DIN, DXS = _nd['ev'], _nd['V'], _nd['inside'], _nd['xs']
_re = sorted((j * j, m, n + 1) for m in range(60) for n, j in enumerate(jn_zeros(m, 30)) if j * j < 1600)
RE = np.array([e for e, m, n in _re]); RMN = [(m, n) for e, m, n in _re]
def _ugaps(E, skip):                                             # gap i: from level i to level i + 1, mean 1 past the first few
    E = np.sort(E); n = np.arange(len(E)); c = np.polyfit(np.sqrt(E[skip:]), n[skip:], 3)
    s = np.diff(np.polyval(c, np.sqrt(E))); return s / s[skip:].mean()
GR, GP = _ugaps(RE, 5), _ugaps(DEV, 20)
# ---------------- the fugue: its subject's rhythm is the primes drum's own gaps ----------------
import fugue as fuga
R_F = fuga.rhythm_from_gaps(GP[44:60])                           # each beat shared 3+1, 2+2 or 1+3, as the drum shares it
assert R_F == [3, 1, 2, 2, 2, 2, 3, 1, 1, 3, 3, 1, 2, 2, 2, 2]
FG0, SECF = T3 + .5, fuga.sec_map()                               # sixteenths of the fugue to seconds of the film
ft = lambda t: FG0 + SECF(t)
FERM = 1.3                                                       # the held breath on the rim's chord
T3B = ft(fuga.TH); T4 = ft(fuga.END); HOLD = 7.5; TOTAL = T4 + HOLD
_TG = np.arange(0, fuga.END + 16.01, .02); _SG = np.array([ft(t) for t in _TG])
tn_of = lambda tau: float(np.interp(tau, _SG, _TG))               # film seconds back to the fugue's sixteenths
assert np.allclose(GR[5:], MD.unfold(RE, 5)) and np.allclose(GP[20:], MD.unfold(DEV, 20))
assert MD.small(GR[5:]) > 2 * MD.small(GP[20:]) and MD.small(_nd["sz"]) < MD.small(GR[5:]) / 2   # gaps under .3: round 21%, primes 9%, zeta 1%
RW_, PW_ = (6, 21), (44, 74)                                     # the levels each drum plays: 16 round, 31 primes
# The stretches keep each drum's true statistics. Round: notes almost together (gap under .15) 2 of 15, as for independent
# notes; primes: none under .15 and about 1 in 10 under .3, its share over all 400 levels (9%). The music collides as the drum does.
_gr, _gp = GR[RW_[0]:RW_[1]], GP[PW_[0]:PW_[1]]
assert (_gr < .15).sum() >= 2 and (_gp < .15).sum() == 0 and .05 < (_gp < .3).mean() < .12 and abs((GP[20:] < .3).mean() - .09) < .01
E_REF = RE[6]; drum_m = lambda E: 61 + 12 * np.log2(np.sqrt(E / E_REF))          # the true pitch: frequency ~ sqrt(level), level 6 on C#
Nz = lambda t: t / (2 * pi) * np.log(t / (2 * pi * np.e)) + 7 / 8                 # how many silences up to t, on average
_tz = TG[TG > 10]; Nz_inv = lambda n: np.interp(n, Nz(_tz), _tz)
assert np.all(np.abs(Nz(ZS[ZS > 10]) - (np.searchsorted(Z0, ZS[ZS > 10]) + .5)) < 1.5)   # it follows the silences
UA1, UA2, UA3, UA4 = 1.0, 2.6, 4.2, 5.6                          # (s after T2E) the line goes, it flattens, it bends, it flies to the moon
DB0 = T2E + UA4                                                  # the round drum plays
TDR = Nz_inv(Nz(t_of(DB0 + .3)) + np.r_[0, np.cumsum(GR[RW_[0]:RW_[1]])])   # its notes on the clock, one silence-spacing per unit
DC0 = tau_of(TDR[-1]) + .7; DD0 = DC0 + 2.6                     # the rim takes the wobble; the primes drum plays
TDP = Nz_inv(Nz(t_of(DD0 + .3)) + np.r_[0, np.cumsum(GP[PW_[0]:PW_[1]])])
assert np.allclose(np.diff(Nz(TDR)), GR[RW_[0]:RW_[1]], atol=1e-3) and np.allclose(np.diff(Nz(TDP)), GP[PW_[0]:PW_[1]], atol=1e-3)
TAUDR, TAUDP = [tau_of(t) for t in TDR], [tau_of(t) for t in TDP]
assert T3 > TAUDP[-1] + 2
# The strikes: the machine's pen lands on the drum at every silence, and that is the beat. All seven drummers of the
# band strike, each as loud as its own wave points that way, (1 + cos(t ln p)) / 2; from the round drum on, the theme
# moves one note per strike, so its rhythm is the silences' own. The drum rings at its own frequencies.
# A toccata and fugue, as Bach's in D minor: free time first, strict time after. The round drum is order of shape and
# disorder of sound: its notes come in families (m, n) that never hear each other, so they fall anywhere. Each ring count n
# is a voice, and plays the theme upside down on its own, colliding when two families land together. The primes drum
# mixes the families, its notes push apart, and the theme comes right side up: one line, accents on the drum's notes, over
# a motor that alternates with a held C#, the drum's fundamental (Bach's bariolage). Between them the rim breaks the circle,
# and the most symmetric chord, the diminished seventh, breaks with it into C# minor.
HM = [0, 2, 3, 5, 7, 8, 11]                                       # C# harmonic minor, steps above C#
deg = lambda m: 7 * ((m - 1) // 12) + HM.index((m - 1) % 12)
mid = lambda d: 1 + 12 * (d // 7) + HM[d % 7]
INV_B = [mid(2 * deg(64) - deg(m)) for m in THEME_B]              # the theme upside down, step for step, around E
assert INV_B == [61, 64, 63, 61, 63, 60, 60, 61, 57, 61, 60, 57, 56, 60, 63, 68]   # as PLAN.md hears it
FUG, _ = fuga.compose(THEME_B, INV_B, R_F, fuga.triplet_from_gaps(GP[60:76]), list(Z0))                        # the fugue, composed by rule (fugue.py)
VOICE_OCT = {1: 12, 2: 0, 3: -12, 4: -24}                         # ring count n: one ring sings high, four rings low
STRIKES = []                                                     # (tau, t, theme note (MIDI) or None, drum kind, level)
for g in ZS:                                                     # off the drum, the pen strikes at zeta's silences
    tt = tau_of(g)
    if g > TEND2 and tt < T3 - 2.0 and (tt < DB0 or DC0 <= tt < DD0): STRIKES.append((tt, g, None, None, None))
_vk = {}
for i, (g, tt) in enumerate(zip(TDR, TAUDR)):                    # the round drum: each family plays the inversion on its own
    lv = RW_[0] + i; n = RMN[lv][1]; k = _vk.get(n, 0); _vk[n] = k + 1
    STRIKES.append((tt, g, INV_B[k % 16] + VOICE_OCT[n], 'r', lv))
for i, (g, tt) in enumerate(zip(TDP, TAUDP)):                    # the primes drum: the theme, right side up
    STRIKES.append((tt, g, THEME_B[i % 16], 'p', PW_[0] + i))
STRIKES.sort()
# Kept on the right while the drums play: the theme and its mirror, one column per note, the axis at E. The round drum's
# families each sing the first notes upside down (blue, below); the primes drum writes the whole theme (amber, above).
MAX_ = 64; _vk2 = {}; MIR_R, MIR_P = [], []
for tt, g, mn, kd, lv in STRIKES:
    if kd == 'r':
        n = RMN[lv][1]; k = _vk2.get(n, 0); _vk2[n] = k + 1
        assert mn - VOICE_OCT[n] == INV_B[k % 16]; MIR_R.append((tt, k % 16))
    if kd == 'p': MIR_P.append((tt, len(MIR_P) % 16))
MDEG = [deg(m) - deg(MAX_) for m in THEME_B]                   # each theme note, in steps above E
assert [deg(m) - deg(MAX_) for m in INV_B] == [-x for x in MDEG]   # the inversion is exactly the reflection in E
assert len(_vk) >= 3 and sum(1 for x in STRIKES if x[3] == 'p') == PW_[1] - PW_[0] + 1
BANDW = lambda g: {p: (1 + cos(g * log(p))) / 2 for p in BAND6}   # how hard each drummer strikes at the silence t = g
PC_NAME = {0: 'B#', 1: 'C#', 2: 'D', 3: 'D#', 4: 'E', 5: 'E#', 6: 'F#', 7: 'G', 8: 'G#', 9: 'A', 10: 'A#', 11: 'B'}
DRUMC = (190, 170, 225)
def D_of(tau): return ease((tau - DC0 - .2) / 2.0)               # how far the moon's rim has taken the wobble
def C_of(tau): return ease((tau - T2E - UA3) / (UA4 - UA3))      # the seas and craters fade: a drum is only its rim

NOCT = [(tau_of(0) - .3, tau_of(9), "All numbers at once: the hand is ζ(½ + it),\ntheir sum carried past where it breaks."),
        (tau_of(9), tau_of(26), "Where the hand finds the center,\nthe music falls silent."),
        (tau_of(26), tau_of(50), "Seven primes alone never fall silent.\nSilence needs all of them."),
        (tau_of(50), LAND, "Each silence adds one wave.\nThe waves draw the primes."),
        (LAND, T2E, "A hundred silences build a stair: it climbs\nat every prime and every prime power."),
        (T2E, DB0 + .5, "Take x away: a wobble is left.\nBend it into a ring: our drum."),
        (DB0 + .5, DC0 - .4, "A round drum first: its notes fall\nanywhere, some almost together."),
        (DC0 - .4, DD0 + .5, "Now the rim takes the primes."),
        (DD0 + .5, T3 - 2, "Its notes keep apart, as the\nsilences do, only less strictly.")]
NCDX = 110                                                       # the drum's words sit further right, clear of the bigger moon
assert len(BAND6) == 7 and BOUND > 0                       # seven primes; their product never reaches 0 on the line
NCX, NCF = 740, 22                                          # the nocturne's words: top right, over the stair
assert all(txt.count('\n') <= 1 and max(F(NCF).getlength(l) for l in txt.split('\n')) <= W - NCX - 20 for *_, txt in NOCT)
assert all(max(F(NCF).getlength(l) for l in txt.split("\n")) <= W - NCX - NCDX - 20 for a, _, txt in NOCT if a >= T2E + UA3)
FCX, FCF = 900, 22                                               # the fugue's words: right of the stage
CAPS2 = NOCT + [
         (ft(0) - .3, ft(96), "Every step up\nhas a step down."),
         (ft(128), ft(184), "Side by side,\nnothing quarrels."),
         (ft(184), ft(248), "θ(1/x) = √x · θ(x)"),
         (ft(fuga.MV), ft(fuga.MV + 64), "In the middle, a chord\nthat is its own mirror."),
         (ft(fuga.MV + 128), ft(fuga.PD), "A silence off the line would\nneed a twin. None needs one."),
         (ft(fuga.FN) + FERM + .2, TOTAL, "ξ(s) = ξ(1 − s)\n\nEvery silence\nsits on the mirror.")]
for _a, _b, _t in CAPS2:                                         # every caption line fits inside the frame
    assert _t in [x[2] for x in NOCT] or all(FCX + F(FCF).getlength(l) <= 1280 - 20 for l in _t.split('\n')), _t
def caps2(d, tau):
    for a, b, txt in CAPS2:
        if a <= tau < b:
            al = min(1, (tau - a) / .4, (b - tau) / .4 if b < TOTAL else 1)
            if (a, b, txt) in NOCT:                         # the nocturne plays its words on the pulse
                p0 = T2 + .4 + ceil((a + .15 - T2 - .4) / PUL) * PUL
                words(d, txt, tau - p0, min(1, (b - tau) / .4), step=PUL, x0=NCX + NCDX * (a >= T2E + UA3), y0=244, sz=NCF)
            else: d.multiline_text((FCX, 300), txt, font=F(FCF), fill=mix(IVORY, .95 * al), spacing=9)

AMBER, BANDC = (224, 169, 109), (79, 138, 131)
SCL, RC = 48, 205
def clip_pt(z):
    r = abs(z)
    if r > RC / SCL: z = z / r * RC / SCL
    return (WC[0] + SCL * z.real, WC[1] - SCL * z.imag)

# Height of a loudness curve: linear (36 px per unit) up to a knee, then eased smoothly toward the ceiling.
# Never a hard clip: hard clipping drew flat tops that look like a pattern but are not.
KNEE, HCAP = 3.0, LY + 22 - 52
AMAX = 64.0                                                      # above every height drawn: |zeta| <= 7.0, the six primes alone <= 61.4
def amp_h(a):                                                    # a log scale, log(1 + a): every peak whole, the silences still at 0
    return HCAP * np.log1p(np.asarray(a, float)) / np.log1p(AMAX)
def amp_ticks(d, FL, k, al=1.0):                                 # the scale, said on screen
    for v in (1, 3, 10, 30):
        y = FL - k * float(amp_h(v)); d.line([(W - 22, y), (W - 16, y)], fill=mix(DIM, 1.6 * al))
        d.text((W - 25, y), str(v), font=F(10), fill=mix((150, 145, 135), al), anchor='rm', stroke_width=2, stroke_fill=BG)

def top_q(tau): return ease((tau - MV0) / (8 * PUL)) * (1 - ease((tau - SET0) / 1.5))   # while the moon is drawn the top graph lies lower
def top_fl(tau): return LY + 22 - 62 * top_q(tau)               # its baseline rises
def top_h(tau, a): return amp_h(a) * (1 - .5 * top_q(tau))      # and its heights are halved, so the moon has room
assert float(max(np.abs(ZT).max(), np.abs(PB).max())) < AMAX
CORAL, BARC = (222, 140, 120), (150, 145, 135)
def side(v): return -1 if v % 6 == 5 else (1 if v % 6 == 1 else 0)   # below the bar (6k - 1), above it (6k + 1), or on it
# the stair loses its line: psi(x) - x is left, the wobble. Bent into a ring, it becomes the moon's rim.
XR = np.linspace(2, 50, 1400); PSR = np.array([psi(v) for v in XR]); WOB = PSR - XR
_REBR = np.interp(XR, XS, REB[100])
YSTR, KW0 = 460.0, (640 - 335) / 52                             # KW0: the stair's own scale, so taking the line away is a plain subtraction
def drum_rim(d, tau):
    KWF, RH = MS * MD.AMP / 4, 1.1 * MS                           # KWF: pixels per unit of wobble on the moon, as the drum was solved
    u = tau - T2E; fade = 1 - ease((tau - SET0) / 1.5)
    q0 = ease(u / .5); cur = _REBR + (PSR - _REBR) * q0          # the silences' stair settles onto the true one
    a = ease((u - UA1) / (UA2 - UA1)); b = ease((u - UA2) / (UA3 - UA2)); f = ease((u - UA3) / (UA4 - UA3)); c = D_of(tau)
    sx = np.array([STX(v) for v in XR])
    lab = 1 - ease((u - UA1) / (UA2 - UA1))                       # the primes' numbers leave with the line
    for p in (2, 5, 11, 17, 23, 31, 37, 43):
        if lab > .01: d.text((STX(p), 652), str(p), font=F(11), fill=mix((150, 145, 135), lab), anchor='mm')
    for v, p in PPOW:                                            # the walk's dots go
        if q0 < 1: d.ellipse([STX(v) - 3, STY(psi(v)) - 3, STX(v) + 3, STY(psi(v)) + 3], fill=mix(IVORY, 1 - q0))
    la = min(ease(u / UA1), 1 - ease((u - UA2 + .6) / .6))       # the line x, dashed: it comes, it is taken away
    if la > .01:
        yl = [(1 - a) * STY(v) + a * YSTR for v in (2, 50)]; x0, x1 = STX(2), STX(50)
        for k in range(24):
            s0, s1 = k / 24, (k + .55) / 24
            d.line([(x0 + (x1 - x0) * s0, yl[0] + (yl[1] - yl[0]) * s0), (x0 + (x1 - x0) * s1, yl[0] + (yl[1] - yl[0]) * s1)], fill=mix(IVORY, .7 * la), width=2)
        if a < .5: d.text((x1 - 8, yl[1] - 10), 'x', font=F(16), fill=mix(IVORY, .8 * la * (1 - 2 * a)), anchor='rs')
    if b <= 0:
        ys = (1 - a) * np.array([STY(v) for v in cur]) + a * (YSTR - KW0 * WOB)
        d.line(list(zip(sx, ys)), fill=AMBER, width=2)
        wl = a * (1 - b)
        wl = ease((a - .7) / .3) * (1 - b)                           # once the stair has lain down, below it
        if wl > .01: d.text((980, YSTR + 66), 'the wobble:  ψ(x) − x', font=F(14), fill=mix(AMBER, .85 * wl), anchor='mm')
        return
    R0 = 520 / (2 * pi * b); arc = sx - 980; phi = 2 * pi * b * arc / 520
    Rf = 520 / (2 * pi); R = R0 + f * (RH - Rf) + c * (MS - RH)
    kw = KW0 + f * (KWF * RH / MS - KW0) + c * (KWF - KWF * RH / MS)
    cx = 980 + f * (MCS[0] - 980); cy = (YSTR + R0) + f * (MCS[1] - YSTR - Rf)
    rr = R + kw * WOB
    pts = list(zip(cx + rr * np.sin(phi), cy - rr * np.cos(phi)))
    al = (1 - .55 * c) * fade
    if al > .01: d.line(pts, fill=mix(AMBER, al), width=2)
    if b < .15: d.text((980, YSTR + 66), 'the wobble:  ψ(x) − x', font=F(14), fill=mix(AMBER, .85 * (1 - ease(b / .15))), anchor='mm')
MSX0, MSDX, MSY, MSDY = 885, 22, 470, 13                        # the strip: first column, column step, the axis, one step of the scale
def _strip_xy(k, dg, tau):                                       # a note's place: on the strip, then turned a quarter so the axis stands
    x, y = MSX0 + MSDX * k, MSY - MSDY * dg                      # upright at the middle of the screen, the theme to its right
    r = ease((tau - SET0 - 1.0) / 1.0)
    if r <= 0: return x, y
    cx, cy = MSX0 + MSDX * 7.5, MSY; dx, dy = x - cx, y - cy
    ang = -pi / 2 * r; ox, oy = cx + r * (640 - cx), cy + r * ((NOWY + 262) / 2 - cy)   # upright where the fugue's axis will stand
    return ox + dx * cos(ang) + dy * sin(ang), oy - dx * sin(ang) + dy * cos(ang)
def mirror_strip(d, tau):
    if tau < DB0 - .3: return
    al = min(1, (tau - DB0 + .3) / 1.0)
    a0, a1 = _strip_xy(-.6, 0, tau), _strip_xy(15.6, 0, tau)       # the axis, dashed
    for q in np.linspace(0, 1, 40)[::2]:
        p0 = (a0[0] + q * (a1[0] - a0[0]), a0[1] + q * (a1[1] - a0[1])); q1 = q + 1 / 78
        d.line([p0, (a0[0] + q1 * (a1[0] - a0[0]), a0[1] + q1 * (a1[1] - a0[1]))], fill=mix(DIM, al), width=1)
    fl = ease((tau - SET0) / 1.0)                                # the theme turns over the axis: its mirror, whole
    cols = {}
    for tt, k in MIR_P:
        if tt <= tau: cols[k] = max(cols.get(k, -9), tt)
    blue = {}
    for tt, k in MIR_R:
        if tt <= tau: blue[k] = max(blue.get(k, -9), tt)
    def dot(p, col, age, rr=4):
        b = 1 + 1.4 * np.exp(-age / .35); r_ = rr * b
        d.ellipse([p[0] - r_, p[1] - r_, p[0] + r_, p[1] + r_], fill=mix(col, min(1, .75 * al * b)))
    for src, col, sg in ((cols, AMBER, 1), (blue, BLUE, -1)):    # each line joins the notes already written
        ks = sorted(src)
        for k0, k1 in zip(ks, ks[1:]):
            if k1 == k0 + 1: d.line([_strip_xy(k0, sg * MDEG[k0], tau), _strip_xy(k1, sg * MDEG[k1], tau)], fill=mix(col, .45 * al), width=2)
        for k in ks: dot(_strip_xy(k, sg * MDEG[k], tau), col, tau - src[k])
    if fl > 0:                                                   # the reflection: every amber note crosses the axis and lands blue
        pts = [_strip_xy(k, MDEG[k] * (1 - 2 * fl), tau) for k in range(16)]
        col = mix(AMBER, 1) if fl < .5 else BLUE
        d.line(pts, fill=mix(col, .5 * al), width=2)
        for k, p in enumerate(pts): dot(p, col, 9)
def frame2(tau):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    tc = t_of(tau); sp = float(np.interp(tc, TG, SPD))
    K = int(np.sum(Z0 < tc))
    # top: how loud, |zeta| and the band alone, around the playhead
    Wt = float(np.clip(5 * sp, 8, 40)); px = 600 / Wt; FL = top_fl(tau)
    d.line([(20, FL), (W - 20, FL)], fill=DIM, width=1); amp_ticks(d, FL, 1 - .5 * top_q(tau))
    ts = np.linspace(max(0, tc - Wt * 1.05), min(TG[-1], tc + Wt * 1.05), 2400)
    for arr, col, wd in ((PB, BANDC, 2), (ZT, IVORY, 2)):
        a = np.abs(np.interp(ts, TG, arr.real) + 1j * np.interp(ts, TG, arr.imag))
        ys = FL - top_h(tau, a); xs = 640 + (ts - tc) * px
        past = ts <= tc
        for msk, al in ((past, 1.0), (~past, .35)):
            pts = list(zip(xs[msk], ys[msk]))
            if len(pts) > 1: d.line(pts, fill=mix(col, al), width=wd)
    labs = []
    for g in ZS:
        x = 640 + (g - tc) * px
        if 20 < x < W - 20:
            al = 1 if g <= tc else .35
            d.ellipse([x - 5, FL - 5, x + 5, FL + 5], fill=mix(AMBER, al))
            if Wt <= 16: labs.append((x, f'{g:.2f}', mix(AMBER, al)))
    for x, t_, c in spread(labs):
        if 44 < x < W - 44: d.text((x, FL + 20), t_, font=F(13), fill=c, anchor='mm')
    for g, tg in ZTAU:
        age = tau - tg
        if 0 <= age < .45:
            rr = 7 + 16 * age / .45; d.ellipse([640 - rr, FL - rr, 640 + rr, FL + rr], outline=mix(AMBER, 1 - age / .45), width=3)
    d.line([(640, 60), (640, FL + 30 - 24 * top_q(tau))], fill=IVORY, width=2)
    d.text((640, 40), f't = {tc:.1f}', font=F(20), fill=mix(IVORY, .6), anchor='mm')
    sal = min(1, max(0, (tau - T2E) / 1.5))
    for tq, g, th, kd, lv in STRIKES:                          # each strike: the seven drummers, and the theme's note
        x = 640 + (g - tc) * px
        if not (20 < x < W - 20) or sal <= .01: continue
        dal = sal * (1 if tq <= tau else .35); age = tau - tq; hit = 0 <= age < .5
        for j, (p, w) in enumerate(BANDW(g).items()):
            yy = FL + 34 + 6 * j; rr = 1 + 2.2 * w + (1.5 * (1 - age / .5) if hit else 0)
            d.ellipse([x - rr, yy - rr, x + rr, yy + rr], fill=mix(COL[p], dal * (.45 + .55 * w)))
        if th is not None:
            d.text((x, FL + 84), PC_NAME[th % 12], font=F(13), fill=mix(DRUMC, dal), anchor='mm')
    d.text((W - 24, 30), f'silences so far: {K}', font=F(14), fill=mix(AMBER, .6), anchor='rm')   # no colour key: the captions name the curves
    # bottom left: the moon on the lake, hung on the hand of zeta; the hand itself shrinks into a loupe on the pen
    # bottom right, while the song plays: a moon on the lake, drawn by turning circles
    pantograph(d, tau, tc)
    ml = moon_layer(tau)
    if ml is not None: im.paste(ImageChops.add(im.crop(MBOX), ml), MBOX[:2])
    m, lc, lp_, lr_, tri = hand(d, tau, tc, sp)
    mirror_strip(d, tau)
    if tq_of(tau) > .05:                                     # what the dial and the pantograph do, once the dial turns
        al = min(1, (tq_of(tau) - .05) / .5)
        d.text((24, 600), 'at every silence the pen lands on the moon', font=F(14), fill=mix(IVORY, .55 * al), anchor='ls')
    for k0, k1, txt in MOON_CAP:
        if NB(k0) <= tau < NB(k1):
            al = min(1, (tau - NB(k0)) / 1.2, (NB(k1) - tau) / 1.2)
            d.text((24, 712), txt, font=F(15), fill=mix(IVORY, .8 * al), anchor='ls')
    # bottom right: the staircase rebuilt from the silences so far
    # small and turned around, rising out of the lake to the moon; when the moon sets at the landing it turns and grows
    ug = 0.0                                                  # the stair stays small, under the moon, to the end
    scx, sw, by0, by1 = [a + (b - a) * ug for a, b in zip((980, 520, 640, 335), (980, 520, 640, 335))]
    dirx = -cos(pi * ug)
    X = lambda v: scx + dirx * (v - 26) / 48 * sw; Y = lambda v: by0 - v / 52 * (by0 - by1)
    bx0, bx1 = min(X(2), X(50)), max(X(2), X(50))
    for g, tg in ZTAU:                                        # every silence drops a pulse from the playhead into the stair
        q = (tau - tg) / PULSE_D
        if 0 <= q < 1:
            e = ease(q); x0, y0, x1, y1 = 640, FL, X(26), Y(float(np.interp(26, XS, REB[min(K, 100)])))
            for j in range(6):                                # a short tail behind it
                u = max(0, e - .04 * j); px_ = (1 - u) ** 2 * x0 + 2 * u * (1 - u) * x1 + u * u * x1; py_ = (1 - u) ** 2 * y0 + 2 * u * (1 - u) * y0 + u * u * y1
                rr = 5 - .7 * j; d.ellipse([px_ - rr, py_ - rr, px_ + rr, py_ + rr], fill=mix(AMBER, (1 - j / 6) * (1 - .3 * q)))
        elif 1 <= q < 1.6:                                    # and rings where it lands
            u = (q - 1) / .6; rr = 5 + 18 * u; x1, y1 = X(26), Y(float(np.interp(26, XS, REB[min(K, 100)])))
            d.ellipse([x1 - rr, y1 - rr, x1 + rr, y1 + rr], outline=mix(AMBER, (1 - u) ** 1.5), width=2)
    if tau >= T2E: drum_rim(d, tau)                           # the stair loses its line and becomes the drum's rim
    elif tau >= ZTAU[0][1]:                                   # nothing before the first silence; then the stair is born from the water
        Kc = min(K, 100); al = min(1, (tau - ZTAU[0][1]) / .4)
        q = ease(min(1, (tau - tau_of(Z0[Kc - 1])) / PULSE_D))    # while the pulse falls, the curve takes on its one new wave
        prev = np.zeros_like(XS) if Kc == 1 else REB[Kc - 1]
        cur = prev + (REB[Kc] - prev) * q
        ta = min(1, max(0, tau - ZTAU[0][1] - PULSE_D) / 1.5)  # the true staircase, faint: where it is heading
        d.line([(bx0, by0), (bx1, by0)], fill=mix(DIM, al))
        if ta > 0: d.line(list(zip(map(X, XS), map(Y, PSI))), fill=mix((110, 106, 98), ta), width=1)
        d.line(list(zip(map(X, XS), map(Y, np.clip(cur, -2, 54)))), fill=mix(AMBER, al), width=2)
        for p in (PRIMES50 if ug > .5 else (2, 5, 11, 17, 23, 31, 37, 43)): d.text((X(p), by0 + 12), str(p), font=F(round(9 + 2 * ug)), fill=mix((150, 145, 135), al), anchor='mm')
        if ug > .5: d.text((bx0, by1 - 4), f'the staircase of the primes, drawn from {K} silence{'s' * (K != 1)}', font=F(15), fill=mix(AMBER, al * (2 * ug - 1)), anchor='ls', stroke_width=3, stroke_fill=BG)
        else: d.text((bx1, by0 + 34), f'the staircase of the primes, drawn from {K} silence{'s' * (K != 1)}', font=F(12), fill=mix(AMBER, al * (1 - 2 * ug)), anchor='rs', stroke_width=3, stroke_fill=BG)
        if tau >= LAND:                                       # walk the steps
            xm = 2 + 48 * min(1, (tau - LAND) / (T2E - LAND - .3))
            d.line([(X(xm), by1), (X(xm), by0)], fill=IVORY, width=1)
            for v, p in PPOW:
                if v <= xm: d.ellipse([X(v) - 3, Y(psi(v)) - 3, X(v) + 3, Y(psi(v)) + 3], fill=IVORY)
                if v == p and v - 2 in PRIMES50 and v <= xm:
                    d.arc([min(X(v - 2), X(v)), by0 + 16, max(X(v - 2), X(v)), by0 + 30], 10, 170, fill=TWIN, width=2)
    caps2(d, tau)
    return im


# =====================================================================================================
# The race between the two sides: L(s, chi_3). Every number plays with a sign: +1 for 3k+1, -1 for 3k+2, 0 for 3k.
# =====================================================================================================
CHI = [0, 1, -1]
TL = np.arange(0, 60.0001, 0.02)
_lc = os.path.join(HERE, 'data', 'l3_line_0_60.npy')
if os.path.exists(_lc): LT = np.load(_lc)
else:
    LT = np.array([complex(mp.dirichlet(.5 + 1j * x, CHI)) for x in TL]); np.save(_lc, LT)
_a = np.abs(LT); _i = np.where((_a[1:-1] < _a[:-2]) & (_a[1:-1] < _a[2:]) & (_a[1:-1] < .08))[0] + 1
LZ = []
for i in _i:
    r = mp.findroot(lambda x: mp.dirichlet(.5 + 1j * x, CHI), TL[i]); assert abs(mp.im(r)) < 1e-8
    LZ.append(float(mp.re(r)))
LZ = np.array(LZ); assert abs(LZ[0] - 8.0397) < 1e-3 and np.all(np.diff(LZ) > .5)
for g in LZ: assert abs(mp.dirichlet(.5 + 1j * g, CHI)) < 1e-10
BLUE = (127, 167, 217)
SIDEC = {-1: CORAL, 1: BLUE, 0: BARC}
RSPD = 1.3
tr_of = lambda tau: float(np.clip((tau - TR - 1.0) * RSPD, 0, 56))
LTAU = [(g, TR + 1.0 + g / RSPD) for g in LZ if g <= 56]
l_at = lambda t: complex(np.interp(t, TL, LT.real) + 1j * np.interp(t, TL, LT.imag))
DX = np.arange(END_N + 1); DD = (LO_CUM[:END_N + 1] - HI_CUM[:END_N + 1]).astype(float)
DMAX = DD.max()
SWEEP = 14.0
# Each silence of the race music is one wave of the race (explicit formula, Rubinstein-Sarnak):
# (lower - upper) ~ sqrt(x)/log x * (1 + 2 Re sum_g x^(ig) / (1/2 + ig)). The 1 is the squares' head start.
RXS = np.linspace(20, END_N, 900).astype(int)
RAMP = .45
def race_waves(tc):
    """The race rebuilt from the silences heard by t = tc; the newest wave fades in over RAMP."""
    lx = np.log(RXS); m = np.ones(len(RXS))
    for g in LZ:
        w = float(np.clip((tc - g) / (RAMP * RSPD), 0, 1))
        if w > 0: m += w * 2 * np.real(np.exp(1j * g * lx) / (.5 + 1j * g))
    return np.sqrt(RXS) / lx * m
_c = [np.corrcoef(DD[RXS], race_waves(g + 1))[0, 1] for g in (LZ[2], LZ[9], 56)]
assert _c[0] < _c[1] < _c[2] and _c[2] > .85, _c   # more silences, closer race

def frame_race(tau):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    tc = tr_of(tau); K = int(np.sum(LZ < tc)); Wt = 14.0; px = 600 / Wt; FL = LY + 22
    d.line([(20, FL), (W - 20, FL)], fill=DIM, width=1)
    ts = np.linspace(max(0, tc - Wt * 1.05), min(60, tc + Wt * 1.05), 1200)
    a = np.abs(np.interp(ts, TL, LT.real) + 1j * np.interp(ts, TL, LT.imag))
    ys = FL - amp_h(a); xs = 640 + (ts - tc) * px; past = ts <= tc
    amp_ticks(d, FL, 1.0)
    for msk, al in ((past, 1.0), (~past, .35)):
        pts = list(zip(xs[msk], ys[msk]))
        if len(pts) > 1: d.line(pts, fill=mix(BLUE, al), width=2)
    labs = []
    for g, tg in LTAU:
        x = 640 + (g - tc) * px
        if 20 < x < W - 20:
            al = 1 if g <= tc else .35
            d.ellipse([x - 5, FL - 5, x + 5, FL + 5], fill=mix(BLUE, al))
            labs.append((x, f'{g:.2f}', mix(BLUE, al)))
        age = tau - tg
        if 0 <= age < .45:
            rr = 7 + 16 * age / .45; d.ellipse([640 - rr, FL - rr, 640 + rr, FL + rr], outline=mix(BLUE, 1 - age / .45), width=3)
    for x, t_, c in spread(labs):
        if 44 < x < W - 44: d.text((x, FL + 20), t_, font=F(13), fill=c, anchor='mm')
    d.line([(640, 60), (640, FL + 30)], fill=IVORY, width=2)
    d.text((640, 40), f't = {tc:.1f}', font=F(20), fill=mix(IVORY, .6), anchor='mm')
    d.text((W - 24, 30), f'its silences so far: {K}', font=F(14), fill=mix(BLUE, .6), anchor='rm')
    # the hand of the race music, where the wheel was
    d.line([(WC[0], WC[1] - RC), (WC[0], WC[1] + RC)], fill=(48, 50, 58), width=1)
    d.line([(WC[0] - RC, WC[1]), (WC[0] + RC, WC[1])], fill=(34, 36, 42), width=1)
    d.ellipse([WC[0] - WR, WC[1] - WR, WC[0] + WR, WC[1] + WR], outline=(40, 42, 50), width=1)
    taus = np.linspace(max(TR, tau - 2.5), tau, 120); tr = [l_at(tr_of(x)) for x in taus]
    for i in range(1, len(tr)):
        if abs(tr[i]) * SCL < RC and abs(tr[i - 1]) * SCL < RC:
            d.line([clip_pt(tr[i - 1]), clip_pt(tr[i])], fill=mix((170, 190, 215), i / len(tr) * .8), width=2)
    zl = l_at(tc); d.line([WC, clip_pt(zl)], fill=BLUE, width=3)
    hush = abs(zl) < .2; rr = 9 if hush else 6
    d.ellipse([WC[0] - rr, WC[1] - rr, WC[0] + rr, WC[1] + rr], outline=BLUE, width=3 if hush else 2)
    d.text((WC[0] + 12, WC[1] + 14), 'silence', font=F(13), fill=mix(BLUE, 1 if hush else .6))
    # the race itself: how far the lower side is ahead, counted to 30,072
    bx0, bx1, by0, by1 = 650, 1230, 690, 505
    X = lambda v: bx1 - v / END_N * (bx1 - bx0); Y = lambda v: by0 - 20 - v / DMAX * (by0 - by1 - 30)
    xm = END_N                                               # the race arrives whole: the descent zoomed out into it
    d.line([(bx0, Y(0)), (bx1, Y(0))], fill=DIM)
    d.text((bx0 - 6, Y(0)), 'tied', font=F(12), fill=(150, 145, 135), anchor='rm')
    xs = np.linspace(5, xm, 900).astype(int)
    d.line([(X(v), Y(DD[v])) for v in xs], fill=mix(IVORY, .55 if K else 1), width=2)
    if K or tc > LZ[0] - RAMP * RSPD:
        wv = race_waves(tc); ok = RXS <= xm
        pts = [(X(v), float(np.clip(Y(w), by1 - 2, by0 + 12))) for v, w in zip(RXS[ok], wv[ok])]
        if len(pts) > 1: d.line(pts, fill=BLUE, width=3)
        for g, tg in LTAU:                                   # the chart flashes when a silence adds its wave
            age = tau - tg
            if 0 <= age < .6: d.rectangle([bx0 - 30, by1 - 22, bx1 + 8, by0 + 14], outline=mix(BLUE, .7 * (1 - age / .6)), width=2)
        d.text((bx0, by1 - 6), f'blue: rebuilt from {K} silence{"s" if K != 1 else ""}', font=F(15), fill=BLUE, anchor='ls')
        d.text((bx1, by1 - 6), f'ivory: the real race', font=F(15), fill=IVORY, anchor='rs')
    else:
        d.text((bx0, by1 - 6), f'up to {fmt(xm)}: lower side ahead by {int(DD[xm])}', font=F(15), fill=IVORY, anchor='ls')
    d.text((bx1, by0 + 2), '0', font=F(12), fill=(150, 145, 135), anchor='rm')
    d.text((bx0, by0 + 2), fmt(END_N), font=F(12), fill=(150, 145, 135), anchor='lm')
    caps2(d, tau)
    return im

# =====================================================================================================
# The way down from the nocturne: each step takes its side as it is passed, the sides subtract, and the gap zooms out into the race.
# =====================================================================================================
def _split(v, sd, w):                                         # the stair of one side; w: log weights (True) or primes counted once
    return sum((log(p) if w else 1.0) for q, p in PPOW if q <= v + 1e-9 and side(q) == sd and (w or q == p))
SPL = {sd: np.array([_split(v, sd, True) for v in XS]) for sd in (-1, 1, 0)}
CNT = {sd: np.array([_split(v, sd, False) for v in XS]) for sd in (-1, 1, 0)}
assert np.allclose(SPL[-1] + SPL[1] + SPL[0], PSI)            # the three stairs add up to the whole stair
assert _split(50, -1, False) == 7 and _split(50, 1, False) == 6                  # counted once: 7 to 6 ("The − side leads, 7 to 6")
assert all((_split(v, -1, False) - _split(v, 1, False)) == DD[v] for v in range(2, 51))   # the − curve minus the + curve is the race
assert LO_CUM[END_N] == 1638 and HI_CUM[END_N] == 1611 and DD[5:].min() >= 0     # "1,638 to 1,611, and it never falls behind"
def lerp(a, b, u): return tuple(int(x + (y - x) * u) for x, y in zip(a, b))
def _steps(xs, ys):                                           # a staircase: flat, then up at each step
    pts = []
    for i in range(len(xs)):
        if i: pts.append((xs[i], ys[i - 1]))
        pts.append((xs[i], ys[i]))
    return pts
STEP_TICKS = (2, 5, 11, 17, 23, 31, 37, 43)
def descent(d, tau):
    t = tau - T2E; xm = DESC_V(tau)
    um = ease(log(50 / xm) / log(25)); us = ease((t - SUB0) / SUBD); z = ease((t - ZM0) / ZMD)
    if t < ZM0:                                               # the stair under the moon, splitting as the walk passes
        d.line([(STX(50), 640), (STX(2), 640)], fill=DIM)
        base = REB[100] + (PSI - REB[100]) * ease(t / .5)
        for sd in (0, 1, -1):
            cur = base * (1 - um) + 3 * CNT[sd] * um; al = 1.0; c = SIDEC[sd]
            if sd == 0: al = 1 - um
            if sd == 1: cur = cur * (1 - us); al = 1 - us
            if sd == -1: cur = cur - 3 * CNT[1] * us; c = lerp(CORAL, IVORY, us)
            if al > .02: d.line(list(zip(map(STX, XS), map(STY, cur))), fill=mix(lerp(AMBER, c, um), al), width=2)
        ca = 1 - ease((t - .5 - DW) / .5)
        if ca > .02: d.line([(STX(xm), 335), (STX(xm), 640)], fill=mix(IVORY, ca), width=1)
        for v, p in PPOW:
            sd = side(v); passed = v >= xm - 1e-9; sc_ = SIDEC[sd]
            y = psi(v) * (1 - um) + 3 * _split(v, sd, False) * um
            if sd == 1: y *= 1 - us
            if sd == -1: y -= 3 * _split(v, 1, False) * us
            al = (1 - um if (v != p or sd == 0) else 1) * (1 - us)
            if al > .02: d.ellipse([STX(v) - 3, STY(y) - 3, STX(v) + 3, STY(y) + 3], fill=mix(sc_ if passed else IVORY, al))
            age = tau - DESC_T(v)
            if 0 <= age < .9:                                 # every step rings, in its side's color, as it is passed
                q = age / .9; rr = 4 + 16 * q
                d.ellipse([STX(v) - rr, STY(y) - rr, STX(v) + rr, STY(y) + rr], outline=mix(sc_, (1 - q) ** 1.5), width=2)
                d.text((STX(v), STY(y) - 22), str(v), font=F(15), fill=mix(sc_, (1 - q) ** .7), anchor='mm')
        for p in STEP_TICKS:
            d.text((STX(p), 652), str(p), font=F(11), fill=mix(SIDEC[side(p)] if p >= xm - 1e-9 else BARC, .9), anchor='mm')
        d.text((STX(2), 674), 'the staircase of the primes, drawn from 100 silences', font=F(12), fill=mix(AMBER, 1 - um), anchor='rs')
        if t > SUB0 - .2:
            d.text((STX(50), 499), 'up to 50: lower side ahead by 1', font=F(15), fill=mix(IVORY, min(1, (t - SUB0 + .2) / .6)), anchor='ls')
        return
    # the gap alone, zooming out from 50 to 30,072: 0 stays on the right, where the walk ended
    xmax = 50 * (END_N / 50) ** z
    xl, xr, v0 = 720 - 70 * z, 1240 - 10 * z, 2 * (1 - z)
    base = 640 + 30 * z; s0, s1 = 3 * 305 / 52, 155 / DMAX; sc = s0 * (s1 / s0) ** z
    X = lambda v: xr - (v - v0) / (xmax - v0) * (xr - xl); Y = lambda dd: base - dd * sc
    d.line([(xl, base), (xr, base)], fill=DIM)
    if xmax < 900: vs = np.arange(2, int(xmax) + 1); pts = _steps([X(v) for v in vs], [Y(DD[v]) for v in vs])
    else: pts = [(X(v), Y(DD[v])) for v in np.linspace(5, int(xmax), 900).astype(int)]
    d.line(pts, fill=IVORY, width=2)
    for p in STEP_TICKS:
        if 1 - 4 * z > .02: d.text((X(p), base + 12), str(p), font=F(11), fill=mix(SIDEC[side(p)], .9 * (1 - 4 * z)), anchor='mm')
    d.text((xr, base + 12 + 10 * z), '0', font=F(12), fill=mix(BARC, z), anchor='rm')
    d.text((xl, base + 12 + 10 * z), fmt(int(xmax)), font=F(12), fill=mix(BARC, z), anchor='lm')
    d.text((xl, 499), f'up to {fmt(int(xmax))}: lower side ahead by {int(DD[int(xmax)])}', font=F(15), fill=IVORY, anchor='ls')
    d.text((xl - 6, base), 'tied', font=F(12), fill=mix(BARC, z), anchor='rm')

# =====================================================================================================
# Part 3. The mirror: theta read backwards is a power. Then the line 1/2, with every silence on it.
# =====================================================================================================
theta = lambda v: float(sum(np.exp(-np.pi * n * n * v) for n in range(-80, 81)))
for v in (0.05, 0.1, 0.37, 1.0, 2.5, 7.0, 20.0): assert abs(theta(1 / v) - np.sqrt(v) * theta(v)) < 1e-11
UU = np.linspace(-3, 3, 601); FU = np.array([np.exp(u) ** .25 * theta(np.exp(u)) for u in UU])
assert np.allclose(FU, FU[::-1], rtol=1e-11)
UX = lambda u: 640 + u * 190; UY = lambda f: LY + 22 - (f - 1) * 105
TICKS = [(-3, '1/20'), (-np.log(7), '1/7'), (-1, '1/e'), (0, '1'), (1, 'e'), (np.log(7), '7'), (3, '20')]
def draw_theta(d, uh, dim=1.0):
    FL = LY + 22
    d.line([(UX(-3.1), FL + 18), (UX(3.1), FL + 18)], fill=mix(DIM, dim))
    for u, lab in TICKS:
        d.line([(UX(u), FL + 14), (UX(u), FL + 22)], fill=mix(DIM, dim)); d.text((UX(u), FL + 36), lab, font=F(14), fill=mix((150, 145, 135), dim), anchor='mm')
    d.line([(640, 58), (640, FL + 22)], fill=mix((120, 116, 108), dim), width=1)
    pts = [(UX(u), UY(f)) for u, f in zip(UU, FU)]
    d.line(pts[:301], fill=mix((127, 167, 217), dim), width=3); d.line(pts[300:], fill=mix(AMBER, dim), width=3)
    d.text((UX(-2.3), UY(1.05)), 'slow (x < 1)', font=F(17), fill=mix((127, 167, 217), dim), anchor='mm')
    d.text((UX(2.3), UY(1.05)), 'fast (x > 1)', font=F(17), fill=mix(AMBER, dim), anchor='mm')
    d.text((24, 30), 'x^¼ · θ(x)', font=F(14), fill=mix(IVORY, .55 * dim), anchor='lm')
    if abs(uh) > 1e-3:
        f = float(np.interp(uh, UU, FU)); y = UY(f)
        for x in range(int(UX(-abs(uh))), int(UX(abs(uh))), 12): d.line([(x, y), (x + 6, y)], fill=mix(IVORY, .6 * dim))
        for u, lab in ((abs(uh), f'x = {np.exp(abs(uh)):.2f}'), (-abs(uh), f'1/x = {np.exp(-abs(uh)):.3f}')):
            d.line([(UX(u), y), (UX(u), FL + 18)], fill=mix(IVORY, dim), width=2)
            d.ellipse([UX(u) - 6, y - 6, UX(u) + 6, y + 6], fill=mix(IVORY, dim))
            d.text((UX(u), y - 20), lab, font=F(16), fill=mix(IVORY, dim), anchor='mm')

# The fugue's stage. Pitch runs across, time climbs up. Every entry is drawn against its own subject, the octave taken
# out, so the subject (amber) lies right of the axis and its mirror (blue) left: the axis is E, the inversion's centre.
_LS = {0: 0, 2: 1, 3: 2, 5: 3, 7: 4, 8: 5, 9: 5, 10: 6, 11: 6}   # letter steps over C#: B and B# both sit on step 6
dgl = lambda m: 7 * ((m - 1) // 12) + _LS[(m - 1) % 12]
NOWY, PXS, FSTEP, AX = 600, 4.6, 32, 640                           # the now line, pixels per sixteenth, per step, the axis
FENT = {}
for n in FUG:
    if n.role in ('T', 'I'): FENT.setdefault(n.ent, []).append(n)
_OFF = {}
for k_, ns in FENT.items():
    ns.sort(key=lambda n: n.t); b0 = THEME_B[0] if ns[0].role == 'T' else INV_B[0]
    _OFF[k_] = 7 * round((dgl(ns[0].m) - dgl(b0) - (dgl(THEME_B[ns[0].k]) - dgl(THEME_B[0]) if ns[0].role == 'T' else dgl(INV_B[ns[0].k]) - dgl(INV_B[0]))) / 7)
for k_ in FENT:                                                  # many voices: the real pitch, so pairs lie mirrored around E
    if k_ >= 100: _OFF[k_] = 0
MSTEP = 14                                                       # narrower steps: seven voices across the stage
fx = lambda n: AX + (MSTEP if n.ent >= 100 else FSTEP) * (dgl(n.m) - dgl(64) - _OFF[n.ent])
AXN = [n for n in FUG if n.role == 'ax']                         # the axis trio: E and a pair around it, at zeta's silences
axx = lambda n: AX + MSTEP * (dgl(n.m) - dgl(64))
assert all(sum(axx(n) - AX for n in AXN if n.t == t) == 0 for t in {n.t for n in AXN})   # each chord: its own mirror
assert all(abs((fx(a) - AX) + (fx(b) - AX)) < 1e-9
           for k_ in FENT if k_ >= 100 and k_ % 2 == 0 for a, b in zip(FENT[k_], FENT[k_ + 1]))   # each pair: exact mirror images
TH2 = (theta(.5), np.sqrt(2) * theta(2)); assert abs(TH2[0] - TH2[1]) < 1e-12
PCOL = {'P1': (AMBER, BLUE), 'P2': ((232, 124, 96), (86, 184, 176)), 'P3': ((226, 128, 170), (150, 130, 224))}   # warm subject, cool mirror
def VCOL(n):
    if n.role == 'ax': return IVORY
    if n.role not in ('T', 'I'): return None
    if n.ent < 100: return AMBER if n.role == 'T' else BLUE
    return PCOL[n.v[:2]][n.role == 'I']
# The primes, always marked: the subject's rhythm is the primes drum's gaps, levels 44 to 60 (and 60 to 76 in threes).
# Every note k of a subject or mirror lights gap k of its row, in its voice's colour.
R3_ENTS = set(range(106, 110))                                   # pair 1 in triplets (fuga.compose_many, statements 3 and 4)
assert sum(fuga.triplet_from_gaps(GP[60:76])) == 32 and len(R3_ENTS) == 4
PONS = sorted((n.t, n.k, int(n.ent in R3_ENTS), VCOL(n)) for n in FUG if n.role in ('T', 'I') and n.k is not None and n.k >= 0)
assert all(len([n for n in FUG if n.ent == e and n.k is not None and n.k >= 0]) == 16 for e in R3_ENTS)
PROWS = [(GP[44:60], R_F, 'the primes drum'),
         (GP[60:76], [round(x * 3 / 4) for x in fuga.triplet_from_gaps(GP[60:76])], 'in threes')]
def draw_primes(d, tn, al):
    x0, xw = 40, 300
    last = {}
    for t, k, row, col in PONS:
        if t > tn: break
        last[(row, k)] = (t, col)
    for row, (g, nums, lab) in enumerate(PROWS):
        if row == 1 and tn < fuga.MV + 60: continue
        y = 500 + 62 * row
        c = np.concatenate([[0], np.cumsum(g)]); xs = x0 + c / c[-1] * xw
        d.text((x0, y - 22), lab, font=F(13), fill=mix((150, 145, 135), al), anchor='lm')
        for x in xs: d.line([(x, y - 7), (x, y + 7)], fill=mix(DIM, al))
        for k in range(16):
            t, col = last.get((row, k), (None, None))
            u = 0 if t is None else max(0, 1 - (tn - t) / 6)
            a = .16 + (0 if t is None else .3 + .54 * u)
            d.rectangle([xs[k] + 1.5, y - 3 - 2 * u, xs[k + 1] - 1.5, y + 3 + 2 * u], fill=mix(col or DIM, al * a))
# The top ruler becomes the critical strip. zeta's silences lie on the line 1/2, which runs on into the stage's axis:
# both are mirrors (s -> 1 - s; a note -> its twin around E), but the strip holds zeta's numbers, the stage our notes.
Z44 = np.asarray(Z0[:44], float)
AXT0 = sorted({n.t for n in AXN if n.m == 64}); assert len(AXT0) == 44  # chord i strikes at silence i
AXW0 = {n.t: n.k for n in AXN if n.m == 64}
SX0, SX1, SYB, SYT = 640 - 150, 640 + 150, 238, 66
SY = lambda g: SYB - (g - Z44[0]) / (Z44[-1] - Z44[0]) * (SYB - SYT)
def draw_strip(d, tn, al):
    d.rectangle([SX0, SYT - 14, SX1, SYB + 14], fill=mix((22, 24, 30), al))
    for x in (SX0, SX1): d.line([(x, SYT - 14), (x, SYB + 14)], fill=mix(DIM, al))
    for yy in range(SYT - 14, 262, 10): d.line([(640, yy), (640, yy + 5)], fill=mix(IVORY, .55 * al))
    for x, lab in ((SX0, '0'), (640, '½'), (SX1, '1')): d.text((x, SYT - 28), lab, font=F(15), fill=mix(IVORY, .7 * al), anchor='mm')
    d.text((SX0 - 18, SYT + 6), 'zeta’s silences', font=F(15), fill=mix(IVORY, .75 * al), anchor='rm')
    for i, g in enumerate(Z44):
        t = AXT0[i]; y = SY(g); age = tn - t
        lit = age >= 0; u = max(0, 1 - age / 4) if lit else 0
        if lit and u > 0:
            w = AXW0[t] * MSTEP; d.line([(640 - w, y), (640 + w, y)], fill=mix(IVORY, .5 * u * al), width=2)   # the chord it strikes, as wide
            r = 4 + 9 * (1 - u); d.ellipse([640 - r, y - r, 640 + r, y + r], outline=mix(IVORY, u * al), width=2)
        r = 2.6 if lit else 2; d.ellipse([640 - r, y - r, 640 + r, y + r], fill=mix(AMBER if lit else IVORY, al * (.9 if lit else .22)))

# The fugue's map: the whole piece at once, small, over the stage. Time runs left to right, E is the horizontal line,
# the subject lies above it and its mirror below (the stage turned a quarter). It is all there, faint, from the first
# note; what has sounded lights in its voice's colour. At the end the lit map is one figure, its own mirror.
MAP_X0, MAP_X1, MAP_Y, MAP_PX = 70, 1210, 150, 4.0                         # left, right, the line E, pixels per letter step
MAPN = [(n, (fx(n) - AX) / (MSTEP if n.ent >= 100 else FSTEP), VCOL(n)) for n in FUG if n.role in ('T', 'I')] + \
       [(n, (axx(n) - AX) / MSTEP, IVORY) for n in AXN]
assert max(abs(st) for _, st, _ in MAPN) * MAP_PX < 76               # the map stays clear of the title and the stage
mxx = lambda t: MAP_X0 + (MAP_X1 - MAP_X0) * t / fuga.END
def draw_map(d, tn, end_u):
    for x in range(MAP_X0, MAP_X1, 10): d.line([(x, MAP_Y), (x + 5, MAP_Y)], fill=mix(IVORY, .22 + .5 * end_u))
    d.text((MAP_X0 - 16, MAP_Y), 'E', font=F(14), fill=mix(IVORY, .45 * (1 - end_u)), anchor='mm')
    if end_u > 0: d.text((MAP_X0 - 16, MAP_Y), '½', font=F(16), fill=mix(IVORY, .8 * end_u), anchor='mm')
    for n, st, col in MAPN:
        y = MAP_Y - MAP_PX * st; x0, x1 = mxx(n.t), max(mxx(n.t) + 1.5, mxx(n.t + n.d) - .6)
        if n.t > tn: a = .13
        else:
            age = tn - n.t; a = .5 + .5 * max(0, 1 - age / 6) + .25 * end_u
            if n.t + n.d > tn: a = 1
        d.rectangle([x0, y - 1, x1, y + 1], fill=mix(col, min(1, a)))
    if tn < fuga.END:                                            # where we are
        x = mxx(max(0, tn)); d.line([(x, MAP_Y - 80), (x, MAP_Y + 80)], fill=mix(IVORY, .35))

DIM7C, DIM7R = (1060, 520), 66                                    # right, clear of the primes' strips and the words

def frame3(tau):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    tn = tn_of(tau); FN, PD, TH, END = fuga.FN, fuga.PD, fuga.TH, fuga.END
    MV = fuga.MV
    draw_primes(d, tn, min(1, max(0, (tn + 2) / 4)) * (1 - ease((tau - T4 + 1) / 3)))
    draw_map(d, tn, ease((tn - FN) / (END - FN)) if tn > FN else 0)
    # the axis: the mirror E, which at the end becomes the line 1/2
    end_u = ease((tn - FN) / (END - FN)) if tn > FN else 0
    glow = ease((tau - T4) / 1.5) if tau > T4 else 0
    top = 262
    if glow > 0:
        for w_, a_ in ((14, .10), (8, .18), (4, .35)): d.line([(AX, top), (AX, NOWY)], fill=mix(AMBER, a_ * glow), width=w_)
    for yy in range(top, NOWY, 10): d.line([(AX, yy), (AX, yy + 5)], fill=mix(IVORY, .35 + .4 * end_u + .25 * glow), width=1)
    d.text((AX, NOWY + 22), 'E', font=F(15), fill=mix(IVORY, .5 * (1 - end_u)), anchor='mm')
    if end_u > 0:
        d.text((AX, NOWY + 22), '½', font=F(18), fill=mix(IVORY, end_u), anchor='mm')
        n_on = int(100 * ease((tau - ft(FN)) / (T4 + 1.5 - ft(FN))))
        for g in Z0[:n_on]:                                       # every silence on the line, by its height
            y = NOWY - g / 236.6 * (NOWY - top); r = 1.8 + .8 * glow
            d.ellipse([AX - r, y - r, AX + r, y + r], fill=mix(AMBER, .55 + .45 * glow))
        if glow > 0: d.text((AX, top - 18), 'the line ½', font=F(17), fill=mix(IVORY, glow), anchor='mm')
    # the voices: each note a bar as long as it lasts, each entry a stair; the past climbs and fades
    fade_all = 1 - ease((tau - T4 + 1) / 3)
    for ns in FENT.values():
        if ns[0].t > tn or ns[-1].t + ns[-1].d < tn - 80: continue
        col = VCOL(ns[0]); prev = None
        for n in ns:
            if n.t > tn: break
            y0 = NOWY - (tn - n.t) * PXS; y1 = NOWY - max(0, tn - n.t - n.d) * PXS; x = fx(n)
            if y1 < top: prev = (x, y1); continue
            y0c = max(top, y0); al = min(1, (y1 - top) / 120) * fade_all
            c = mix(col, .9 * al)
            if prev and prev[1] >= top: d.line([prev, (x, y0)], fill=mix(col, .45 * al), width=2)
            d.rounded_rectangle([x - 4, y0c, x + 4, max(y0c + 1, y1)], radius=4, fill=c)
            age = tn - n.t
            if age < 2.5 and al > 0:                              # each onset rings once
                u = age / 2.5; r = 6 + 12 * u
                d.ellipse([x - r, NOWY - r, x + r, NOWY + r], outline=mix(col, (1 - u) * al), width=2)
            prev = (x, y1)
    for n in AXN:
        if n.t > tn or n.t < tn - 80: continue
        y0 = NOWY - (tn - n.t) * PXS; y1 = NOWY - max(0, tn - n.t - n.d) * PXS; x = axx(n)
        if y1 < top: continue
        al = min(1, (y1 - top) / 120) * fade_all * (1 if n.m == 64 else .7)
        d.rounded_rectangle([x - 3, max(top, y0), x + 3, max(max(top, y0) + 1, y1)], radius=3, fill=mix(IVORY, .75 * al))
        if n.m != 64 and abs(y0 - y1) < 1e9 and y0 >= top: d.line([(x, y0), (AX, y0)], fill=mix(IVORY, .25 * al))   # the chord's span
        if tn - n.t < 1.5: u = (tn - n.t) / 1.5; r = 5 + 9 * u; d.ellipse([x - r, NOWY - r, x + r, NOWY + r], outline=mix(IVORY, (1 - u) * al), width=2)
    d.line([(AX - 300, NOWY), (AX + 300, NOWY)], fill=mix(DIM, .7 * fade_all))
    # the rim's chord comes back: the octave cut in four equal parts, its four notes lit as they climb
    a0, a1 = ft(PD + 24), ft(FN) + FERM
    if a0 - .5 < tau < a1 + 1.5:
        al = min(1, (tau - a0 + .5) / .5, (a1 + 1.5 - tau) / 1.5)
        cx, cy = DIM7C; d.ellipse([cx - DIM7R, cy - DIM7R, cx + DIM7R, cy + DIM7R], outline=mix(DIM, al), width=1)
        k = min(12, max(0, int((tn - PD - 24) / (8 / 12)) + 1)) if tn >= PD + 24 else 0
        for i, nm in enumerate(('B#', 'D#', 'F#', 'A')):
            ang = pi / 2 - i * pi / 2; px, py = cx + DIM7R * cos(ang), cy - DIM7R * sin(ang)
            lit = any(j % 4 == i for j in range(k)); fresh = k and (k - 1) % 4 == i and tn < FN
            c = mix(AMBER, al * (1 if fresh else .7 if lit else .18)); r = 9 if fresh else 6
            d.ellipse([px - r, py - r, px + r, py + r], fill=c)
            d.text((cx + (DIM7R + 26) * cos(ang), cy - (DIM7R + 26) * sin(ang)), nm, font=F(16), fill=mix(IVORY, al * (.9 if lit else .3)), anchor='mm')
        if k >= 4:
            q = [(cx + DIM7R * cos(pi / 2 - i * pi / 2), cy - DIM7R * sin(pi / 2 - i * pi / 2)) for i in range(4)]
            d.polygon(q, outline=mix(AMBER, .5 * al))
    caps2(d, tau)
    if tau > T4 + 2.0:
        al = min(1, (tau - T4 - 2.0) / 1.0)
        d.text((640, 690), 'music and film: Bruno Cavalcanti with Claude  ·  v1.0', font=F(18), fill=mix((170, 165, 155), al), anchor='mm')
    if tau > TOTAL - 1.5:
        im = Image.blend(im, Image.new('RGB', (W, H), BG), min(1, (tau - (TOTAL - 1.5)) / 1.5))
    return im

# ---------------- the interlude: sound ----------------
RW_PR = {n: RW0 + (END_N - n) * RWS for n in range(END_N - 1, RW_LOW, -1) if PRIME[n]}   # the way back: only the primes we pass sing
assert sorted(RW_PR) == [30029, 30047, 30059, 30071]
for n, tt in RW_PR.items(): note(tt, .8, HOUSE_NOTE[n % 60], 42, IVORY, PH)
def lh_back(t0, t1, v0, v1, slow=None):                          # the left hand of every way back: C# G# C# read downwards,
    k, tt = 0, t0                                                # each group of three swelling into its last note, like a reversed piano
    while tt < t1 - 1e-6:
        g = v0 + (v1 - v0) * (tt - t0) / max(1e-6, t1 - t0)
        note(tt, .6, (61, 56, 49)[k % 3], g * (.55, .75, 1.0)[k % 3]); k += 1
        tt += PUL if slow is None else slow(tt)
lh_back(RW0, RW_M, 26, 34)                                       # going back
for i, tt in enumerate(RW_KT[2:-1]): note(tt, .6, (49, 56, 61)[i % 3], 22 + 8 * i / 13)   # forward again: the same figure, the right way up, braking with the line
for i, n in enumerate(range(RW_LOW + 1, 30030)):                # forward again, braking: each number knocked by its drummers, the prime sings
    hit = [p for p in (2, 3, 5, 7, 11, 13) if n % p == 0]; assert bool(hit) != PRIME[n]
    if PRIME[n]: note(RW_KT[2 + i], .8, HOUSE_NOTE[n % 60], 40, IVORY, PH)
    for j, p in enumerate(hit): note(RW_KT[2 + i], .45, DRUM_PITCH[p], 24 + 16 * i / 13, COL[p], (640, LY - 16 - 13 * j))
ped.append((RW0 + .05, RW_M - .02)); ped.append((RW_M, TI - .35))
def trip(t0, t1, cyc, v0, v1):                                  # the triplet that never stops
    k = 0
    while t0 + k * PUL < t1 - 1e-6:
        tt = t0 + k * PUL; note(tt, .5, cyc[k % 3], v0 + (v1 - v0) * (tt - t0) / max(1e-6, t1 - t0)); k += 1
for p in (2, 3, 5, 7, 11, 13): note(TI, 4.0, DRUM_PITCH[p], 46, COL[p], PB_AT)      # on 30,030: the drummers, once more, softly
trip(TI, TI_A, (49, 56, 61), 22, 20)                            # the left hand keeps going: the way back's figure, now the right way up
note(TI_A, TI_S - TI_A, 68, 60, IVORY, (592, LY)); note(TI_A, TI_S - TI_A, 44, 36)     # 30,029: G#, prime
note(TI_B, TI_S - TI_B, 72, 56, OUT_COL, (688, LY)); note(TI_B, TI_S - TI_B, 32, 34)   # 30,031: B#, the dominant, waiting
note(TI_C, 2.4, 56, 40, IVORY, wpos(29, 60, WR)); note(TI_C, 2.4, 49, 44, AMBER, wpos(59, 60, WR))   # 509 lands on G#, 59 on C#, low: the theme itself starts up high
trip(TI_A, TI_B, (56, 63, 68), 20, 20); trip(TI_B, TI_S, (56, 60, 63), 20, 30); trip(TI_S, TU, (49, 56, 61), 22, 18)
ped.append((TI - .3, TI_A - .02)); ped.append((TI_A, TI_S - .02)); ped.append((TI_S, TU - .02))
for j, d in enumerate(D_PAIRS):                                 # the theme unfolds both ways: left voice, then its mirror
    t0 = T_D[d]; t1 = T_D[D_PAIRS[j + 1]] if j < 7 else TCAD
    l, r = LEFT[j], RIGHT[j]; v = 52 + 8 * sin(pi * j / 7)
    for k_, (ts, du, m, c, side, vv) in enumerate(((t0, 2 * PUL * 1.15, l, IVORY, 30 - d, v - 4), (t0 + 2 * PUL, t1 - t0 - 2 * PUL + .06, r, AMBER, 30 + d, v))):
        if k_ and j == 7: continue
        at = wpos(side, 60, WR); on = {Np: (QL, QR)[k_][Np][j] for Np in PRIMORIALS}
        if not on[2310]: note(ts, du, m, 24, c, at)            # the tune is always there, a whisper where 2,310's voice is silent
        for i_, Np in enumerate(PRIMORIALS):
            if on[Np]: note(ts + .008 * i_, du, m + LAYER_UP[Np], (vv - 26, vv - 14, vv, vv - 4)[i_], c, at)
    note(t0, t1 - t0, l - 24, 40); trip(t0, t1, (l - 17, l - 12, l - 5), 19, 19)       # the triplet stays under the song, never on its note
    ped.append((t0 + .01, t1 - .02))
CD = TIE - TCAD + 1.6                                           # home: 59's C# on top, the empty fifth below; then silence
note(TCAD, CD, 61, 60, AMBER, wpos(59, 60, WR)); note(TCAD, CD, 68, 46); note(TCAD, CD, 73, 34); note(TCAD, CD, 37, 46); note(TCAD, CD, 25, 38)
trip(TCAD, TIE - .3, (49, 56, 61), 24, 12)
ped.append((TCAD, TIE + 1.5))
GEARS = (2, 3, 5, 7, 11, 13, 17)
GEAR_TH = {p: 2 * pi * i / 7 for i, p in enumerate(GEARS)}       # each wheel's place on the rim, clockwise from the top
GEAR_C = {p: (WC[0] + WR * sin(GEAR_TH[p]), WC[1] - WR * cos(GEAR_TH[p])) for p in GEARS}
GEAR_M = {p: 25 + 12 * lg(p) for p in GEARS}                      # each drummer's true harmonic of C#: its pitch is log p, its speed
assert all(abs(1200 * (GEAR_M[q] - GEAR_M[p]) / 12 - 1200 * lg(q / p)) < 1e-6 for p in GEARS for q in GEARS)   # pitch above C# is log p: the wheel's speed
BR_GROW = [(17, 2.0), (19, 2.9), (23, 3.6), (29, 4.15), (31, 4.6), (37, 4.95), (41, 5.25), (43, 5.5), (47, 5.7)]   # who joins, when (s after TIE)
U_INF, U_SH = 5.9, 6.0                                           # the turn would be endless; it shatters
gear_done = lambda i: TIE + U_SH + .5 + .2 * i                  # when wheel i has curled out of a shard
_sh = TIE + U_SH                                                 # the blow: C# in the deep, held by the pedal
for m, v in ((25, 112), (37, 96), (32, 84), (49, 60)): note(_sh, 6.0, m, v, None, WC)
ped.append((_sh, T2 - .03))
for i, p in enumerate(GEARS):                                    # each wheel, once whole, sounds its own note and holds it
    note(gear_done(i), T2 - gear_done(i) + .2, GEAR_M[p], 28 + 2 * i, COL[p], GEAR_C[p])
for i, p in enumerate(GEARS):                                    # t = 0: the last tutti, every wheel in line
    note(T2, 4.5, GEAR_M[p], 70 - 3 * i, COL[p], GEAR_C[p]); note(T2 + .01, 4.5, GEAR_M[p] + 12, 50 - 3 * i, COL[p], GEAR_C[p])
note(T2, 4.5, 25, 62); note(T2 + .01, 4.5, 37, 46); ped.append((T2, T2 + 3.5))
GEAR_HITS = []                                                   # then each strikes when its wheel comes round again: never together
for p in GEARS:
    k = 1
    while tau_of(2 * pi * k / log(p)) < T2 + GW - 1.2:
        tk = tau_of(2 * pi * k / log(p)); GEAR_HITS.append((tk, p)); k += 1
        g_ = 1 - .55 * (tk - T2) / GW
        note(tk, 2.2, GEAR_M[p], 34 * g_, COL[p], GEAR_C[p]); note(tk + .01, 2.2, GEAR_M[p] + 12, 22 * g_, COL[p], GEAR_C[p])
_ht = sorted(t for t, _ in GEAR_HITS)
assert len(_ht) >= 8 and min(b - a for a, b in zip(_ht, _ht[1:])) > .05   # after t = 0 no two wheels ever strike together

# ---------------- the interlude: picture ----------------
NOTE_NAME = {61: 'C#', 64: 'E', 66: 'F#', 68: 'G#', 69: 'A', 72: 'B#', 73: 'C#'}
IBAND = (2, 3, 5, 7, 11, 13)
ICAPS = [("30,029 is prime. 30,031 only seems to be:", 0, 0, None, 26), ("it is 59 × 509.", 1, 16, None, 26),
         ("Step out both ways where 2, 3, 5 never land,", 0, 27, None, 60),
         ("and from 30, 210, 2,310: ever fewer primes.", 1, 46, None, 60),
         ("Steps 6 4 2 4 2 4 6: the same both ways.", 0, 61, None, 999), ("It begins in 509's house and ends in 59's.", 1, 68, None, 999)]
assert all(F(CAPF).getlength((a + ' ' if a else '') + t) <= W - CAPX - 20 for t, _, _, a, _ in ICAPS)
ON = {}                                                       # when each house of the wheel lights
for d in D_PAIRS: ON[30 - d], ON[30 + d] = T_D[d], T_D[d] + 2 * PUL
RIP = dict(ON); ON.update({29: TI_A, 31: TI_B, 59: TI_C})
def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)
def tx(t): return 640 + 10 * (t - TU) / PUL                  # the score: time left to right, which is also the step from 30,030 (20 px a step)
def py(m): return 580 - (m - 61) * 10
def frame_int(tau):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    ring = lambda x, y, age, base: d.ellipse([x - base - 26 * age, y - base - 26 * age, x + base + 26 * age, y + base + 26 * age],
                                              outline=mix(IVORY, (1 - age) ** 1.5), width=2) if 0 <= age < 1 else None
    split = ease((tau - TI_S) / (TI_C - TI_S)); zoom = ease((tau - TI_C) / (TU - TI_C))
    # the line around 30,030: close up, then wide enough to hold 30,030 ± 29
    sp = SP0 + (20 - SP0) * zoom; K = int((W / 2 - 20) / sp) + 1
    d.line([(20, LY), (W - 20, LY)], fill=DIM, width=1)
    for m in range(30030 - K, 30030 + K + 1):
        x = 640 + (m - 30030) * sp; e = m - 30030
        if x < 14 or x > W - 14: continue
        if m == 30030:
            d.rectangle([x - 2, LY - 70, x + 2, LY + 26], fill=IVORY); d.text((x, LY - 84), '30,030', font=F(17), fill=IVORY, anchor='mm'); continue
        hit = [p for p in IBAND if m % p == 0]; rr = 4 if sp > 30 else 3
        for j, p in enumerate(hit): d.ellipse([x - rr, LY - 16 - 13 * j - rr, x + rr, LY - 16 - 13 * j + rr], fill=mix(COL[p], .55))
        if not hit:
            dia = [(x, LY - 7), (x + 7, LY), (x, LY + 7), (x - 7, LY)]
            if m == 30029: d.polygon(dia, fill=IVORY); ring(x, LY, (tau - TI_A) / 1.1, 11)
            elif m == 30031: d.polygon(dia, outline=mix(OUT_COL, 1 - .6 * split), width=2); ring(x, LY, (tau - TI_B) / 1.1, 11)
            else: d.polygon(dia, fill=mix(IVORY, .5) if PRIME[m] else None, outline=mix(IVORY, .5), width=2)
            if abs(e) == 1 and zoom < 1:
                d.text((x, LY + 22), fmt(m), font=F(14), fill=mix(IVORY if m == 30029 else OUT_COL, 1 - zoom), anchor='mm')
        if abs(e) in T_D:                                     # the step lights when the theme reaches it
            ton = RIP[30 + e]
            if tau >= ton:
                g = ease((tau - ton) / .3); c = AMBER if e > 0 else IVORY
                d.line([(x, LY + 32), (x, LY + 42)], fill=mix(c, g), width=2)
                d.text((x, LY + 56), ('+' if e > 0 else '−') + str(abs(e)), font=F(13), fill=mix(c, g), anchor='mm')
                ring(x, LY, (tau - ton) / 1.1, 8)
    if tau >= TI_S and zoom < 1: d.text((688, LY + 50), '30,031 = 59 × 509', font=F(19), fill=mix(OUT_COL, ease((tau - TI_S) / .5) * (1 - zoom)), anchor='mm')
    d.line([(640, LY - 100), (640, LY + 34)], fill=mix(IVORY, .5), width=2)
    # the same walk from the smaller primorials: three short rows under the line, one diamond per step, filled where prime
    if zoom > 0:
        a2 = zoom * (1 - ease((tau - TIE) / 1.0))
        for row, Np in enumerate((2310, 210, 30)):
            R2 = LY + 70 + 14 * row
            if tau >= TU: d.text((1234, R2), f'{Np:,}', font=F(12), fill=mix(IVORY, .8 * a2), anchor='lm')   # before TU the kept label is still on its way
            for e in range(-29, 30):
                if e == 0 or gcd(abs(e), 30) > 1: continue
                x = 640 + 20 * e; m = Np + e; rr = 5
                ton = RIP[30 + e]; g = ease((tau - ton) / .3) if tau >= ton else 0; c = AMBER if e > 0 else IVORY
                dia = [(x, R2 - rr), (x + rr, R2), (x, R2 + rr), (x - rr, R2)]
                if PRIME[m]: d.polygon(dia, fill=mix(c if g else IVORY, a2 * (.35 + .65 * g)))
                else: d.polygon(dia, outline=mix(IVORY, a2 * (.3 + .15 * g)), width=1)
                if g and PRIME[m]: ring(x, R2, (tau - ton) / 1.1, 5)
    # the wheel of 60: its 16 houses are the theme's 16 notes; 30,030 sits at its bottom, the middle
    d.line([(WC[0], WC[1] - WR - 22), (WC[0], WC[1] + WR + 22)], fill=(70, 72, 82), width=1)
    d.ellipse([WC[0] - WR, WC[1] - WR, WC[0] + WR, WC[1] + WR], outline=DIM, width=2)
    for dd_ in D_PAIRS:                                       # each pair of mirror steps: a rung drawn from one voice to the other
        t0 = T_D[dd_]
        if tau < t0: continue
        q = ease((tau - t0) / (2 * PUL)); (x0, y0), (x1, y1) = wpos(30 - dd_, 60, WR - 9), wpos(30 + dd_, 60, WR - 9)
        a = .35 + .55 * max(0, 1 - max(0, tau - t0 - 2 * PUL) / 2.5)
        d.line([(x0, y0), (x0 + q * (x1 - x0), y0 + q * (y1 - y0))], fill=mix(IVORY, a), width=2)
    for r in HOUSES60:
        x, y = wpos(r, 60, WR); g = ease((tau - ON[r]) / .3)
        c = AMBER if r > 30 else IVORY
        if r == 31 and tau < RIP[31]: c = OUT_COL
        d.polygon([(x, y - 6), (x + 6, y), (x, y + 6), (x - 6, y)], fill=mix(c, .3 + .7 * g))
        lx, ly = wpos(r, 60, WR + 22); d.text((lx, ly), str(r), font=F(13), fill=mix(c, .4 + .6 * g), anchor='mm')
        if g > 0:
            nx, ny = wpos(r, 60, WR - 24); d.text((nx, ny), NOTE_NAME[HOUSE_NOTE[r]], font=F(15), fill=mix(c, g), anchor='mm')
        ring(x, y, (tau - RIP[r]) / 1.1, 7)
    x, y = wpos(30, 60, WR); d.rectangle([x - 2, y - 12, x + 2, y + 12], fill=IVORY)
    x, y = wpos(0, 60, WR); d.rectangle([x - 2, y - 12, x + 2, y + 12], fill=IVORY)
    d.text((WC[0], WC[1] - WR - 38), '0 = 60 = 120 = …', font=F(15), fill=mix((150, 145, 135), 1 - zoom), anchor='mm')
    d.text((WC[0], WC[1] + WR + 44), 'a wheel of 60: the 16 houses 2, 3 and 5 never touch', font=F(15), fill=(150, 145, 135), anchor='mm')
    sw = min(30, max(0, (tau - TU) / (2 * PUL)))              # two hands leave house 30 both ways, and meet at the top
    for sgn in ((-1, 1) if sw > 0 else (1,)):
        hx, hy = wpos(30 + sgn * sw, 60, WR - 64); d.line([WC, (hx, hy)], fill=IVORY, width=2)
    d.ellipse([WC[0] - 4, WC[1] - 4, WC[0] + 4, WC[1] + 4], fill=IVORY)
    d.text((WC[0], WC[1] - 24), '30,030', font=F(20), fill=IVORY, anchor='mm')
    # the crack: 59 and 509 leave 30,031 and fly to their houses
    if tau >= TI_S:
        for f_, r, lab in ((59, 59, '59'), (509, 29, '509')):
            x0, y0 = 688, LY + 8; x1, y1 = wpos(r, 60, WR); q = split
            cx, cy = (x0 + x1) / 2 + (60 if f_ == 509 else -60), min(y0, y1) + 40
            x = (1 - q) ** 2 * x0 + 2 * (1 - q) * q * cx + q * q * x1; y = (1 - q) ** 2 * y0 + 2 * (1 - q) * q * cy + q * q * y1
            if q < 1:
                d.polygon([(x, y - 6), (x + 6, y), (x, y + 6), (x - 6, y)], fill=IVORY)
                d.text((x + 12, y - 12), lab, font=F(17), fill=IVORY, anchor='lm')
            else:
                ring(x1, y1, (tau - TI_C) / 1.1, 9)
                ox, oy = wpos(r, 60, WR - 52); d.text((ox, oy), lab, font=F(17), fill=mix(IVORY, ease((tau - TI_C) / .4)), anchor='mm')
    if tau >= TCAD:                                           # home: the empty fifth, a chord across the wheel
        d.line([wpos(59, 60, WR - 9), wpos(29, 60, WR - 9)], fill=mix(AMBER, .6 * ease((tau - TCAD) / .6)), width=2)
    # the score, written as it sounds: left voice ivory, its mirror amber
    if tau > TU - 1.0:
        a0 = ease((tau - TU + 1.0) / 1.0)
        d.line([(640, 600), (1250, 600)], fill=mix(DIM, a0), width=1)
        for j, dd_ in enumerate(D_PAIRS):
            t0 = T_D[dd_]; t1 = T_D[D_PAIRS[j + 1]] if j < 7 else TIE
            for ts, te, m, c, jn in ((t0, t0 + 2 * PUL, LEFT[j], IVORY, sum(QL[N][j] for N in PRIMORIALS)), (t0 + 2 * PUL, t1, RIGHT[j], AMBER, sum(QR[N][j] for N in PRIMORIALS))):
                if tau < ts: continue
                xs, xe = tx(ts) + 1, min(tx(te) - 2, tx(tau), 1250); h = (3, 2, 3, 4, 6)[jn]
                if xe > xs:
                    if jn: d.rounded_rectangle([xs, py(m) - h, xe, py(m) + h], radius=h, fill=c)
                    else: d.rounded_rectangle([xs, py(m) - 3, xe, py(m) + 3], radius=3, outline=mix(c, .6), width=1)
            if tau >= t0:
                g = ease((tau - t0) / .3)
                d.text((tx(t0), 616), str(dd_), font=F(13), fill=mix(IVORY, .75 * g), anchor='mm')
                if j: d.text(((tx(t0) + tx(T_D[D_PAIRS[j - 1]])) / 2, 640), str(GAPS[j - 1]), font=F(15), fill=mix(TWIN, g), anchor='mm')
        if tau >= T_D[1]: d.text((tx(T_D[1]) + 4, py(LEFT[0]) - 16), '509', font=F(14), fill=mix(IVORY, ease((tau - T_D[1]) / .4)), anchor='lm')
        if tau >= TCAD: d.text((1250, py(RIGHT[-1]) - 16), '59', font=F(14), fill=mix(AMBER, ease((tau - TCAD) / .4)), anchor='rm')
        if TU <= tau <= TCAD: d.line([(tx(tau), 440), (tx(tau), 600)], fill=mix(IVORY, .3), width=1)
    # captions, word by word on the pulse
    for txt, li, k0, after, k1 in ICAPS:
        t0 = TI + k0 * PUL; t1 = min(TI + k1 * PUL, T2)
        al = min(1, (t1 - .4 - tau) / .4)
        if tau >= t0 and al > 0:
            x0 = CAPX + (F(CAPF).getlength(after + ' ') if after else 0)
            words(d, txt, tau - t0, al, step=PUL, x0=x0, y0=318 + li * (CAPF + 11))
    return im
def frame_back(tau):                                            # the way back: the same line, read down past 30,030, then forward onto it
    nv = float(np.interp(tau, RW_KT, RW_KN))
    ag = {m: tau - t_ for m, t_ in RW_PR.items()} if tau < RW_M else None   # going back, the primes we pass ring
    return frame(float(np.interp(nv, N, T)), caps=False, ages=ag)

XF = 2.0                                                     # crossfade between parts, seconds
# Landing on 30,030, the interlude keeps only 2, 3 and 5: the theme lives in the 16 houses of the wheel of 60. On its own
# wheel 30,030 is zero, at the top; on the wheel of 60 it is house 30, the bottom, since 30,030 = 500 x 60 + 30. So the
# wheel is relabelled and the hand swings half a turn, instead of a cut through the dark.
assert 30030 == 500 * 60 + 30
_WMC = {}
def frame_wmorph(tau):
    u = (tau - TI) / 1.5
    if 'A' not in _WMC:
        _WMC['A'] = frame_back(RW1)
        mk = Image.new('L', (W, H), 0); dm = ImageDraw.Draw(mk)
        dm.ellipse([WC[0] - WR - 48, WC[1] - WR - 48, WC[0] + WR + 48, WC[1] + WR + 48], fill=255)
        dm.rectangle([WC[0] - 240, WC[1] + WR + 14, WC[0] + 240, WC[1] + WR + 72], fill=255)
        dm.rectangle([WC[0] - 150, WC[1] - WR - 52, WC[0] + 150, WC[1] - WR - 26], fill=255); _WMC['M'] = mk
    A, B = _WMC['A'], frame_int(tau); bg = Image.new('RGB', (W, H), BG)
    out = Image.blend(A, B, ease(u))                             # the line: the same 30,030, cross-faded
    wl = bg.copy(); d = ImageDraw.Draw(wl)                       # the wheel, drawn through the change
    d.ellipse([WC[0] - WR, WC[1] - WR, WC[0] + WR, WC[1] + WR], outline=mix(IVORY, .55), width=2)
    k = ease((u - .1) / .55); th = pi * k; L = WR + 10 + (WR - 64 - WR - 10) * k
    d.line([WC, (WC[0] + L * sin(th), WC[1] - L * cos(th))], fill=IVORY, width=2); d.ellipse([WC[0] - 4, WC[1] - 4, WC[0] + 4, WC[1] + 4], fill=IVORY)
    yv = WC[1] + 18 + (-24 - 18) * k
    d.text((WC[0], yv), '30,030', font=F(22 + int(-2 * k)), fill=IVORY, anchor='mm')
    a1, a2 = 1 - ease(u / .45), ease((u - .2) / .45)            # the labels change: a turn of 30,030 becomes a turn of 60
    d.text((WC[0], WC[1] - WR - 38), '0 = 30,030 = 60,060 = …', font=F(15), fill=mix((150, 145, 135), a1), anchor='mm')
    d.text((WC[0], WC[1] - WR - 38), '0 = 60 = 120 = …', font=F(15), fill=mix((150, 145, 135), a2), anchor='mm')
    d.text((WC[0], WC[1] + WR + 34), 'one turn = 30,030 steps', font=F(19), fill=mix(IVORY, a1), anchor='mm')
    d.text((WC[0], WC[1] + WR + 34), 'one turn = 60 steps', font=F(19), fill=mix(IVORY, a2), anchor='mm')
    d.text((WC[0], WC[1] + WR + 58), '30,030 = 500 × 60 + 30', font=F(15), fill=mix(AMBER, a2), anchor='mm')
    wl = Image.blend(wl, B, ease((u - .72) / .28))               # and hands over to the interlude's own wheel
    return Image.composite(wl, out, _WMC['M'])
LIT = lambda c, k=1.3: tuple(min(255, int(v * k + 10)) for v in c)
GR_ = 26                                                         # a wheel's radius on screen
def gears(d, t, al, flash=True, k_of=None):                     # the seven wheels at time t of the nocturne
    for i, p in enumerate(GEARS):
        k = 1 if k_of is None else k_of(i)
        if k < 1: continue
        cx, cy = GEAR_C[p]; c = LIT(COL[p]); a = t * log(p)
        d.ellipse([cx - GR_, cy - GR_, cx + GR_, cy + GR_], outline=mix(c, al), width=2)
        d.line([(cx, cy - GR_ - 5), (cx, cy - GR_ + 3)], fill=mix(IVORY, .7 * al), width=2)   # the mark at the top: in line
        d.line([(cx, cy), (cx + (GR_ - 4) * sin(a), cy - (GR_ - 4) * cos(a))], fill=mix(c, al), width=3)
        d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=mix(c, al))
        ox, oy = cx + (GR_ + 17) * sin(GEAR_TH[p]), cy - (GR_ + 17) * cos(GEAR_TH[p])
        d.text((ox, oy), str(p), font=F(15), fill=mix(c, al), anchor='mm')
        if flash:                                                # it rings when it comes round to the mark
            kk = int(t * log(p) / (2 * pi) + 1e-9)
            tk = tau_of(2 * pi * kk / log(p)); age = TAUNOW[0] - tk
            if 0 <= age < .7:
                rr = GR_ + 4 + 16 * age / .7; d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=mix(c, al * (1 - age / .7)), width=2)
TAUNOW = [0.0]
BCAPS = [(1.0, 8.2, "There are always more primes: the wheel\nnever closes, so each gets a wheel of its own."),
         (8.4, 11.9, "At t = 0 they line up one last time.")]
assert all(F(NCF).getlength(l) <= W - NCX - 20 for _, _, t in BCAPS for l in t.split('\n'))
_BRC = {}
def star(d, tau):                                                # t = 0: a star of light joins the seven pointers, then snaps
    v = tau - T2
    if not 0 <= v < 2.6: return
    t = t_of(tau); al = 1 if v < .6 else max(0, 1 - (v - .6) / 2.0); r = ease((v - .9) / 1.2)
    tips = [(GEAR_C[p][0] + (GR_ - 4) * sin(t * log(p)), GEAR_C[p][1] - (GR_ - 4) * cos(t * log(p))) for p in GEARS]
    for i in range(7):
        (ax, ay), (bx, by) = tips[i], tips[(i + 3) % 7]
        if r <= 0: d.line([(ax, ay), (bx, by)], fill=mix(AMBER, al), width=2)
        else:
            h = (1 - r) / 2
            d.line([(ax, ay), (ax + (bx - ax) * h, ay + (by - ay) * h)], fill=mix(AMBER, al), width=2)
            d.line([(bx, by), (bx - (bx - ax) * h, by - (by - ay) * h)], fill=mix(AMBER, al), width=2)
def frame_bridge(tau):
    u = tau - TIE
    if 'F0' not in _BRC:
        _BRC['F0'] = frame_int(TIE - 1e-3)
        TAUNOW[0] = T2; g2 = frame2(T2 - .05); gears(ImageDraw.Draw(g2), 0.0, 1.0, flash=False); _BRC['G2'] = g2   # before its first word
        mk = Image.new('L', (W, H), 0); dm = ImageDraw.Draw(mk)
        dm.ellipse([WC[0] - WR - 48, WC[1] - WR - 48, WC[0] + WR + 48, WC[1] + WR + 48], fill=255)
        dm.rectangle([WC[0] - 210, WC[1] + WR + 20, WC[0] + 210, WC[1] + WR + 64], fill=255)
        dm.rectangle([WC[0] - 120, WC[1] - WR - 52, WC[0] + 120, WC[1] - WR - 30], fill=255); _BRC['MW'] = mk
        ms = Image.new('L', (W, H), 0); ImageDraw.Draw(ms).rectangle([600, 250, W, H], fill=255); _BRC['MS'] = ms
    F0 = _BRC['F0']; bg = Image.new('RGB', (W, H), BG)
    im = Image.composite(Image.blend(F0, bg, ease(u / 1.2)), F0, _BRC['MS'])             # the score goes
    im = Image.composite(Image.blend(im, bg, ease((u - .8) / .8)), im, _BRC['MW'])       # the wheel's houses and chords go
    d = ImageDraw.Draw(im)
    d.ellipse([WC[0] - WR, WC[1] - WR, WC[0] + WR, WC[1] + WR], outline=(40, 42, 50), width=1)   # the circle the hand will walk
    if 1.0 <= u < U_SH:                                          # the wheel grows, in silence: its turn is the product of its primes
        joined = [(p, a) for p, a in BR_GROW if u >= a]; k = len(joined)
        Pw = 30030 * prod(p for p, _ in joined); al = min(1, (u - 1.0) / .6)
        since = (u - joined[-1][1]) if joined else (u - 1.0)
        nd = min(1400, int(96 * 1.5 ** (k + min(1, since / .3))))
        spin = .12 * (np.exp(.95 * (u - 1.0)) - 1); jit = 3.0 * max(0, u - 4.6)
        for j in range(nd):
            a = 2 * pi * j / nd + spin; rr = WR + jit * sin(7 * a + 23 * u)
            x, y = WC[0] + rr * sin(a), WC[1] - rr * cos(a); d.ellipse([x - 1.3, y - 1.3, x + 1.3, y + 1.3], fill=mix(IVORY, .6 * al))
        txt = 'every ∞' if u >= U_INF else f'every {Pw:,}'
        d.text(WC, txt, font=F(19), fill=mix(IVORY, .95 * al), anchor='mm')
        for p, a in joined[-1:]:                                 # only the newest: the last ones come too fast to stack
            if 0 <= u - a < .9:
                d.text((WC[0], WC[1] + 32), f'× {p}', font=F(18), fill=mix(LIT(COL[p]) if p in COL else AMBER, 1 - (u - a) / .9), anchor='mm')
    if u >= U_SH:                                                # it shatters: shards fly; every third curls into a wheel
        v = u - U_SH
        if v < .35:
            rr = WR + 90 * v; d.ellipse([WC[0] - rr, WC[1] - rr, WC[0] + rr, WC[1] + rr], outline=mix(IVORY, 1 - v / .35), width=3)
        for j in range(21):
            th = 2 * pi * j / 21; arc = [(s_, (WC[0] + WR * sin(th + s_ * pi / 21 * .85), WC[1] - WR * cos(th + s_ * pi / 21 * .85))) for s_ in np.linspace(-1, 1, 14)]
            M0 = (WC[0] + WR * sin(th), WC[1] - WR * cos(th))
            if j % 3:
                if v >= 1.6: continue
                e = v / 1.6; dist = 280 * (1 - (1 - e) ** 2); rot = (1 if j % 2 else -1) * 3.0 * e
                Mx, My = M0[0] + dist * sin(th), M0[1] - dist * cos(th)
                pts = [(Mx + (x - M0[0]) * cos(rot) - (y - M0[1]) * sin(rot), My + (x - M0[0]) * sin(rot) + (y - M0[1]) * cos(rot)) for _, (x, y) in arc]
                d.line(pts, fill=mix((205, 198, 186), (1 - e) ** 1.3), width=2)
            else:
                i = j // 3; p = GEARS[i]; k = ease((v - .2 * i) / .5)
                if k >= 1: continue
                cx, cy = GEAR_C[p]; pts = []
                for s_, (bx, by) in arc:
                    sx, sy = cx + GR_ * sin(th + pi + s_ * pi), cy - GR_ * cos(th + pi + s_ * pi)
                    pts.append((bx + (sx - bx) * k, by + (sy - by) * k))
                d.line(pts, fill=tuple(int(a + (b - a) * k) for a, b in zip((205, 198, 186), LIT(COL[p]))), width=2)
        TAUNOW[0] = tau; gears(d, 0.0, 1.0, flash=False, k_of=lambda i: ease((v - .2 * i) / .5))
    if u > BR - 1.2: im = Image.blend(im, _BRC['G2'], ease((u - BR + 1.2) / 1.2))       # into the nocturne's first picture
    d = ImageDraw.Draw(im)                                       # the words stay on top through the blend
    for a, b, txt in BCAPS:
        if a <= u < b:
            al = min(1, (u - a) / .5, (b - u) / .5); d.multiline_text((NCX, 244), txt, font=F(NCF), fill=mix(IVORY, .95 * al), spacing=9)
    return im
def dip(a, b, s):                                            # out to the dark, then in: no doubled headers
    dk = Image.new('RGB', (W, H), BG)
    return Image.blend(a, dk, ease(2 * s)) if s < .5 else Image.blend(dk, b, ease(2 * s - 1))
# The primorials, kept: each one the line passes is set aside in the top right corner, under the counts, one under the
# other, small. In the interlude the three smaller ones come down to name their rows; 30,030 gives way to the big label.
assert all(tn(N_) < TI for N_ in (30, 210, 2310, 30030))
STASH = [(N_, 62 + 14 * i) for i, N_ in enumerate((30030, 2310, 210, 30))]
def stash(im, tau):
    if tau >= TU: return
    d = ImageDraw.Draw(im)
    for N_, y0 in STASH:
        t0 = tn(N_)
        if tau < t0: continue
        x, y, a = W - 24, y0, .55 + .45 * (1 - ease((tau - t0 - .6) / 1.2))       # it arrives bright and settles
        if N_ == 30030: a *= 1 - ease((tau - TI) / .6)
        elif tau > TU - 2.0:                                                     # down to its row, at the line's right end
            q = ease((tau - TU + 2.0) / 2.0); row = (2310, 210, 30).index(N_)
            x1 = 1234 + d.textlength(f'{N_:,}', font=F(12)); y1 = LY + 70 + 14 * row
            x, y = x + q * (x1 - x), y + q * (y1 - y); a = a + q * (.8 - a)
        if a > 0: d.text((x, y), f'{N_:,}', font=F(12), fill=mix(IVORY, a), anchor='rm')
        if 0 <= tau - t0 < 1.1:
            g = (tau - t0) / 1.1; w_ = d.textlength(f'{N_:,}', font=F(12))
            d.ellipse([x - w_ / 2 - 8 - 14 * g, y - 8 - 14 * g, x - w_ / 2 + 8 + 14 * g, y + 8 + 14 * g], outline=mix(IVORY, .6 * (1 - g) ** 1.5), width=1)
def frame_core(tau):
    im = _frame_core(tau)
    if tau < TU: stash(im, tau)
    return im
def _frame_core(tau):
    if tau < RW0: return frame(tau)
    if tau < RW1: return frame_back(tau)
    if tau < TI + 1.5: return frame_wmorph(tau)
    if tau < TIE: return frame_int(tau)
    if tau < T2: return frame_bridge(tau)
    if tau < T3:                                                 # the toccata stays on the same stage: the machine keeps running
        im = frame2(tau)
        if tau < T2 + GW: TAUNOW[0] = tau; dg = ImageDraw.Draw(im); gears(dg, t_of(tau), 1 - ease((tau - T2 - GW + 1.5) / 1.5)); star(dg, tau)
        return im
    if tau < T3 + XF: return dip(frame2(T3 - 1e-3), frame3(tau), (tau - T3) / XF)
    return frame3(tau)

# ---------------- sound for parts 2 and 3 ----------------
CHORDS = [(37, 1, 4, 8), (33, 9, 1, 4), (30, 6, 9, 1), (32, 8, 0, 3)]           # C#m A F#m G#
def voicing(r, th, fi):
    R = 60 + r if r < 8 else 48 + r
    return [R, R + (fi - r) % 12, R + 12 + (th - r) % 12]
# ---- the nocturne: Beethoven's pulse underneath, Chopin's song in the middle, Debussy's bells on top ----
# the accompaniment is a soft ground: the song, the runs and the bells carry the nocturne
NB = lambda k: T2 + .4 + k * PUL                                 # pulse k of the nocturne; 12 pulses = one 12/8 bar
SEC = [0, 48, 144, 240]                                          # in pulses: every number at once, the song, the seven primes, the waves
assert all(abs(NB(k) - tau_of(t)) < .03 for k, t in zip(SEC[1:], (9, 26, 50)))   # each caption starts on a bar line
BARCH = [(37, (1, 4, 8)), (32, (8, 0, 3, 6)), (30, (6, 9, 1)), (33, (9, 1, 4, 8)),   # one chord per bar: C#m G#7 F#m Amaj7
         (32, (8, 0, 3)), (36, (0, 3, 6, 9)), (33, (9, 1, 4)), (30, (6, 9, 1))]       # G# B#dim7 A F#m (then C#m)
assert all(THEME_B[2 * i] % 12 in pcs and THEME_B[2 * i + 1] % 12 in pcs for i, (_, pcs) in enumerate(BARCH))   # both theme notes of a bar sit in its chord
# The rain as a whirlwind with a shape (Chopin's Aeolian Harp: a song carried inside a swirl). Every prime still falls at
# its own moment; the noise is only in where it lands. Each fast stretch plays the theme once, slowly, one note per
# sixteenth of the stretch, over the passacaglia's chords. A drop takes a note of the chord of its moment, above or below
# the theme note by its own gap r = gap / ln n, through 2(1 - e^-r) - 1: r above ln 2 throws it up, below down. At this
# size gaps are small even numbers (6 the commonest), so the cloud leans up a little (mean +.11). The cloud widens with the swell. In each step the drop nearest the theme note rings on: the song surfaces.
RAIN_VAR = True                                                      # each stretch sings its own variation of the theme
RG_STEPS, RG_VAR = [], []                                            # per stretch: (start, end, step length, [(time, song note)]); the notes sung
for a, b in FAST_RUNS:
    SL = (b - a) / 16; step = {}
    for n in sorted(RAIN_N):
        t = T[n - 1]
        if not (a - 1e-6 <= t <= b + 1e-6): continue
        k = min(15, int((t - a) / SL)); g = swell(t); centre = THEME_B[k] + 12; pcs = BARCH[k // 2][1]
        x = centre + (2 * (1 - np.exp(-GAPR[n])) - 1) * (3 + 11 * g)
        m = min((q for q in range(48, 100) if q % 12 in pcs), key=lambda q: abs(q - x))
        v = 16 * (.35 + 1.65 * g)
        note(t, .4, m, v * 1.1, tuple(min(255, int(c * (.55 + .9 * g))) for c in (205, 220, 240)), 'drop')
        step.setdefault(k, []).append((t, m, n))
    assert sorted(step) == list(range(16))                           # every step of the theme has its drops
    song = []
    for k in range(16):
        # The variation: the prime that opens the step decides. After a wide gap the song steps up to the next note of the
        # chord, after a tight one down, in between it keeps the theme's note (at this size: up 36%, same 46%, down 18% of
        # the rain's primes, so the variations climb). The first and last notes stay: each starts and ends on the theme.
        tgt = THEME_B[k] + 12
        if RAIN_VAR and 0 < k < 15:
            L = [q for q in range(48, 100) if q % 12 in BARCH[k // 2][1]]
            u = 2 * (1 - np.exp(-GAPR[min(step[k])[2]])) - 1
            tgt = L[L.index(tgt) + int(round(u * 1.49))]
        t = min(step[k], key=lambda x: (abs(x[1] - tgt), x[0]))[0]  # the drop nearest that note carries it
        song.append((t, tgt))
    for k, (t, m) in enumerate(song): note(t + .004, SL * 1.6, m, 30 + 40 * swell(t), AMBER, PH)   # the song comes from its prime on the line, as every note does
    for i in range(8):                                               # the chord's root, soft, once per bar
        r = BARCH[i][0]; t = a + 2 * i * SL; note(t, 2 * SL * 1.1, r, 34); note(t + .01, 2 * SL * 1.1, r - 12, 26)
    RG_STEPS.append((a, b, SL, song)); RG_VAR.append([m for _, m in song])
assert sum(1 for e in EVAT if e == 'drop') == len(RAIN_N)          # every fast prime is one drop, none skipped
# The enigma, the nocturne announced. The primes counted so far, heard as waves (each prime power p^k a wave of
# frequency log p^k, weight log p / p^(k/2), tapered at the end), all dip together exactly at zeta's silences: already
# by the end of the first stretch, with the primes and prime powers up to 2,251, the ten deepest dips sit on the ten lowest
# zeros (Riemann's explicit formula; a tapered version of Mazur and Stein's sum; the taper is what makes it this sharp). So after each stretch the nocturne's bell rings, faintly, on the silences the rain has revealed: one after
# the first, two after the second, three after the third, spaced as the silences are (a quarter second per unit).
from scipy.signal import find_peaks as _fp
_G = np.arange(8, 52, .01)
for i, (a, b) in enumerate(FAST_RUNS):
    x = max(n for n in RAIN_N if T[n - 1] <= b + 1e-6); ns, ws = [], []
    for p in range(2, x + 1):
        if PRIME[p]:
            q = p
            while q <= x: ns.append(q); ws.append(log(p) / q ** .5); q *= p
    ns = np.log(np.array(ns, float)); ws = np.array(ws) * np.cos(pi / 2 * ns / log(x)) ** 2
    S = -(ws[None, :] * np.cos(_G[:, None] * ns[None, :])).sum(1)
    pk = _fp(S)[0]; pk = pk[S[pk] > S.mean() + S.std()]
    assert len(pk) == 10 and np.abs(_G[pk] - Z0[:10]).max() < .02   # the primes and prime powers so far hold the first ten silences
    for j, g in enumerate(Z0[:i + 1]):
        tb = b + .4 + .25 * (g - Z0[0])
        for e, m in enumerate((85, 92, 99)): note(tb + .02 * e, 2.4, m, 30 - 4 * e - 2 * i, AMBER, (640, LY + 22))
def wide(bass, pcs):                                             # Chopin's left hand: root, fifth, octave, tenth, octave, fifth
    L = [m for m in range(bass, bass + 30) if m % 12 in pcs]
    return [L[0], L[2], L[3], L[4], L[3], L[2]]
assert wide(37, (1, 4, 8)) == [37, 44, 49, 52, 49, 44]
SCALE = [m for m in range(55, 104) if m % 12 in (1, 3, 4, 6, 8, 9, 0)]   # C# harmonic minor
def fioritura(a, b, n):                                          # n notes from a up to a peak and down, curling onto b
    ia, ib = SCALE.index(a), SCALE.index(b)
    for end in (ib + 1, ib - 1, ib + 2):                         # land a step (or a third) above b, or a step below
        dd = end - ia
        if (n + dd) % 2 == 0 and n >= abs(dd): u = (n + dd) // 2; break
    path = [SCALE[ia + q] for q in range(1, u + 1)] + [SCALE[ia + u - q] for q in range(1, n - u + 1)]
    assert len(path) == n and 1 <= abs(SCALE.index(path[-1]) - ib) <= 2
    return path
FIOR = {3: 7, 7: 11, 11: 13, 13: 17}                             # the seven primes' song never stops: runs of 7, 11, 13, 17 notes
PENT = [m for m in range(73, 104) if m % 12 in (1, 4, 6, 8, 11)] # C# minor pentatonic, for the bells of the waves
ROOTS = [37, 35, 33, 35, 37, 39, 40, 42, 44, 45, 47, 48, 49, 49] # the waves: one open chord sliding up, bar by bar
SHAPE = (0, 7, 12, 14, 19)                                       # root, fifth, octave, ninth, fifth: no third, so it slides anywhere
WAVES = os.environ.get('WAVES', 'theme')                         # 'pent': the first cut (open fifths, pentatonic bells); 'theme': thirds, the theme's bells
def triad(R):                                                    # third and fifth over R in C# minor: natural, but harmonic (B#) over G# and B#
    S = {1, 3, 4, 6, 8, 9, 0} if R % 12 in (8, 0) else {1, 3, 4, 6, 8, 9, 11}
    return (3 if (R + 3) % 12 in S else 4), (7 if (R + 7) % 12 in S else 6)
def third(R): return triad(R)[0]
def wshape(R): th, fi = triad(R); return SHAPE if WAVES == 'pent' else (0, fi, 12, 12 + th, 12 + fi)
KD = int(ceil((LAND - NB(SEC[3])) / PUL)); assert len(ROOTS) * 12 >= KD
def bar_root(k):
    if k < SEC[1]: return CHORDS[(k // 12) % 4][0]
    if k < SEC[3]: q = ((k - SEC[1]) % 96) // 12; return 37 if (k - SEC[1]) % 96 >= 90 else BARCH[q][0]
    return ROOTS[min(len(ROOTS) - 1, (k - SEC[3]) // 12)]
# ---------------- the moon on the lake: a picture drawn by turning circles (Fourier epicycles) ----------------
# One closed line through the moon, its seas and its craters (pen-lifts drawn faint). Its Fourier series turns it into
# circles: circle k turns k whole times while the pen goes round once. The reflection is the same circles turning the
# other way, because the mirror of sum c_k e^{ikt} is sum conj(c_k) e^{-ikt}.
from PIL import ImageFilter
def _moon_path():
    pts, ink = [], []
    def seg(a, b, n=40):                                         # a pen-lift: a faint straight line
        for u in np.linspace(0, 1, n, endpoint=False): pts.append(a + (b - a) * u); ink.append(0.0)
    def loop(c, rf, a0, n=400):
        for th in np.linspace(a0, a0 + 2 * pi, n, endpoint=False): pts.append(c + rf(th) * np.exp(1j * th)); ink.append(1.0)
    MC = 1.26j                                                   # the moon's centre, its radius 1, above the water line (y = 0)
    feats = [(MC + (-.33 + .30j), lambda th: .30 * (1 + .16 * sin(3 * th) + .09 * cos(5 * th) + .07 * sin(2 * th))),   # seas
             (MC + (.30 + .16j), lambda th: .21 * (1 + .18 * cos(4 * th) + .10 * sin(3 * th))),
             (MC + (.36 - .22j), lambda th: .13 * (1 + .22 * sin(2 * th + 1) + .08 * cos(5 * th))),
             (MC + (-.12 - .26j), lambda th: .16 * (1 + .22 * sin(2 * th) + .10 * cos(5 * th))),
             (MC + (-.58 - .28j), lambda th: .065 * (1 + .05 * cos(3 * th))),                                         # craters
             (MC + (.12 - .63j), lambda th: .085 * (1 + .04 * sin(4 * th))),
             (MC + (-.30 + .74j), lambda th: .05),
             (MC + (.62 + .42j), lambda th: .045),
             (MC + (.05 + .52j), lambda th: .11 * (1 + .25 * sin(3 * th) + .1 * cos(7 * th))),                       # more seas and craters
             (MC + (-.70 + .05j), lambda th: .09 * (1 + .2 * cos(3 * th + .5))),
             (MC + (.72 - .05j), lambda th: .035),
             (MC + (-.05 - .82j), lambda th: .04),
             (MC + (.45 + .70j), lambda th: .03),
             (MC + (-.48 + .55j), lambda th: .028),
             (MC + (.55 - .55j), lambda th: .03)]
    start = MC - 1j
    loop(MC, lambda th: 1.0, -pi / 2, 900)                       # the rim first
    cur = start
    left = feats[:]
    while left:                                                  # then the nearest sea or crater, one after another
        c, rf = min(left, key=lambda f: abs(f[0] - cur)); left.remove((c, rf))
        a0 = float(np.angle(cur - c)); p0 = c + rf(a0) * np.exp(1j * a0)
        seg(cur, p0); loop(c, rf, a0, 260); cur = p0
    seg(cur, start)
    z, ink = np.array(pts), np.array(ink)
    s = np.r_[0, np.cumsum(np.abs(np.diff(np.r_[z, z[:1]])))]   # resample by arc length, so the pen moves at an even speed
    u = np.linspace(0, s[-1], 4096, endpoint=False)
    zz = np.interp(u, s, np.r_[z.real, z[0].real]) + 1j * np.interp(u, s, np.r_[z.imag, z[0].imag])
    return zz, np.interp(u, s, np.r_[ink, ink[0]])
MZ, MINK = _moon_path(); MM = len(MZ)
_mc = np.fft.fft(MZ) / MM; _mk = np.fft.fftfreq(MM, 1 / MM).astype(int)
NCIRC = 240
_keep = sorted(np.argsort(-np.abs(_mc))[:NCIRC], key=lambda i: (_mk[i] != 0, -abs(_mc[i])))   # the still arrow first, then largest to smallest
MK, MC_ = _mk[_keep], _mc[_keep]
MOONA = (np.exp(2j * pi * np.outer(np.arange(MM) / MM, MK)) * MC_).sum(1)   # the line the circles really draw
assert MK[0] == 0 and np.all(np.abs(MC_[1:-1]) >= np.abs(MC_[2:]))
assert np.abs(MOONA - MZ)[MINK > .5].mean() < .02                  # 240 circles draw the moon to within 2% of its radius on average
_ms = .3137; _mv = np.exp(2j * pi * _ms * MK) * MC_; _mr = np.exp(-2j * pi * _ms * MK) * np.conj(MC_)
assert np.allclose(np.cumsum(_mr), np.conj(np.cumsum(_mv)))         # the same circles turning the other way draw the mirror image
# The triangle: 0, the band's tip, zeta's tip. Turn and shrink it until the band's tip sits at 1: zeta's tip lands on
# zeta / band (a quotient: on the line 1/2 the product over the other primes does not converge). The moon's 240 circles (70 times that size) turn at that tip,
# so pen = zeta/band + 70 * moon. At every silence zeta = 0, the triangle goes flat and the pen lies exactly on the true
# moon. With the band alone the tip would stay at 1 for ever: that pen never lands.
MX = 70                                                          # the moon is 70 times the unit of the triangle: the pen strays at most |zeta/band|/70 = 4.9% of its radius between silences
POSE0, POSE1 = (118, 600, 427), (145, 640, 573)                 # moon radius in pixels; the point on the water under its centre:
MS, MHX, MHY = POSE0                                             # on the lake, then lower and bigger once the lake is gone (the drum)
MBOX = (250, 140, 950, 715)
MV0 = NB(SEC[1]) - 10 * PUL                                     # the hand moves up and left, the moon begins
SET0 = T3 - 2.0                                                  # the moon and the loupe set as the toccata ends
FLIPK = 3                                                        # pulses: the pen crosses the water from the moon to its reflection
MOON0 = NB(SEC[2])                                               # the moon is drawn on the song's second time, once the dial has turned
_FL0, _FL1 = NB(SEC[3]) - FLIPK * PUL, NB(SEC[3])
REF1 = NB(SEC[3]) + 96 * PUL                                     # the reflection takes as long as the moon; then the quicker rounds
def _mp(z): return ((MHX + z.real * MS / MX - MBOX[0]) * 2, (MHY - z.imag * MS / MX - MBOX[1]) * 2)   # zeta units -> 2x layer
def _moon_at(s, A=MOONA):
    x = (s % 1) * MM; i = int(x) % MM; f = x - int(x)
    return A[i] + (A[(i + 1) % MM] - A[i]) * f
# the drum: the moon's rim alone (the path draws it first), then the same rim carrying the primes' wobble
RIMN = int(np.argmax(MINK < .5)); RIMF = RIMN / MM
assert 1100 < RIMN < 1300 and np.all(np.abs(np.abs(MZ[:RIMN] - 1.26j) - 1) < 1e-3)   # the first stretch of the path is the round rim
_mzd = MZ.copy(); _ang = np.angle(MZ[:RIMN] - 1.26j)
_mzd[:RIMN] = 1.26j + (MZ[:RIMN] - 1.26j) * MD.rim(_ang)         # the same radius map as the drum that was solved
MCD = (np.fft.fft(_mzd) / MM)[_keep]                             # the same 240 circles, new sizes
MOONA_D = (np.exp(2j * pi * np.outer(np.arange(MM) / MM, MK)) * MCD).sum(1)
assert np.abs(MOONA_D - _mzd)[:RIMN].mean() < .03
MCS = (MHX, MHY - 1.26 * MS)                                     # the moon's centre on screen
GLINT = []                                                       # (time, place 0..1): notes that glitter on the water
def _moon_s(tau, k0, glints=False):                              # how far round the pen is, following the music
    x = (tau - NB(k0)) / PUL
    if x <= 0: return 0.0
    if x >= 96: return 1.0
    if not glints:                                               # the song: each note pushes the pen on, then it eases
        u = x / 6; return (u + .1 * sin(2 * pi * u)) / 16
    w = lambda y: 1 + 1.5 * sum(1 for i in FIOR if 6 * i + 2 <= y < 6 * i + 6)   # the runs rush the pen
    ys = np.linspace(0, 96, 961); cw = np.r_[0, np.cumsum([w(y) for y in ys[:-1]])]
    return float(np.interp(x, ys, cw) / cw[-1])
def _song(q):                                                    # 16 notes, each pushes the pen on, then it eases
    u = 16 * min(1, max(0, q)); return (u + .1 * sin(2 * pi * u)) / 16
CYC = 2 * (FLIPK + 48)                                           # pulses for one more round: up, the moon, down, the reflection
DR0 = REF1 + CYC * PUL + FLIPK * PUL                             # round 2, back on the moon: from here the pen keeps to the rim
assert T2E < DR0 < T2E + UA1
_STK = [x[0] for x in STRIKES if x[0] >= DR0]
def moon_state(tau):                                             # (phase, s, w, round): 0 assembling, 1 moon, 2 crossing, 3 reflection
    if tau >= DR0:                                               # the drum: the pen steps round its rim, one step per silence
        past = [x for x in _STK if x <= tau]; k = len(past); u = ease((tau - past[-1]) / .55) if past else 0
        return 1, RIMF * (((k - 1 + u) / 16) % 1 if k else 0.0), 0.0, 2
    if tau < MOON0: return 0, 0.0, 0.0, 0                        # w = how far the circles have turned into their mirror
    if tau < _FL0: return 1, min(1.0, _moon_s(tau, SEC[2], True) * 96 / (96 - FLIPK)), 0.0, 0
    if tau < _FL1: return 2, 1.0, ease((tau - _FL0) / (_FL1 - _FL0)), 0
    if tau < REF1: return 3, _song((tau - _FL1) / (REF1 - _FL1)), 1.0, 0
    x = (tau - REF1) / PUL; r = 1 + int(x // CYC); y = x % CYC      # then again, a little quicker, until the moon sets
    if y < FLIPK: return 2, 0.0, 1 - ease(y / FLIPK), r
    if y < FLIPK + 48: return 1, _song((y - FLIPK) / 48), 0.0, r
    if y < 2 * FLIPK + 48: return 2, 1.0, ease((y - FLIPK - 48) / FLIPK), r
    return 3, _song((y - 2 * FLIPK - 48) / 48), 1.0, r
def round_start(r): return MOON0 if r == 0 else REF1 + (r - 1) * CYC * PUL
def moon_F(tau):                                                 # the moon part of the pen, in zeta units
    ph, s, w, r = moon_state(tau); f = _moon_at(s); D = D_of(tau)
    if D > 0: f = f + D * (_moon_at(s, MOONA_D) - f)
    return MX * ((1 - w) * f + w * np.conj(f))
_PT = np.arange(MOON0, SET0 + 1.5, PUL / 40)                # the pen's whole line, sampled
_PZ = np.array([zeta_at(t_of(x)) for x in _PT]); _PF = np.array([moon_F(x) for x in _PT])
_PB = np.array([band_at(t_of(x)) for x in _PT]); _PR = _PZ / _PB; PEN = _PR + _PF
_PS = [moon_state(x) for x in _PT]
PINK = np.array([(MINK[int(s * MM) % MM] if ph != 2 else .6) for ph, s, w, r in _PS]); PMIR = np.array([ph == 3 for ph, s, w, r in _PS])
PRND = np.array([r for ph, s, w, r in _PS])
assert np.allclose(PEN - _PF, _PR) and np.allclose(_PR * _PB, _PZ)   # pen minus the moon circles is the triangle's tip, zeta/band
assert all(abs(_moon_at(s) - _moon_at(0)) < 1e-12 for s in (0.0, 1.0))   # each round starts where the last one ended
_zs = [g for g in ZS if t_of(_PT[0]) <= g <= t_of(_PT[-1])]
assert len(_zs) >= 10 and all(abs(complex(mp.zeta(mp.mpc(.5, g)))) < 1e-6 for g in _zs)   # true silences while it draws
assert np.abs(_PB).min() > BOUND                                 # the band alone never falls silent while the moon is drawn
LANDS = [(g, tau_of(g)) for g in _zs if _PT[0] <= tau_of(g) <= _PT[-1]]   # each silence: the pen on the moon, exactly
for g, tg in LANDS:
    rr = complex(mp.zeta(mp.mpc(.5, g))) / complex(1 / mp.fprod([1 - mp.power(q, -mp.mpc(.5, g)) for q in BAND6]))
    assert abs(rr) < 1e-6 and abs((rr + moon_F(tg)) - moon_F(tg)) < 1e-6
_S2 = sorted(tau_of(g) for g in ZS if tau_of(g) > MV0)[1]      # the second silence after the hand has moved up
TQ0, TQD = _S2 + .6, 2.5                                 # the panel keeps zeta's own curls through the first two silences,
def tq_of(tau): return ease((tau - TQ0) / TQD) * (1 - ease((tau - SET0) / 1.5))   # then the dial turns them into zeta/band
assert LANDS[0][1] > TQ0 + TQD + 1.5 and TQ0 + TQD + 1.5 < MOON0 and tq_of(TQ0 + TQD) == 1   # turned, and the pantograph in, before the third
for _t in np.linspace(TQ0, TQ0 + TQD, 9):                        # while it turns the triangle keeps its shape: zeta'/band' = zeta/band
    _b, _z = band_at(t_of(_t)), zeta_at(t_of(_t))
    for _q in (0, .3, .7, 1):
        _a, _c = (1 - _q) * 2.9, _q * 46
        assert abs((_a * _z + _c * _z / _b) / (_a * _b + _c) - _z / _b) < 1e-9
# The machine. Up in the corner the panel is a toothed dial: it turns by minus the band's angle, so the band's tip
# stays on 1 and the panel shows the turned triangle 0, 1, zeta/band, U pixels to the unit. Down at the moon the same
# triangle is u = MS/MX pixels to the unit. One pantograph joins them: its tracer rides the white tip in the panel, its
# pen is the white tip under the moon. Only that corner moves (0 and 1 stay put), so one machine is enough. The pivot O
# is the one point from which the small triangle is the big one seen k times smaller: O = (k M - C) / (k - 1).
TRIF = (40, 40, 44)                                             # the triangle's fill, the same in the panel and at the moon
PC, PR = (175, 365), 160                                        # where the hand goes while the moon is drawn
PU = 46                                                          # pixels to the unit in the panel
PK = PU / (MS / MX)                                              # the pantograph's ratio
_C = np.array(PC, float)
def pose_at(tau):                                                # the moon moves while the wobble bends into its ring
    k = ease((tau - T2E - UA3) / (UA4 - UA3)); return tuple(a + k * (b - a) for a, b in zip(POSE0, POSE1))
def set_pose(tau):                                               # every frame (and every sound placed on the moon) sets where the moon is
    global MS, MHX, MHY, MCS, PK, PO
    MS, MHX, MHY = pose_at(tau); MCS = (MHX, MHY - 1.26 * MS)
    PK = PU / (MS / MX); PO = (PK * np.array((MHX, MHY), float) - _C) / (PK - 1)
set_pose(0)
assert PU * np.abs(_PR).max() < PR * .985                        # the turned triangle fits in the dial (tightest at t = 255.9)
_PHT = np.arange(MV0, SET0 + 1.6, PUL / 40)
_PHI = np.unwrap([-np.angle(band_at(t_of(x))) for x in _PHT])    # how far the dial has turned
def dial_angle(tau): return float(np.interp(tau, _PHT, _PHI))
def _tri_px(c, unit, r): return np.array((c[0] + unit * r.real, c[1] - unit * r.imag))
def panto(T):                                                    # joints O, B, A, D, P, T for a tracer at T
    O = PO; dd = np.linalg.norm(T - O); e = (T - O) / dd; nrm = np.array((-e[1], e[0]))
    x = (PL1 ** 2 - PL2 ** 2 + dd ** 2) / (2 * dd); h = (PL1 ** 2 - x ** 2) ** .5
    A = O + x * e + h * nrm                                      # the elbow, always on the lower side
    if A[1] < (O + x * e - h * nrm)[1]: A = O + x * e - h * nrm
    B = O + (A - O) / PK; D = A + (T - A) / PK; P = B + (T - A) / PK
    return O, B, A, D, P, T
_dd = []
for _q in (0, DB0):
    set_pose(_q); _dd += list(np.linalg.norm(np.array([_tri_px(PC, PU, r) for r in _PR]) - PO, axis=1))
_dd = np.array(_dd)
PL1 = PL2 = float(np.ceil(_dd.max() / 2 / .96))                 # its two long bars: as short as they can be, so the elbow stays shallow
assert _dd.max() < .97 * (PL1 + PL2) and _dd.min() > abs(PL1 - PL2) + 20   # it never stretches to its end
def _panto_check(r):                                             # rigid bars, and the pen lands on the moon's triangle
    O, B, A, D, P, T = panto(_tri_px(PC, PU, r))
    assert abs(np.linalg.norm(A - O) - PL1) < 1e-9 and abs(np.linalg.norm(T - A) - PL2) < 1e-9
    assert abs(np.linalg.norm(P - B) - PL2 / PK) < 1e-9 and abs(np.linalg.norm(D - P) - PL1 * (1 - 1 / PK)) < 1e-9
    assert np.allclose(P, _tri_px((MHX, MHY), MS / MX, r)) and np.allclose(D - P, A - B)
for _q in np.linspace(T2E + UA3 - .1, DB0 + .1, 9):
    set_pose(_q)
    for _r in _PR[::37]: _panto_check(_r)
set_pose(0)
def pantograph(d, tau, tc):
    a = ease((tau - (TQ0 + TQD)) / 1.5) * (1 - ease((tau - SET0) / 1.5))   # only once the panel is fully turned: its tip is the bar's end
    if a <= .01: return
    a *= .32 + .4 * np.exp(-max(0, tau - (TQ0 + TQD)) / 3)      # it shows itself, then steps back
    O, B, A, D, P, T = panto(_tri_px(PC, PU, zeta_at(tc) / band_at(tc)))
    col = mix((150, 146, 138), a)
    for p0, p1, wd in ((O, A, 2), (A, T, 2), (B, P, 1), (P, D, 1)): d.line([tuple(p0), tuple(p1)], fill=col, width=wd)
    for q, rr in ((O, 6), (B, 3), (A, 4), (D, 3)):
        d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], outline=col, width=1)
    d.ellipse([O[0] - 2, O[1] - 2, O[0] + 2, O[1] + 2], fill=col)
    for q in (P, T): d.ellipse([q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3], outline=mix(IVORY, min(1, 1.6 * a)), width=1)
MEL_T = [NB(SEC[1] + 6 * i) for i in range(16)] + [NB(SEC[2] + 6 * i) for i in range(16)]
def _chs(): return int(round(2 * DXS[-1] * MS * 2))              # the drum's grid, in the 2x layer: the moon's radius is MS * 2
_CH = {}
def chladni(kd, lv):                                             # bright where the mode stands still (its nodal lines)
    CHS = _chs()
    if (kd, lv, CHS) not in _CH:
        Xg, Yg = np.meshgrid(DXS, DXS); rg = np.hypot(Xg, Yg)
        if kd == 'r':
            m, n = RMN[lv]; ins = rg < 1; f = jv(m, jn_zeros(m, n)[-1] * rg) * np.cos(m * np.arctan2(Yg, Xg)); f[~ins] = 0
            assert abs(jn_zeros(m, n)[-1] ** 2 - RE[lv]) < 1e-9
        else:
            ins = DIN; f = np.zeros(DIN.shape); f[DIN] = DV[:, lv]
        M = np.exp(-(f / np.abs(f).max() / .07) ** 2) * ins
        _CH[(kd, lv, CHS)] = np.asarray(Image.fromarray((M[::-1] * 255).astype(np.uint8)).resize((CHS, CHS), Image.BILINEAR), float) / 255
    return _CH[(kd, lv, CHS)]
def moon_layer(tau):
    fade = 1 - ease((tau - SET0) / 1.5)                      # the moon stays on the lake until the landing
    if fade <= 0 or tau < TQ0 + TQD: return None                # nothing on the lake until the machine is ready
    rise = ease((tau - (TQ0 + TQD)) / (MOON0 - (TQ0 + TQD)))
    L = Image.new('RGB', ((MBOX[2] - MBOX[0]) * 2, (MBOX[3] - MBOX[1]) * 2), (0, 0, 0)); d = ImageDraw.Draw(L)
    G = Image.new('RGB', L.size, (0, 0, 0)); dg = ImageDraw.Draw(G)
    nv = int(np.clip(NCIRC * rise, 0, NCIRC))                   # the circles rise from the water before the song comes back
    ph, s, w, rnd = moon_state(tau)
    last = max([t for t in MEL_T if t <= tau], default=-9); env = .75 + .35 * np.exp(-(tau - last) / .9)
    hx = (MHX - MBOX[0]) * 2; hy = (MHY - MBOX[1]) * 2
    d.line([((380 - MBOX[0]) * 2, hy), (L.size[0], hy)], fill=mix(DIM, .7 * fade * rise * (1 - C_of(tau)), (0, 0, 0)), width=2)   # the water line, clear of the panel
    if tau >= MOON0:                                             # the true moon, faint: where the pen lands at every silence
        ga = .22 * fade * min(1, (tau - MOON0) / 1.5); Dn, Cn = D_of(tau), C_of(tau)
        A_ = MOONA + Dn * (MOONA_D - MOONA)
        for gz, on in ((MX * A_, 1.0), (MX * np.conj(A_), (tau >= _FL0) * (1 - C_of(tau)))):   # the reflection goes with the seas
            if on <= .01: continue
            Q = [_mp(z) for z in gz]
            for i in range(1, MM, 2):
                ai = (ga * (1 - Cn) if i >= RIMN else ga * (1 + 1.2 * Cn)) * on   # the drum is only its rim
                if MINK[i] > .5 and ai > .01: d.line([Q[i - 1], Q[min(i + 1, MM - 1)]], fill=mix(IVORY, ai, (0, 0, 0)), width=2)
    n = int(np.searchsorted(_PT, tau))
    P = [_mp(z) for z in PEN[:n]]
    for i in range(1, n):
        mir = PMIR[i]; a = (.12 + .88 * PINK[i]) * fade * (.6 if mir else env)
        if PRND[i] == 0 and tau > T2E: a *= 1 - C_of(tau)           # the first moon, seas and all, goes: the drum is only its rim
        if PRND[i] > 0:                                          # later rounds: only the pen's fresh tail, over the first moon
            age = tau - _PT[i]
            if PRND[i] != rnd or PRND[i - 1] != PRND[i] or age > 1.6: continue
            a *= (1 - age / 1.6) ** 1.5
        if mir:                                                  # water: the reflection broken into ripples
            dy = P[i][1] - hy; a *= (.35 + .65 * ((dy * .11 + .4 * sin(P[i][0] * .03 + tau * 1.7)) % 1 < .62)) * max(.25, 1 - dy / 300)
        if a > .02:
            d.line([P[i - 1], P[i]], fill=mix(IVORY, a, (0, 0, 0)), width=3)
            dg.line([P[i - 1], P[i]], fill=mix(IVORY, a * .8, (0, 0, 0)), width=9)
    if tau >= _FL0:                                              # the finished moon glows
        g = min(1, (tau - _FL0) / 2.0) * fade
        cx, cy = _mp(MX * 1.26j); rr = MS * 2
        dg.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=mix((30, 28, 24), g, (0, 0, 0)))
    if 0 < nv and fade > .02:                                    # the zeta hand, then the circles, joint to joint, at the pen
        v = MX * np.exp(2j * pi * s * MK[:nv]) * (MC_[:nv] + D_of(tau) * (MCD[:nv] - MC_[:nv]))
        v = (1 - w) * v + w * np.conj(v)
        tt = t_of(tau); z = zeta_at(tt) / band_at(tt); J = np.r_[0, z, z + np.cumsum(v)]
        c0, c1, cb = _mp(0), _mp(z), _mp(1)                      # the triangle, turned so the band sits at 1
        d.polygon([c0, cb, c1], fill=mix(TRIF, fade, (0, 0, 0)))
        d.line([c0, cb], fill=mix(BANDC, fade, (0, 0, 0)), width=3)
        d.line([cb, c1], fill=mix((120, 116, 108), fade, (0, 0, 0)), width=2)
        d.line([c0, c1], fill=mix(IVORY, fade, (0, 0, 0)), width=3)
        tp = _mp(1 + J[-1] - z); d.ellipse([tp[0] - 5, tp[1] - 5, tp[0] + 5, tp[1] + 5], outline=mix(BANDC, fade, (0, 0, 0)), width=2)
        for i in range(2, nv + 2):
            r = abs(v[i - 2]) * MS / MX * 2; c0, c1 = _mp(J[i - 1]), _mp(J[i])
            if r > 3 and i > 2: d.ellipse([c0[0] - r, c0[1] - r, c0[0] + r, c0[1] + r], outline=mix((70, 72, 80), .55 * fade, (0, 0, 0)), width=1)
            d.line([c0, c1], fill=mix((200, 192, 175), (.55 if i < 40 else .3) * fade, (0, 0, 0)), width=2 if i < 40 else 1)
        pe = _mp(J[-1]); d.ellipse([pe[0] - 6, pe[1] - 6, pe[0] + 6, pe[1] + 6], fill=mix(AMBER, fade, (0, 0, 0)))
    for g, tg in LANDS:                                          # the landings stay: each silence leaves its dot on the moon
        if tg > tau: break
        age = tau - tg; q = _mp(moon_F(tg))
        ka = (1 - C_of(tau)) if tg < T2E else max(0, 1 - age / 2.5)   # the moon's landings go with its seas; the drum's strikes fade
        if ka <= .01: continue
        d.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], fill=mix(AMBER, fade * ka, (0, 0, 0)))
        if age < .9:
            rr = 8 + 30 * age / .9
            d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], outline=mix(AMBER, (1 - age / .9) * fade, (0, 0, 0)), width=3)
    for tg, q in GLINT:                                          # the moon's path on the water: notes glitter on it
        age = tau - tg
        if 0 <= age < 1.4:
            a = (1 - age / 1.4) ** 2 * fade; y = hy + 24 + 300 * q ** 1.3; wd = 12 + 60 * q
            x = hx + 40 * sin(q * 17.0)
            dg.line([(x - wd, y), (x + wd, y)], fill=mix(AMBER, a, (0, 0, 0)), width=4)
            d.line([(x - wd * .6, y), (x + wd * .6, y)], fill=mix((255, 236, 200), a, (0, 0, 0)), width=2)
    fl = [(tau - tk, kd, lv) for tk, g, th, kd, lv in STRIKES if kd and 0 <= tau - tk < 1.2]   # struck, the drum rings: its pattern flashes
    if fl:                                                       # each drum note: its pattern flashes on the moon, sand on the still lines
        La, Ga = np.asarray(L, float).copy(), np.asarray(G, float).copy()
        cx, cy = _mp(MX * 1.26j); S = _chs(); x0, y0 = int(round(cx - S / 2)), int(round(cy - S / 2))
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(La.shape[1], x0 + S), min(La.shape[0], y0 + S)
        for age, kd, lv in fl:
            M = chladni(kd, lv)[ya - y0:yb - y0, xa - x0:xb - x0, None] * (.9 * np.exp(-age / .45) * fade)
            La[ya:yb, xa:xb] += M * np.array((235, 222, 255)); Ga[ya:yb, xa:xb] += M * .7 * np.array(DRUMC)
        L, G = Image.fromarray(np.clip(La, 0, 255).astype(np.uint8)), Image.fromarray(np.clip(Ga, 0, 255).astype(np.uint8))
    L = ImageChops.add(L, G.filter(ImageFilter.GaussianBlur(10)))
    return L.resize((MBOX[2] - MBOX[0], MBOX[3] - MBOX[1]), Image.LANCZOS)
# The loupe: the old hand of zeta, shrunk, its centre riding on the moon's line. The ivory arrow is zeta, from the moon
# to the pen; the teal arrow starts at the pen and ends where the band alone would put it.
def _arrow(d, p0, p1, col, wd, head=7):
    d.line([p0, p1], fill=col, width=wd)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = (dx * dx + dy * dy) ** .5
    if L > head * 1.5:
        ux, uy = dx / L, dy / L
        d.polygon([p1, (p1[0] - head * ux + head * .5 * uy, p1[1] - head * uy - head * .5 * ux),
                   (p1[0] - head * ux - head * .5 * uy, p1[1] - head * uy + head * .5 * ux)], fill=col)
def g_(zb, zz, sc, rc): return min(1.0, .92 * rc / (sc * max(abs(zb), abs(zz), 1e-9)))
def hand(d, tau, tc, sp):
    m = ease((tau - MV0) / (8 * PUL)) * (1 - ease((tau - SET0) / 1.5))
    k = PR / RC; cx, cy = WC[0] + (PC[0] - WC[0]) * m, WC[1] + (PC[1] - WC[1]) * m
    f = 1 + (k - 1) * m; sc, rc, wr = SCL * f, RC * f, WR * f
    tq0 = tq_of(tau)                                             # until the dial turns: Riemann's own curls, as in part II
    sc *= 1 + 2.0 * tq0                                          # once turned the triangle is shown larger
    def P(z):
        r = abs(z)
        if r > rc / sc: z = z / r * rc / sc
        return (cx + sc * z.real, cy - sc * z.imag)
    d.line([(cx, cy - rc), (cx, cy + rc)], fill=(48, 50, 58), width=1)
    d.line([(cx - rc, cy), (cx + rc, cy)], fill=(34, 36, 42), width=1)
    d.ellipse([cx - wr, cy - wr, cx + wr, cy + wr], outline=(40, 42, 50), width=1)
    taus = np.linspace(max(T2, tau - min(3.5, 5.0 / sp)), tau, 700)
    tr = [zeta_at(t_of(x)) for x in taus]
    zb, zz = band_at(tc), zeta_at(tc)
    tri = None
    if m >= .5 and tq0 > 0:                                      # the dial turns the band onto 1: the curls become zeta/band
        tq = min(ease(2 * m - 1), tq_of(tau)); ph = dial_angle(tau) * tq
        rv = [zeta_at(t_of(x)) / band_at(t_of(x)) for x in taus]
        def Pm(z, r):
            a_ = sc * z if abs(z) * sc < rc else z / abs(z) * rc; b_ = PU * r
            w_ = (1 - tq) * a_ + tq * b_; return (cx + w_.real, cy - w_.imag)
        for i in range(1, len(tr)):
            d.line([Pm(tr[i - 1], rv[i - 1]), Pm(tr[i], rv[i])], fill=mix((200, 190, 170), i / len(tr) * .8), width=2)
        ro, ri = rc + 7, rc + 3                                  # the toothed rim, turning with the band
        TOOTH = mix(tuple(int(.55 * a + .45 * b) for a, b in zip((70, 72, 80), BANDC)), .55 * tq)   # teal-tinted: it works on the teal
        for j in range(72 if tq > .01 else 0):
            q = ph + 2 * pi * j / 72; dq = pi / 72 * .55
            d.polygon([(cx + ri * cos(q - dq * 1.4), cy - ri * sin(q - dq * 1.4)), (cx + ro * cos(q - dq), cy - ro * sin(q - dq)),
                       (cx + ro * cos(q + dq), cy - ro * sin(q + dq)), (cx + ri * cos(q + dq * 1.4), cy - ri * sin(q + dq * 1.4))],
                      fill=TOOTH)
        if tq > .01: d.arc([cx - ri, cy - ri, cx + ri, cy + ri], 0, 360, fill=TOOTH, width=1)
        g0 = g_(zb, zz, sc, rc)                                  # the raw triangle shrunk as one, morphing into the turned one
        gr = min(PU, .92 * rc / max(abs(zb), abs(zz), 1e-9))   # faint: the band and zeta as they are, shrunk as one to fit
        Rb, Rz = gr * zb, gr * zz
        d.polygon([(cx, cy), (cx + Rb.real, cy - Rb.imag), (cx + Rz.real, cy - Rz.imag)], outline=mix((90, 88, 84), .5 * tq))
        d.line([(cx, cy), (cx + Rb.real, cy - Rb.imag)], fill=mix(BANDC, .45 * tq), width=2)
        d.line([(cx, cy), (cx + Rz.real, cy - Rz.imag)], fill=mix(IVORY, .3 * tq), width=1)
        rb = abs(Rb); a0 = np.degrees(np.angle(zb))                # the turn the dial makes: from the band as it is down to the axis
        if rb > 8: d.arc([cx - rb, cy - rb, cx + rb, cy + rb], min(0, -a0), max(0, -a0), fill=mix(BANDC, .35 * tq), width=1)
        if tq > .01:                                             # a teal pointer on the rim reads the band's angle, as the top graph moves it
            q = np.angle(zb); u, v_ = cos(q), -sin(q); n_, o_ = -v_, u
            d.polygon([(cx + (ro + 9) * u + 5 * n_, cy + (ro + 9) * v_ + 5 * o_), (cx + (ro + 9) * u - 5 * n_, cy + (ro + 9) * v_ - 5 * o_),
                       (cx + (ri - 1) * u, cy + (ri - 1) * v_)], fill=mix(BANDC, .9 * tq))
            d.line([(cx + rb * u, cy + rb * v_), (cx + (ri - 2) * u, cy + (ri - 2) * v_)], fill=mix(BANDC, .25 * tq), width=1)
        zb, zz = (1 - tq) * sc * g0 * zb + tq * PU, (1 - tq) * sc * g0 * zz + tq * PU * zz / zb
    else:
        for i in range(1, len(tr)):
            if abs(tr[i]) * sc < rc and abs(tr[i - 1]) * sc < rc:
                d.line([P(tr[i - 1]), P(tr[i])], fill=mix((200, 190, 170), i / len(tr) * .8), width=2)
    if m < .5 or tq0 <= 0:
        d.line([(cx, cy), P(zb)], fill=BANDC, width=3)               # the band's hand, from 0
        d.line([(cx, cy), P(zz)], fill=IVORY, width=3)
    else:                                                        # the triangle 0, band, zeta: shrunk as one, so its shape is true
        al = 2 * m - 1                                           # zb, zz are already in pixels here
        Q = lambda z: (cx + z.real, cy - z.imag)
        d.polygon([(cx, cy), Q(zb), Q(zz)], fill=mix(TRIF, al * tq))
        d.line([(cx, cy), Q(zb)], fill=mix(BANDC, al), width=3)
        d.line([Q(zb), Q(zz)], fill=mix((120, 116, 108), al), width=2)
        d.line([(cx, cy), Q(zz)], fill=IVORY, width=3)
        q = Q(zb); d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=mix(BANDC, al))
        tri = ((cx, cy), Q(zb), Q(zz), al)
    hush = abs(zeta_at(tc)) < .2; rr = 9 if hush else 6
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=AMBER, width=3 if hush else 2)
    d.text((cx + 12, cy + 14), 'silence', font=F(13), fill=mix(AMBER, 1 if hush else .6))
    return m, (cx, cy), P(zz), rc, tri
MOON_CAP = [(SEC[2], SEC[3], f'a moon, drawn by {NCIRC - 1} turning circles riding on the triangle'), (SEC[3], SEC[3] + 24, 'its reflection: the same circles, turning the other way')]

lp = NB(0); k = 0
while NB(k) < LAND - 1e-6:
    tau = NB(k); tz = t_of(tau); a = abs(zeta_at(tz)); ab = abs(band_at(tz)); j = k % 12
    at = (640, float(top_fl(tau) - top_h(tau, a))); za = min(1, a / 2.5) ** 1.3
    if j == 0 and k: ped.append((lp, tau - .02)); lp = tau + .01
    if k < SEC[1]:                                               # every number at once: the close triplet and the low octaves
        b, r, th, fi = CHORDS[(k // 12) % 4]
        if a > .3: note(tau, .5, voicing(r, th, fi)[k % 3] - 12, 8 + 30 * za, None, at)
        if j == 0: note(tau, 12 * PUL, b, 16 + 14 * min(1, a / 2.5)); note(tau, 12 * PUL, b - 12 if b >= 33 else b + 12, 14 + 10 * min(1, a / 2.5))
    elif k < SEC[3]:                                             # the song, twice: first as zeta (it falls silent), then as the band (it never does)
        kk = (k - SEC[1]) % 96; second = k >= SEC[2]; i = kk // 6
        bass, pcs = (37, (1, 4, 8)) if kk >= 90 else BARCH[kk // 12]
        g = min(1, ab / 3) if second else za
        if a > .3 or second:
            note(tau, .9, wide(bass, pcs)[kk % 6], 6 + 22 * g, BANDC if second else None, at)
        if kk % 6 == 0:
            m = THEME_B[i] + 12 * second; c = BANDC if second else IVORY
            if kk == 90: ped.append((lp, tau - .02)); lp = tau + .01   # the last half bar turns to C# minor
            if bass - 12 >= 21 and kk % 12 == 0: note(tau, 12 * PUL, bass - 12, 10 + 8 * g)
            if second and i in FIOR:                             # Chopin: hold the note, then a run in the time it had left
                note(tau, 2 * PUL + .05, m, 54, c, at)
                run = fioritura(m, THEME_B[i + 1] + 12, FIOR[i]); s0, sp_ = tau + 2 * PUL, 4 * PUL - .05
                for q, mm in enumerate(run):
                    x = (q + .5) / len(run); tq = s0 + sp_ * (x - .12 * sin(2 * pi * x))   # rubato: it leans in, rushes, and settles
                    note(tq, .18, mm, 30 + 16 * sin(pi * x), c, at)
                    GLINT.append((tq, x))                       # each run note glitters on the water
            else: note(tau, 6 * PUL + .15, m, 52 + 6 * sin(pi * i / 15) + 4 * second, c, at)
    else:                                                        # each silence adds one wave: Debussy's open chords slide up, the harp sweeps
        q = (k - SEC[3]) // 12; R = ROOTS[min(len(ROOTS) - 1, q)]; gw = (k - SEC[3]) / KD
        if a > .3: note(tau, .5, ((R + 12, R + 19, R + 26) if WAVES == 'pent' else (R + 12, R + 12 + triad(R)[0], R + 12 + triad(R)[1]))[k % 3], (8 + 24 * za) * (.75 + .45 * gw), None, at)
        if j == 0:
            note(tau, 12 * PUL, R, 16 + 12 * gw); note(tau, 12 * PUL, R - 12 if R >= 33 else R + 12, 14 + 8 * gw)
            for e, s in enumerate(wshape(R)[1:]): note(tau + .03 * e, 12 * PUL, R + 24 + s - 12, 14 + 12 * gw, AMBER, at)
        if j == 6 and gw > .25:                                  # the harp: up through the same open chord, three octaves
            hp = [R + 12 * o + s for o in range(1, 5) for s in ((0, 7, 14) if WAVES == 'pent' else (0,) + triad(R)) if R + 12 * o + s <= 100]
            for e, mm in enumerate(hp): note(tau + .05 * e * (1.1 - .4 * gw), .9, mm, 12 + 18 * gw * (.6 + .4 * e / len(hp)), AMBER, at)
    k += 1
ped.append((lp, LAND - .03))
CLIMAX = (25, 37, 44, 49, 51, 56, 61, 63, 68, 73, 75, 80, 85)    # landing on the stair: C# minor with its ninth, rolled over the whole piano
for e, m in enumerate(CLIMAX): note(LAND + .045 * e, 3.0, m, 64 - 2 * e, AMBER if m > 60 else None, (640, LY + 22))
trip(LAND + 1.0, T2E - .2, (49, 56, 61), 20, 14)                 # under the stair, the triplet goes on
ped.append((LAND, LAND + 2.6)); ped.append((LAND + 2.62, T2E - .05))
WBELL = [0]
for i, (g, tt) in enumerate(ZTAU):                               # a bell exactly on every silence
    k = int(round((tt - NB(0)) / PUL)); R = bar_root(max(0, k))
    if tt < NB(SEC[2]):                                          # in the song: a high open fifth with its ninth, over the bar's root
        r6 = next(m for m in range(78, 90) if m % 12 == R % 12)
        for e, m in enumerate((r6, r6 + 7, r6 + 14)): note(tt + .02 * e, 2.4, m, 40 - 4 * e, AMBER, (640, LY + 22))
    elif tt < NB(SEC[3]): note(tt, 1.6, next(m for m in range(78, 90) if m % 12 == R % 12), 24, AMBER, (640, LY + 22))   # the band never stops: zeta's silences, faint
    else:                                                        # the waves: every silence a bell, climbing as the stair takes shape
        gz = (tt - NB(SEC[3])) / (LAND - NB(SEC[3])); ix = int(np.clip(2 + (len(PENT) - 6) * gz + (i % 3) - 1, 0, len(PENT) - 3))
        if WAVES == 'pent':
            note(tt, 1.2, PENT[ix], 22 + 18 * gz, AMBER, (640, LY + 22)); note(tt + .02, 1.2, PENT[ix + 2], 18 + 16 * gz, AMBER, (640, LY + 22))
        else:                                                    # the silences sing the theme, note by note, an octave higher once the stair is half built
            kz = int(round((tt - NB(0)) / PUL)); Rz = bar_root(max(0, kz)); WBELL[0] += 1
            mb = THEME_B[(WBELL[0] - 1) % 16] + 12 + 12 * (gz > .5)
            if mb % 12 == 0 and Rz % 12 == 11: mb -= 1           # over a B chord the theme's B# is sung as B (melodic minor, down)
            note(tt, 1.2, mb, 24 + 18 * gz, AMBER, (640, LY + 22)); note(tt + .02, 1.2, mb + 12, 12 + 10 * gz, AMBER, (640, LY + 22))
        GLINT.append((tt, .15 + .7 * ((i * .618) % 1)))          # and glitters on the water under the moon
# the stair: each prime sings its house of the wheel of 60, so 7 … 47 play the theme's notes 2 to 13 in order;
# 2, 3 and 5 (which have no house) play their drums; every prime power echoes its prime an octave higher per power
PNOTE = {p: (HOUSE_NOTE[p] if p > 5 else DRUM_PITCH[p]) for p in PRIMES50}
assert [PNOTE[p] for p in PRIMES50 if p > 5] == THEME_B[1:13]
STX = lambda v: 980 - (v - 26) / 48 * 520; STY = lambda y: 640 - y / 52 * (640 - 335)   # the stair under the moon
def stair_note(tt, v, p, vel):
    kpow = round(log(v) / log(p)); assert p ** kpow == v
    SA = (STX(v), STY(psi(v)))                                    # the step on the stair as it is drawn
    c = COL.get(p, IVORY) if p <= 5 else (IVORY if v == p else AMBER)
    note(tt, 1.0 if v == p else .7, PNOTE[p] + 12 * (kpow - 1), vel if v == p else vel - 18, c, SA)
    if v == p and p > 5: note(tt + .01, 1.0, PNOTE[p] + 12, vel - 16, c, SA)              # the theme in octaves, bright
    if v == p and v - 2 in PRIMES50: note(tt + .04, .9, 76, 30, TWIN, SA); note(tt + .04, .9, 80, 26, TWIN, SA)    # twins: the hug
# the climb: each step sings its prime's note, in the octave nearest the stair's height, so the tune climbs as the stair does:
# a big prime is a tall step and a wide leap, a prime power a small one; numbers that are no step are rests, so the rhythm is the gaps
def near(pc, tgt): return min((m for m in range(21, 109) if m % 12 == pc % 12), key=lambda m: abs(m - tgt))
_up = []
for v, p in PPOW:
    tt = LAND + (T2E - LAND - .3) * (v - 2) / 48; h = psi(v) / psi(50); m = near(PNOTE[p], 56 + 30 * h)
    SA = (STX(v), STY(psi(v))); c = COL.get(p, IVORY) if p <= 5 else (IVORY if v == p else AMBER)
    note(tt, T2E - tt + .4, m, 44 + 22 * h if v == p else 34 + 14 * h, c, SA)          # held under the pedal: the climb piles up into a chord
    if v == p and p > 5: note(tt + .012, 1.2, m - 12, 30 + 14 * h, c, SA)
    if v == p and v - 2 in PRIMES50: note(tt + .04, .9, m + 3, 24, TWIN, SA)           # twins: the hug
    _up.append(m)
assert _up[-1] > _up[0] + 24                                                            # it climbs
# ---- the toccata: the machine keeps running. Every silence the pen strikes the drum (a low C#, uneven as the silences are);
# under it a motor of open fifths on the pulse; over it the drum's own notes, at their true pitch, on the silences' clock ----
_k0 = int(ceil((T2E - .2 - (LAND + 1.0)) / PUL - 1e-9))
trip(LAND + 1.0 + _k0 * PUL, DB0, (49, 56, 61), 14, 8)          # the triplet goes on, thinning, while the stair turns into the ring
note(T2E - .05, UA4 + .4, 25, 26)                                # under it all: low C#
for e, m in enumerate((37, 44, 49, 56)): note(T2E + UA3 + .03 * e, 2.4, m, 26 - 2 * e, AMBER, MCS)   # the ring closes: an open fifth
ped.append((T2E - .05, T2E + UA3 - .04)); ped.append((T2E + UA3 - .02, DB0 - .04))
def _pen_px(tt): set_pose(tt); q = _mp(moon_F(tt)); return (MBOX[0] + q[0] / 2, MBOX[1] + q[1] / 2)
for g in ZS:                                                     # the strikes: the pen lands, exactly, at every silence
    tt = tau_of(g)
    if g > TEND2 and tt < SET0: pass                             # (the strikes are below, with the band)
for tt, g, mn, kd, lv in STRIKES:
    at = _pen_px(tt); bw = BANDW(g)
    for p, w in bw.items():                                      # only the drummers whose wave points this way strike
        if w > .5:
            note(tt, 1.6, DRUM_PITCH[p], 12 + 40 * w, COL[p], at, TIMP); note(tt + .006, 1.6, DRUM_PITCH[p] + 12, 8 + 28 * w, COL[p], at, TIMP)
            if TIMP: PERC.append((tt + FLAM * BAND6.index(p), 'timp', tp(p), 14 + 44 * w, 1.6))
    if mn is None: continue
    oc = 1 + min(2, sum(w > .75 for w in bw.values()) // 2)      # in octaves, as many as the waves that agree
    for o, off in enumerate((0, -12, 12)[:oc]):
        note(tt + .008 * o, 1.8 if kd == 'r' else 1.0, mn + off, (56 if kd == 'r' else 62) - 10 * o, DRUMC, MCS)
    E = RE if kd == 'r' else DEV                                 # and the drum rings at its own frequencies
    for e in range(3): note(tt + .03 + .02 * e, 1.6, drum_m(E[lv + e]), 22 - 4 * e, DRUMC, MCS)
# the round drum, free time: no beat under it, only the drum's fundamental; a long gap is a fermata
note(DB0, DC0 - DB0 + .2, 25, 24); note(DB0, DC0 - DB0 + .2, 37, 16); ped.append((DB0, DC0 - .03))
# the primes drum, strict time: a motor of sixteenths, the held C# against a line that walks to the theme's next note,
# and under each pair of theme notes the chord of its bar
_pt = [x[0] for x in STRIKES if x[3] == 'p']; NPT = len(_pt)
HMS = [m for m in range(36, 100) if (m - 1) % 12 in HM]
def walk(a, b, n):                                               # n steps from a toward b on the scale; on the spot, a turn
    ia, ib = HMS.index(a), HMS.index(b)
    if ia == ib: return [HMS[ia + (q % 2 == 0)] for q in range(n)]
    return [HMS[ia + round((ib - ia) * (q + 1) / (n + 1))] for q in range(n)]
SX = PUL / 2; NK = int((SET0 - .4 - _pt[0]) / SX) + 1; lp = DD0
slot_i = [max(j for j in range(NPT) if _pt[j] <= _pt[0] + k * SX + 1e-6) for k in range(NK)]
line = {}
for i in range(NPT):                                             # the odd sixteenths of each theme note walk to the next one
    ks = [k for k in range(NK) if k % 2 and slot_i[k] == i]
    line.update(zip(ks, walk(THEME_B[i % 16] - 12, THEME_B[(i + 1) % 16] - 12, len(ks))))
for k in range(NK): note(_pt[0] + k * SX, SX * 1.6, line.get(k, 49), 18 + 8 * (k % 4 == 0), None, (640, LY + 22))
for i, tt in enumerate(_pt):                                     # the bass: the theme's own chords, one per two notes
    if i % 2: continue
    r = BARCH[(i // 2) % 8][0]; nd = (_pt[i + 2] if i + 2 < NPT else SET0 - .2) - tt
    note(tt, nd, r, 30); note(tt, nd, r - 12, 24)
    if tt - lp > .4: ped.append((lp, tt - .02)); lp = tt + .01
ped.append((lp, SET0 - .25))
for e, m in enumerate((32, 44, 48, 51, 56)): note(SET0 - .2 + .02 * e, 2.4, m, 40 - 3 * e)   # it stops on G# major: the door to the fugue
ped.append((SET0 - .18, T3 + .1))
DIM7 = [m for m in range(36, 100) if m % 12 in (0, 3, 6, 9)]     # B# D# F# A: the octave cut in four equal parts
note(DC0, DD0 - DC0 + .1, 25, 30); ped.append((DC0, DD0 - .03))   # over the drum's C#, as Bach builds his over D
for i, p in enumerate(PRIMES50):                                 # the rim takes the wobble: each prime's step adds one note of it
    th = -pi / 2 + 2 * pi * (p - 2) / 48
    note(DC0 + .2 + i * PUL / 2, DD0 - DC0 - i * PUL / 2, DIM7[i], 30 + i, AMBER, (MCS[0] + MS * cos(th), MCS[1] - MS * sin(th)))
# part 3: the fugue in the mirror (fugue.py). Entries sing, free voices accompany, the pedals hold, the rim's chord climbs.
VEL_F = {'T': 50, 'I': 48, 'free': 36, 'ped': 42, 'arp': 30, 'end': 54, 'ax': 32}
FUGDYN = os.environ.get('FUGDYN', 'breath')                       # 'flat': the first cut; 'breath': the fugue breathes (lesson of the F# film's sax)
# the long line, in sixteenths: voices enter and it grows; the episode sinks; the stretto rises; the slow theta is broad;
# many voices start soft and climb for 40 s to the pedal; the last statement settles
FUG_ARC = ([0, 96, 97, 127, 128, 184, 185, 248, 249, 440, 472, 473, 504], [-6, 3, -5, -3, 3, 9, 0, 0, -7, 13, 17, 6, 3])
_ENTSPAN = {}
for n in FUG:
    if n.ent is not None: a, b = _ENTSPAN.get(n.ent, (n.t, n.t + n.d)); _ENTSPAN[n.ent] = (min(a, n.t), max(b, n.t + n.d))
_hrng = np.random.default_rng(565)
def fug_breath(n):
    """velocity change and a small timing lean for one note: the arc, each statement's hairpin, the bar's weight, a hand's unevenness"""
    dv = float(np.interp(n.t, *FUG_ARC))
    if n.ent is not None and n.role in ('T', 'I'):
        a, b = _ENTSPAN[n.ent]; u = (n.t - a) / max(1e-6, b - a); dv += 9 * sin(pi * u) - 2.5
    if n.role == 'free': dv -= 2
    dv += 3 * (n.t % 16 == 0) + 1.5 * (n.t % 8 == 0) + .5 * (n.t % 4 == 0) + _hrng.normal(0, 1.5)
    lean = .02 if n.role in ('T', 'I') and n.k == 0 else 0.0     # a statement's first note arrives a breath late
    return dv, lean + _hrng.normal(0, .005)
_FEV = []
for n in FUG:
    a_, e_ = ft(n.t), ft(n.t + n.d)
    if abs(n.t + n.d - fuga.FN) < 1e-6: e_ += FERM                # notes that reach the breath hold through it
    if n.role == 'end': e_ = TOTAL - .05
    v = VEL_F[n.role] + (4 if n.role in ('T', 'I') and n.k == 0 else 0) + (4 if n.v == 'B' and n.role in ('T', 'I') else 0)
    if n.role == 'arp': v += 1.5 * round((n.t - fuga.PD - 24) * 12 / 8)
    if n.ent is not None and n.ent >= 100: v -= 6 + 4 * (n.v[:2] == 'P3') + 6 * (n.k == -1)   # many voices: each a little softer
    if n.role == 'ax': v += 10 * (n.t - fuga.MV) / (fuga.PD - fuga.MV) - 6 * (n.m != 64)    # the axis grows as the silences crowd
    if n.role == 'end': v -= 2 * sorted(x.m for x in FUG if x.role == 'end').index(n.m) // 2
    if FUGDYN == 'breath' and n.role != 'end':
        dv, dl = fug_breath(n); v = max(12, v + dv); a_ = a_ + dl
    col = VCOL(n)
    at = (fx(n), NOWY) if n.role in ('T', 'I') else (axx(n), NOWY) if n.role == 'ax' else None
    _FEV.append([a_, e_ - .01, n.m, v, col, at])
# Two voices on one key: a piano has one string, so the later strike takes it over and holds as long as either voice
# needs it; two voices striking it together are one stronger strike. Nothing is cut short.
_FEV.sort(key=lambda e: (e[0], -e[3])); _last = {}
_keep = []
for e in _FEV:
    p = _last.get(e[2])
    if p is not None and abs(p[0] - e[0]) < 1e-6: p[1] = max(p[1], e[1]); p[3] = min(127, p[3] + 3); continue
    if p is not None and p[1] > e[0]: e[1] = max(e[1], p[1])
    _last[e[2]] = e; _keep.append(e)
for a_, e_, m_, v, col, at in _keep: note(a_, e_ - a_, m_, v, col, at)
ped.append((ft(fuga.PD + 24), ft(fuga.FN) + FERM - .03))          # only the rim's chord, the breath and the last chord ring on
ped.append((T4 + .01, TOTAL))


# =====================================================================================================
# The keyboard under everything: every note the score plays falls onto an 88-key piano at the bottom.
# =====================================================================================================
_BLK = {1, 3, 6, 8, 10}
KBH, FALLH, LEAD = 58, 160, 1.6                                      # key height, fall zone, seconds of look-ahead
FALL_GAP = 2                                                         # px between two notes on one key
TOPH = 22                                                            # a thin strip on top: who the part is after, and its name
SC = (H - KBH - TOPH) / H                                            # the picture shrinks a little to make room
CW, CH = int(round(W * SC)), H - KBH - TOPH; CX0 = (W - CW) // 2
_wh = [m for m in range(21, 109) if m % 12 not in _BLK]; KW = W / len(_wh)
KX = {m: KW * (i + .5) for i, m in enumerate(_wh)}
for m in range(21, 109):
    if m % 12 in _BLK: KX[m] = (KX[m - 1] + KX[m + 1]) / 2
_ord = sorted(range(len(ev)), key=lambda i: ev[i][0])
EVS = [ev[i] + (EVC[i], EVAT[i]) for i in _ord]; EVT = np.array([e[0] for e in EVS])
ring = lambda age, m: np.exp(-max(0, age) / min(5.0, max(.7, 2.6 * 2 ** (-(m - 48) / 24))))
KEY_W, FELT, BLK_H = (150, 145, 134), (74, 26, 28), .62              # ivory in shadow, the red felt, black-key length
def _white(d, x, c):                                                 # one white key: darker under the felt, a lip at the front
    for y in range(3, KBH):
        f = .74 + .26 * min(1, (y - 3) / (KBH * .55)) if y < KBH - 5 else .66
        d.line([(x - KW * .47, y), (x + KW * .47, y)], fill=tuple(int(v * f) for v in c))
def _black(d, x, c):                                                 # one black key: a lighter bevel at the front
    hb = KBH * BLK_H; d.rectangle([x - KW * .3, 3, x + KW * .3, hb], fill=c)
    d.rectangle([x - KW * .3, hb - 5, x + KW * .3, hb], fill=tuple(min(255, int(v * 1.25 + 24)) for v in c))
    d.line([(x - KW * .3, 3), (x - KW * .3, hb - 5)], fill=tuple(min(255, int(v + 18)) for v in c))
KB_WHITE = Image.new('RGB', (W, KBH), (6, 6, 8)); _d = ImageDraw.Draw(KB_WHITE)
for m in _wh: _white(_d, KX[m], KEY_W)
_d.rectangle([0, 0, W, 2], fill=FELT)
KB_BLACK = Image.new('RGB', (W, KBH), (0, 0, 0)); KB_MASK = Image.new('L', (W, KBH), 0)
_d, _dm = ImageDraw.Draw(KB_BLACK), ImageDraw.Draw(KB_MASK)
for m in range(21, 109):
    if m % 12 in _BLK: _black(_d, KX[m], (14, 14, 17)); _dm.rectangle([KX[m] - KW * .3, 3, KX[m] + KW * .3, KBH * BLK_H], fill=255)
def keyboard(tau, op):
    ky = H - KBH; v_ = FALLH / LEAD
    lay = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(lay)
    press = {}
    i0, i1 = int(np.searchsorted(EVT, tau - 8)), int(np.searchsorted(EVT, tau + LEAD))
    for a, du, m, vel, ct, col, at in EVS[i0:i1]:
        if tau < _sh <= a < _sh + 3: continue                      # the blow comes unannounced: nothing falls toward it
        if at == 'drop':                                              # a drop: a bead of light falling onto its key, a splash
            x = KX[m]; br = op * min(1, .35 + vel / 45)
            if a - LEAD <= tau < a:
                y = ky - (a - tau) * v_
                for j, (r_, f_) in enumerate(((2.2, 1), (1.7, .5), (1.3, .25))):   # the head, and its short tail
                    c_ = tuple(int(c * f_ * br) for c in col); yy = y - 7 * j; d.ellipse([x - r_, yy - r_ * 1.4, x + r_, yy + r_ * 1.4], fill=c_)
            elif a <= tau < a + .3:
                u = (tau - a) / .3; r_ = 3 + 9 * u; c_ = tuple(int(c * br * (1 - u) * .8) for c in col)
                d.ellipse([x - r_, ky - 3 - r_ * .35, x + r_, ky - 3 + r_ * .35], outline=c_)
                k = (1 - u) * br * .8
                if k > press.get(m, (0,))[0]: press[m] = (k, col)
            continue
        if a + du < tau: continue
        bed = .3 if at is None else 1.0; at = at if isinstance(at, tuple) else None
        while m < 21: m += 12                                         # fold notes below the piano up an octave
        while m > 108: m -= 12
        blk = m % 12 in _BLK; x = KX[m] + ct / 100 * (KX[min(108, m + 1)] - KX[m] if ct > 0 else KX[m] - KX[max(21, m - 1)]); wd = KW * (.28 if blk else .36)   # between the keys
        yb = min(ky, ky - (a - tau) * v_); yt = max(ky - FALLH, ky - (a + du - tau) * v_ + FALL_GAP)
        if yb - yt > 1:                                               # one rounded bar, brightening smoothly toward its key
            rg = ring(tau - a, m) if a <= tau else 1.0
            lvl = op * bed * (.6 + vel / 160) * rg
            r_ = min(wd, 3.0, (yb - yt) / 2); y = int(yt); ob = 0
            while y < yb:
                h = (ky - y) / FALLH; o = lvl * min(.9, .12 + .5 * (1 - h) ** 2); ob = o
                e = min(y - yt, yb - y)                               # rounded ends: narrower in the last few rows
                hw = wd - (r_ - (max(0.0, r_ * r_ - (r_ - e) ** 2)) ** .5 if e < r_ else 0)
                if o > .01 and hw > .3: d.line([(x - hw, y), (x + hw, y)], fill=tuple(int(c * o) for c in col))
                y += 1
            if a > tau and ob > .01:                                  # still falling: its front edge catches the light
                c_ = tuple(int(min(255, (c + (255 - c) * .2) * min(.9, ob * 1.7))) for c in col)
                d.line([(x - wd + 1, yb - 1), (x + wd - 1, yb - 1)], fill=c_)
        if a <= tau < a + du + .15:                                   # the key is down
            k = (np.exp(-(tau - a) * 2) * .7 + .3) * ring(tau - a, m) * op * min(1, .4 + vel / 110) * (.45 if at is None else 1)
            if at is not None and tau - a < .5:                       # the thread: from the point on screen down to its key
                g_ = (1 - (tau - a) / .5) ** 1.5 * op * min(1, .35 + vel / 90)
                sx, sy = CX0 + at[0] * SC, TOPH + at[1] * SC
                d.line([(sx, sy), (x, ky)], fill=tuple(int(c * g_ * .7) for c in col), width=2 if vel > 40 else 1)
                d.ellipse([sx - 5, sy - 5, sx + 5, sy + 5], fill=tuple(int(c * g_) for c in col))
            if k > press.get(m, (0,))[0]: press[m] = (k, col)
    for a_, b_, SL, song in RG_STEPS:                                 # the whirlwind's bowl
        if a_ - .4 <= tau <= b_ + .4:                                           # the bowl: the keys of the chord of the moment glow faintly
            k = min(15, max(0, int((tau - a_) / SL))); pcs = BARCH[k // 2][1]
            ga = op * min(1, (tau - a_ + .4) / .4, (b_ + .4 - tau) / .4) * (.18 + .3 * swell(min(max(tau, a_), b_)))
            for m in range(48, 100):
                if m % 12 not in pcs: continue
                for j in range(10):
                    c_ = tuple(int(c * ga * (1 - j / 10) ** 2) for c in AMBER); d.line([(KX[m] - KW * .32, ky - 1 - 2 * j), (KX[m] + KW * .32, ky - 1 - 2 * j)], fill=c_, width=2)
    kb = KB_WHITE.copy(); dk = ImageDraw.Draw(kb)                   # pressed white keys take the note's colour ...
    for m, (k, col) in press.items():
        if m % 12 not in _BLK: _white(dk, KX[m], tuple(int(KEY_W[j] + (min(255, col[j] * 1.35) - KEY_W[j]) * k) for j in range(3)))
    kb.paste(KB_BLACK, (0, 0), KB_MASK)                              # ... the black keys sit on top of them ...
    for m, (k, col) in press.items():
        if m % 12 in _BLK: _black(dk, KX[m], tuple(int(14 + (col[j] - 14) * k) for j in range(3)))
    return lay, kb

SECTS = [(0, "Prelude", "Eratosthenes"),
         (tn(37), "Passacaglia on the wheel", "Eratosthenes  ·  after Bach"),
         (tn(241), "Passacaglia: the rain", "Euclid  ·  Gauss  ·  Hadamard, de la Vallée Poussin  ·  Cramér  ·  Riemann  ·  texture after Chopin, Op. 25 No. 1"),
         (RW0, "Interlude: 59 × 509", "Euclid  ·  Euler  ·  texture after Beethoven, Op. 27 No. 2"),
         (T2, "Nocturne: the silences", "Euler  ·  Riemann  ·  von Mangoldt  ·  Fourier  ·  after Beethoven, Chopin and Debussy"),
         (T2E, "Toccata: the moon drum", "Hilbert, Pólya  ·  Montgomery, Dyson  ·  Odlyzko  ·  Bohigas  ·  Kac  ·  after Bach"),
         (T3, "Fugue in the mirror", "Jacobi  ·  Riemann  ·  Alpöge  ·  after Bach")]
assert 59 * 509 == 30031
FI = ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc', 13, index=4)
# The fugue's name: "Fugue" in amber, a hairline, and its mirror image in blue, in Didot
def _fugue_title():
    fd = ImageFont.truetype('/System/Library/Fonts/Supplemental/Didot.ttc', 19, index=1)
    w = int(fd.getlength('Fugue')) + 2; h = TOPH
    a_ = Image.new('L', (w, h), 0); ImageDraw.Draw(a_).text((1, h / 2 + 1), 'Fugue', font=fd, fill=255, anchor='lm')
    b_ = a_.transpose(Image.FLIP_LEFT_RIGHT); gap = 9
    img = Image.new('RGB', (2 * w + 2 * gap + 1, h), (0, 0, 0)); mask = Image.new('L', img.size, 0)
    img.paste(Image.new('RGB', (w, h), AMBER), (0, 0), a_); mask.paste(a_, (0, 0))
    img.paste(Image.new('RGB', (w, h), BLUE), (w + 2 * gap + 1, 0), b_); mask.paste(b_.point(lambda p: int(p * .8)), (w + 2 * gap + 1, 0))
    ImageDraw.Draw(img).line([(w + gap, 4), (w + gap, h - 4)], fill=IVORY); ImageDraw.Draw(mask).line([(w + gap, 4), (w + gap, h - 4)], fill=150)
    return img, mask
FT_IMG, FT_MASK = _fugue_title(); FUGUE_TITLE = []
def labels(d, tau):
    for i, (a, mv, who) in enumerate(SECTS):
        b = SECTS[i + 1][0] if i + 1 < len(SECTS) else TOTAL + 9
        a_, b_ = a + XF / 2 * (a == T3), b + XF / 2 * (b == T3)    # through the dip before the fugue, the names change in the dark
        fa, fb = (.5 if a == T3 else 1.0), (.5 if b == T3 else 1.0)   # at T2 the bridge flows into the nocturne: plain fades
        al = min(1, (tau - a_) / fa if i else 1, (b_ - tau) / fb if i + 1 < len(SECTS) else 1)
        if al > 0:
            d.text((16, TOPH / 2 + 2), who, font=FI, fill=mix(IVORY, .5 * al), anchor='lm')
            if a == T3: FUGUE_TITLE.append(al); continue
            d.text((W - 16, TOPH / 2 + 2), mv, font=FI, fill=mix(IVORY, .5 * al), anchor='rm')
def frame_all(tau):
    set_pose(tau)
    im = frame_core(tau).resize((CW, CH), Image.LANCZOS)
    out = Image.new('RGB', (W, H), BG); out.paste(im, (CX0, TOPH)); FUGUE_TITLE.clear(); labels(ImageDraw.Draw(out), tau)
    if FUGUE_TITLE:
        out.paste(FT_IMG, (W - 14 - FT_IMG.width, 0), FT_MASK.point(lambda p: int(p * FUGUE_TITLE[0])))
    op = min(1, tau / 1.5) * (1 if tau < TOTAL - 1.5 else max(0, (TOTAL - tau) / 1.5))
    lay, kb = keyboard(tau, op)
    out = ImageChops.add(out, lay); out.paste(kb, (0, H - KBH))
    if op < 1: out = Image.blend(Image.new('RGB', (W, H), BG), out, op) if tau > 2 else out
    return out

# ---------------- the title: the film opens and closes on the same image ----------------
# Chaos, then light (Haydn's Creation): a hundred points scattered like stars, while the primes enter one by one as
# drummers, drummer p from pulse p * p on (as Eratosthenes crosses out), striking the sieve's pulse. Then the points fly to the line 1/2 in
# order of height; the silences grow denser as they climb, so the landings speed up by themselves. The hundredth lands:
# tutti, the bell, the title. The line turns into the number line and the prelude begins. The close is the same road
# backwards: the drummers leave in reverse, at the same prime distances from the end, while the line widens out to all
# the silences we have, one thread of light.
OPEN = 32.0                                                        # the opening
LAND0, LAND1 = 13.0, 22.0                                          # the silences fly to the line; the hundredth lands at LAND1
CL_X, CL_Z0, CL_Z1, CL_E, CL_F = 2.0, 4.0, 12.0, 23.8, 2.5         # closing: crossfade, zoom out, the drums gone, fade
FREEZE = TOTAL - 1.5                                               # the fugue's last full picture, before its own fade
GRAND = OPEN + FREEZE + CL_E + CL_F                                # the whole film, title to title
SERIES, TITLE, KEYNAME = 'SPARKS OF THE PRIMES', 'FANTASIA No. 2', 'in C-sharp minor'
FT_T, FT_K, FT_S = F(40), ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc', 26, index=4), F(17)
_ZT = (Z0[:100] / 236.6)                                           # each silence's place on the line, bottom 0, top 1
_NF0 = n_at(0); _SP0 = 600 / float(np.clip(1.7 / dt_at(_NF0), 14, 60))
_NX = lambda m: 640 + (m - _NF0) * _SP0                            # where the prelude's first picture puts the number m
def _lerp(a, b, u): return a + (b - a) * u
def still(r=0.0, u=0.0, lab=1.0, dots=1.0):
    """The line 1/2 with its silences, on the stage. r: how far it has turned, carrying its silences (0 upright, 1 lying);
    u: how far, lying, it has risen and stretched into the number line, the silences sliding onto 1, 2, 3, ..."""
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    cx, cy = 640, _lerp((NOWY + 262) / 2, LY, u); L = _lerp((NOWY - 262) / 2, W / 2 - 20, u)
    th = pi / 2 * (1 - r); dx, dy = cos(th), -sin(th)              # from the bottom end to the top end: up, then right
    pt = lambda q: (cx + (2 * q - 1) * L * dx, cy + (2 * q - 1) * L * dy)
    glow = 1 - u
    if glow > 0:
        for w_, a_ in ((14, .10), (8, .18), (4, .35)): d.line([pt(0), pt(1)], fill=mix(AMBER, a_ * glow), width=w_)
    n = int(2 * L / 10)
    for i in range(n):                                             # the dashes close up into the plain line as it lies down
        q0 = i / n; q1 = q0 + _lerp(.5, 1.0, u) / n
        d.line([pt(q0), pt(q1)], fill=mix(IVORY, _lerp(1.0, .0, u)) if u < 1 else DIM, width=1)
    if u > 0: d.line([pt(0), pt(1)], fill=mix(DIM, u), width=1)
    if lab > 0:
        d.text((AX, NOWY + 22), '½', font=F(18), fill=mix(IVORY, lab), anchor='mm')
        d.text((AX, 262 - 18), 'the line ½', font=F(17), fill=mix(IVORY, lab), anchor='mm')
    v = u                                                          # the silences leave the line for the integers
    p0 = lambda q: (640 + (2 * q - 1) * (NOWY - 262) / 2 * dx, (NOWY + 262) / 2 + (2 * q - 1) * (NOWY - 262) / 2 * dy)
    for k, q in enumerate(_ZT):
        x, y = p0(q)                                               # each silence keeps its place on the turned line, then flies
        a = 1 if k < 15 else 1 - ease(u / .4)
        if a <= 0: continue
        if k >= 15 or v == 0:
            r = 1.8 + .8 * glow
            d.ellipse([x - r, y - r, x + r, y + r], fill=mix(AMBER, (.55 + .45 * glow) * a * dots)); continue
        kind, ty, tc = _GLY[k + 1]                                 # and becomes what the prelude draws at that number
        x, y = _lerp(x, _NX(k + 1), v), _lerp(y, ty, v)
        c = tuple(int(_lerp(mix(AMBER, 1.0)[i], tc[i], v)) for i in range(3))
        if kind == 'dot':
            r = _lerp(2.6, 4, v); d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        elif kind == 'bar':
            d.rectangle([x - 2, y - _lerp(2.6, 70, v), x + 2, y + _lerp(2.6, 26, v)], fill=c)
        else:
            sz = _lerp(2.6, 7, v); dia = [(x, y - sz), (x + sz, y), (x, y + sz), (x - sz, y)]
            if kind == 'dia': d.polygon(dia, fill=c)
            else: d.polygon(dia, outline=c, width=2)
    return im
# What the prelude's first picture draws at 1..15 (band 2, 3; only 1 is already played): a bar at the tuttis 6 and 12, a
# drummer's dot above each number 2 or 3 hits (the first drummer only: the morph lands one dot per number), a diamond
# for the rest, full for the primes (2 and 3 included: a drummer never hits its own number), hollow for 1, not prime.
_GLY = {}
for _m in range(1, 16):
    _a = 1.0 if _m == 1 else .38
    _h = [p for p in (2, 3) if _m % p == 0 and _m != p]
    if _m % 6 == 0: _GLY[_m] = ('bar', LY, mix(IVORY, _a))
    elif _h: _GLY[_m] = ('dot', LY - 16, mix(COL[_h[0]], _a))
    else: _GLY[_m] = ('dia' if PRIME[_m] else 'hollow', LY, mix(IVORY, _a))
assert [m for m in range(1, 16) if _GLY[m][0] == 'dia'] == [2, 3, 5, 7, 11, 13] and _GLY[1][0] == 'hollow'
def _place(stage):                                                 # the stage into the picture, as frame_all does
    out = Image.new('RGB', (W, H), BG); out.paste(stage.resize((CW, CH), Image.LANCZOS), (CX0, TOPH)); return out
def _credit(stage):                                               # the credit where the fugue already wrote it, so nothing moves
    ImageDraw.Draw(stage).text((640, 690), 'music and film: Bruno Cavalcanti with Claude  ·  v1.0', font=F(18), fill=mix((170, 165, 155), 1), anchor='mm')
    return stage
def _title(out, al):
    d = ImageDraw.Draw(out)
    if al > 0:
        d.text((640, 72), SERIES, font=FT_S, fill=mix((170, 165, 155), .9 * al), anchor='mm')
        d.text((640, 112), TITLE, font=FT_T, fill=mix(AMBER, al), anchor='mm')
        d.text((640, 160), KEYNAME, font=FT_K, fill=mix(AMBER, .85 * al), anchor='mm')
    return out
_rng = np.random.default_rng(30030)
_STAR = [(float(_rng.uniform(60, W - 60)), float(_rng.uniform(40, H - 40)), float(_rng.uniform(2, 12))) for _ in range(100)]
_TL = [LAND0 + (LAND1 - LAND0) * (g - Z0[0]) / (Z0[99] - Z0[0]) for g in Z0[:100]]   # landing times: by height, so they speed up
assert _TL[-1] == LAND1 and (_TL[10] - _TL[0]) > 2 * (_TL[99] - _TL[89])            # the first ten take more than twice the last ten
ZY = lambda g, z=1.0: NOWY - g / (236.6 * z) * (NOWY - 262)        # a silence's height on the line, at zoom z
def chaos(G):
    """Before the title: the points scattered, then flying to the line, each to its height."""
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    n_in = sum(1 for t in _TL if t <= G)
    if n_in:                                                       # the line draws itself as the silences arrive
        top = ZY(Z0[n_in - 1])
        for yy in range(int(top), NOWY, 10): d.line([(AX, yy), (AX, yy + 5)], fill=mix(IVORY, .2 + .35 * n_in / 100), width=1)
    for k, ((sx, sy, ta), g, tl) in enumerate(zip(_STAR, Z0[:100], _TL)):
        a = ease((G - ta) / .8)
        if a <= 0: continue
        f = ease((G - (tl - .7)) / .7)                             # the flight
        x, y = _lerp(sx, AX, f), _lerp(sy, ZY(g), f)
        tw = .75 + .25 * sin(2.3 * G + 7 * k) if f == 0 else 1     # stars twinkle; on the line they hold still
        r = 2.2 + .4 * f
        d.ellipse([x - r, y - r, x + r, y + r], fill=mix(AMBER, a * tw * (.8 + .2 * f)))
        if 0 <= G - tl < .6:                                       # it rings as it lands
            q = (G - tl) / .6; rr = 3 + 12 * q
            d.ellipse([AX - rr, y - rr, AX + rr, y + rr], outline=mix(AMBER, .7 * (1 - q)), width=1)
    return im
def zoom_still(z):
    """The closing: the line 1/2 seen from farther and farther, holding all the silences we have."""
    im = still(); d = ImageDraw.Draw(im)
    if z <= 1: return im
    d.rectangle([AX - 20, 250, AX + 20, NOWY + 6], fill=BG)
    for w_, a_ in ((14, .10), (8, .18), (4, .35)): d.line([(AX, 262), (AX, NOWY)], fill=mix(AMBER, a_), width=w_)
    for g in Z0:
        y = ZY(g, z)
        if y < 262: break
        r = 2.6 / z ** .5
        d.ellipse([AX - r, y - r, AX + r, y + r], fill=mix(AMBER, 1.0))
    return im
def frame_film(G):
    """The whole film at time G: the opening, the movements (frame_all, shifted by OPEN), the closing."""
    if G < OPEN:
        if G >= OPEN - 2: return Image.blend(frame_film(OPEN - 2 - 1e-6), frame_all(0.0), ease((G - OPEN + 2) / 2))
        if G < LAND1:
            return _place(chaos(G))
        r, u = ease((G - 26) / 2.2), ease((G - 27.6) / 2.2)         # it turns, then rises and lies down as the number line,
        st = still(r, u, lab=ease((G - LAND1) / .4) * (1 - ease((G - 26) / .8)))   # in place before the prelude fades in
        out = _title(_place(st), min(1, (G - LAND1) / .25) * (1 - ease((G - 25.5) / 1.5)))
        fl = 1 - ease((G - LAND1) / 1.0)                           # the light: a flash that falls away
        return Image.blend(out, Image.new('RGB', (W, H), (255, 246, 228)), .4 * fl) if fl > 0 else out
    tau = G - OPEN
    if tau < FREEZE: return frame_all(tau)
    c = tau - FREEZE
    z = 1 + (Z0[-1] / 236.6 - 1) * ease((c - CL_Z0) / (CL_Z1 - CL_Z0))
    st = _credit(zoom_still(z))
    if c > CL_Z1 - 1:                                              # all of them, on the line
        ImageDraw.Draw(st).multiline_text((FCX, 300), 'All of them on the line.', font=F(FCF), fill=mix(IVORY, .95 * ease((c - CL_Z1 + 1) / 1.2)), spacing=9)
    end = _title(_place(st), 1)
    if c < CL_X:                                                   # the fugue's map and words leave first, then the title comes
        bare = _place(_credit(zoom_still(z)))
        if c < .6 * CL_X: return Image.blend(frame_all(FREEZE), bare, ease(c / (.6 * CL_X)))
        return Image.blend(bare, end, ease((c - .6 * CL_X) / (.4 * CL_X)))
    if c < CL_E: return end
    return Image.blend(end, Image.new('RGB', (W, H), BG), ease((c - CL_E) / CL_F))
# The title's music, made of the piece's own voices. The drummers of the prelude (2, 3, 5, 7, 11, 13), each on its own
# pitch and singing its own harmonic of C#, enter at pulse p * p and strike the sieve: drummer p on every p-th pulse.
# The landings climb C# harmonic minor by height, faster and louder; the hundredth is the tutti, the prelude's bell for
# all six. Out of its ringing, the theme's head upside down. At the close, the same drummers leave in reverse order,
# drummer p falling silent p * p pulses before the end, until only C# is left.
OEV, OPED = [], []
def _o(t, d, m, v, at=None):
    mi = int(round(m)); OEV.append((float(t), float(d), mi, int(max(1, min(127, v))), round((m - mi) * 100, 2)))
DRUMS = (2, 3, 5, 7, 11, 13)
SPUL = PUL / 2                                                     # the sieve's pulse: a sixteenth of the piece
def sieve(n_max, at, vel, voice):
    """Eratosthenes on a pulse: drummer p strikes pulse n when p divides n, starting at n = p * p, where Eratosthenes
    starts crossing out (every composite below p * p already has a smaller factor). So at every moment the pulses with
    no strike are exactly the primes. at(n): the time of pulse n; voice(p, t, v): what drummer p plays."""
    for n in range(2, n_max + 1):
        for j, p in enumerate(DRUMS):
            if n % p == 0 and n >= p * p: voice(p, at(n), vel(at(n)) - 2 * j)
N_OPEN = int(LAND1 / SPUL) - 1                                       # 199: below 17 * 17, so 2..13 sieve it completely
assert N_OPEN < 17 * 17 and [n for n in range(2, N_OPEN + 1) if all(n % p or n < p * p for p in DRUMS)] == \
       [n for n in range(2, N_OPEN + 1) if PRIME[n]]                 # the silent pulses are exactly the primes to 199
OPERC = []                                                           # the opening's percussion, in film time
def _drum_minor(p, t, v):                                            # the opening: the drummers' own voices from the prelude
    if TIMP: OPERC.append((t + FLAM * DRUMS.index(p), 'timp', tp(p), v * 1.5, max(.18, SPUL * p * 1.2))); return        # each drummer its timpano, tuned to its harmonic
    _o(t, SPUL * p * 1.2, DRUM_PITCH[p], v); _o(t + .004, SPUL * p, HARM(p, 49), .7 * v)
_o(.3, LAND1 - .1, 25, 22); _o(.3, LAND1 - .1, 37, 16)             # the first harmonic, alone, under everything
sieve(N_OPEN, lambda n: n * SPUL, lambda t: 12 + 44 * (t / LAND1) ** 1.5, _drum_minor)
HMS2 = [m for m in range(36, 100) if (m - 1) % 12 in (0, 2, 3, 5, 7, 8, 11)]
for g, tl in zip(Z0[:100], _TL):                                   # each landing a note, higher as the silence sits higher
    m = HMS2[HMS2.index(49) + int(21 * g / Z0[99] + .5)]
    _o(tl, .5, m, 26 + 50 * (tl - LAND0) / (LAND1 - LAND0))
for p in DRUMS:
    if TIMP: OPERC.append((LAND1 + FLAM * DRUMS.index(p), 'timp', tp(p), 100))
    else: _o(LAND1, 6.0, DRUM_PITCH[p], 104); _o(LAND1, 6.0, DRUM_PITCH[p] + 12, 92)   # the tutti: the bell
if TIMP: OPERC.extend([(LAND1, 'roll', 37, 80, 2.4), (LAND1, 'bd', 0, 110), (LAND1, 'gong', 0, 100)])
for m, v in ((25, 118), (37, 112), (49, 100), (61, 92), (73, 80), (80, 66), (85, 60)): _o(LAND1, 6.5, m, v)
OPED += [(.5, LAND1 - .05), (LAND1, 26.9)]
_HEAD = list(zip(INV_B[:8], (2, 1, 2, 1, 1, 1, 1, 3)))           # the theme's head upside down: long short, long short, three even, long
# in a slow three whose beat is two of the prelude's pulses: four bars of the head, a bar of rest, and the prelude's first
# note falls on the next downbeat
_P0 = OPEN + min(e[0] for e in ev); _PP = sorted(e[0] for e in ev)[1] - sorted(e[0] for e in ev)[0]; BEAT = 2 * _PP
t = _P0 - 15 * BEAT
for i, (m, b) in enumerate(_HEAD): _o(t, b * BEAT * 1.1, m + 12, 36 + 6 * (b > 1) - 3 * (i == 7)); t += b * BEAT
_o(27.0, OPEN - 27.3, 25, 22); _o(27.0, OPEN - 27.3, 49, 16); OPED += [(27.0, OPEN - .2)]
assert abs(BEAT - .66) < .01 and abs(_P0 - t - 3 * BEAT) < 1e-6 and t - 12 * BEAT > LAND1 + 1 and _HEAD[-1][0] % 12 == 1
_c0 = OPEN + FREEZE
# The close is the same sieve read from the end: pulse n counts back from the end, so drummer p falls silent p * p pulses
# before it, and the silent pulses, counted backwards, are the primes again. Each drummer sings only its true harmonic of
# C#: 2, 3 and 5 are the C# major chord the fugue ends on (the 5th harmonic is its E#, 14 cents low); 7, 11 and 13 fall
# between the piano's keys (B -31, G -49, A +41 cents), as the series does. They start once the fugue's chord has died.
CL_D0 = (T4 + 7.44 + .1) - FREEZE                                  # the fugue's last chord rings 7.44 s from T4
N_CL = int((CL_E - CL_D0) / SPUL); _cE = _c0 + CL_E
assert N_CL >= 13 * 13
def _drum_true(p, t, v): _o(t, SPUL * p * 1.4, 25 + 12 * lg(p), v - 6 * (p > 7))
sieve(N_CL, lambda n: _cE - n * SPUL, lambda t: 18 + 22 * (_cE - t) / CL_E, _drum_true)
_o(_c0 + CL_D0, CL_E - CL_D0 + 1.5, 25, 26); _o(_c0 + CL_D0, CL_E - CL_D0 + 1.5, 37, 18)   # C#, the last one left
OPED += [(_c0 + .3, GRAND - .1)]

# drawn at 1280x720; the published film is scaled to 4K (--4k) or 1080p (--hd) (YouTube streams 1080p uploads at a higher bitrate)
UP, CRF = ((['-vf', 'scale=3840:2160:flags=lanczos'], '18') if '--4k' in sys.argv else
           (['-vf', 'scale=1920:1080:flags=lanczos'], '18') if '--hd' in sys.argv else ([], '23'))

def _render_seg(i0, i1, path):                                       # one stretch of frames, video only
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-'] + UP + ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', CRF, '-threads', '2', path],
                         stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(frame_film(i / FPS).tobytes())
    p.stdin.close(); p.wait()

def follow(pe):
    """Pedal timpani: a stroke that would strike a semitone against a piano note sounding then moves, by at most two
    semitones, to the nearest note the piano is holding; with nothing near, it keeps its own note."""
    pn = sorted([(e[0] + OPEN, e[1], e[2]) for i, e in enumerate(ev) if i not in SILENT] + [(e[0], e[1], e[2]) for e in OEV])
    st = np.array([x[0] for x in pn]); out = []
    for e in pe:
        if e[1] not in ('timp', 'roll'): out.append(e); continue
        t, m = e[0], e[2]; i1 = np.searchsorted(st, t + .05)
        snd = {x[2] % 12 for x in pn[max(0, i1 - 400):i1] if x[0] <= t + .05 and x[0] + x[1] > t}
        if any(min((m - q) % 12, 12 - (m - q) % 12) == 1 for q in snd):
            cand = [m + d for d in (0, -1, 1, -2, 2) if (m + d) % 12 in snd and not any(min((m + d - q) % 12, 12 - (m + d - q) % 12) == 1 for q in snd)]
            if cand: m = cand[0]
        out.append((t, e[1], m) + tuple(e[3:]))
    return out

def main(until=None, start=0.0):                                     # until: render only up to there; start: begin there (one part)
    end = min(GRAND, until or GRAND)
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    y = sampler.render_events([(e[0] + OPEN,) + e[1:] for i, e in enumerate(ev) if i not in SILENT] + OEV, [(a + OPEN, b + OPEN) for a, b in ped] + OPED, GRAND)
    if PERC or OPERC:
        import perc
        pc, en = perc.render(follow([(e[0] + OPEN,) + e[1:] for e in PERC] + OPERC), GRAND, env=True)
        # the piano steps back when the drums strike and comes back as they ring out: never cut, at most DUCK dB lower
        n_ = min(len(y), len(pc)); u = np.clip(en[:n_] / np.percentile(en[en > 1e-4], 95), 0, 1)
        y = y[:n_] * (10 ** (-DUCK * u / 20))[:, None] + pc[:n_]
    y = y / (np.abs(y).max() + 1e-9) * 0.89
    wv = os.path.join(HERE, 'out', 'the-music-of-the-primes-c-sharp-minor.wav'); wavfile.write(wv, sampler.SR, (y * 32767).astype(np.int16))
    if start: wavfile.write(wv, sampler.SR, (y[int(start * sampler.SR):] * 32767).astype(np.int16))
    # The master (as in the F♯ film): one-pass loudnorm left this film at -17.6 LUFS, since the drums' peaks block the gain.
    # Measure, lift to -16 LUFS, and let a brick-wall limiter take only the peaks (0.16% of samples, about 7% of half-seconds).
    _m = subprocess.run(['ffmpeg', '-nostats', '-i', wv, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    _gain = -16 - float(_m.split('"input_i" : "')[1].split('"')[0]) + .6
    MASTER = f'volume={_gain:.2f}dB,alimiter=limit=0.79:attack=2:release=80:level=false,aresample=48000'
    if '--audio' in sys.argv:                                         # sound only, for listening before the picture
        out = os.path.join(HERE, 'out', f'the-music-of-the-primes-c-sharp-minor_{start:.0f}-{end:.0f}s.m4a')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wv, '-t', f'{end - start:.2f}', '-af', MASTER,
                        '-c:a', 'aac', '-b:a', '192k', out], check=True); print(out); return
    out = os.path.join(HERE, 'out', 'the-music-of-the-primes-c-sharp-minor.mp4' if end == GRAND and not start else f'the-music-of-the-primes-c-sharp-minor_{start:.0f}-{end:.0f}s.mp4')
    jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 1
    if jobs > 1:                                                      # every frame depends only on its time: split them over the cores
        import multiprocessing as mpr
        f0, f1 = int(start * FPS), int(end * FPS); cuts = np.linspace(f0, f1, jobs + 1).astype(int)
        segs = [os.path.join(HERE, 'out', f'_seg{j:02d}.mp4') for j in range(jobs)]
        with mpr.get_context('fork').Pool(jobs) as pool:
            pool.starmap(_render_seg, [(int(cuts[j]), int(cuts[j + 1]), segs[j]) for j in range(jobs)])
        lst = os.path.join(HERE, 'out', '_segs.txt'); open(lst, 'w').write(''.join(f"file '{s}'\n" for s in segs))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wv,
                        '-af', MASTER, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                        '-t', f'{end - start:.2f}', '-shortest', out], check=True)
        for s in segs + [lst]: os.remove(s)
        print(f'{end:.1f} s, {len(ev)} notes -> {out}'); return
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-i', wv, '-af', MASTER] + UP + [
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', CRF, '-c:a', 'aac', '-b:a', '192k',
                          '-t', f'{end - start:.2f}', '-shortest', out], stdin=subprocess.PIPE)
    for i in range(int(start * FPS), int(end * FPS)):
        p.stdin.write(frame_film(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    print(f'{end:.1f} s, {len(ev)} notes -> {out}')

if __name__ == '__main__':
    print(f'part 2 at {T2:.1f}, land {LAND:.1f}, part 3 at {T3:.1f}, 3b {T3B:.1f}; ', end='')
    print(f'film {GRAND:.1f} s (movements {TOTAL:.1f}, opening {OPEN:.0f}); stages at', [f'{s:.1f}' for s in STAGE_T],
          'tuttis at', [f'{tn(P):.1f}' for P in (210, 2310, 30030)])
    if '--frames' in sys.argv:
        for x in sys.argv[sys.argv.index('--frames') + 1:]:
            frame_film(float(x)).save(os.path.join(HERE, 'out', f'frame_{x}.png'))
    else:
        main(float(sys.argv[sys.argv.index('--until') + 1]) if '--until' in sys.argv else None,
             float(sys.argv[sys.argv.index('--from') + 1]) if '--from' in sys.argv else 0.0)

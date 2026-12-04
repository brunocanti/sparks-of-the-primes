"""Soundtrack for 'Sparks of the Primes: Fantasia No. 1 in A♭ minor' — late-Beethoven style, timeline in seconds (tempo 60: 1 beat = 1 s).
Writes soundtrack.wav (200 s) and cues.json (onset times the visuals sync to)."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
import numpy as np, mido, subprocess
from scipy.io import wavfile
from music21 import pitch

SR = 44100
TOTAL = 200.0
EV = []   # (start, dur, midi, vel, cents)
PED = []  # (start, end)

def m(name):
    return pitch.Pitch(name[0] + name[1:].replace('b', '-')).midi

TAGS = {}  # (start, midi) -> the prime a note comes from; the keyboard paints it in that prime's colour

def note(t, d, names, v, cents=0.0, tag=None):
    """names: 'C4 Eb4', or with cents per note: 'C4@-13.7 Gb4@-31.2' (the piano is rendered with these offsets)."""
    for nm in names.split():
        nm, _, c = nm.partition('@')
        EV.append((t, d, m(nm), v, cents + float(c or 0)))
        if tag: TAGS[(round(t, 4), m(nm))] = tag

# just intonation relative to the chord root (interval in semitones -> cents vs. the keyboard)
JI = {0: 0, 1: 11.7, 2: 3.9, 3: 15.6, 4: -13.7, 5: -2.0, 6: -9.8, 7: 2.0,
      8: 13.7, 9: -15.6, 10: 17.6, 11: -11.7}          # 16/15 9/8 6/5 5/4 4/3 45/32 3/2 8/5 5/3 9/5 15/8

def pure(root, names, seventh=-31.2):
    """Tune each note to its own chord: thirds 5/4 and 6/5, fifth 3/2; minor 7th over a major 3rd = 7/4."""
    r = m(root) % 12
    ivs = {(m(n) - r) % 12 for n in names.split()}
    out = []
    for n in names.split():
        iv = (m(n) - r) % 12
        c = seventh if (iv == 10 and 4 in ivs) else JI[iv]
        out.append(f"{n}@{c:+.1f}")
    return ' '.join(out)

def smooth01(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

def ped(a, b):
    PED.append((a, b))

cues = {}

# ---------- S1  0–24  Adagio ma non troppo, Ab minor ----------
note(0.3, 7.5, 'Ab1 Eb2', 34); ped(0.2, 7.9)
note(8.0, 7.0, 'Db2 Ab2', 34); ped(8.0, 14.9)
note(15.0, 5.0, 'Eb2 Bb2', 34); note(15.0, 5.0, 'Db3 G3', 28); ped(15.0, 19.9)
note(20.2, 3.8, 'Eb2 Cb3', 28); ped(20.1, 24.5)
note(20.9, 3.0, 'Ab4', 42); note(20.9, 3.7, 'Ab1', 44)     # the whole string: harmonic 1, handed to S2
cues['one_note'] = 20.9
cues['s1_notes'] = [1.2, 3.4, 5.0, 8.8, 10.4, 11.8, 15.6, 17.6]
for n, t_ in enumerate(cues['s1_notes'][:6], 1):            # half the string = one octave up
    note(t_, 2.2, f'Ab{1 + n}', (40, 40, 40, 38, 34, 30)[n - 1], tag=2)   # the melody IS the halvings: one Ab, many chords
cues['s1_beyond'] = cues['s1_notes'][6:]                    # halvings 7, 8: past the keyboard

# ---------- S2  24–50  Recitativo: harmonic series on Ab, then Euler chorale ----------
series = ['Ab1', 'Ab2', 'Eb3@+2.0', 'Ab3', 'C4@-13.7', 'Eb4@+2.0', 'Gb4@-31.2', 'Ab4']   # harmonics 1-8, pure
on = [24.6, 26.2, 27.5, 28.6, 30.1, 31.2, 32.5, 34.2]
cues['harmonics'] = on
SERIES_TAG = {2: 2, 3: 3, 4: 2, 5: 5, 7: 7, 8: 2}   # 6 = 2·3 mixes two primes: no single colour
for k, (nm, t) in enumerate(zip(series, on), 1):
    note(t, 37.0 - t, nm, int(52 / k**0.35), tag=SERIES_TAG.get(k))
ped(24.5, 36.9)
# comma pump: Ab -> Eb -> Bb -> F (common tone held pure) -> Ab by a pure third: home is 81/80 (+21.5 c) higher
chorale = [('Ab2 Eb3@+2.0',        'C4@-13.7 Eb4@+2.0 Ab4'),
           ('Eb2@+2.0 Bb2@+3.9',   'G3@-11.7 Eb4@+2.0 Bb4@+3.9'),
           ('Bb1@+3.9 F2@+5.9',    'D4@-9.8 F4@+5.9 Bb4@+3.9'),
           ('F2@+5.9 C3@+7.8',     'C4@+7.8 F4@+5.9 A4@-7.8'),
           ('Ab2@+21.5 Eb3@+23.5', 'C4@+7.8 Eb4@+23.5 Ab4@+21.5')]
cues['chorale'] = [37.2 + 2.5 * i for i in range(5)]
# each chord: root (with its octave) held, then its pure fifth walks up in the bass; that fifth is the next root (x3)
for i, (l, r) in enumerate(chorale):
    t = 37.2 + 2.5 * i
    root, fifth = l.split()
    rn, _, rc = root.partition('@')
    low = rn[:-1] + str(int(rn[-1]) - 1) + ('@' + rc if rc else '')
    last = i == len(chorale) - 1                      # the last chord arrives by a third (x5)
    note(t, 2.45, low + ' ' + root, 46, tag=5 if last else None)
    note(t + 1.25, 1.2, fifth, 44, tag=3)
    note(t, 2.45, r, 46, tag=5 if last else None); ped(t, t + 2.4)

# ---------- S3  50–70  Circle of fifths, then the comma (sines beating) ----------
fifths = ['C3', 'G3', 'D3', 'A3', 'E3', 'B3', 'F#3', 'C#4', 'G#3', 'D#4', 'A#3', 'E#4', 'B#3']
cues['fifths'] = []
C5 = 1200 * math.log2(1.5) - 700          # +1.955 c per pure fifth
def fold(x, lo, hi):
    while x < lo: x += 12
    while x > hi: x -= 12
    return x
for i, nm in enumerate(fifths):
    t = 50.6 + 0.9 * i
    last = i == 12
    dc = 0.95 if not last else 1.0
    r0 = m(nm); dr = i * C5                                    # every voice carries the drift
    # soft legato chord in one narrow register (smooth voice-leading), pedalled, root in the bass
    EV.append((t, dc, fold(r0, 36, 47), 36 + i // 2, dr))
    for iv, c in ((0, 0.0), (4, -13.7), (7, 2.0)):
        EV.append((t, dc, fold(r0 + iv, 55, 66), 28 + i // 3, dr + c))
    EV.append((t, 1.2 if not last else 1.0, fold(r0, 67, 78), 40 + i // 2, dr))   # the fifth walks on top
    ped(t, t + 0.86)
    cues['fifths'].append(t)
# 62.4: B# chord again (+23.46 c) together with a pure C major: same keys, a comma apart -> every pair beats
B = 12 * C5
note(62.4, 7.0, 'C2 C3', 40); note(62.4, 7.0, 'C4 E4@-13.7 G4@+2.0', 36)
note(62.4, 7.0, 'C2 C3', 38, cents=B); note(62.4, 7.0, 'C4 E4@-13.7 G4@+2.0', 34, cents=B)
ped(62.3, 69.8)
# seam: the gap fades, pure C grows its 7th harmonic (Bb, 31 c low) and leans down a fifth into S4's F7
note(68.3, 1.9, 'C3 E4@-13.7', 30); note(68.3, 1.9, 'Bb3@-31.2', 32, tag=7)
cues['comma'] = 62.4

# ---------- S3P  the pianist's circle (inserted before S3 in the film) ----------
# Authored on its own stretch of the timeline [PA, PA + PIANO_DUR); at the end the mix is spliced so the film plays
# S1 S2 | S3P | S3 ... . Ordinary piano tuning (equal temperament): every fifth 700 c, so after twelve it closes.
# Downhill by fifths, each chord a dominant seventh that leans into the next; the inner voices slide down by half steps.
from itertools import permutations
PA, PIANO_DUR = 210.0, 18.0
roots = [(60 - 7 * k) % 12 for k in range(13)]            # C F Bb Eb Ab Db Gb B E A D G C
durs = [1.25 - 0.03 * k for k in range(11)] + [1.7]
cues['pianist'] = []; VL = []; t = PA + 0.5
note(PA + 0.02, 1.75, 'C4', 26)                             # seam: the C of S2's last Ab chord, held over
# the classic chain: the third of one chord becomes the seventh of the next and every guide voice steps down
# a half step per chord (C7: E5 Bb4 -> F7: Eb5 A4 -> ... -> G7: F4 B3 -> C: E4 C4). A top voice sings over them.
g1, g2, top = 76, 70, 79                                    # E5, Bb4, G5
for k in range(12):
    r = roots[k]
    if k > 0:
        g1 -= 1; g2 -= 1
        opts = [pc + 12 * o for pc in ((r + 7) % 12, r, (r + 2) % 12, (r + 9) % 12) for o in range(4, 7)]
        opts = [x for x in opts if x >= max(g1, g2) + 3 and x <= 81]
        top = min(opts, key=lambda x: (abs(x - top), x))
    d = durs[k]
    bass = r + 36 if r + 36 <= 45 else r + 24
    EV.append((t, d + 0.05, bass, 40, 0.0)); EV.append((t, d + 0.05, bass + 12, 30, 0.0))
    EV.append((t, d + 0.05, g2, 30, 0.0)); EV.append((t + 0.02, d + 0.05, g1, 30, 0.0))
    EV.append((t + 0.04, d + 0.05, top, 34, 0.0))
    ped(t, t + d - 0.06)
    VL.append([g2, g1, top])
    cues['pianist'].append(t); t += d
home_v = [60, 64, 72]                                       # B->C, F->E, top lands on C5
note(t, 3.4, 'C2 C3', 42); ped(t, t + 3.3)                  # home: tempered C, exactly where we began
for j, v in enumerate(home_v): EV.append((t + 0.03 * j, 3.4, v, 34 + 2 * j, 0.0))
cues['pianist'].append(t)
cues['pianist_voices'] = VL + [home_v]   # the picture draws the two guide voices sliding down, and the top voice
cues['pianist_span'] = [PA, PIANO_DUR]

# ---------- S4  70–96  Op. 110 Recitativo, bar 5: the tied A — one key, struck twice (fingers 4 then 3) ----------
# Czerny / Halle: first note very tenuto, the second re-struck softly and short. Over F7, resolving to Bb minor.
note(70.4, 21.8, 'F1@+13.7 C2@+15.7', 30); note(70.4, 21.8, 'Eb3@-17.5 A3 C4@+15.7', 26); ped(70.3, 92.2)   # F7 as 4:5:6:7, A untouched
# Beethoven's Bebung: one A, re-struck without a break, the pulse quickening then easing. The touches are counted 1..23.
NT = 23
isprime = lambda n: n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))
# After Schiff (Wigmore Hall lecture on Op. 110): a tie is normally not struck again, but Beethoven's fingering 4-3 asks
# for the second note to be heard, softer (the clavichord's Bebung). Over the repetitions he goes from una corda to all
# the strings and back, "like opening a closed window, then closing it again": the window is the TIMBRE (done in the
# mix, see UNA below), with the pulse. It opens quicker than it closes. Pairs stay strong-weak: finger 4 tenuto,
# finger 3 softer and shorter. The primes among the touches are lit only in the picture, never accented.
PK = 0.38                                                       # where the window is widest
_u = [(i + 0.5) / (NT - 1) for i in range(NT - 1)]
WIN = lambda x: math.sin(math.pi / 2 * x / PK) if x < PK else math.cos(math.pi / 2 * (x - PK) / (1 - PK))
_old = sum(1.2 - 0.72 * math.sin(math.pi * i / (NT - 2)) for i in range(NT - 1))   # keep the old span: the picture's clock
gaps = [(1.25 - 0.74 * WIN(x)) * (1.12 if i % 2 == 0 else 0.88) for i, x in enumerate(_u)]
gaps = [g_ * _old / sum(gaps) for g_ in gaps]
t = 71.0; beb = []
for n in range(1, NT + 1):
    sh = WIN((n - 1) / (NT - 1))
    v = int(32 + 22 * sh) if n % 2 else int((32 + 22 * sh) * 0.68)
    gap = gaps[n - 1] if n < NT else 3.0
    d = (min(0.95 * gap, 1.0) if n % 2 else 0.6 * gap) if n < NT else 3.0
    note(t, d, 'A4', v)
    beb.append(t)
    if n < NT:
        t += gap
cues['bebung'] = beb
cues['bebung_window'] = [71.0, beb[-1], PK]
cues['touches'] = beb
# the waves Riemann found: F7's own overtones roll up softly under the last caption, so the touch fades into sound, not silence
for k_, nm_ in enumerate(['F1@+13.7', 'C2@+15.7', 'F2@+13.7', 'C3@+15.7', 'Eb3@-17.5', 'F3@+13.7', 'A3', 'C4@+15.7']):
    note(89.6 + 0.32 * k_, 2.75 - 0.32 * k_, nm_, 30 if k_ < 2 else 24 - k_)
ped(89.55, 92.3)
note(92.4, 2.2, 'Bb1@+11.7 F2@+13.7', 34); note(92.4, 2.2, 'Db4@+27.3 F4@+13.7 Bb4@+11.7', 36); ped(92.3, 94.5)
# seam: down one more fifth to Eb7 (Bb * 2/3, Db held), the dominant of S5's Ab minor
note(94.6, 1.65, pure('Eb', 'Eb2 Bb2'), 32, cents=9.7); note(94.6, 1.65, pure('Eb', 'G3 Db4 Bb4'), 30, cents=9.7); ped(94.55, 96.2)
cues['bebung_end'] = 92.4

# ---------- S5  96–136  Arioso dolente (Ab minor), zeta theme = Eb Bb Db Fb Gb Ab A Bb ----------
P3 = 0.375  # repeated-chord pulse (12/16 feel)
prog = [('Ab2', 'Cb4 Eb4'), ('Ab2', 'Cb4 Eb4'), ('Fb2', 'Cb4 Ab3'), ('Db3', 'Fb4 Ab3'),
        ('Eb2', 'Db4 G3'), ('Ab2', 'Cb4 Eb4'), ('Gb2', 'Bb3 Db4'), ('Fb2', 'Ab3 Cb4'),
        ('F2', 'A3 Eb4'), ('Bb2', 'Db4 F4'), ('Eb2', 'Db4 G3'), ('Ab2', 'Cb4 Eb4'),
        ('Fb2', 'Ab3 Cb4'), ('Db3', 'Fb3 Ab3'), ('Eb2', 'G3 Db4'), ('Ab2', 'Cb4 Eb4'),
        ('Ab1', 'Eb3 Ab3')]
CH = 2.25
ROOTS = []
# the zeros breathe: their waves (first ~60, softly weighted) summed in log time swell where a prime lands.
PP0, PPD = 110.0, 22.0
_ZG = np.array(json.load(open(os.path.join(HERE, 'data', 'zeros.json'))))
_uu = np.linspace(0.55, 4.1, 6000)
_S = -(np.exp(-(_ZG / 60) ** 2)[:, None] * np.cos(np.outer(_ZG, _uu))).sum(0); _S = np.clip(_S / _S.max(), 0, 1)
def breath(a, b):
    ua, ub = 0.55 + 3.55 * (a - PP0) / PPD, 0.55 + 3.55 * (b - PP0) / PPD
    if ub < 0.55 or ua > 4.1: return 0.0
    m = (_uu >= ua) & (_uu < ub)
    return float(_S[m].max()) if m.any() else float(np.interp(ua, _uu, _S))
UNB, UNBT, UNBR = [0.0, 0.0], [], []   # the unbending (long version), filled at S5's last chord
for i, (b, r) in enumerate(prog):
    t0 = 96.3 + CH * i
    if t0 >= 133.5: break
    quiet = 110 <= t0 < 132
    ROOTS.append((t0, t0 + CH, b[:-1]))
    if i == 16:   # end: Ab1's own overtones (no third, still mourning) - the string the prime pings came from
        if os.environ.get('LONG') != '1':
            note(t0, CH * 0.98, 'Ab1', 38); note(t0, CH * 0.98, 'Ab2 Eb3@+2.0 Ab3 Eb4@+2.0', 28); ped(t0, t0 + CH - 0.05); continue
        # long version: the way back down, while the axis unbends from log x to x (the Arioso's own picture).
        # Under it the harmony finds G minor: the bare fifth, then A-flat major (the string's own 5th overtone, C,
        # wakes: G minor's Neapolitan), then D7 (its dominant, 7th tuned 7/4), then the Arioso. Bass Ab -> D -> G.
        b1, b2 = 133.9, 135.0
        note(t0, b1 - t0, 'Ab1', 34); note(t0, b1 - t0, 'Ab2 Eb3@+2.0 Ab3 Eb4@+2.0', 24); ped(t0, b1 - 0.05)
        note(b1, b2 - b1, 'Ab1', 26); note(b1, b2 - b1, 'Ab2', 18); ped(b1, b2 - 0.05)
        SC_ = 1.2                                             # = SC5, S5's stretch (set further down)
        note(b2, 136.0 - b2 + 0.6 / SC_, 'D2', 26); ped(b2, 136.0 + 0.55 / SC_)
        # the primes' ritardando (a retrograde in log time): the same steps down, 59, 53, ..., 3, 2, each where log x puts it, mirrored around the top (60):
        # step p comes at s*ln(60/p) after the turn. In log x the primes spread apart going down, so the count slows
        # by itself, and 2 lands on the Arioso's first chord (tau = 0.6). One note per step, a line falling through
        # the bridge: A-flat minor's scale over the bare fifth, A-flat major, D7, and on into G minor's B-flat.
        UNB[0], UNB[1] = SC_ * (132.4 - 136.0), -0.9
        tt_ = SC_ * (PP0 + PPD * (math.log(60) - 0.55) / 3.55 - 136.0)          # the top: 60, the climb's last
        PR_ = [59, 53, 47, 43, 41, 37, 31, 29, 23, 19, 17, 13, 11, 7, 5, 3, 2]
        sd_ = (0.6 - tt_) / math.log(60 / 2)
        DESC = [(p, tt_ + sd_ * math.log(60 / p)) for p in PR_]
        LINE = ['Gb6', 'Fb6', 'Eb6', 'Db6', 'Cb6', 'Bb5', 'Ab5', 'Gb5', 'Fb5', 'Eb5', 'Db5', 'C5', 'Ab4', 'Eb4', 'D4', 'C4']
        def tone_(rt, nm, ctx): return pure(rt, ctx + ' ' + nm).split()[-1]
        for k_, ((p, a), nm) in enumerate(zip(DESC[:-1], LINE)):
            nxt = DESC[k_ + 1][1]
            if a < SC_ * (b1 - 136): nm_ = tone_('Ab', nm, 'Ab3 Cb4 Eb4')
            elif a < SC_ * (b2 - 136): nm_ = tone_('Ab', nm, 'Ab3 C4 Eb4')
            else: nm_ = tone_('D', nm, 'D3 F#3 A3 C4')
            v_ = int(round(23 - 5 * (k_ / 15)))
            d = max(0.5, 1.2 * (nxt - a))
            if a < 0: note(136.0 + a / SC_, d / SC_, nm_, v_)
            else: UNBR.append((a, d, nm_, v_))
        cues['descent'] = [[p, 136.0 + a / SC_] for p, a in DESC]
        cues['unbend'] = [136.0 + UNB[0] / SC_, 136.0 + UNB[1] / SC_]; continue
    note(t0, CH * 0.98, b, int(22 + 12 * breath(t0, t0 + 0.5)) if quiet else 38)
    for k in range(6):
        tk = t0 + k * P3
        note(tk, P3 * 0.8, pure(b[:-1], r), int(12 + 22 * breath(tk, tk + P3)) if quiet else 30)
    ped(t0, t0 + CH - 0.05)

# the sieve as a polyrhythm, on the zeros' own clock (log time): every prime keeps its own beat,
# hitting each of its multiples with its own harmonic of Ab1. A number nobody hits is a new prime: a new voice is born.
# 6 = 2+3 sounds a fifth, 30 = 2+3+5 the whole major chord; the stair steps only where one prime plays alone (p^k).
# (Revised after Schiff's reading, 3 Dec 2026. Before, every prime sang a fixed Eb7/p whatever the Arioso's chord was,
# in the melody's own register and off its pulse: 45 of 96 notes were outside the chord sounding with them.)
# Now each prime sings a ratio of the chord of its moment: over a major chord p times its root, under a minor chord its
# fifth divided by p (the undertones of the fifth are the minor chord itself). So 2 and 3 are always the chord's octave
# and fifth, 5 its third, 7 the natural seventh (a chord tone of the dominant sevenths). All of it in one octave above
# the melody (a soft bell register), so the lament keeps its own space; times sit on the Arioso's 64th-note grid
# (P3/4, at most 47 ms off the log-time clock, ~1.4 frames once stretched).
# Bigger primes are born between the keys, then lean onto the nearest chord tone: an appoggiatura, out and home.
# After that their multiples are beats: a very soft touch on the chord's root, up high.
_PCN = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
_SH = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
def _pc(nm):
    s = nm.rstrip('0123456789'); return (_PCN[s[0]] + s[1:].count('#') - s[1:].count('b')) % 12
def chord_at(t):
    i = max(0, min(len(prog) - 1, int((t - 96.3) // CH))); b, r = prog[i]
    root = _pc(b); pcs = {root} | {_pc(x) for x in r.split()}
    return b[:-1], root, ((root + 3) % 12 in pcs and (root + 4) % 12 not in pcs), pcs
BELL = (84, 96)
def _fold(x, lo=BELL[0], hi=BELL[1]):
    while x < lo: x += 12
    while x >= hi: x -= 12
    return x
def prime_pitch(p, t):
    rn, root, minor, pcs = chord_at(t)
    x = (root + 7 - 12 * math.log2(p)) if minor else (root + 12 * math.log2(p))
    return _fold(x), rn, root, pcs
_NM = ['C', 'D♭', 'D', 'E♭', 'E', 'F', 'G♭', 'G', 'A♭', 'A', 'B♭', 'C♭']
def _label(x):
    mi = round(x); dv = int(round(100 * (x - mi)))
    return _NM[mi % 12] + (f" {dv:+d}¢".replace('-', '−') if abs(dv) >= 3 else ''), abs(dv)
UT = 99                                     # Eb7: the variations (SV) still sing Eb7 / p
cues["undertone_root"] = UT
Q16 = P3 / 4
cues['prime_names'] = {}
for n in range(2, 61):
    fac = [p for p in range(2, n + 1) if n % p == 0 and all(p % q for q in range(2, int(p ** .5) + 1))]
    t_ = PP0 + PPD * (math.log(n) - 0.55) / 3.55
    t_ = 96.3 + round((t_ - 96.3) / Q16) * Q16
    for p in fac:
        born = p == n
        x_, rn, root, pcs = prime_pitch(p, t_)
        if born:
            lb, dv = _label(x_); cues['prime_names'][str(p)] = lb + (' · no key' if dv >= 40 else '')
        if p <= 7:
            mi = round(x_); c_ = 100 * (x_ - mi)
            v = 34 if born else (25 if len(fac) > 1 else 22)
            d = 1.6 if born else min(1.0, 0.5 + 8 / n)
            EV.append((t_, d, mi, v, c_)); TAGS[(round(t_, 4), mi)] = p
        elif born:
            mi = round(x_); c_ = 100 * (x_ - mi); v = 26 if p <= 13 else 22
            EV.append((t_, 0.32, mi, v, c_)); TAGS[(round(t_, 4), mi)] = p
            tg = min((k for k in range(BELL[0] - 2, BELL[1] + 3) if k % 12 in pcs), key=lambda k: abs(k - x_))
            note(t_ + 0.24, 1.1, pure(rn, _SH[tg % 12] + str(tg // 12 - 1)), v - 4)
        else:
            mi = _fold(root, 96, 108)
            EV.append((t_, 0.25, mi, 14, JI[0])); TAGS[(round(t_, 4), mi)] = p

def tune_to(t, nm):              # the melody tunes itself to the chord it falls on
    for a, b_, rt in ROOTS:
        if a <= t < b_: return pure(rt, nm)
    return nm
mel = [('Eb5', 3.0), ('Bb4', 1.5), ('Db5', 2.25), ('Fb5', 2.25), ('Eb5', 1.5), ('Gb5', 1.5), ('Ab5', 1.5),
       ('A5', 2.25), ('Bb5', 3.0), ('Ab5', 1.5), ('Gb5', 1.5), ('Fb5', 1.5), ('Eb5', 3.0),
       ('Db5', 1.5), ('Cb5', 1.5), ('Bb4', 2.25), ('Ab4', 4.0)]
t = 96.6
cues['arioso_notes'] = []
for nm, d in mel:
    quiet = 110 <= t < 132
    cues['arioso_notes'].append(t)
    note(t, d * 0.97, tune_to(t, nm), 40 if quiet else 52); t += d
cues['arioso_end'] = t

# poi a poi: repeated dominant chord, accelerating, crescendo
LONG = os.environ.get('LONG') == '1'          # the long version: S5 rests on its last chord, the variations follow
def poi(tt_, end, gap_=0.55, v0=26, floor=0.14, ratio=0.86, vmax=64):
    k_ = 0
    while tt_ < end:
        note(tt_, gap_ * 0.8, 'G3 Bb3 Db4 Eb4', min(vmax, v0 + 6 * k_)); note(tt_, gap_ * 0.8, 'Eb2', min(vmax - 4, v0 - 2 + 5 * k_))
        tt_ += gap_; gap_ = max(floor, gap_ * ratio); k_ += 1
if not LONG: poi(133.9, 136.3)

# ---------- S6  136–176  poi a poi di nuovo vivente: fugato on the zeta motif, con brio (contained) ----------
subj = ['Ab3', 'Eb4', 'Gb4', 'A4', 'Cb5', 'Db5', 'D5', 'Eb5']
def transpose(names, semi):
    return [pitch.Pitch(m and n[0] + n[1:].replace('b', '-')).transpose(semi).nameWithOctave.replace('-', 'b') for n in names]
# THE VISE (Dec 2026). Every note is a zero's or the pedal's. Subject = the zeros' theme, right way up (SI had it
# upside down). A zero off the line keeps its height (its pitch) but its wave grows like x^beta: its note, the 4th
# (A, the 4th zero), gets louder at every entry, and its mirror twin (1 - beta, same height) is the same note as a
# fading echo. Each theta lift is one entry; entries start on the theme read backwards (Eb5 D5 Db5 B4 A4 Gb4 Eb4),
# so the ceiling falls toward the first zero's note, A-flat, which is the pedal (the floor). Off the line, it
# overshoots to G against A-flat (the crash: below 1); back on the line it lands on A-flat in unison with the floor.
# Then A-flat major, fortissimo: how Op. 110 ends (Schiff). The shape of the proof, not its numbers.
Z8V = json.load(open(os.path.join(HERE, 'data', 'zeros.json')))[:8]; Z8 = Z8V   # SZ uses Z8 too
VSEMI = [round(12 * math.log2(z / Z8V[0])) for z in Z8V]
assert VSEMI == [0, 7, 10, 13, 15, 17, 18, 19]                       # the zeros' theme, from their heights
VTH = [56 + s_ for s_ in VSEMI]                                       # Ab3 Eb4 Gb4 A4 B4 Db5 D5 Eb5
VN, VOFF = 0.3, 3                                                     # one note (SI's poi lands on 0.3 s); the 4th zero steps off
NN_ = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B']
mn = lambda mm: f"{NN_[mm % 12]}{mm // 12 - 1}"
V = {'notes': []}                                                     # [t, midi, kind, zero index]: the picture's threads
def vkey(t_, d_, mm, v_, kind, k=-1):
    note(t_, d_, mn(mm), int(max(1, min(127, v_)))); V['notes'].append([round(t_, 4), mm, kind, k])
def ventry(t0, start, v, swell=0.0, twin=0.0, n=VN):
    sh = start - VTH[0]
    for i, mm in enumerate(VTH):
        vv = v + (10 if i == 0 else 0)
        if i == VOFF and swell > 0:
            vv = v + 34 * swell
            if twin > 0: vkey(t0 + i * n + 0.13, n * 1.2, mm + sh, v * 0.55 * twin, 'twin', i)
        vkey(t0 + i * n, n * 1.15, mm + sh, vv, 'off' if (i == VOFF and swell > 0) else 'theme', i)
    return t0 + len(VTH) * n
def vpedal(t_, d_, v_):
    vkey(t_, d_, 32, v_, 'pedal'); vkey(t_, d_, 44, v_, 'pedal')
vpedal(136.4, 2.7, 34); ventry(136.5, 56, 46)                         # the theme alone: every zero on the line
V['off'] = [139.2, 141.6]
vpedal(139.2, 2.8, 38); ventry(139.4, 56, 48, swell=0.6, twin=1.0)    # suppose: the 4th zero steps off
ped(136.4, 141.9)
V['entries'] = []; t_ = 142.1
GAPS = [2.6, 2.45, 2.3, 2.15, 2.0, 1.9]                               # the lifts come closer: stretto
for j, st in enumerate(VTH[::-1][:7]):
    end_ = ventry(t_, st, 46 + 6 * j, swell=0.6 + 0.4 * j / 6, twin=1 - 0.8 * j / 6)
    vpedal(t_, end_ - t_ + 0.1, 42 + 5 * j)
    V['entries'].append([round(t_, 4), st])
    t_ = t_ + GAPS[j] if j < len(GAPS) else end_ + 0.2
ped(142.0, t_ - 0.05)
V['crash'] = CR6 = round(t_, 4)                                       # off the line: past the floor, G against A-flat
for mm in (55, 56, 44, 32, 67, 68): vkey(CR6, 1.3, mm, 112, 'crash')
ped(CR6, CR6 + 1.2)
V['back'] = [CR6 + 1.5, CR6 + 3.9]                                    # silence; the zero slides home
for k_, (dt_, vv) in enumerate(((0.2, 40), (1.3, 30), (2.4, 24))): vkey(CR6 + 1.5 + dt_, 1.3, 69, vv, 'home', VOFF)
V['land'] = LD6 = round(CR6 + 4.1, 4)                                 # on the line: the theme lands on A-flat, the floor
vpedal(LD6 - 0.02, 2.6, 70); end_ = ventry(LD6, 56, 74); ped(LD6, end_ + 0.1)
V['fin'] = FN6 = round(end_ + 0.3, 4)
assert FN6 + 3.0 < 168.2, FN6                                          # room for the fortissimo before the chorale
for mm in (32, 44, 51, 56, 60, 63, 68, 72, 75, 80): vkey(FN6, 168.1 - FN6, mm, 118, 'fin')   # A-flat major: the theme's fifth + C
for mm in (84, 87, 92): vkey(FN6 + 0.12, 168.0 - FN6, mm, 104, 'fin')
ped(FN6, 168.1)
cues['vise'] = V
# quiet chorale (Nov 2026)
# home, the dominant (G rises to Ab), its mirror about the Ab-Eb axis (Fb falls to Eb), home: s <-> 1 - s
# each root moves by a pure interval and common tones stay exactly put; the loop of S2 in reverse closes the comma
home = [(168.2, 1.75, 'Ab', 21.51, 'Ab2 Eb3', 'C4 Eb4 Ab4'),
        (170.0, 1.95, 'Ab', 21.51, 'Ab2 Eb3', 'C4 Eb4 Ab4'),
        (172.0, 0.9, 'F', 5.87, 'F2 C3', 'C4 F4 Ab4'),           # Ab = F * 6/5, C held
        (172.9, 0.9, 'Bb', 3.91, 'Bb1 F2', 'Db4 F4 Bb4'),        # F held
        (173.8, 0.9, 'Eb', 1.96, 'Eb2 Bb2', 'G3 Db4 Eb4 Bb4'),   # Bb held, Db = natural 7th
        (174.7, 1.5, 'Ab', 0.0, 'Ab1 Ab2 Eb3', 'C4 Eb4 Ab4')]    # Eb held: home, exactly
for i, (t0, d, rt, rc, l, r) in enumerate(home):
    vv = 30 if i == 1 else 38
    note(t0, d, pure(rt, l), vv, cents=rc); note(t0, d, pure(rt, r), vv + 4, cents=rc); ped(t0, t0 + d - 0.05)
# two voices, one above and one below, walk toward each other and land an octave apart on the home chord
duet = [(172.0, 'F', 5.87, 'C5', 'Ab3'), (172.9, 'Bb', 3.91, 'Bb4', 'F3'),
        (173.8, 'Eb', 1.96, 'G4', 'G3'), (174.7, 'Ab', 0.0, 'Ab4', 'Ab3')]
for t0, rt, rc, hi_, lo_ in duet:
    last = t0 > 174
    note(t0 + 0.02, 1.6 if last else 0.85, pure(rt, hi_), 40, cents=rc)
    note(t0 + 0.02, 1.6 if last else 0.85, pure(rt, lo_), 36, cents=rc)
cues['home_chorale'] = [h[0] for h in home[1:]]
cues['home_cents'] = [h[3] for h in home[1:]]

# ---------- S7  176–200  Arietta-like coda ----------
note(176.4, 9.5, pure('Ab', 'Ab1 Eb2 Ab2'), 30); note(176.4, 9.5, pure('Ab', 'C4 Eb4'), 24); ped(176.3, 185.9)
t = 176.8
while t < 183.0:  # high trill Eb6-F6
    note(t, 0.07, pure('Ab', 'Eb6'), 26); note(t + 0.08, 0.07, pure('Ab', 'F6'), 24); t += 0.16
cues['arietta'] = []
ari = [('C6', 0.9), ('Ab5', 0.3), ('Ab5', 1.2), ('Eb5', 0.9), ('F5', 0.3), ('Eb5', 1.8)]
t = 183.4
for nm, d in ari:
    cues['arietta'].append(t); note(t, d * 0.95, pure('Ab', nm), 34); t += d
note(186.2, 9.0, pure('Ab', 'Ab1 Eb2 Ab2 C3'), 30); note(186.2, 9.0, pure('Ab', 'Eb4 Ab4 C5 Eb5'), 28); ped(186.1, 199.5)
note(193.6, 5.5, 'Ab4', 30)
note(194.6, 4.5, 'Gb5@-31.2', 14)     # the 7th harmonic: the first prime the keyboard cannot play
cues['last_one'] = 193.6
note(197.2, 2.6, pure('Ab', 'Ab2 Eb3 Ab3'), 20)   # the gathered string sounds its own note once more: A-flat, the key

# ---------- MIDI ----------
TPB = 480
mid = mido.MidiFile(ticks_per_beat=TPB)
tr = mido.MidiTrack(); mid.tracks.append(tr)
tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(60)))
tr.append(mido.Message('program_change', channel=0, program=0))
tr.append(mido.Message('control_change', channel=0, control=91, value=55))
ab = []
for s, d, mm, v, *_ in EV:
    ab.append((int(s * TPB), 2, mido.Message('note_on', note=mm, velocity=max(1, min(127, v)))))
    ab.append((int((s + d) * TPB), 1, mido.Message('note_off', note=mm, velocity=0)))
for a, b in PED:
    ab.append((int(a * TPB), 0, mido.Message('control_change', control=64, value=110)))
    ab.append((int(b * TPB), 0, mido.Message('control_change', control=64, value=0)))
ab.append((int(TOTAL * TPB), 3, mido.MetaMessage('end_of_track')))
ab.sort(key=lambda x: (x[0], x[1]))
last = 0
for tk, _, msg in ab:
    tr.append(msg.copy(time=tk - last)); last = tk
mid.save('piano.mid')
import sampler
S5A, S5D, SC5 = 96.0, 40.0, 1.2              # S5 plays 20% slower than authored: the stair gets room to breathe
S5B = PA + PIANO_DUR + 2.0
cues['s5_scale'] = SC5
# ---------- SZ (plays between S4 and S5): zeta walks the golden line; each zero it meets sounds the next theme note ----------
# on the Eb pedal (dominant of the Arioso's Ab minor); pitch steps follow the zeros' heights, 12*log2(g/g1) rounded to the keys
ZA, ZD = S5B + S5D * SC5 + 2.0, 23.0
ZT0, ZT1, ZS0, ZS1 = 8.0, 45.0, 4.0, 19.5
zt = lambda g: ZA + ZS0 + (g - ZT0) * (ZS1 - ZS0) / (ZT1 - ZT0)
cues['zeta_span'] = [ZA, ZD, ZT0, ZT1, ZS0, ZS1]
cues['zeta_hits'] = [round(zt(g), 4) for g in Z8]
# Euler's chorale comes back for two chords (its first two, same pure tuning) over a low Eb: Ab/Eb -> Eb
note(ZA + 0.1, 1.85, 'Eb1', 30); note(ZA + 0.1, 1.85, 'Ab2 Eb3@+2.0 C4@-13.7 Eb4@+2.0 Ab4', 32); ped(ZA + 0.05, ZA + 1.95)
note(ZA + 2.0, 1.95, 'Eb1', 28); note(ZA + 2.0, 1.95, 'Eb2@+2.0 Bb2@+3.9 G3@-11.7 Eb4@+2.0 Bb4@+3.9', 30); ped(ZA + 1.98, ZA + 3.95)
# S5's own pulse (repeated chord, 0.45 s once stretched) starts here, in phase with S5's first chord, so the scene
# already sits inside the Arioso's beat; the irregular zero notes ring over a perfectly even clock.
PZ = P3 * SC5; ZE = ZA + ZD + (96.3 - S5A) * SC5            # S5's first chord, on the film clock
grid = sorted(ZE - PZ * m for m in range(1, 60) if ZE - PZ * m >= ZA + 4.0)
for j, tk in enumerate(grid):
    late = max(0.0, (tk - (ZA + 19.0)) / 4.0)                 # last bars: Eb7 gathers itself and leans into Ab minor
    if j % 6 == 0:
        note(tk, PZ * 6 * 0.98, 'Eb1 Eb2', 26 + int(8 * late)); ped(tk - 0.02, tk + PZ * 6 - 0.06)
    note(tk, PZ * 0.8, pure('Eb', 'Bb2 Db3 G3' if late > 0 else 'Bb2 Db3'), 15 + int(4 * (j % 6 == 0)) + int(12 * late))
for g, st in zip(Z8, [0, 7, 10, 13, 15, 17, 18, 19]):
    t_ = zt(g); EV.append((t_, 1.8, 63 + st, 44, 0.0)); TAGS[(round(t_, 4), 63 + st)] = 1
# ---------- SR (long version, right after S5): L'istesso tempo di Arioso, ermattet (Op. 110) ----------
# The Arioso comes back a half step lower (G minor), its melody broken by rests. The picture takes the zeros away,
# half at a time (512, 256, ... 1, 0), so the stair wears down to its smooth slope. Then the G major chords of Op. 110
# come back to life, each a little louder; each one doubles the zeros (1, 2, 4, ... 512) and the stair stands again.
# A soft dominant (Eb7) at the end leans into the variations' A-flat minor.
RA, RD = ZA + ZD + 2.0, 48.0
cues['rep_span'] = [RA, RD]
s_ = RA + 0.6
for a, d, nm_, v_ in UNBR: note(RA + a, d, nm_, v_)   # the last D7 ticks, after the seam
for i, (b, r) in enumerate(prog[:12]):
    t0 = s_ + CH * i
    b2 = transpose([b], -1)[0]; r2 = ' '.join(transpose(r.split(), -1)); rt = b2[:-1]
    sf_ = 0.8 if i == 0 else 1.0   # the first chord resolves the bridge's D7 softly
    note(t0, CH * 0.98, b2, round(24 * sf_))
    for k in (1, 2, 4, 5):                       # Schiff: a heartbeat off the beat (lub on the 2nd sixteenth, dub on the 3rd)
        note(t0 + k * P3, P3 * 0.6, pure(rt, r2), round((15 if k % 3 == 1 else 11) * sf_))
    ped(t0, t0 + CH - 0.05)
RCH = [(s_ + CH * i, transpose([b], -1)[0][:-1]) for i, (b, r) in enumerate(prog[:12])]
t = s_ + 0.3; cues['rep_notes'] = []
SOB = [.82, .36, .64, .3, .74, .44, .32, .7, .52, .27, .66, .4, .86]   # ermattet: broken by rests, irregular, like sobs
for (nm, d), sb in zip(mel[:13], SOB):
    rt = [c for a, c in RCH if a <= t + 1e-6][-1]
    cues['rep_notes'].append(t); note(t, d * sb, pure(rt, transpose([nm], -1)[0]), 30 if not cues['rep_notes'][:-1] else 38); t += d
VOC = ['B3 D4 G4', 'D4 G4 B4', 'G4 B4 D5', 'B4 D5 G5', 'D5 G5 B5']
cues['rep_chords'] = []
for j in range(10):                             # the chords come back to life: N = 1, 2, 4, ... 512 zeros
    t0 = RA + 28.4 + 1.6 * j; cues['rep_chords'].append(t0)
    note(t0, 1.5, pure('G', 'G1 G2'), 22 + 4 * j); note(t0, 1.5, pure('G', VOC[j // 2]), 20 + 5 * j); ped(t0, t0 + 1.55)
# The last two chords (256 and 512 zeros: the stair is sharp again) play the stair's steps on the piano instead of the
# sine sweep: at every prime power p^k up to 60 the slope psi' has a step of height log p, heard as the (p^k)-th
# harmonic of G1, the same point the sweep passed. 2, 3, 5 land on G, D, B: the chord coming back to life is made of
# the first primes. 7 is the natural seventh (31 cents flat), 11, 13 ... sit between the keys. Time runs with sqrt(x),
# so the small primes get room; the cursor in the picture follows the same clock (cues['rep_runs']).
RUNS = [(8, 1.5, 34), (9, 2.7, 40)]                 # (chord index, seconds for x: 2 -> 60, base velocity)
cues['rep_runs'] = []; cues['rep_primes'] = []
_PP = []
for p_ in range(2, 61):
    if all(p_ % q for q in range(2, int(p_ ** .5) + 1)):
        k_ = p_
        while k_ <= 60: _PP.append((k_, p_)); k_ *= p_
_PP.sort()
assert [k for k, _ in _PP][:8] == [2, 3, 4, 5, 7, 8, 9, 11]
for j_, dur_, v0_ in RUNS:
    t0 = cues['rep_chords'][j_] + 0.05
    cues['rep_runs'].append([round(t0, 4), dur_, j_])
    for k_, p_ in _PP:
        tk = t0 + dur_ * (math.sqrt(k_) - math.sqrt(2)) / (math.sqrt(60) - math.sqrt(2))
        x_ = 31 + 12 * math.log2(k_); mi = round(x_)                 # the k-th harmonic of G1 (MIDI 31)
        v_ = int(v0_ + 6 * math.log(p_))                             # the step's height, log p, as loudness
        EV.append((tk, 0.9, mi, v_, 100 * (x_ - mi))); TAGS[(round(tk, 4), mi)] = p_
        cues['rep_primes'].append([round(tk, 4), k_, p_, j_])
    ped(t0 - 0.02, t0 + dur_ + 0.4)
# (held to the very end of the span: the piano's ring carries it over the cut onto the theme's A-flat minor, no silence)
EB7 = cues['rep_runs'][-1][0] + RUNS[-1][1] + 0.15                   # after the last run, not over it (B against B-flat)
assert EB7 < RA + RD - 1.5
note(EB7, RA + RD + 2.0 - EB7, pure('Eb', 'Eb2'), 30); note(EB7, RA + RD + 2.0 - EB7, pure('Eb', 'G3 Db4 Eb4 Bb4'), 26); ped(EB7 - 0.05, RA + RD + 2.0)
# ---------- SV (long version, after SR): the sieve as a theme with four variations, after Op. 111 ----------
# The zeros' theme (Eb Bb Db Fb Gb Ab A Bb) slowly, alone; then four times again over a steady count 1, 2, 3, ...
# Each variation adds one prime: it sings its S5 note (Eb7 / p) on every one of its multiples. The count gets faster
# each time (the Arietta's diminution). Numbers nobody plays are left over; with 2, 3, 5, 7 every one below 121 is prime.
VA, VD = RA + RD + 2.0, 65.0
THEME = ['Eb5', 'Bb4', 'Db5', 'Fb5', 'Gb5', 'Ab5', 'A5', 'Bb5']
HARM = [('Ab2', 'Cb4 Eb4'), ('Eb2', 'G3 Db4'), ('Db3', 'Fb3 Ab3'), ('Fb2', 'Ab3 Cb4'),
        ('Gb2', 'Bb3 Db4'), ('Ab2', 'Cb4 Eb4'), ('F2', 'A3 Eb4'), ('Eb2', 'G3 Db4')]
VARS = [(None, 0, 1.0, VA + 1.0, None), ([2], 16, 0.6, VA + 10.4, [2] * 8), ([2, 3], 24, 0.45, VA + 21.4, [3] * 8),
        ([2, 3, 5], 36, 0.33, VA + 33.6, [5, 4] * 4), ([2, 3, 5, 7], 60, 0.24, VA + 46.9, [8, 7] * 4)]
# between variations: the last chord (Eb7) is held a breath longer, and the prime that joins next sings its note
# alone over it, so each variation is announced by its new voice instead of starting cold
cues['var_span'] = [VA, VD]
cues['vars'] = []
for act, N, Q, s0, durs in VARS:
    cues['vars'].append([act or [], N, Q, s0])
    if act is None:                                   # the theme: one chord a beat, the melody alone on top
        for i, (nm, (b, r)) in enumerate(zip(THEME, HARM)):
            t_ = s0 + i * Q
            note(t_, Q * 0.98, b, 26); note(t_, Q * 0.95, pure(b[:-1], r), 20); note(t_, Q * 0.97, pure(b[:-1], nm), 40)
            ped(t_, t_ + Q - 0.04)
        continue
    on = [1 + sum(durs[:i]) for i in range(8)]       # the count each theme note starts on
    for i, (nm, (b, r)) in enumerate(zip(THEME, HARM)):
        t_ = s0 + (on[i] - 1) * Q; d_ = durs[i] * Q
        note(t_, d_ * 0.98, b, 28); note(t_, d_ * 0.97, pure(b[:-1], nm), 42 + 2 * len(act)); ped(t_, t_ + d_ - 0.04)
        for k in range(durs[i]):                       # the count itself: the chord, softly, once per number
            note(t_ + k * Q, Q * 0.7, pure(b[:-1], r), 13 + 2 * len(act))
    for n in range(2, N + 1):
        t_ = s0 + (n - 1) * Q
        hit = [p for p in act if n % p == 0]
        for p in hit:
            x_ = UT - 12 * math.log2(p); mi = round(x_)
            EV.append((t_, min(1.2, 2.5 * Q), mi, 30 if len(hit) > 1 else 26, 100 * (x_ - mi))); TAGS[(round(t_, 4), mi)] = p
        if not hit and len(act) == 4:                  # left over with 2, 3, 5, 7 below 121: a new prime, born on its own note
            x_ = UT - 12 * math.log2(n)
            while x_ < 54: x_ += 12
            mi = round(x_); EV.append((t_, 1.0, mi, 24, 100 * (x_ - mi))); TAGS[(round(t_, 4), mi)] = n
for k in range(len(VARS) - 1):
    act, N, Q, s0, _ = VARS[k]; e_ = s0 + max(N, 8) * Q; g_ = VARS[k + 1][3] - e_
    note(e_, g_ + 0.1, 'Eb2', 22); note(e_, g_ + 0.1, pure('Eb', 'G3 Db4'), 15); ped(e_, e_ + g_ - 0.03)
    p = VARS[k + 1][0][-1]; x_ = UT - 12 * math.log2(p); mi = round(x_)
    EV.append((e_ + 0.35, 1.0, mi, 32, 100 * (x_ - mi))); TAGS[(round(e_ + 0.35, 4), mi)] = p
cues['var_bridges'] = [VARS[k][3] + max(VARS[k][1], 8) * VARS[k][2] for k in range(len(VARS))]
# the sieve is done: a soft dominant, held, and the fugue begins on its own
e_ = cues['var_bridges'][-1]
note(e_, VA + VD - e_ + 2.0, 'Eb1 Eb2', 30); note(e_, VA + VD - e_ + 2.0, pure('Eb', 'G3 Db4 Eb4 Bb4'), 24); ped(e_, VA + VD + 2.0)   # rings over the cut into the fugue
# ---------- SI (long version, after SV, straight into S6): the fugue inverted, poi a poi di nuovo vivente (Op. 110) ----------
# The subject upside down (every interval that rose now falls), four entries, each a little faster. Then the walk:
# 1/zeta gives every whole number n a sign mu(n) (+1, -1, or 0 when a prime repeats in n), and the melody IS the running
# total M(n): a step up on +1, a step down on -1, a rest on 0. Once the count runs too fast to hear note by note, the
# melody plays M(x)/sqrt(x) on the same scale (7 steps = the whole sqrt(x)), so it stays inside its octave.
IA, ID = VA + VD + 2.0, 49.0
cues['inv_span'] = [IA, ID]
inv = transpose(['Ab5', 'Db5', 'Bb4', 'G4', 'F4', 'Eb4', 'D4', 'Db4'], -1)   # subj mirrored: 0 -7 -10 -13 -15 -17 -18 -19; in G, as Beethoven's inversion
ient = [(IA + 1.0, 0, 0.44, 30), (IA + 4.8, -7, 0.40, 35), (IA + 8.3, -12, 0.36, 41), (IA + 11.4, -24, 0.32, 48)]   # far away, quiet, coming back to life
cues['inv_entries'] = [e[0] for e in ient]
for n_, (t0, semi, q, v) in enumerate(ient):
    s = transpose(inv, semi)
    for i, nm in enumerate(s):
        note(t0 + q * i, q * 0.92, nm, v + (12 if i == 0 else 0))
    if n_ < 3:                                     # countersubject: the subject the right way up
        for j, nm in enumerate(transpose(subj, semi + 11)):
            note(t0 + 8 * q + 0.05 + 0.8 * q * j, 0.75 * q, nm, v - 18)
t, gp, k_ = IA + 4.8, 0.5, 0
while t < IA + 14.0:                               # poi a poi: the bass pulse quickens
    note(t, gp * 0.8, 'G1 G2' if k_ % 2 == 0 else 'D2', min(42, 22 + 2 * k_)); t += gp; gp = max(0.25, gp * 0.95); k_ += 1
NM, T0, DW = 10000, IA + 14.0, 29.0
cues['inv_walk'] = [T0, DW, NM]
mu_ = np.ones(NM + 1, int); mu_[0] = 0; isp_ = np.ones(NM + 1, bool)
for p in range(2, NM + 1):
    if isp_[p]:
        isp_[2 * p::p] = False; mu_[p::p] *= -1; mu_[p * p::p * p] = 0
MM = np.cumsum(mu_)
STEPS = [0, 2, 4, 5, 7, 9, 11]                      # G major
def deg(d, top=67):
    o, r = divmod(d, 7); return top + 12 * o + STEPS[r]
tn = lambda n: T0 + DW * math.log(n) / math.log(NM)
nhear = 1
for n in range(1, NM):
    gap = tn(n + 1) - tn(n)
    if gap < 0.06: break
    nhear = n
    if mu_[n]:
        EV.append((tn(n), min(0.5, gap * 0.9), deg(int(MM[n])), 46, 0.0))
# too fast to hear one by one: the steps fuse into a trill (Op. 111's last variations: diminution until the pulse
# becomes a shimmer). The trill sits on the walk seen from afar, M(x)/sqrt(x) (7 steps = sqrt(x)), and wanders with it
t, k_, TR = tn(nhear + 1), 0, 0.065
lev = lambda n: 7 * MM[n] / math.sqrt(n)
while t < T0 + DW:
    n = int(NM ** ((t - T0) / DW))
    c_ = int(round(np.mean([lev(max(1, int(n * f))) for f in (0.85, 0.92, 1.0)])))   # the centre moves slowly
    v_ = int(34 + 10 * (t - tn(nhear + 1)) / (T0 + DW - tn(nhear + 1)))
    EV.append((t, TR * 1.4, deg(c_ + (k_ % 2)), v_, 0.0)); t += TR; k_ += 1
note(T0, 14.0, 'G1 D2', 30); ped(T0, T0 + 13.95)
note(T0 + 14.0, 7.0, 'C2 G2', 32); ped(T0 + 14.0, T0 + 20.95)
note(T0 + 21.0, 8.0, 'D2 A2', 36); note(T0 + 21.0, 8.0, pure('D', 'C3'), 26); ped(T0 + 21.0, T0 + 28.95)
# the ceiling: on the trill's scale 7 steps are exactly sqrt(x), so sqrt(x) is one fixed note, Ab5, an octave over the
# walk's centre. Landau: a ceiling alone (the walk never past x^(1/2+eps)) already puts every zero on the line.
cues['inv_ceiling'] = IA + 27.8
t = IA + 27.8; k_ = 0
while t < T0 + DW - 0.3:
    EV.append((t, 0.8, deg(7), 26 + min(10, k_), 0.0)); t += 0.9; k_ += 1
cues['inv_end'] = IA + 43.0
# no ending: the dominant stays, and poi a poi the fugue turns the right way up (S6 follows with no pause)
note(IA + 43.0, 2.2, 'Eb1 Eb2', 30); note(IA + 43.0, 2.2, pure('Eb', 'G3 Db4'), 20); ped(IA + 43.0, IA + 45.15)
poi(IA + 45.2, IA + 48.95, 0.6, 24, floor=0.3, ratio=0.9, vmax=54)   # Schiff: come back to tempo gradually, never past it: lands on the fugue's 0.3 s
# ---------- SH (long version, after S2): da capo, the first string again, and now its overtones are drawn ----------
# One low A-flat, held: the piano's own 2, 3, 4, 5 ... are read off the real mix (data/sh_spec.npz). Then one chord in
# pure tuning (5 x Ab2 = 2 x C4, the overtones meet) and the same chord as the piano tunes it (they miss by 13.7 cents
# and beat ~4 times a second).
HA, HD = IA + ID + 2.0, 42.0
cues['rep1_span'] = [HA, HD]
# no seams: the A-flat lands on the cut while S2 still rings, and its key stays down under both chords (the root is
# the same in either tuning, so only the notes above it change); the chords hand over on one pedal change; the last
# one is held past the span, so it rings on into the pianist (the 2 s tail) instead of dying to silence
# In: S2's last chord is an A-flat (pumped 21.5 c high); its keys stay down over the cut, and the true A-flat of S1
# comes in under it as its bass, so the chord thins out into the one low note (the comma beats as it goes).
if LONG:
    EV[:] = [(a_, max(d_, 52.0 - a_), m_, v_, c_) if 47.0 <= a_ < 50.0 else (a_, d_, m_, v_, c_) for a_, d_, m_, v_, c_ in EV]
note(HA + 0.05, 40.3, 'Ab1', 58); ped(HA + 0.02, HA + 18.3)
CHD = 'Ab2 Eb3 C4 Eb4 Ab4'
note(HA + 18.4, 9.4, pure('Ab', CHD), 46); ped(HA + 18.33, HA + 27.76)
# Out: the tempered chord thins to its C, the C the pianist's circle starts from (S3P opens on that C, then C7)
note(HA + 27.8, 12.6, 'Ab2 Eb3 Eb4 Ab4', 46); note(HA + 27.8, HD - 27.8 + 2.0, 'C4', 46); ped(HA + 27.79, HA + 40.3)
cues['rep1_marks'] = [HA + 0.3, HA + 18.4, HA + 27.8]
in5 = lambda a: S5A <= a < S5A + S5D
w5 = lambda a: S5B + (a - S5A) * SC5
EVR = [(w5(a), d * SC5, m, v, c) if in5(a) else (a, d, m, v, c) for a, d, m, v, c in EV]
PEDR = [(w5(a), w5(b)) if in5(a) else (a, b) for a, b in PED]
# fermatas (holds.py): the clock slows where a caption needs reading time; every time below goes through W
import timewarp
HOLDS = timewarp.load(); WP = timewarp.Warp(HOLDS.get('tempo')); W = WP.W
cues['holds'] = HOLDS.get('tempo', [])
EVR = [(W(a), W(a + d) - W(a), m, v, c) for a, d, m, v, c in EVR]
PEDR = [(W(a), W(b)) for a, b in PEDR]
AUTH = W(HA + HD + 1.5)
mix = np.zeros((int(AUTH * SR), 2))           # synth layers only; the piano is rendered per scene below

def add(sig, at, gain):                       # at: mix time
    i = int(W(at) * SR); j = min(len(mix), i + len(sig))
    mix[i:j] += (sig[:j - i] * gain)[:, None]

def tt(d): return np.arange(int(d * SR)) / SR

def clock(at, d):                             # real sample times, and the mix clock they show (slow inside a fermata)
    w0 = W(at); xr = tt(W(at + d) - w0); return xr, WP.inv(w0 + xr) - at

# comma: C4 against C4*(3^12/2^19), audible beating
d = 7.2; xr, x = clock(62.5, d)
env = np.sin(np.pi * x / d) ** 2
comma = (np.sin(2 * np.pi * 261.63 * xr) + np.sin(2 * np.pi * 261.63 * 3**12 / 2**19 * xr)) * env
add(comma, 62.5, 0.04)
for k_, t_ in zip((7, 8), cues['s1_beyond']):                # 6.6 and 13.3 kHz: halving goes past the piano, then past hearing
    xx = tt(1.2); add(np.sin(2 * np.pi * 51.913 * 2 ** k_ * xx) * np.exp(-xx * 4), t_, 0.012 / (k_ - 6))
# the same bell rings on the longer fermatas: the top note sounding there, up in the piano's last octave
for h in HOLDS.get('bells', []):
    if True:
        f_ = 440 * 2 ** ((h['bell_midi'] - 69 + h['bell_cents'] / 100) / 12); xx = tt(2.4)
        add(np.sin(2 * np.pi * f_ * xx) * np.exp(-xx * 2.2) * np.clip(xx / 0.004, 0, 1), h['at'], 0.010)

# primes from zeros: 600 zeros summed in log-time, pings on Eb5
p_ = os.path.join(HERE, 'data', 'zeros.npy')
g = np.load(p_) if os.path.exists(p_) else np.array(json.load(open(os.path.join(HERE, 'data', 'zeros.json'))))
PD = 22.0; P0 = 110.0
x = tt(PD); u = 0.55 + (4.1 - 0.55) * x / PD
w = np.exp(-3 * (g / g[-1]) ** 2)
f = np.zeros_like(u)
for gi, wi in zip(g, w):
    f -= wi * np.cos(gi * u)
f = np.clip(f / (4 * f.std()), 0, None) ** 2
f = np.convolve(f, np.ones(200) / 200, 'same'); f /= f.max()
envp = np.zeros_like(f); a = math.exp(-1 / (0.18 * SR)); acc = 0.0
for i in range(len(f)):
    acc = max(f[i], acc * a); envp[i] = acc
# each spike at n = p^k sounds as the n-th harmonic of Ab1 (51.91 Hz): the prime IS the pitch
F0 = 51.913
ppn = sorted({p ** k for p in range(2, 62) if all(p % q for q in range(2, int(p ** .5) + 1)) for k in range(1, 7) if p ** k <= 61})
lx = np.log(np.exp(u))
nidx = np.argmin(np.abs(lx[:, None] - np.log(np.array(ppn))[None, :]), axis=1)
freq = F0 * np.array(ppn)[nidx]
phase = np.cumsum(2 * np.pi * freq / SR)
# (the pings themselves are piano notes in the S5 score; this sum only feeds the visual cues)
primes = [p for p in range(2, 60) if all(p % q for q in range(2, int(p**.5) + 1))]
cues['ping_u'] = [0.55, 4.1]; cues['ping_t0'] = P0; cues['ping_dur'] = PD
cues['pings'] = {str(p): P0 + PD * (math.log(p) - 0.55) / (4.1 - 0.55) for p in primes}


# SR, heard from the formula itself (long version only)
if LONG:
    ZR = np.array(json.load(open(os.path.join(HERE, 'data', 'zeros.json'))))[:512]
    # 1) the tired part: every zero is a tone, its frequency in proportion to its height (G2 for the first) and its
    #    loudness 1/|rho|, its weight in the formula. When a zero is taken away its tone goes; at 0 only the Arioso is left.
    rn = cues['rep_notes']; NK = {k: (2 ** (10 - k) if k <= 10 else 0) for k in range(2, len(rn))}
    #    They come in from the lowest up, so the hum rises out of the Arioso's first chord instead of starting as a hiss,
    #    and each tone also carries the smoothing weight the picture uses, so we hear the same sum we see.
    wz = np.exp(-3 * (ZR / ZR[-1]) ** 2)
    for i, gm in enumerate(ZR):
        t_in = RA + 1.0 + 3.5 * (i / len(ZR)) ** 0.7
        t_off = min(rn[k] for k in NK if NK[k] <= i)
        d = t_off + 0.5 - t_in
        if d <= 0.1: continue
        xx = tt(d)
        env = np.clip(xx / (1.8 + 3.0 * i / len(ZR)), 0, 1) ** 2 * np.clip((d - xx) / 0.5, 0, 1)   # higher tones fade in slower
        add(np.sin(2 * np.pi * 98.0 * gm / ZR[0] * xx + 1.7 * i) * env * wz[i] / abs(0.5 + 1j * gm), t_in, 0.26)
    # 2) coming back: after each chord a cursor runs x from 2 to 60 and plays the stair's slope as the zeros rebuild it,
    #    psi'(x) = 1 - 2 sum x^(-1/2) cos(g log x), on the x-th harmonic of Ab1. No zeros: just the 1, a smooth glide.
    #    More zeros: the glide breaks into pings, each exactly at a prime or a prime's power.
    SW = 1.3; cues['rep_sweep'] = [2.0, 60.0, SW]
    envs = []
    for j, t0 in enumerate(cues['rep_chords']):
        N = 2 ** j; xr = tt(SW); xv = 2.0 + 58.0 * xr / SW
        dps = 1 - 2 * (xv ** -0.5) * (wz[:N, None] * np.cos(np.outer(ZR[:N], np.log(xv)))).sum(0)
        envs.append((t0 + 0.05, xv, np.clip(dps, 0, None) ** 0.5, j))
    G_ = max(e.max() for _, _, e, _j in envs)                 # same loudness scale as before
    RUNJ = [r[2] for r in cues['rep_runs']]
    for t0, xv, e, j in envs:
        if j in RUNJ: continue                                 # these chords play the steps on the piano instead
        ph = 2 * np.pi * np.cumsum(48.999 * xv) / SR      # G1: the string goes down the half step with Beethoven (was A-flat 1, a semitone above every chord tone)
        fade = np.clip(np.arange(len(xv)) / (0.02 * SR), 0, 1) * np.clip((len(xv) - np.arange(len(xv))) / (0.05 * SR), 0, 1)
        add(np.sin(ph) * (e / G_) * fade, t0, 0.10)

# splice: S1 S2 | S3P | S3 ... S7   (short fades at the seams so no click)
def seg(a, b):
    x_ = mix[int(a * SR):int(b * SR)].copy(); n_ = int(0.03 * SR)
    x_[:n_] *= np.linspace(0, 1, n_)[:, None]; x_[-n_:] *= np.linspace(1, 0, n_)[:, None]; return x_
SPANS = [(0.0, 50.0), (PA, PA + PIANO_DUR), (50.0, S5A), (ZA, ZA + ZD), (S5B, S5B + S5D * SC5), (S5A + S5D, TOTAL)]
if LONG: SPANS = [SPANS[0], (HA, HA + HD)] + SPANS[1:-1] + [(RA, RA + RD), (VA, VA + VD), (IA, IA + ID), (S5A + S5D, TOTAL)]
# the piano of each span is rendered on its own and rings 2 s on into the next one (a pedal, not a cut)
TAIL = 2.0
# una corda (Schiff): the Recitativo starts on one string; over the Bebung Beethoven opens to all the strings and closes
# again ("like opening a closed window"); the ten G major chords are una corda, muffled; the inverted fugue comes back
# to life one string at a time (una corda, then two, then three). One string: duller and a little softer.
from scipy.signal import butter, sosfilt
_UC = butter(2, 1700, 'low', fs=SR, output='sos')
def openness(mt):                             # mix time -> 1 all strings, 0 una corda; and where it applies
    b0, b1, pk = cues['bebung_window']
    x = np.clip((mt - b0) / (b1 - b0), 0, 1)
    w = np.where(x < pk, np.sin(np.pi / 2 * x / pk), np.cos(np.pi / 2 * (x - pk) / (1 - pk)))
    w = np.where((mt >= b0) & (mt <= b1), w, 0.0)
    w = np.where(mt > 92.3, np.clip((mt - 92.3) / 2.2, 0, 1), w)          # all strings again across the B-flat minor chord
    a = (mt >= 70.2) & (mt < 94.5)
    r = (mt >= RA + 27.4) & (mt < RA + RD + 2.0) if LONG else np.zeros_like(a)
    i_ = (mt >= IA) & (mt < IA + ID + 2.0) if LONG else np.zeros_like(a)
    o = np.ones_like(mt)
    o = np.where(a, w, o)
    o = np.where(r, np.interp(mt, [RA + 27.4, RA + 28.3], [1.0, 0.0]), o)
    o = np.where(i_, np.interp(mt, [IA, IA + 4.0, IA + 14.0, IA + 30.0], [0.0, 0.0, 0.5, 1.0]), o)
    return o, a | r | i_
def una(pw, wa):
    o, on = openness(WP.inv(wa + np.arange(len(pw)) / SR))
    if not on.any(): return pw
    lp = sosfilt(_UC, pw, axis=0) * 0.85; o = o[:, None]
    return np.where(on[:, None], o * pw + (1 - o) * lp, pw)
parts, tail, pstart = [], None, {}
for a, b in SPANS:
    pstart[a] = sum(len(p_) for p_ in parts)
    wa, wb = W(a), W(b)
    ev_ = [(s_ - wa, d_, m_, v_, c_) for s_, d_, m_, v_, c_ in EVR if wa <= s_ < wb]
    pd_ = [(max(p0, wa) - wa, p1 - wa) for p0, p1 in PEDR if wa <= p1 and p0 < wb]
    pw = (1.0 if LONG and a == HA else 0.6) * sampler.render_events(ev_, pd_, wb - wa + TAIL)   # SH: one note alone, lift it
    pw = una(pw, wa)
    x_ = seg(wa, wb); n_ = len(x_)
    x_ += pw[:n_, :] if pw.shape[0] >= n_ else np.pad(pw, ((0, n_ - pw.shape[0]), (0, 0)))
    if tail is not None:
        k_ = min(len(tail), n_); x_[:k_] += tail[:k_]
    rest = pw[n_:n_ + int(TAIL * SR)]
    tail = rest * (np.cos(np.linspace(0, np.pi / 2, len(rest))) ** 2)[:, None]
    parts.append(x_)
mix = np.concatenate(parts)
# long version, SZ -> S5: the first zero's wave is heard as it unrolls, a pure E-flat (its note, Eb4), and it hands over
# to the piano's E-flat that opens the Arioso tune. It crosses the splice, so it goes in after the spans are joined.
if LONG:
    fz = 311.127 * 2 ** (2.0 / 1200)                     # tuned as the Arioso's Eb (a pure fifth over A-flat)
    d1 = W(ZA + ZD) - W(ZA + ZD - 2.3); d2 = W(S5B + 3.0) - W(S5B)
    x_ = tt(d1 + d2); i0 = pstart[S5B] - int(d1 * SR)
    env = np.where(x_ < d1, np.clip(x_ / 1.6, 0, 1) ** 2, np.clip(1 - (x_ - d1) / d2, 0, 1) ** 2)
    mix[i0:i0 + len(x_)] += (0.045 * np.sin(2 * np.pi * fz * x_) * env)[:, None]
SCN = [('S1', 0, 24), ('S2', 24, 26), ('SH', HA, HD), ('S3P', PA, PIANO_DUR), ('S3', 50, 20), ('S4', 70, 26), ('SZ', ZA, ZD),
       ('S5', S5B, S5D * SC5), ('SR', RA, RD), ('SV', VA, VD), ('SI', IA, ID), ('S6', 136, 40), ('S7', 176, 24)]
cues['order'] = [n for n, *_ in SCN if LONG or n not in ('SH', 'SV', 'SR', 'SI')]
cues['mix0'] = {n: m0 for n, m0, _ in SCN}
cues['scene_real'] = {n: round(W(m0 + d_) - W(m0), 3) for n, m0, d_ in SCN}
if LONG:   # SH: the spectrum of the real mix, frame by frame (30 fps), on a key grid; windows centred, longer for low notes
    x_ = mix.mean(1); i0 = pstart[HA]; n_ = int(round(cues['scene_real']['SH'] * 30))
    GRID = np.arange(21.0, 108.0001, 0.05); FQ = 440.0 * 2 ** ((GRID - 69) / 12); NF = 1 << 15
    WS = [(0.5, GRID < 50), (0.25, (GRID >= 50) & (GRID < 64)), (0.12, GRID >= 64)]
    S = np.zeros((n_, len(GRID)), np.float32); BAND = np.zeros(n_, np.float32)
    ff = np.fft.rfftfreq(NF, 1 / SR); bw = int(0.1 * SR); hb = np.hanning(bw); fb = np.fft.rfftfreq(bw, 1 / SR); bb = (fb > 508) & (fb < 534)
    for k in range(n_):
        c_ = i0 + int(k * SR / 30)
        for wd, sel in WS:
            w_ = int(wd * SR); h_ = np.hanning(w_); a_ = c_ - w_ // 2
            seg_ = np.zeros(w_); lo_, hi_ = max(a_, 0), min(a_ + w_, len(x_)); seg_[lo_ - a_:hi_ - a_] = x_[lo_:hi_]
            sp_ = np.abs(np.fft.rfft(seg_ * h_, NF)) * 2 / h_.sum()
            S[k, sel] = np.interp(FQ[sel], ff, sp_)
        a_ = c_ - bw // 2; BAND[k] = np.abs(np.fft.rfft(x_[a_:a_ + bw] * hb))[bb].max() * 2 / hb.sum()
    S[:, GRID < 27] = 0                                         # below A-flat 1's own fundamental: rumble, not music
    dB = 20 * np.log10(np.maximum(S, 1e-9)); fm = dB.max(1)
    ref = np.array([max(fm[max(0, k - 90):k + 1].max(), fm[max(0, k - 450):k + 1].max() - 14) for k in range(n_)])
    dB -= ref[:, None]          # auto gain: loudest of the last 3 s, but never more than 14 dB above the last 15 s
    bdB = 20 * np.log10(np.maximum(BAND, 1e-9))
    np.savez_compressed(os.path.join(HERE, 'data', 'sh_spec.npz'), db=np.clip(dB, -80, 0).astype(np.float16), band=bdB.astype(np.float32), grid=GRID)
# gentle limiter + fade
mix /= np.max(np.abs(mix)) / 0.9
fade = int(3 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
wavfile.write('soundtrack.wav', SR, (mix * 32767).astype(np.int16))
json.dump(cues, open(os.path.join(HERE, 'data', 'cues.json'), 'w'), indent=1)
json.dump([[round(a, 4), round(b, 4), int(c), int(d), round(float(e), 2), TAGS.get((round(a, 4), int(c)), 0)] for a, b, c, d, e in sorted(EV)],
          open(os.path.join(HERE, 'data', 'events.json'), 'w'))   # the falling-notes keyboard draws these
print('ok', len(mix) / SR)

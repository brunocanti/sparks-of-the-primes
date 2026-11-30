"""Sonata dos Primos — I. Allegro con brio (C minor)
Material:
  Theme A  ("os inteiros")  : rising arpeggio = harmonic series 1,2,3,4,(5),6,7,8 in C minor
  Zeta motif                : first 8 zeta zeros, intervals above the 1st zero rounded to semitones
                              0,7,10,13,15,17,18,19  -> C G Bb Db Eb F Gb G  (a 7b9 arpeggio + chromatic climb)
  Theme B                   : lyrical version of the zeta motif (Eb major / C major in recap)
  Closing                   : chord attacks spaced 2,3,5,7,11 eighths (prime rhythm)
  Development               : true microtonal zeta zeros (pitch bend), Collier-style
  Coda                      : pings placed at log(p) for primes 2..59
"""
import math, copy
import mido
from music21 import stream, note, chord, meter, key, tempo, dynamics, clef, pitch, interval, layout, metadata, instrument, expressions

def P(s):
    s = s.strip()
    return s[0] + s[1:].replace('b', '-')

# ---- event helpers: each event = dict(p=[names], d=dur, v=vel, c=[cents])
def n(names, d, v=None, cents=None):
    ps = [P(x) for x in names.split()] if names else []
    return dict(p=ps, d=d, v=v, c=cents or [0]*len(ps))
R = lambda d: n('', d)

def line(spec):  # "C4:.5 G4:.5 ..." single-note line
    out = []
    for tok in spec.split():
        nm, d = tok.split(':')
        out.append(n('' if nm == 'r' else nm, float(d)))
    return out

def octs(root, d):  # eighth-note octaves on root
    r = pitch.Pitch(P(root)); up = r.transpose(12)
    return [n(f"{r.nameWithOctave.replace('-','b')} {up.nameWithOctave.replace('-','b')}", .5) for _ in range(int(d*2))]

def trem(a, b, d):
    return [n(a if i % 2 == 0 else b, .5) for i in range(int(d*2))]

def alb(b, m, t, d):  # Alberti: b t m t
    seq = [b, t, m, t]
    return [n(seq[i % 4], .5) for i in range(int(d*2))]

def blk(names, d):
    return [n(names, d)]

def T(evs, semis_interval):
    out = []
    iv = interval.Interval(semis_interval)
    for e in evs:
        e2 = copy.deepcopy(e)
        e2['p'] = [pitch.Pitch(x).transpose(iv).nameWithOctave for x in e['p']]
        out.append(e2)
    return out

# ================= THEME A (C minor) =================
A1 = (line('C4:.5 G4:.5 C5:.5 Eb5:.5 G5:.5 Bb5:.5 C6:1'), octs('C2', 4))
A2 = ([n('F4 Ab4 C5', 1.5), n('F4 G4 B4 D5', 1.5), n('Eb4 G4 C5', 1)],
      [n('F2 F3', 1.5), n('G2 G3', 1.5), n('C2 C3', 1)])
A3 = (line('G5:.5 F5:.5 Eb5:.5 D5:.5 C5:.5 B4:.5 C5:1'), octs('C2', 2) + octs('G1', 1) + octs('C2', 1))
A4 = ([n('Ab4 C5 F5', 1.5), n('F4 Ab4 B4 D5', 1.5), n('G4 B4 D5', 1)],
      [n('F2 F3', 1.5), n('G2 G3', 1.5), n('G1 G2', 1)])
themeA = [A1, A2, A3, A4, A1, A2, A3, A2]

# ================= TRANSITION (to Eb) =================
T1 = (line('Bb3:.5 F4:.5 Ab4:.5 Cb5:.5 Db5:.5 Eb5:.5 E5:.5 F5:.5'), trem('Bb1', 'Bb2', 4))
T2 = (line('Ab5:1 F5:1 D5:1 Bb4:1'), trem('Bb1', 'Bb2', 4))
T4 = ([n('D4 F4 Bb4', 2), R(2)], [n('Bb1 Bb2', 2), R(2)])
trans = [T1, T2, T1, T4]

# ================= THEME B (Eb major) =================
B = [
    (line('Eb4:2 Bb4:1 Db5:1'), alb('Eb2', 'G2', 'Bb2', 2) + alb('Eb2', 'G2', 'Db3', 2)),
    (line('Fb5:1.5 Eb5:.5 Db5:1 C5:1'), alb('Ab2', 'C3', 'Eb3', 4)),
    (line('Bb4:2 Ab4:1 G4:1'), alb('Eb2', 'G2', 'Bb2', 2) + alb('Bb2', 'D3', 'Ab3', 2)),
    (line('F4:2 Bb4:1 Eb5:1'), alb('Bb2', 'D3', 'Ab3', 4)),
    (line('Gb5:1 Ab5:1 A5:1 Bb5:1'), [n('Eb3 Gb3 Bb3', 1), n('Ab2 C3 Eb3', 1), n('F2 A2 Eb3', 1), n('Bb2 D3 F3', 1)]),
    (line('C6:2 Bb5:1 G5:1'), alb('Ab2', 'C3', 'Eb3', 2) + alb('Bb2', 'Eb3', 'G3', 2)),
    (line('Ab5:1 F5:1 D5:1 Bb4:1'), alb('Bb2', 'D3', 'Ab3', 4)),
    ([n('Eb5', 2), R(2)], [n('Eb2 Bb2 G3', 2), R(2)]),
]

# ================= CLOSING: prime rhythm 2,3,5,7,11 eighths =================
gaps = [2, 3, 5, 7, 11, 4]
rh_ch = ['Eb4 G4 Bb4 Eb5', 'Eb4 Ab4 C5 Eb5', 'D4 F4 Ab4 Bb4', 'Eb4 G4 Bb4 Eb5', 'D4 F4 Ab4 Bb4', 'G4 Bb4 Eb5']
lh_rt = ['Eb2', 'Ab1', 'Bb1', 'Eb2', 'Bb1', 'Eb2']
closing_rh = [n(c, g/2) for c, g in zip(rh_ch, gaps)]
closing_lh = sum([octs(r, g/2) for r, g in zip(lh_rt, gaps)], [])

# ================= DEVELOPMENT =================
D1 = (line('F3:.5 C4:.5 F4:.5 Ab4:.5 C5:.5 Eb5:.5 F5:1'), octs('F1', 4))
D2 = ([n('Bb3 Db4 F4', 1.5), n('Bb3 C4 E4 G4', 1.5), n('Ab3 C4 F4', 1)],
      [n('Bb1 Bb2', 1.5), n('C2 C3', 1.5), n('F1 F2', 1)])
D3 = (line('Db4:.5 Ab4:.5 Db5:.5 F5:.5 Ab5:.5 Cb6:.5 Db6:1'), octs('Db2', 4))
D4 = ([n('Gb4 Bb4 Db5', 1.5), n('Gb4 Ab4 C5 Eb5', 1.5), n('F4 Ab4 Db5', 1)],
      [n('Gb2 Gb3', 1.5), n('Ab2 Ab3', 1.5), n('Db2 Db3', 1)])
# microtonal zeta: first zero = C4, exact cents
zeta_cents = [0, 687, 988, 1327, 1464, 1693, 1840, 1939]
micro = []
for c in zeta_cents:
    semi = round(c / 100); off = c - semi*100
    pn = pitch.Pitch('C4').transpose(semi).nameWithOctave
    micro.append(dict(p=[pn], d=2, v=None, c=[off]))
D58 = (micro, [n('C2 G2', 4) for _ in range(4)])
D9 = (line('G3:.5 D4:.5 F4:.5 Ab4:.5 Bb4:.5 C5:.5 Db5:.5 D5:.5'), trem('G1', 'G2', 4))
D10 = (line('G4:.5 D5:.5 F5:.5 Ab5:.5 Bb5:.5 C6:.5 Db6:.5 D6:.5'), trem('G1', 'G2', 4))
D11 = ([n('B4 D5 F5 Ab5', .5) for _ in range(8)], octs('G1', 4))
D12 = ([n('G4 B4 D5 F5', 2), R(2)], [n('G1 G2', 2), R(2)])

# ================= RECAP =================
Tr1 = (line('G3:.5 D4:.5 F4:.5 Ab4:.5 Bb4:.5 C5:.5 Db5:.5 D5:.5'), trem('G1', 'G2', 4))
Tr2 = (line('F5:1 D5:1 B4:1 G4:1'), trem('G1', 'G2', 4))
Tr4 = ([n('B3 D4 G4', 2), R(2)], [n('G1 G2', 2), R(2)])
B_C = [(T(r, 'm-3'), T(l, 'm-3')) for r, l in B]
cl_rh_C = T(closing_rh, 'm-3'); cl_lh_C = T(closing_lh, 'm-3')

# ================= CODA: pings at log p =================
primes = [p for p in range(2, 60) if all(p % q for q in range(2, int(p**.5)+1))]
span = 16.0
on = [round(span * (math.log(p) - math.log(2)) / (math.log(61) - math.log(2)) * 4) / 4 for p in primes]
for i in range(1, len(on)):
    if on[i] <= on[i-1]: on[i] = on[i-1] + .25
ping_p = ['C5', 'G5', 'Bb5', 'Db6', 'Eb6', 'F6', 'Gb6', 'G6']
coda_rh = []
for i, t0 in enumerate(on):
    t1 = on[i+1] if i+1 < len(on) else span
    coda_rh.append(n(ping_p[i % 8] if i < 8 else pitch.Pitch(P(ping_p[i % 8])).transpose(-12).nameWithOctave.replace('-', 'b'), t1 - t0))
coda_lh = [n('C2 G2', 4) for _ in range(4)]
Cd7 = ([n('G4 B4 D5 F5', 1), R(1), n('C4 Eb4 G4 C5', 1), R(1)], [n('G1 G2', 1), R(1), n('C1 C2', 1), R(1)])
Cd8 = ([n('C4 Eb4 G4 C5', 4)], [n('C1 C2', 4)])

# ================= ASSEMBLY with sections (dyn, vel, tempo) =================
sections = []
def sec(name, bars_or_pair, dyn, vel, bpm=None, pedal=None, label=None):
    if isinstance(bars_or_pair, tuple):
        rh, lh = bars_or_pair
    else:
        rh = sum([b[0] for b in bars_or_pair], []); lh = sum([b[1] for b in bars_or_pair], [])
    assert abs(sum(e['d'] for e in rh) - sum(e['d'] for e in lh)) < 1e-9, name
    sections.append(dict(name=name, rh=rh, lh=lh, dyn=dyn, vel=vel, bpm=bpm, pedal=pedal, label=label))

sec('A', themeA, 'f', 96, bpm=132, label='Allegro con brio — I. os inteiros')
sec('Tr', trans, 'mf', 80, label='transição: motivo zeta')
sec('B', B, 'p', 58, pedal='half', label='dolce — tema dos zeros')
sec('Cl', (closing_rh, closing_lh), 'f', 92, label='ritmo primo 2·3·5·7·11')
sec('D1', [D1, D2, D3, D4], 'f', 96, label='Desenvolvimento')
sec('Dm', [D58], 'pp', 40, bpm=66, pedal='all', label='Adagio misterioso — zeros verdadeiros (microtonal)')
sec('D2', [D9, D10, D11, D12], 'mf', 88, bpm=132, label='a tempo, crescendo')
sec('A', themeA, 'ff', 104, label='Recapitulação')
sec('Tr', [Tr1, Tr2, Tr1, Tr4], 'mf', 80)
sec('B', B_C, 'p', 58, pedal='half', label='dolce')
sec('Cl', (cl_rh_C, cl_lh_C), 'f', 92)
sec('Co', (coda_rh, coda_lh), 'pp', 44, bpm=72, pedal='all', label='Coda — os primos em log p')
sec('Fi', [A1, A2, Cd7, Cd8], 'ff', 110, bpm=132, label='Tempo I')

# ================= MIDI (mido) =================
TPB = 480
mid = mido.MidiFile(ticks_per_beat=TPB)
abs_ev = []  # (tick, order, msg)
beat = 0.0
for s in sections:
    t0 = beat
    if s['bpm']:
        abs_ev.append((int(t0*TPB), 0, mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(s['bpm']))))
    for hand in ('rh', 'lh'):
        t = t0
        for e in s[hand]:
            v = s['vel'] - (8 if hand == 'lh' else 0)
            for pn, c in zip(e['p'], e['c']):
                m = pitch.Pitch(pn).midi
                ch = 0
                if c:
                    ch = 1 + zeta_cents.index(next(z for z in zeta_cents if round(z/100)*100 + c == z)) % 8
                    bend = int(round(c / 200 * 8191))
                    abs_ev.append((int(t*TPB), 1, mido.Message('pitchwheel', channel=ch, pitch=bend)))
                dur = e['d'] if s['pedal'] != 'all' else e['d']
                abs_ev.append((int(t*TPB), 3, mido.Message('note_on', channel=ch, note=m, velocity=max(1, min(127, v)))))
                abs_ev.append((int((t+dur)*TPB)-6, 2, mido.Message('note_off', channel=ch, note=m, velocity=0)))
            t += e['d']
    length = sum(e['d'] for e in s['rh'])
    # pedal
    if s['pedal'] == 'all':
        wins = [(t0, t0+length)]
    elif s['pedal'] == 'half':
        wins = [(t0+i, t0+i+2) for i in range(0, int(length), 2)]
    else:
        wins = []
    for a, b in wins:
        for ch in range(9):
            abs_ev.append((int(a*TPB)+10, 1, mido.Message('control_change', channel=ch, control=64, value=100)))
            abs_ev.append((int(b*TPB)-4, 1, mido.Message('control_change', channel=ch, control=64, value=0)))
    beat += length
abs_ev.append((int((beat+3)*TPB), 4, mido.MetaMessage('end_of_track')))
abs_ev.sort(key=lambda x: (x[0], x[1]))
tr = mido.MidiTrack(); mid.tracks.append(tr)
tr.append(mido.MetaMessage('track_name', name='Sonata dos Primos'))
for ch in range(9):
    tr.append(mido.Message('program_change', channel=ch, program=0))
    tr.append(mido.Message('control_change', channel=ch, control=91, value=40))  # reverb
last = 0
for tk, _, msg in abs_ev:
    tr.append(msg.copy(time=max(0, tk-last))); last = max(last, tk)
mid.save('sonata_dos_primos.mid')
print('beats', beat, 'bars', beat/4)

# ================= SCORE (music21) =================
sc = stream.Score()
sc.insert(0, metadata.Metadata(title='Sonata dos Primos', composer='a partir dos zeros de ζ(s)'))
sc.metadata.movementName = 'I. Allegro con brio'
rhp, lhp = stream.Part(), stream.Part()
rhp.insert(0, instrument.Piano()); lhp.insert(0, instrument.Piano())
rhp.append(clef.TrebleClef()); lhp.append(clef.BassClef())
for prt in (rhp, lhp):
    prt.append(meter.TimeSignature('4/4')); prt.append(key.Key('c'))
for s in sections:
    if s['bpm']:
        rhp.append(tempo.MetronomeMark(number=s['bpm']))
    if s['label']:
        rhp.append(expressions.TextExpression(s['label']))
    rhp.append(dynamics.Dynamic(s['dyn']))
    for hand, prt in (('rh', rhp), ('lh', lhp)):
        for e in s[hand]:
            if not e['p']:
                o = note.Rest(quarterLength=e['d'])
            elif len(e['p']) == 1:
                o = note.Note(e['p'][0], quarterLength=e['d'])
                if e['c'][0]:
                    o.pitch.microtone = e['c'][0]
                    o.lyric = f"{e['c'][0]:+d}¢".replace("-", "−")
            else:
                o = chord.Chord(e['p'], quarterLength=e['d'])
            prt.append(o)
sc.insert(0, rhp); sc.insert(0, lhp)
sc.insert(0, layout.StaffGroup([rhp, lhp], symbol='brace'))
sc = sc.makeNotation()
sc.write('musicxml', fp='sonata_dos_primos.musicxml')
print('ok')

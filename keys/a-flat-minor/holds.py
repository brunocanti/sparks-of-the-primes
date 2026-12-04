"""Reading time as rubato. Every caption gets ~14 characters a second + 0.5 s. Where a scene runs short of that,
its tempo eases slower around the caption (a smooth curve, like a pianist's ritardando and a tempo), never a stop.
Writes data/holds.json: per-scene tempo curves + the few bells. Reads the previous run's events.json / cues.json."""
import json, os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
CPS, BASE, FADE = 14.0, 0.5, 0.7
STEP, SIG, QUANT = 0.01, 2.0, 0.2          # curve step, smoothing (s) so tempo bends slowly, scene growth in 0.2 s
BELL_MIN, BELL_GAP = 1.4, 12.0

cues = json.load(open(os.path.join(HERE, 'data', 'cues.json')))
ev = json.load(open(os.path.join(HERE, 'data', 'events.json')))
PA_, PD_ = cues['pianist_span']; ZA_ = cues['zeta_span'][0]; SC5 = cues['s5_scale']
S5B = PA_ + PD_ + 2.0
src = open(os.path.join(HERE, 'scenes.py')).read()
SCN = {'S1': (0, 24, 0, 1), 'S2': (24, 26, 24, 1), 'S3P': (PA_, PD_, PA_, 1), 'S3': (50, 20, 50, 1),
       'S4': (70, 26, 70, 1), 'SZ': (ZA_, 23, ZA_, 1), 'S5': (96, 40, S5B, SC5), 'S6': (136, 40, 136, 1),
       'S7': (176, 24, 176, 1)}
VA_ = cues.get('var_span', [None])[0]
if VA_ is not None: SCN['SV'] = (VA_, cues['var_span'][1], VA_, 1)
RA_ = cues.get('rep_span', [None])[0]
if RA_ is not None: SCN['SR'] = (RA_, cues['rep_span'][1], RA_, 1)
IA_ = cues.get('inv_span', [None])[0]
if IA_ is not None: SCN['SI'] = (IA_, cues['inv_span'][1], IA_, 1)
HA_ = cues.get('rep1_span', [None])[0]
if HA_ is not None: SCN['SH'] = (HA_, cues['rep1_span'][1], HA_, 1)
ORDER = cues.get('order', ['S1', 'S2', 'S3P', 'S3', 'S4', 'SZ', 'S5', 'S6', 'S7'])
k_ = np.arange(-int(4 * SIG / STEP), int(4 * SIG / STEP) + 1) * STEP
KER = np.exp(-0.5 * (k_ / SIG) ** 2); KER /= KER.sum()
tempo, bells, report = [], [], []
for m in re.finditer(r'class (\w+)\(Timed\):(.*?)(?=\nclass |\Z)', src, re.S):
    name, body = m.group(1), m.group(2)
    if name not in SCN or name not in ORDER: continue
    st, ln, m0, sc = SCN[name]
    mix = lambda g: m0 + (g - st) * sc
    L = ln * sc; n = int(round(L / STEP)) + 1; mm = m0 + np.arange(n) * STEP
    caps = []
    for c in re.finditer(r'\("([^"]+)",\s*([^,]+),\s*([^)]+)\)', re.search(r'CAPS = \[(.*?)\]\n', body, re.S).group(1)):
        a, b = (eval(c.group(i), {'PA_': PA_, 'ZA_': ZA_, 'VA_': VA_, 'RA_': RA_, 'IA_': IA_, 'HA_': HA_, 'LONG_': 'SR' in ORDER}) for i in (2, 3))
        lo, hi = mix(a) + FADE / 2 * sc, mix(b) - FADE / 2 * sc   # half of each fade is readable
        caps.append((c.group(1), int((lo - m0) / STEP), int((hi - m0) / STEP), len(c.group(1)) / CPS + BASE))
    d = np.zeros(n); edge = np.ones(n); edge[:int(1.0 / STEP)] = np.linspace(0, 1, int(1.0 / STEP))
    if name != 'S7':                           # and is back a tempo 2.5 s before its end, so the pulse runs on unbroken
        k2 = int(2.5 / STEP); edge[-k2:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k2))
    for it in range(600):                      # raw demand d where a caption is short; the tempo is d smoothed
        ex = np.convolve(d, KER, 'same') * edge  # (scene start keeps its tempo: morphs and seams)
        short = 0
        for text, i0, i1, need in caps:
            have = (i1 - i0) * STEP + ex[i0:i1].sum() * STEP
            if have < need - 1e-3:
                d[i0:i1] += 0.3 * (need - have) / ((i1 - i0) * STEP); short += 1
        if not short: break
    E = ex.sum() * STEP
    if E < 1e-3: continue
    E2 = QUANT * np.ceil(E / QUANT - 1e-6); ex *= E2 / E          # whole 0.2 s per scene: frame-exact chunks
    tempo.append({'scene': name, 'm0': round(m0, 3), 'extra': [round(float(v), 5) for v in ex]})
    report.append((name, E2, 1 / (1 + ex.max())))
    for text, i0, i1, need in caps:          # bell candidates: the captions that got the most extra time
        gain = ex[i0:i1].sum() * STEP
        if gain >= BELL_MIN:
            j = i0 + int(np.argmax(ex[i0:i1])); h = m0 + j * STEP
            ring = [e for e in ev if st <= e[0] < st + ln and mix(e[0]) <= h < mix(e[0] + e[1])]
            top = max(ring, key=lambda e: e[2]) if ring else None
            bells.append({'film': ORDER.index(name) * 1000 + h, 'scene': name, 'at': round(h, 3), 'gain': gain,
                          'bell_midi': (top[2] % 12) + 96 if top else 99, 'bell_cents': round(top[4], 1) if top else 0.0})
keep, last = [], -1e9
for b in sorted(bells, key=lambda b: b['film']):
    if b['film'] - last >= BELL_GAP: keep.append(b); last = b['film']
for b in keep: b.pop('film'); b.pop('gain')
# pinned scenes keep an approved tempo even when their captions change (S4: the Bebung, approved 3 Dec 2026)
PIN = os.path.join(HERE, 'data', 'holds_pin.json')
if os.path.exists(PIN):
    pin = json.load(open(PIN)); ps = {e['scene'] for e in pin['tempo']}
    tempo = [e for e in tempo if e['scene'] not in ps] + pin['tempo']
    keep = sorted([b for b in keep if b['scene'] not in ps] + pin['bells'], key=lambda b: (ORDER.index(b['scene']), b['at']))
    report = [r for r in report if r[0] not in ps] + [(e['scene'], 0.01 * sum(e['extra']) * STEP / 0.01, 0) for e in pin['tempo']]
json.dump({'tempo': tempo, 'bells': keep}, open(os.path.join(HERE, 'data', 'holds.json'), 'w'))
for nm, e, slow in report:
    print(f"{nm:4} +{e:4.1f}s  slowest {100 * slow:3.0f}% speed")
print('total +%.1f s, %d bells' % (sum(r[1] for r in report), len(keep)))

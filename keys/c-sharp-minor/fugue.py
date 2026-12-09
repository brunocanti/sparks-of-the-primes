"""The mirror fugue: the toccata's theme and its inversion around E, in three voices (four at the end).

Time is in sixteenths (a beat is 4, a bar 16). The subject's rhythm is the primes drum's own: its first sixteen notes,
taken in pairs, share each beat as their gaps share it (3+1, 2+2, 1+3). The free voices are found by a search that
never lets a beat clash, never moves two voices in parallel fifths or octaves, and keeps each voice in its own range.
"""
import numpy as np

HM = [0, 2, 3, 5, 7, 8, 11]                       # C# harmonic minor, steps above C#
NM = [0, 2, 3, 5, 7, 8, 10]                       # C# natural minor = E major: the episode turns toward E
def deg(m, S=HM): return 7 * ((m - 1) // 12) + S.index((m - 1) % 12)
def mid(d, S=HM): return 1 + 12 * (d // 7) + S[d % 7]
def tr(ms, s, S=HM): return [mid(deg(m, S) + s, S) for m in ms]
PCS = lambda S: {(1 + x) % 12 for x in S}

ORDER = {'S': 0, 'A': 1, 'T': 2, 'B': 3, 'P3t': -1, 'P1t': 0, 'P2t': 1, 'Xu': 1.4, 'X': 1.5, 'Xd': 1.6, 'P2i': 2, 'P1i': 2.5, 'P3i': 4}
RANGE = {'S': (64, 86), 'A': (54, 76), 'T': (47, 67), 'B': (30, 56)}


def rhythm_from_gaps(g):
    """Pair i of the drum's gaps shares beat i: the first note takes round(4 a / (a + b)) sixteenths, at least 1, at most 3."""
    out = []
    for a, b in zip(g[::2], g[1::2]):
        k = int(min(3, max(1, round(4 * a / (a + b))))); out += [k, 4 - k]
    return out


def triplet_from_gaps(g):
    """The same reading in threes: pair i shares a beat of three triplet eighths as 2+1 or 1+2, as its gaps share it."""
    out = []
    for a, b in zip(g[::2], g[1::2]):
        k = 2 if a > b else 1; out += [k * 4 / 3, (3 - k) * 4 / 3]
    return out


class N:
    __slots__ = ('v', 't', 'd', 'm', 'role', 'ent', 'k')
    def __init__(s, v, t, d, m, role='free', ent=None, k=None): s.v, s.t, s.d, s.m, s.role, s.ent, s.k = v, t, d, m, role, ent, k
    def __repr__(s): return f'{s.v}{s.t:g}+{s.d:g}:{s.m}'


def cons(a, b, low):
    iv = abs(a - b) % 12
    if iv in (0, 3, 4, 7, 8, 9): return True
    return iv == 5 and min(a, b) != low


def sounding(ctx, t): return [n for n in ctx if n.t <= t < n.t + n.d]


def clash_at(ctx, t):
    """Dissonant pairs among the notes sounding at time t."""
    s = sounding(ctx, t)
    if len(s) < 2: return 0
    low = min(n.m for n in s)
    return sum(not cons(a.m, b.m, low) for i, a in enumerate(s) for b in s[i + 1:])


SEV = {1: 3, 11: 3, 2: 1, 10: 1, 6: 1.5, 5: .5}            # how much each dissonance hurts: seconds and sevenths most


def clash_w(ctx, t):
    s = [n.m for n in sounding(ctx, t) if n.role != 'ped']
    if len(s) < 2: return 0
    low = min(s)
    return sum(SEV.get(abs(a - b) % 12, 0) for i, a in enumerate(s) for b in s[i + 1:] if not cons(a, b, low))


def parallels(ctx):
    """Pairs of voices moving in parallel fifths or octaves between consecutive onsets of either."""
    by = {}
    for n in ctx: by.setdefault(n.v, []).append(n)
    for v in by: by[v].sort(key=lambda n: n.t)
    def at(v, t):
        for n in by[v]:
            if n.t <= t < n.t + n.d: return n
    bad = []
    vs = sorted(by)
    for i, a in enumerate(vs):
        for b in vs[i + 1:]:
            ts = sorted({n.t for n in by[a]} | {n.t for n in by[b]})
            for t0, t1 in zip(ts, ts[1:]):
                p, q, r, s = at(a, t0), at(a, t1), at(b, t0), at(b, t1)
                if None in (p, q, r, s) or p is q or r is s or p.m == q.m or r.m == s.m: continue
                if (p.m - r.m) % 12 in (0, 7) and (q.m - s.m) % 12 == (p.m - r.m) % 12 and (q.m - p.m) * (s.m - r.m) > 0:
                    bad.append((a, b, t0, t1))
    return bad


def gen(v, slots, ctx, scale=lambda t: PCS(HM), start=None, end=None, pivot=None, W=400, lo=None, hi=None):
    """The free voice v on the given (t, d) slots against ctx: a beam search. Hard rules: every beat consonant with all that
    sounds, no parallel fifths or octaves, no crossing, no leap over an octave, no tritone or augmented second in the line.
    Off-beat dissonances are allowed only as steps in and out."""
    lo = lo or RANGE[v][0]; hi = hi or RANGE[v][1]
    others = {}
    for n in ctx: others.setdefault(n.v, []).append(n)
    def at(w, t):
        for n in others[w]:
            if n.t <= t < n.t + n.d: return n
    onsets = sorted({n.t for n in ctx})
    pre = [n for n in ctx if n.v == v and abs(n.t + n.d - slots[0][0]) < 1e-6]   # the note this voice just sang, if any
    beam = [(0.0, [pre[0].m] if pre else [], False, 0)]   # cost, pitches, pending step-out flag, last motion
    slots = ([(slots[0][0] - pre[0].d, pre[0].d)] if pre else []) + list(slots); i0 = 1 if pre else 0
    for i, (t, d) in enumerate(slots):
        if i < i0: continue
        nxt = []
        over = [n for n in ctx if n.t < t + d and n.t + n.d > t and n.v != v]
        chk = [t] + [u for u in onsets if t < u < t + d]
        for m in range(lo, hi + 1):
            if m % 12 not in scale(t): continue
            if any((ORDER[n.v] < ORDER[v] and m > n.m) or (ORDER[n.v] > ORDER[v] and m < n.m) for n in over): continue
            hard = False; soft = 0.0; diss_on = False
            for u in chk:
                s = [n.m for n in sounding(ctx, u) if n.v != v and n.role != 'ped']   # over a pedal, anything goes
                if not s: continue
                low = min(s + [m]); bad = sum(not cons(m, x, low) for x in s)
                if not bad: continue
                if u % 4 == 0: hard = True; break
                if u == t: diss_on = True; soft += 2.0 if u % 2 else 3.0
                else: soft += 1.0
            if hard: continue
            for c, ms, flag, mot in beam:
                cost = c + soft
                if ms:
                    p = ms[-1]; iv = abs(m - p)
                    if iv > 12 or iv in (6, 10, 11) or (iv == 3 and {p % 12, m % 12} == {9, 0}): continue
                    if flag and not (0 < iv <= 2): continue
                    if diss_on and not (0 < iv <= 2): continue
                    piv = pivot is not None and (m % 12 == pivot or p % 12 == pivot)
                    if piv: cost += .4 * (iv > 2)
                    else: cost += {0: 3.0, 1: 0, 2: 0, 3: .8, 4: 1.0, 5: 2.0, 7: 2.6, 8: 3.5, 9: 3.5, 12: 3.0}.get(iv, 9)
                    if abs(mot) > 4 and not piv and not (0 < iv <= 2 and (m - p) * mot < 0): cost += 2.0
                    bad = False                            # parallels against every other voice
                    for w in others:                       # the other voice just before this note, and with it
                        if w == v: continue
                        a, b = at(w, t - 1e-6), at(w, t)
                        if a is None or b is None or a is b or a.m == b.m or p == m: continue
                        if (p - a.m) % 12 in (0, 7) and (m - b.m) % 12 == (p - a.m) % 12 and (m - p) * (b.m - a.m) > 0: bad = True; break
                    if bad: continue
                    nm = m - p
                else:
                    nm = 0
                    if start is not None: cost += .6 * abs(m - start)
                if pivot is not None and i % 2 == 1: cost += 0 if m % 12 == pivot else 1.6
                if end is not None and i == len(slots) - 1: cost += 0 if m % 12 == end % 12 else 8
                mm = (lo + hi) / 2; cost += .02 * abs(m - mm)
                nxt.append((cost, ms + [m], diss_on, nm))
        best = {}
        for c, ms, flag, mot in nxt:
            key = (ms[-1], flag, np.sign(mot) * (abs(mot) > 4), ms[-2] if len(ms) > 1 else None)
            if key not in best or c < best[key][0]: best[key] = (c, ms, flag, mot)
        beam = sorted(best.values(), key=lambda x: x[0])[:W]
        if not beam: raise RuntimeError(f'voice {v}: no note fits at t={t}')
    c, ms, _, _ = beam[0]
    return [N(v, t, d, m) for (t, d), m in list(zip(slots, ms))[i0:]]


def even(t0, t1, step): return [(t, step) for t in np.arange(t0, t1, step)]


def entry(v, kind, t, ms, R, ent, scale=1.0):
    out, u = [], t
    for k, (m, d) in enumerate(zip(ms, R)):
        out.append(N(v, u, d * scale, m, kind, ent, k)); u += d * scale
    return out


def fit(v, base, ctx, t, R, scale, shifts, S=HM):
    """The diatonic shift (and octave) of an entry that fits v's range and clashes least with ctx on the beats."""
    lo, hi = RANGE[v]; best = None
    for s in shifts:
        for o in (-24, -12, 0, 12, 24):
            ms = [x + o for x in tr(base, s, S)]
            if min(ms) < lo or max(ms) > hi: continue
            e = entry(v, 'x', t, ms, R, None, scale)
            over = [n for n in ctx if n.v != v]
            cross = sum(1 for a in e for n in over if n.t < a.t + a.d and n.t + n.d > a.t and
                        ((ORDER[n.v] < ORDER[v] and a.m > n.m) or (ORDER[n.v] > ORDER[v] and a.m < n.m)))
            beats = sorted({a.t for a in e if a.t % 2 == 0})
            cl = sum(clash_w(ctx + e, u) for u in beats)
            pa = len([p for p in parallels([n for n in ctx + e if n.role not in ('ped', 'arp', 'end') and n.t + n.d > t - 4]) if v in p[:2]])
            sc = 10 * cross + 3 * cl + 10 * pa + .5 * abs(s) + .01 * abs(np.mean(ms) - np.mean(RANGE[v]))
            if best is None or sc < best[0]: best = (sc, ms, s)
    return best


EP, ST, TH, MV, PD, FN, END = 96, 128, 184, 248, 440, 472, 504   # episode, stretto, theta, many voices, pedal, end, last chord


def ornament(ns, up, kind='prall'):
    """Bach's ornaments, mirrored: the subject turns to the note above (Pralltriller), the mirror to the note below (Mordent).
    'prall' on every note of three sixteenths or more; 'trill' on the last note, all through it."""
    out, sgn = [], 1 if up else -1
    for i, n in enumerate(ns):
        nb = tr([n.m], sgn)[0]
        if kind == 'prall' and n.d >= 3 - 1e-6:
            q = .5
            out += [N(n.v, n.t, q, n.m, n.role, n.ent, n.k), N(n.v, n.t + q, q, nb, n.role, n.ent, -1),
                    N(n.v, n.t + 2 * q, n.d - 2 * q, n.m, n.role, n.ent, -1)]
        elif kind == 'trill' and i == len(ns) - 1:
            q = .5; c = int(round(n.d / q))
            out += [N(n.v, n.t + j * q, q, n.m if j % 2 == 0 or j == c - 1 else nb, n.role, n.ent, n.k if j == 0 else -1) for j in range(c)]
        else: out.append(n)
    return out


def pair(THEME, INV, t, k, R, scale, ent, s, tag, orn=None, adj={}):
    """A mirror pair: the subject k octaves above E, its inversion k below, shifted s steps and -s steps, so the two
    stay mirror images around E4 note for note. Ornaments mirror too: the subject turns up, the mirror down.
    adj bends note i of the subject by adj[i] steps and its twin the other way, so the mirror stays exact."""
    a = entry('P%dt' % tag, 'T', t, [mid(deg(x) + s + adj.get(i, 0)) + 12 * k for i, x in enumerate(THEME)], R, ent, scale)
    b = entry('P%di' % tag, 'I', t, [mid(deg(x) - s - adj.get(i, 0)) - 12 * k for i, x in enumerate(INV)], R, ent + 1, scale)
    if orn: a, b = ornament(a, True, orn), ornament(b, False, orn)
    return a + b


# the chords of C# harmonic minor a beat may rest on: the seven triads, the dominant seventh, and the diminished seventh,
# which is its own mirror around E (D# and F#, B# and A), the rim's chord
CHORDS = [{mid(d + j) % 12 for j in (0, 2, 4)} for d in range(7)] + [{8, 0, 3, 6}, {0, 3, 6, 9}]


def out_of_chord(ms):
    """How many notes sounding together sit outside the chord that fits them best."""
    pc = [m % 12 for m in ms]
    return min(sum(p not in c for p in pc) for c in CHORDS) if len(pc) > 2 else 0


def cost(F, t0, t1, tags):
    """How badly the notes between t0 and t1 sound: clashes at every onset, twice on the beat, and parallels of tags."""
    G = [n for n in F if n.role not in ('ped', 'arp', 'end') and n.t <= t1 and n.t + n.d >= t0]   # the notes at both edges too: a parallel across them counts
    us = sorted({n.t for n in G if t0 <= n.t < t1})
    cl = sum(clash_w(G, u) * (.6 if u % 4 else .3) + (4 * out_of_chord([n.m for n in sounding(G, u)]) ** 2 if u % 2 == 0 else 0) for u in us)
    pa = len([p for p in parallels(G) if p[0][:2] in tags or p[1][:2] in tags])
    return cl + 40 * pa


def compose_many(THEME, INV, R, R3, zeros):
    """Many voices in the mirror, 3 -> 5 -> 7: pairs of subject and mirror, and one voice alone on the axis. A pair has
    a twin on each side of E; only E is its own mirror, so an odd count always has one voice on the axis.
    Pair 1 sings at the drum's speed with ornaments, then in triplets; pair 2 twice as slow in the middle; pair 3 twice
    as fast at the outer edges. The axis voice strikes E4 at the zeta silences, which crowd closer as they climb.
    Each pair's shift is chosen against all the others, round after round, until none wants to move."""
    # (time, octaves from E, rhythm, speed, pair, ornament, shifts allowed)
    SP = [(MV, 1, R, 1, 1, 'prall', (0,)), (MV + 32, 1, R, 1, 1, 'prall', (2, -2, 3, -3, 1, -1)),
          (MV + 64, 0, R, 2, 2, None, (0,)), (MV + 64, 1, R3, 1, 1, None, None), (MV + 96, 1, R3, 1, 1, None, None),
          (MV + 128, 0, R, 2, 2, 'trill', None), (MV + 128, 1, R, 1, 1, 'prall', None), (MV + 160, 1, R, 1, 1, 'prall', None)]
    SP += [(MV + 128 + 16 * j, 2, R, .5, 3, None, None) for j in range(4)]
    # the axis is a trio: E, and a pair of its own hugging it, one step up and the same step down, so the chord is its
    # own mirror: C# minor, the key itself, is symmetric around E. It strikes at zeta's silences; how far the pair opens
    # is how far the next silence is: a close silence, the close chord (C# E G#); a far one, the open chord (G# E C#).
    # The silences are fixed, so the trio comes first and the pairs fit around it.
    z = np.asarray(zeros[:44], float)                            # all 44 silences sound, each on its own sixteenth
    ts = [MV + int(round((g - z[0]) / (z[-1] - z[0]) * 188)) for g in z]
    assert len(set(ts)) == len(ts) == 44 and len(z) == 44       # so chord i is silence i, and its width is gap i
    gz = np.diff(z); gz = gz / np.convolve(gz, np.ones(9) / 9, 'same')   # each gap against its neighbours: the drum's own spacing
    qs = np.quantile(gz, [.25, .5, .75])
    AXT = []
    for i, (a, b) in enumerate(zip(ts, ts[1:] + [PD])):
        w = (2, 2, 5, 5)[int(np.searchsorted(qs, gz[min(i, len(gz) - 1)]))]
        d = min(8, b - a)
        e = min(2, d)                                            # E holds the axis; its pair is struck, like the drum
        AXT += [N('X', a, d, 64, 'ax', None, w), N('Xu', a, e, mid(deg(64) + w), 'ax', None, w), N('Xd', a, e, mid(deg(64) - w), 'ax', None, w)]
    ALL = (0, 1, -1, 2, -2, 3, -3, 4, -4)
    sh = [0] * len(SP); adj = [{} for _ in SP]
    def notes(i, s):
        t, k, R_, sc, tag, orn, _ = SP[i]
        ns = pair(THEME, INV, t, k, R_, sc, 100 + 2 * i, s, tag, orn, adj[i])
        return ns if max(n.m for n in ns) <= 94 and min(n.m for n in ns) >= 31 else None
    for rnd in range(4):
        moved = 0
        for i, (t, k, R_, sc, tag, orn, allow) in enumerate(SP):
            rest = AXT + [n for j in range(len(SP)) if j != i and (rnd or j < i) for n in notes(j, sh[j])]
            best = None
            for s in allow or ALL:
                ns = notes(i, s)
                if ns is None: continue
                c = cost(rest + ns, t, t + 32 * sc, ('P%d' % tag,)) + .5 * abs(s)
                if best is None or c < best[0]: best = (c, s)
            moved += best[1] != sh[i]; sh[i] = best[1]
        if rnd and not moved: break
    # then, as Bach bends a subject to fit, a note that still grinds steps aside, and its twin the other way: never
    # the head (first four notes), at most four notes a statement, and only where it sounds clearly better
    for rnd in range(3):
        for i, (t, k, R_, sc, tag, orn, _) in enumerate(SP):
            rest = AXT + [n for j in range(len(SP)) if j != i for n in notes(j, sh[j])]
            for q in range(4, 16):
                if len(adj[i]) >= 4 and q not in adj[i]: continue
                u0 = t + sum(R_[:q]) * sc; u1 = u0 + R_[q] * sc
                win = lambda: cost(rest + notes(i, sh[i]), u0 - 1, u1 + 1, ('P%d' % tag,))
                c0 = win(); old = adj[i].get(q, 0); best = (c0 - 1.5, old)
                for dlt in (-1, 1, 0):
                    adj[i][q] = dlt
                    if notes(i, sh[i]) is None: continue
                    c = win() + .7 * abs(dlt)
                    if c < best[0]: best = (c, dlt)
                adj[i][q] = best[1]
                if best[1] != old:                               # and never at the price of parallels anywhere else
                    full = lambda: len(parallels(rest + notes(i, sh[i])))
                    p1 = full(); adj[i][q] = old; p0 = full()
                    if p1 <= p0: adj[i][q] = best[1]
                if not adj[i][q]: del adj[i][q]
    F = [n for i in range(len(SP)) for n in notes(i, sh[i])]
    F += AXT
    return F, (sh, adj)


def compose(THEME, INV, R, R3=None, zeros=None):


    assert len(THEME) == len(INV) == len(R) == 16 and sum(R) == 32
    F = []; ent = 0
    def put(notes):
        F.extend(notes)
    # ---- exposition: subject (alto), answer = the mirror (soprano), subject again (bass) ----
    put(entry('A', 'T', 0, THEME, R, 0))
    put(entry('S', 'I', 32, [m + 12 for m in INV], R, 1))
    put(gen('A', even(32, 64, 2), F, pivot=1, start=61, end=1, hi=70))            # countersubject: bariolage on C#
    put(entry('B', 'T', 64, [m - 24 for m in THEME], R, 2))
    put(gen('S', even(64, 96, 2), F, start=78, pivot=8))  # the countersubject moves up, pivot G#
    put(gen('A', even(64, 96, 4), F, start=66))
    # ---- episode: the head goes down by steps, its mirror goes up: the two meet near the axis; the bass turns to E ----
    head, mhead = THEME[:4], INV[:4]
    for j in range(4):
        put(entry('S', 'T', 96 + 8 * j, [m + 12 for m in tr(head, -j, NM)], R[:4], 3 + j))
        put(entry('A', 'I', 96 + 8 * j, tr(mhead, j, NM), R[:4], 7 + j))
    put(gen('B', even(96, 128, 4), F, scale=lambda t: PCS(NM), start=44, end=4))
    # ---- stretto in the mirror: the subject and its inversion start together; the bass answers with the mirror ----
    put(entry('S', 'T', 128, [m + 12 for m in THEME], R, 11))
    put(entry('A', 'I', 128, INV, R, 12))
    put(gen('B', even(128, 152, 4), F, start=37, end=INV[0] - 12))
    put(entry('B', 'I', 152, [m - 12 for m in INV], R, 13))
    put(gen('S', even(160, 184, 2), F, start=73, pivot=8))
    put(gen('A', even(160, 184, 4), F, start=61))
    # ---- theta: the bass sings the mirror twice as slow, above it the theme runs twice as fast, four times ----
    put(entry('B', 'I', TH, [m - 12 for m in INV], R, 14, 2.0))
    e = 15
    for j, v in enumerate('SASA'):
        t = TH + 16 * j
        f = fit(v, THEME, F, t, R, .5, [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6])
        put(entry(v, 'T', t, f[1], R, e, .5)); e += 1
        o = 'A' if v == 'S' else 'S'
        put(gen(o, even(t, t + 16, 2), F, start=70 if o == 'S' else 63))
    # ---- many voices in the mirror: 3, 5, 7 ----
    if zeros is not None: F.extend(compose_many(THEME, INV, R, R3, zeros)[0])
    # ---- dominant pedal: the head climbs in stretto, subject and mirror by turns; then the rim's chord, and a held breath ----
    put([N('B', PD, 32, 32, 'ped'), N('B', PD, 32, 44, 'ped')])
    for j, (v, kind) in enumerate((('T', 'T'), ('A', 'I'), ('S', 'T'), ('T', 'I'), ('A', 'T'))):
        base = head if kind == 'T' else mhead
        f = fit(v, base, F, PD + 4 * j, R[:4], 1, [j - 1, j, j + 1, j - 2, j + 2])
        put(entry(v, kind, PD + 4 * j, f[1], R[:4], e, 1)); e += 1
    DIM7 = [m for m in range(48, 90) if m % 12 in (0, 3, 6, 9)]
    put([N('S', PD + 24 + 8 * i / 12, 8 - 8 * i / 12, m, 'arp') for i, m in enumerate(DIM7[:12])])
    # ---- the end: over the tonic, the subject and its mirror together, slowing; they land on C# and G# ----
    put([N('B', FN, 32, 25, 'ped'), N('B', FN, 32, 37, 'ped')])
    put(entry('S', 'T', FN, [m + 12 for m in THEME], R, e)); e += 1
    put(entry('A', 'I', FN, INV, R, e)); e += 1
    put(gen('T', even(FN, FN + 28, 4), F, start=56))
    put([N('T', FN + 28, 2, 48), N('T', FN + 30, 2, 49)])  # the leading tone B# rises to C#: under F# and D#, B# is the dominant
    FIN = [25, 37, 49, 56, 65, 68, 73, 77]                 # C# major: the third raised, as Bach ends in minor
    put([N('S', END, 16, m, 'end') for m in FIN])
    return sorted(F, key=lambda n: (n.t, -n.m)), e


def sec_map(fermata=1.3, rit=(FN + 16, END, .22, .40), PUL=.22):
    """Sixteenths to seconds: steady, a held breath at 272, and a slowing over the last bar."""
    a, b, p0, p1 = rit
    def sec(t):
        s = min(t, a) * PUL + (fermata if t > FN else 0)
        if t > a:
            u = min(t, b) - a; s += p0 * u + (p1 - p0) * u * u / (2 * (b - a))
        if t > b: s += (t - b) * p1
        return s
    return sec


def report(F):
    beats = sorted({n.t for n in F if n.t % 4 == 0 and n.role not in ('arp', 'end')})
    cl = [(u, clash_at([n for n in F if n.role not in ('arp', 'end', 'ped', 'ax')], u)) for u in beats]
    return [c for c in cl if c[1]], parallels([n for n in F if n.role not in ('ped', 'arp', 'end', 'ax')])


if __name__ == '__main__':
    import sys
    THEME = [68, 64, 66, 68, 66, 69, 69, 68, 72, 68, 69, 72, 73, 69, 66, 61]
    INV = [mid(2 * deg(64) - deg(m)) for m in THEME]
    R = [3, 1, 2, 2, 2, 2, 3, 1, 1, 3, 3, 1, 2, 2, 2, 2]
    import json, os
    Z = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'a-flat-minor', 'data', 'zeros.json')))
    R3 = [x * 4 / 3 for x in (2, 1, 2, 1, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1, 1, 2)]   # the drum, GP[60:76]
    F, e = compose(THEME, INV, R, R3, Z)
    cl, par = report(F)
    print(len(F), 'notes;', 'beat clashes', cl, 'parallels', par)
    NAMES = ['C', 'C#', 'D', 'D#', 'E', 'E#', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    for bar in range(int(sys.argv[1]) if len(sys.argv) > 1 else 0, 33):
        row = [f'{bar:2d}']
        for v in (['P3t', 'P1t', 'P2t', 'X', 'P2i', 'P1i', 'P3i'] if 15 <= bar < 27 else 'SATB'):
            ns = [n for n in F if n.v == v and bar * 16 <= n.t < bar * 16 + 16]
            row.append(v + ' ' + ' '.join(f'{NAMES[n.m % 12]}{n.m // 12 - 1}' for n in ns))
        print(' | '.join(row))

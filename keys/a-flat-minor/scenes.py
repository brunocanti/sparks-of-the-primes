import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
import numpy as np
from manim import *

_PREVIEW = os.environ.get('PREVIEW') == '1'   # set by `render.sh preview`
_UHD = os.environ.get('UHD') == '1'           # set by render4k.sh: the published 4K film
config.pixel_width = 854 if _PREVIEW else (3840 if _UHD else 1920)
config.pixel_height = 480 if _PREVIEW else (2160 if _UHD else 1080)
config.frame_rate = 30
config.background_color = "#0a0d13"
# a thin strip on top for the credits (as in C♯ minor): the camera sees 0.4 more above, so the picture shrinks ~5%
# and the keyboard stays on the bottom edge, full width
STRIP = 0.4
config.frame_height = 8.0 + STRIP
config.frame_width = config.frame_height * 16 / 9
FRAME_C = np.array([0.0, STRIP / 2, 0.0])

INK = "#e9e3d3"
DIM = "#8a8577"
GOLD = "#d9a441"
BLUE = "#7fb0dd"
RED = "#d4506a"     # was #e0705c: lighter green, deeper red, so 5 and 7 stay apart for colour-blind eyes
GREEN = "#a8d88e"
def _pick_font():
    try:
        import manimpango
        have = set(manimpango.list_fonts())
        for f in ("Linux Libertine O", "Linux Libertine"):
            if f in have:
                return f
    except Exception:
        pass
    return "Linux Libertine O"
FONT = _pick_font()
CUES = json.load(open(os.path.join(HERE, 'data', 'cues.json')))
import timewarp
WARP = timewarp.Warp(timewarp.load().get('tempo', []))   # fermatas: the same slowed clock the soundtrack uses
def _load_zeros():
    p = os.path.join(HERE, 'data', 'zeros.npy')
    if os.path.exists(p):
        return np.load(p)
    return np.array(json.load(open(os.path.join(HERE, 'data', 'zeros.json'))))
ZEROS = _load_zeros()
def NOTE_OF(n):
    names = ['A♭', 'A', 'B♭', 'B', 'C', 'D♭', 'D', 'E♭', 'E', 'F', 'G♭', 'G']
    c = 1200 * math.log2(n) % 1200
    k = int(round(c / 100)) % 12
    dev = int(round(c - round(c / 100) * 100))
    return names[k] + (f" {dev:+d}¢".replace('-', '−') if abs(dev) >= 3 else '')


def UNDER_OF(p, root=99):
    """Name of the undertone root/p (root = Eb7): the note prime p sings in S5."""
    names = ['C', 'D♭', 'D', 'E♭', 'E', 'F', 'G♭', 'G', 'A♭', 'A', 'B♭', 'C♭']
    x = root - 12 * math.log2(p); m = round(x); dev = int(round(100 * (x - m)))
    return names[m % 12] + (f" {dev:+d}¢".replace('-', '−') if abs(dev) >= 3 else '')


PCOL = {1: GOLD, 2: GOLD, 3: BLUE, 5: GREEN, 7: RED}   # 1: a note sounded by a zero of zeta


def smooth01(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def window(t, a, b, f=0.7):
    if t < a or t > b:
        return 0.0
    return smooth01(min((t - a) / f, (b - t) / f, 1.0))




# ---------------------------------------------------------------- the keyboard under every scene
# Every note the score plays falls onto an 88-key piano at the bottom; a note tuned off the keys
# (a pure third −14¢, the natural seventh −31¢) lands between them, where the piano has no key.
EVENTS = json.load(open(os.path.join(HERE, 'data', 'events.json'))) if os.path.exists(os.path.join(HERE, 'data', 'events.json')) else []
EV_START = np.array([e[0] for e in EVENTS]) if EVENTS else np.zeros(0)
KB_Y0, KB_H = -4.0, 0.5                 # keyboard band (bottom of frame)
KB_TOP = KB_Y0 + KB_H
FALL_V, FALL_LEAD = 2.2, 3.6             # units / s, seconds of look-ahead
_BLACK = {1, 3, 6, 8, 10}
def _kb_layout():
    whites = [m for m in range(21, 109) if m % 12 not in _BLACK]
    w = config.frame_width / len(whites)
    cx = {}
    for i, m in enumerate(whites):
        cx[m] = -config.frame_width / 2 + w * (i + 0.5)
    for m in range(21, 109):
        if m % 12 in _BLACK:
            cx[m] = (cx[m - 1] + cx[m + 1]) / 2
    return whites, w, cx
KB_WHITES, KB_W, KB_CX = _kb_layout()
def kb_x(p):                              # p = midi + cents/100, may sit between keys
    lo = int(math.floor(p)); fr = p - lo
    lo = min(max(lo, 21), 108); hi = min(lo + 1, 108)
    return KB_CX[lo] + (KB_CX[hi] - KB_CX[lo]) * fr

def keyboard_static():
    g = VGroup()
    for m in KB_WHITES:
        g.add(Rectangle(width=KB_W * 0.92, height=KB_H, stroke_width=0)
              .set_fill('#272c35', opacity=1).move_to([KB_CX[m], KB_Y0 + KB_H / 2, 0]))
    for m in range(21, 109):
        if m % 12 in _BLACK:
            g.add(Rectangle(width=KB_W * 0.6, height=KB_H * 0.6, stroke_width=0)
                  .set_fill('#07090c', opacity=1).move_to([KB_CX[m], KB_Y0 + KB_H * 0.7, 0]))
    g.add(Line([-config.frame_width / 2, KB_TOP, 0], [config.frame_width / 2, KB_TOP, 0], color=GOLD, stroke_width=1).set_stroke(opacity=0.35))
    return g

def ring(age, mi):
    """How much of a struck piano note is still heard: it fades by itself, low strings slowly, high ones fast."""
    if age <= 0: return 1.0
    tau = min(5.0, max(0.7, 2.6 * 2 ** (-(mi - 48) / 24)))
    return math.exp(-age / tau)

FALL_GAP = 0.05      # a breath between two notes on one key, so repeated notes read as separate bars
FALL_H = 4.5         # the bars fade out this high above the keys


def falling(t, op):
    """Each note is one rounded bar that brightens smoothly as it nears its key (one gradient, no slices),
    with a bright leading edge while it is still falling. Colour = the prime the note comes from."""
    g = VGroup()
    if op <= 0.01 or not EVENTS:
        return g
    i0 = int(np.searchsorted(EV_START, t - 12.0))
    i1 = int(np.searchsorted(EV_START, t + FALL_LEAD))
    for a, d, mi, v, c, p in EVENTS[i0:i1]:
        if a + d < t:
            continue
        yb = max(KB_TOP + (a - t) * FALL_V, KB_TOP)
        top = min(KB_TOP + (a + d - t) * FALL_V - FALL_GAP, KB_TOP + FALL_H)
        if top <= yb + 0.02:
            continue
        x = kb_x(mi + c / 100)
        wd = KB_W * (0.55 if mi % 12 in _BLACK else 0.7)
        col = PCOL.get(p, INK) if p else INK
        amp = op * (2.4 if p else 0.8) * (0.6 + v / 160) * ring(t - a, mi)
        lvl = lambda y: min(0.9, amp * (0.04 + 0.2 * (1 - (y - KB_TOP) / FALL_H) ** 2))
        ob, om, ot = lvl(yb), lvl((yb + top) / 2), lvl(top)
        if ob < 0.004:
            continue
        h = top - yb
        bar = RoundedRectangle(width=wd, height=h, corner_radius=min(wd * 0.3, h / 2), stroke_width=0)
        bar.set_fill([col, col, col], opacity=[ot, om, ob]).set_sheen_direction(DOWN)
        g.add(bar.move_to([x, (yb + top) / 2, 0]))
        if yb > KB_TOP + 0.01:                       # still falling: its front edge catches the light
            g.add(RoundedRectangle(width=wd * 0.92, height=0.035, corner_radius=0.0175, stroke_width=0)
                  .set_fill(interpolate_color(ManimColor(col), WHITE, 0.2), opacity=min(0.9, ob * 1.7))
                  .move_to([x, yb + 0.02, 0]))
    return g

def pressed(t, op):
    g = VGroup()
    if op <= 0.01 or not EVENTS:
        return g
    i0 = int(np.searchsorted(EV_START, t - 12.0))
    i1 = int(np.searchsorted(EV_START, t))
    for a, d, mi, v, c, p in EVENTS[i0:i1]:
        if not (a <= t < a + d + 0.15):
            continue
        k = (math.exp(-(t - a) * 2.0) * 0.7 + 0.3) * ring(t - a, mi)
        x = kb_x(mi + c / 100)
        blk = mi % 12 in _BLACK
        col = PCOL.get(p, INK) if p else INK
        g.add(Rectangle(width=KB_W * (0.6 if blk else 0.9), height=KB_H * (0.6 if blk else 1.0), stroke_width=0)
              .set_fill(col, opacity=min(1.0, op * k * (0.25 + v / 200) * (1.8 if p else 0.7)))
              .move_to([x, KB_Y0 + (KB_H * 0.7 if blk else KB_H / 2), 0]))
        if p > 1 and t - a < 1.6:                     # the prime's number floats up off its key (1 = a zeta zero: no number)
            u = (t - a) / 1.6
            g.add(Text(str(p), font=FONT, font_size=18, color=col)
                  .move_to([x, KB_TOP + 0.22 + 0.5 * u, 0]).set_opacity(op * (1 - u) * 0.9))
    return g

def redraw(f):
    """like always_redraw, but swaps the children each frame (become() mis-aligns groups whose size changes)"""
    m = VGroup()
    def u(mm):
        mm.remove(*mm.submobjects)
        mm.add(f())
    m.add_updater(u)
    return m

def shape_pts(spec, n=97):
    # a shape as n points, so any two shapes morph point by point: a circle starts at its top and runs clockwise,
    # so a circle becoming a line unrolls from the top
    kind = spec[0]
    if kind == 'circle':
        c, r = np.array(spec[1], dtype=float), spec[2]
        th = math.pi / 2 - 2 * math.pi * np.linspace(0, 1, n)
        return np.c_[c[0] + r * np.cos(th), c[1] + r * np.sin(th), np.zeros(n)]
    p0, p1 = np.array(spec[1], dtype=float), np.array(spec[2], dtype=float)
    return p0 + np.linspace(0, 1, n)[:, None] * (p1 - p0)


# the thin strip on top (as in C♯ minor): left, whose ideas this part is after; right, the movement's name
SECTIONS = {'S1': ("Prelude", "Pythagoras"),
            'S2': ("Theme", "Pythagoras  ·  Euler"),
            'SH': ("Da capo", "Fourier  ·  Helmholtz"),
            'S3P': ("Circle of fifths", "Zhu Zaiyu  ·  Stevin"),
            'S3': ("Interlude: the gap", "Pythagoras  ·  Euler"),
            'S4': ("Recitativo", "Riemann  ·  after Beethoven, Op. 110"),
            'SZ': ("Interlude: the zeros", "Riemann"),
            'S5': ("Arioso dolente", "Riemann  ·  von Mangoldt  ·  after Beethoven, Op. 110"),
            'SR': ("Arioso, ermattet", "Riemann  ·  von Mangoldt  ·  after Beethoven, Op. 110"),
            'SV': ("Variations on the sieve", "Eratosthenes  ·  after Beethoven, Op. 111"),
            'SI': ("Fugue, inverted", "Möbius  ·  Mertens  ·  Littlewood  ·  Landau  ·  Odlyzko, te Riele  ·  after Beethoven, Op. 110"),
            'S6': ("Fugue, the right way up", "Jacobi  ·  Riemann  ·  Alpöge  ·  after Beethoven, Op. 110 and 111"),
            'S7': ("Coda", "Riemann  ·  after Beethoven, Op. 111")}
SFONT = "Avenir Next"   # the series' frame font (strip and captions), the same as C♯ minor
CAP_W = 47              # a caption: at most 2 lines of 47 characters


def cap_lines(text):
    """Split a caption into at most two lines of CAP_W characters, as even as possible."""
    if len(text) <= CAP_W:
        return [text]
    ws = text.split(' '); best = None
    for i in range(1, len(ws)):
        l1, l2 = ' '.join(ws[:i]), ' '.join(ws[i:])
        if len(l1) <= CAP_W and len(l2) <= CAP_W:
            d = abs(len(l1) - len(l2))
            if best is None or d < best[0]:
                best = (d, [l1, l2])
    assert best, f"caption longer than 2 lines of {CAP_W}: {text}"
    return best[1]


BELLS = timewarp.load().get('bells', [])   # the bell on the long fermatas (soundtrack.py), seen as a gold dot
BELL_SPOT = {'S3': (-6.3, 2.9), 'S4': (-5.2, 2.2), 'SZ': (-4.0, 2.4), 'SR': (5.6, -0.4)}   # where a scene's picture leaves no room at random


class Timed(Scene):
    START = 0.0
    DUR = 10.0
    CAPS = []
    PROG = None  # (text, pos, a, b): small italic programme note, e.g. which movement we are in
    HAND_OUT = None  # (p0, p1): gold segment kept on top of the end veil
    HAND_IN = None   # (p0, p1, q0, q1): the previous scene's segment glides to where this scene begins
    MORPH_OUT = None  # shape spec kept on top of the end veil: ('circle', c, r) or ('line', p0, p1)
    MORPH_IN = None   # (from_spec, to_spec): the previous scene's shape becomes this scene's first shape
    MORPH_HOLD = 0.0  # seconds the arrived shape stays before the scene's own drawing takes over
    LAST = False     # the last scene ends on the title, no veil
    NO_VEIL = False  # the scene runs straight into the next one (its own picture fades; the music goes on)
    FALL = True      # falling notes above the keys
    FALL_GAIN = 1.0  # how bright they fall (SH has only three notes, so it lifts them)
    SC = 1.0         # real seconds per authored second (S5 plays slower than authored)

    def get_moving_and_static_mobjects(self, animations):
        # every visual here is redrawn each frame; hand the renderer top-level mobjects only, so it re-reads
        # their (changing) families every frame instead of a stale flat list frozen when wait() began
        return list(self.mobjects) + [m for m in self.foreground_mobjects if m not in self.mobjects], []

    def construct(self):
        # Optional chunking (render.sh): render only [CHUNK_OFF, CHUNK_OFF + CHUNK_DUR) of this scene.
        # Safe because every visual is a pure function of global time G().
        off = float(os.environ.get('CHUNK_OFF', 0))
        name = type(self).__name__
        self.camera.frame_center = FRAME_C
        self.M0 = CUES['mix0'][name]; self.W0 = WARP.W(self.M0)
        self.RDUR = CUES['scene_real'][name]         # real seconds, fermatas included
        dur = float(os.environ.get('CHUNK_DUR', self.RDUR - off))
        self.t = off
        self.add_updater(lambda dt: setattr(self, 't', self.t + dt))
        kb_op = lambda: smooth01(self.G() / 1.5)
        if self.FALL:
            self.add(redraw(lambda: falling(self.G(), kb_op() * self.FALL_GAIN)))
        rend = self.RDUR
        if hasattr(self, 'pre_build'):
            self.pre_build()
        self.build()
        for text, a, b in self.CAPS:
            self.caption(text, a, b)
        sec = SECTIONS.get(name) if 'SR' in CUES.get('order', []) else None
        if sec:
            fade = lambda mm: mm.set_opacity(0.5 * smooth01(self.t / 1.0) * (1 - smooth01((self.t - (rend - 0.7)) / 0.6)))
            for txt, x, side in ((sec[0], 6.9, RIGHT), (sec[1], -6.9, LEFT)):
                m = Text(txt, font=SFONT, font_size=11, color=INK, slant=ITALIC)
                m.move_to([0, 4.0 + STRIP * 0.6, 0]).align_to([x * config.frame_width / 14.2, 0, 0], side).set_opacity(0)
                m.add_updater(fade)
                self.add(m)
        bt = [(WARP.W(h['at']) - self.W0, h['at']) for h in BELLS if h['scene'] == name]
        if bt:
            def bells():
                g = VGroup()
                for tb, at in bt:
                    age = self.t - tb
                    if 0 <= age < 3.0:                   # lights with the bell, fades as it does (2.4 s ring)
                        e = min(age / 0.05, 1.0) * math.exp(-age * 2.2)
                        rng = np.random.default_rng(int(at * 100))
                        x = rng.choice([-1, 1]) * rng.uniform(4.6, 6.5); y = rng.uniform(0.6, 3.1)
                        x, y = BELL_SPOT.get(name, (x, y))
                        g.add(Dot([x, y, 0], radius=0.22 + 0.12 * age, color=GOLD).set_opacity(0.10 * e))
                        g.add(Dot([x, y, 0], radius=0.045, color=GOLD).set_opacity(0.95 * e))
                return g
            self.add(redraw(bells))
        if self.PROG and not sec:
            txt, pos, a, b = self.PROG
            self.label(txt, pos, size=24, color=DIM, a=a, b=b, italic=True)
        if not (self.LAST or self.NO_VEIL):  # short breath to black between scenes, so every cut lands on silence of the eye
            veil = Rectangle(width=config.frame_width + 1, height=config.frame_height + 1, stroke_width=0).move_to(FRAME_C)
            veil.set_fill(config.background_color, opacity=0)
            veil.add_updater(lambda m: m.set_fill(config.background_color, opacity=smooth01((self.t - (rend - 0.6)) / 0.6)))
            self.add(veil)
        kb = keyboard_static()
        kb.add_updater(lambda m: m.set_opacity(kb_op()))
        self.add(kb, redraw(lambda: pressed(self.G(), kb_op())))
        if self.HAND_OUT:
            p0, p1 = self.HAND_OUT
            ho = Line(p0, p1, color=GOLD, stroke_width=2.4).set_stroke(opacity=0)
            ho.add_updater(lambda m: m.set_stroke(opacity=0.85 * smooth01((self.t - (rend - 1.2)) / 0.5)))
            self.add(ho)
        if self.MORPH_OUT:
            A = shape_pts(self.MORPH_OUT)
            mo = VMobject(stroke_color=GOLD, stroke_width=2.4).set_points_smoothly(A).set_stroke(opacity=0)
            mo.add_updater(lambda m: m.set_stroke(opacity=0.85 * smooth01((self.t - (rend - 1.2)) / 0.5)))
            self.add(mo)
        if self.MORPH_IN:
            A, B = shape_pts(self.MORPH_IN[0]), shape_pts(self.MORPH_IN[1])
            st_, hold = self.START, self.MORPH_HOLD

            def morph(m):
                k = smooth01((self.G() - st_) / 1.3)
                m.set_points_smoothly(A + (B - A) * k)
                m.set_stroke(opacity=0.85 * (1 - smooth01((self.G() - st_ - 1.3 - hold) / 0.5)))
            mi = VMobject(stroke_color=GOLD, stroke_width=2.4).set_points_smoothly(A)
            mi.add_updater(morph)
            self.add(mi)
        if self.HAND_IN:
            p0, p1, q0, q1 = [np.array(p, dtype=float) for p in self.HAND_IN]
            st = self.START

            def hand(m):
                k = smooth01((self.G() - st) / 1.1)
                m.put_start_and_end_on(p0 + (q0 - p0) * k, p1 + (q1 - p1) * k)
                m.set_stroke(opacity=0.85 * (1 - smooth01((self.G() - st - 1.0) / 0.5)))
            hi = Line(p0, p1, color=GOLD, stroke_width=2.4)
            hi.add_updater(hand)
            self.add(hi)
        self.wait(min(dur, self.RDUR - off))

    def thread(self, g, t, t0, midi, pos, col, op=1.0, width=1.6, life=0.5):
        """C♯ minor's thread: when a note sounds, a line of light runs from where it comes from on screen to its key."""
        age = t - t0
        if not (0 <= age < life) or op <= 0.01:
            return
        k = (1 - age / life) ** 1.5 * op
        g.add(Line(np.array(pos, dtype=float), [kb_x(midi), KB_TOP, 0], color=col, stroke_width=width).set_stroke(opacity=0.7 * k))
        g.add(Dot(pos, radius=0.05 + 0.04 * k, color=col).set_opacity(k))

    def thread_at(self, g, t, t0, pos, col, pick=None, op=1.0, width=1.6, tol=0.035, all_=False):
        """A thread to the note(s) that start at t0 (found in events.json); by default only the top one."""
        if not (0 <= t - t0 < 0.5) or op <= 0.01 or not len(EV_START):
            return
        i = int(np.searchsorted(EV_START, t0 - tol)); cs = []
        while i < len(EVENTS) and EVENTS[i][0] <= t0 + tol:
            if pick is None or pick(EVENTS[i]): cs.append(EVENTS[i])
            i += 1
        for e in (cs if all_ else sorted(cs, key=lambda e: e[2])[-1:]):
            self.thread(g, t, t0, e[2] + e[4] / 100, pos, col, op=op, width=width)

    def G(self):
        return self.START + (WARP.inv(self.W0 + self.t) - self.M0) / self.SC

    STEP = 0.24   # a caption is played, not shown: one word every STEP seconds of the scene's own clock

    def caption(self, text, a, b, y=-3.0, size=21, italic=False):
        """At most two lines of 47; each word rises a little and flashes as it arrives, like the C♯ minor film."""
        lines = cap_lines(text)
        rows = [Text(l, font=SFONT, font_size=size, color=INK, slant=ITALIC if italic else NORMAL, disable_ligatures=True)
                for l in lines]
        for j, r in enumerate(rows):                 # each line centred; two lines sit around the old single line
            r.move_to([0, y + 0.19 * (len(rows) - 1) - 0.38 * j, 0])
        m = VGroup(*rows)
        words = []                                   # glyph groups, word by word, in reading order
        for line, row in zip(lines, rows):
            k = 0
            for w in line.split(' '):
                n = len(w)
                words.append(VGroup(*row.submobjects[k:k + n])); k += n + 1   # Text keeps a glyph for each space
        nw = len(words); step = min(self.STEP, max(0.08, (b - a - 1.6) / max(nw, 1)))
        for i, g in enumerate(words):
            g.set_opacity(0); g.save_state(); g.i = i

            def up(gg, i=i):
                t = self.G(); w_ = window(t, a, b)
                age = t - a - i * step
                u = smooth01(age / 0.22) if age > 0 else 0.0
                gg.restore(); gg.shift(UP * 0.06 * (1 - u))
                gg.set_opacity(min(1.0, 0.86 * w_ * u * (1 + 0.35 * max(0.0, 1 - age / 0.5))))
            g.add_updater(up)
            self.add(g)
        return m

    def label(self, text, pos, size=30, color=INK, a=0, b=1e9, italic=False, f=0.7):
        m = Text(text, font=FONT, font_size=size, color=color, slant=ITALIC if italic else NORMAL)
        m.move_to(pos).set_opacity(0)
        m.add_updater(lambda mm: mm.set_opacity(window(self.G(), a, b, f)))
        self.add(m)
        return m


# ---------------------------------------------------------------- S1
class S1(Timed):
    START, DUR = 0.0, 24.0

    def pre_build(self):
        def sparks():                                # 6.6 and 13.3 kHz: past the piano, then past hearing
            t = self.G(); g = VGroup()
            for j, t0 in enumerate(CUES.get('s1_beyond', [])):
                age = t - t0
                if 0 <= age < 1.5:
                    e = math.exp(-age * 4); p = np.array([5.6 + 0.6 * j, 2.3 + 0.7 * j, 0]); r = 0.16 * (1 - 0.3 * j)
                    g.add(Line(p - [r, 0, 0], p + [r, 0, 0], color=INK, stroke_width=1.2).set_stroke(opacity=0.8 * e))
                    g.add(Line(p - [0, r, 0], p + [0, r, 0], color=INK, stroke_width=1.2).set_stroke(opacity=0.8 * e))
                    g.add(Dot(p, radius=0.03, color=INK).set_opacity(e))
            return g
        self.add(redraw(sparks))
    HAND_OUT = ([-3.2, 0, 0], [0, 0, 0])   # the string from 0 to 1 ...
    CAPS = [("Halve a string and it sings an octave higher.", 1.5, 7.4),
            ("Again, and again, past the top of the piano.", 7.9, 13.8),
            ("Whole numbers don't work like that. They stay one step apart.", 14.4, 20.2),
            ("Between 0 and 1: no whole number at all.", 20.5, 23.8)]

    def build(self):
        def scale_center(t):
            z = smooth01((t - 3) / 9) - smooth01((t - 13) / 6)
            s = 3.2 * (1 + 2.6 * z)
            c = 1.0 + (0.5 - 1.0) * z
            return s, c

        def draw():
            t = self.G()
            s, c = scale_center(t)
            X = lambda x: (x - c) * s
            g = VGroup()
            alpha = smooth01(t / 1.5)
            g.add(Line([-7.5, 0, 0], [7.5, 0, 0], stroke_width=2, color=DIM).set_stroke(opacity=alpha))
            # string 0..1 vibrating: mode 2^n when the n-th halving sounds (octave n), mode 1 at "One"
            modes = [(2 ** n, 0.45 * 0.72 ** n, CUES['s1_notes'][n - 1], 1.1) for n in range(1, 9)]
            modes.append((1, 0.34, CUES['one_note'], 0.45))
            act = [(mm, a_ * math.exp(-(t - t0) * dk) * math.cos(2 * math.pi * (1.3 + 0.25 * math.log2(mm)) * (t - t0)))
                   for mm, a_, t0, dk in modes if t >= t0]
            act = [(mm, a_) for mm, a_ in act if abs(a_) > 0.004]
            if act:
                lo, hi = max(0.0, c - 8 / s), min(1.0, c + 8 / s)
                if hi > lo:
                    xs_ = np.linspace(lo, hi, 2400)
                    ys_ = sum(a_ * np.sin(mm * np.pi * xs_) for mm, a_ in act)
                    g.add(VMobject(stroke_width=2.2, stroke_color=GOLD, fill_opacity=0).set_points_as_corners(
                        [np.array([X(x_), y_, 0]) for x_, y_ in zip(xs_, ys_)]).set_stroke(opacity=0.85 * alpha))
            for n in range(1, 9):
                appear = CUES['s1_notes'][n - 1]
                op = smooth01((t - appear) / 0.8) * (1 - smooth01((t - 16 - n * 0.2) / 2))
                if op <= 0.01:
                    continue
                h = 0.45 * 0.72 ** n
                step = 1 / 2 ** n
                k0 = math.floor((c - 8 / s) / step); k1 = math.ceil((c + 8 / s) / step)
                for k in range(k0, k1 + 1):
                    if k % 2 == 0:
                        continue
                    x = X(k * step)
                    if abs(x) > 7.6:
                        continue
                    g.add(Line([x, -h, 0], [x, h, 0], stroke_width=1.6, color=BLUE).set_stroke(opacity=op * alpha * 0.8))
            for n in range(-3, 6):
                x = X(n)
                if abs(x) > 7.6:
                    continue
                pulse = 0.0
                if n == 1:
                    pulse = math.exp(-max(0, t - CUES['one_note']) * 1.2) * (t >= CUES['one_note'])
                glow = 0.5 + 0.5 * smooth01((t - 14.5) / 2)
                d = Dot([x, 0, 0], radius=0.11 + 0.12 * pulse, color=GOLD).set_opacity(alpha * glow)
                g.add(d)
                if n == 1 and t > 19:
                    g.add(Circle(radius=0.11 + 1.6 * (1 - pulse), color=GOLD, stroke_width=2).move_to([x, 0, 0]).set_stroke(opacity=0.6 * pulse))
                lab = Text(str(n), font=FONT, font_size=34, color=INK).move_to([x, -0.6, 0]).set_opacity(alpha * glow)
                g.add(lab)
            # slowed way down, pitch is rhythm: each halving beats twice as fast (a sweep = one beat of the whole string)
            rop = 0.0                     # the rhythm is explained once, in S2 (2 beats against 3)
            if rop > 0.01:
                ph = ((t - CUES['s1_notes'][0]) / 2.4) % 1
                L_, R_ = -2.2, 2.2
                g.add(Text("slowed way down: each halving beats twice as fast", font=FONT, font_size=20, color=DIM, slant=ITALIC)
                      .move_to([0, 3.62, 0]).set_opacity(rop))
                g.add(Line([L_ + (R_ - L_) * ph, 1.75, 0], [L_ + (R_ - L_) * ph, 3.35, 0], color=GOLD, stroke_width=1).set_stroke(opacity=0.35 * rop))
                for n in range(0, 5):
                    on_ = CUES['s1_notes'][max(0, n - 1)]
                    o_ = smooth01((t - on_) / 0.6) * rop
                    if o_ <= 0.01: continue
                    y_ = 3.2 - 0.34 * n; k_ = 2 ** n
                    g.add(Text(str(k_), font=FONT, font_size=18, color=DIM).move_to([L_ - 0.35, y_, 0]).set_opacity(o_))
                    for j in range(k_):
                        pj = (j + 0.5) / k_
                        fl = math.exp(-((ph - pj) % 1) * 2.4 * 5)
                        g.add(Dot([L_ + (R_ - L_) * pj, y_, 0], radius=0.035 + 0.06 * fl, color=GOLD).set_opacity(o_ * (0.3 + 0.7 * fl)))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- S2
class S2(Timed):
    MORPH_OUT = ('circle', [-4.6, -0.9, 0], 0.14)        # home, the node 1 ...
    START, DUR = 24.0, 26.0
    HAND_IN = ([-3.2, 0, 0], [0, 0, 0], [-3.6, 2.7, 0], [3.6, 2.7, 0])   # ... becomes harmonic 1
    CAPS = [("A string also rings at 2, 3, 4… times its own pitch.", 24.8, 30.6),
            ("Only the primes bring new steps. 4, 6 and 8 just stack them: 6 = 2×3.", 31.1, 36.8),
            ("In 1739 Euler drew music as a map of ×3 and ×5.", 37.4, 43.0),
            ("Euler also found this: a sum over every whole number is a product over primes.", 43.4, 49.7)]

    def build(self):
        on = CUES['harmonics']
        facs = ["1", "2", "3", "2·2", "5", "2·3", "7", "2·2·2"]

        def draw():
            t = self.G()
            g = VGroup()
            fade = 1 - smooth01((t - 36.6) / 1.2)
            if fade > 0.01:
                for k in range(1, 9):
                    t0 = on[k - 1]
                    op = smooth01((t - t0) / 0.4) * fade
                    if op <= 0.01:
                        continue
                    y = 2.7 - 0.68 * (k - 1)
                    amp = 0.26 * math.exp(-(t - t0) * 0.25) + 0.05
                    xs = np.linspace(-3.6, 3.6, 160)
                    ys = y + amp * np.sin(k * np.pi * (xs + 3.6) / 7.2) * math.cos(2 * math.pi * (2.2 + 0.35 * k) * (t - t0))
                    c = VMobject(stroke_width=2.2, stroke_color=INK).set_points_smoothly(
                        [np.array([x, yy, 0]) for x, yy in zip(xs, ys)])
                    g.add(c.set_stroke(opacity=op))
                    # slowed down: one sweep = one beat of the string; harmonic k beats k times, on its antinodes
                    ph = ((t - on[0]) / 2.0) % 1
                    for j in range(k):
                        pj = (j + 0.5) / k
                        fl = math.exp(-((ph - pj) % 1) * 2.0 * 5)
                        pr_ = [int(p) for p in facs[k - 1].split('·')] if k > 1 else []
                        dc = PCOL.get(pr_[0], INK) if pr_ and len(set(pr_)) == 1 else INK
                        g.add(Dot([-3.6 + 7.2 * pj, y, 0], radius=0.03 + 0.07 * fl, color=dc).set_opacity(op * (0.25 + 0.75 * fl)))
                    g.add(Text(str(k), font=FONT, font_size=30, color=INK).move_to([-4.4, y, 0]).set_opacity(op))
                    g.add(Text(f"{k} × 52 = {52 * k} Hz" if k > 1 else "52 Hz", font=FONT, font_size=19, color=DIM)
                          .next_to([-4.85, y, 0], LEFT, buff=0).set_opacity(op * 0.85))
                    primes_here = [int(p) for p in facs[k - 1].split('·')] if k > 1 else []
                    col = PCOL.get(primes_here[0], INK) if len(set(primes_here)) == 1 else INK
                    lab = Text(facs[k - 1], font=FONT, font_size=30, color=col if k > 1 else DIM)
                    g.add(lab.move_to([4.6, y, 0]).set_opacity(op))
                    new = k in (2, 3, 5, 7)               # only the primes bring a new note
                    nm = 'A♭' if k == 1 else NOTE_OF(k)
                    if k == 7:                            # on its own line: beside the name it ran off the frame
                        g.add(Text("between the keys", font=FONT, font_size=17, color=RED, slant=ITALIC)
                              .next_to([5.55, y - 0.26, 0], RIGHT, buff=0).set_opacity(op * 0.85))
                    flash = math.exp(-max(0.0, t - t0) * 1.5) if new else 0
                    g.add(Text(nm, font=FONT, font_size=28 if new else 20, color=GOLD if new or k == 1 else DIM, slant=ITALIC)
                          .scale(1 + 0.25 * flash).next_to([5.5, y, 0], RIGHT, buff=0).set_opacity(op * (0.95 if new or k == 1 else 0.55)))
            if fade > 0.01 and t >= on[1]:
                ph = ((t - on[0]) / 2.0) % 1
                so = smooth01((t - on[1]) / 0.6) * fade
                g.add(Line([-3.6 + 7.2 * ph, 2.95, 0], [-3.6 + 7.2 * ph, -2.3, 0], color=GOLD, stroke_width=1).set_stroke(opacity=0.3 * so))
                g.add(Text("slowed way down, each note is a rhythm: 2 beats against 3", font=FONT, font_size=20, color=DIM, slant=ITALIC)
                      .move_to([0, 3.45, 0]).set_opacity(so))
            ch = CUES['chorale']
            lop = smooth01((t - ch[0] + 0.2) / 0.8) * (1 - smooth01((t - 49.2) / 0.8))
            if lop > 0.01:
                ex = np.array([1.85, 0, 0]); ey = np.array([0.95, 1.45, 0]); o = np.array([-4.6, -0.9, 0])
                names = [["A♭", "E♭", "B♭", "F", "C"], ["C", "G", "D", "A", "E"], ["E", "B", "F♯", "C♯", "G♯"]]
                row_on = [ch[0], ch[0], ch[2]]
                for i in range(4):                      # the chord being played = its triangle (root, x3, x5)
                    if t >= ch[i]:
                        a = math.exp(-(t - ch[i]) * 1.2)
                        tri = Polygon(o + i * ex, o + (i + 1) * ex, o + i * ex + ey, stroke_width=0)
                        g.add(tri.set_fill(GOLD, opacity=(0.10 + 0.35 * a) * lop))
                for i in range(4):                      # the bass walks up a pure fifth: the x3 step lights up
                    te = ch[i] + 1.25
                    if t >= te:
                        a = math.exp(-(t - te) * 1.3)
                        g.add(Line(o + i * ex, o + (i + 1) * ex, stroke_width=2 + 6 * a, color=BLUE).set_stroke(opacity=(0.25 + 0.7 * a) * lop))
                for b_ in range(3):
                    for a_ in range(5):
                        n = 3 ** a_ * 5 ** b_
                        p = o + a_ * ex + b_ * ey
                        r = smooth01((t - row_on[b_] - 0.12 * a_) / 0.4) * lop
                        if r <= 0: continue
                        if a_ < 4:
                            g.add(Line(p, p + ex, stroke_width=1.5, color=BLUE).set_stroke(opacity=0.6 * r))
                        if b_ < 2 and t >= row_on[b_ + 1]:
                            g.add(Line(p, p + ey, stroke_width=1.5, color=GREEN).set_stroke(opacity=0.6 * r))
                        g.add(Dot(p, radius=0.08, color=INK).set_opacity(r))
                        g.add(Text(str(n), font=FONT, font_size=24, color=INK).move_to(p + [0.0, -0.32, 0]).set_opacity(r))
                        g.add(Text(names[b_][a_], font=FONT, font_size=20, color=DIM, slant=ITALIC).move_to(p + [0.0, 0.3, 0]).set_opacity(r))
                if t >= ch[4] - 0.3:                    # the last chord arrives by a third (x5) from C = 81: A♭ at 81/5,
                    r5 = smooth01((t - ch[4] + 0.3) / 0.4) * lop  # not at 1: home, 81/80 too high (21.5 cents)
                    a = math.exp(-max(0.0, t - ch[4]) * 1.2)
                    q = o + 4 * ex - ey
                    g.add(Polygon(q, q + ex, q + ey, stroke_width=0).set_fill(RED, opacity=(0.12 + 0.35 * a) * r5))
                    g.add(Line(q, q + ex, stroke_width=1.5, color=BLUE).set_stroke(opacity=0.6 * r5))
                    g.add(Line(q, q + ey, stroke_width=1.5, color=GREEN).set_stroke(opacity=0.6 * r5))
                    te = ch[4] + 1.25                   # its bass walks up the pure fifth too: the x3 step lights up like the others
                    if t >= te:
                        a3 = math.exp(-(t - te) * 1.3)
                        g.add(Line(q, q + ex, stroke_width=2 + 6 * a3, color=BLUE).set_stroke(opacity=(0.25 + 0.7 * a3) * r5))
                    for pq, num, nm_, col_ in ((q, "81/5", "A♭ + 21.5 ¢", RED), (q + ex, "243/5", "E♭", DIM)):
                        g.add(Dot(pq, radius=0.08, color=col_ if col_ == RED else INK).set_opacity(r5))
                        g.add(Text(nm_, font=FONT, font_size=20, color=col_, slant=ITALIC).move_to(pq + [0.0, 0.3, 0]).set_opacity(r5))
                        g.add(Text(num, font=FONT, font_size=22, color=INK).next_to(pq, LEFT if num == "81/5" else RIGHT, buff=0.15).set_opacity(r5))
                    g.add(Dot(o, radius=0.13, color=GOLD).set_opacity(r5 * (0.4 + 0.6 * a)))
                    g.add(Text("home again? 21.5 ¢ too high", font=FONT, font_size=22, color=RED, slant=ITALIC)
                          .move_to([4.75, -1.6, 0]).set_opacity(r5))
                g.add(Text("× 3  (fifths)", font=FONT, font_size=28, color=BLUE).move_to(o + 4 * ex + [1.5, 0.0, 0]).set_opacity(lop))
                g.add(Text("× 5  (thirds)", font=FONT, font_size=28, color=GREEN).move_to(o + 2 * ey + [-1.75, 0.2, 0]).set_opacity(lop))
            return g
        self.add(redraw(draw))
        eq = Text("ζ(s)  =  Σ 1/nˢ  =  Π 1 / (1 − p⁻ˢ)", font=FONT, font_size=50, color=INK)
        eq.move_to([0, 3.2, 0]).set_opacity(0)
        eq.add_updater(lambda m: m.set_opacity(window(self.G(), CUES['chorale'][3], 49.6, 1.0)))
        self.add(eq)


# ---------------------------------------------------------------- S3
class S3(Timed):
    MORPH_IN = (('circle', [-2.2, 0.45, 0], 2.3), ('circle', [-2.2, 0.45, 0], 2.3))    # the same circle, now with pure fifths
    MORPH_OUT = ('circle', [-2.2, 0.45, 0], 2.3)
    START, DUR = 50.0, 20.0
    CAPS = [("Now make every fifth pure. Twelve steps up should land on C again.", 50.5, 56.4),
            ("They don't. You land a little sharp.", 57.0, 60.6),
            ("3¹² is odd, 2¹⁹ is even: they never meet. The gap is two primes keeping apart.", 61.2, 66.3),
            ("The piano hides the gap: its fifths are 2 cents flat.", 66.6, 69.8)]

    def build(self):
        fifth = math.log2(1.5)
        on = CUES['fifths']
        C = np.array([-2.2, 0.45, 0])

        def P(k):
            ang = math.pi / 2 - 2 * math.pi * ((k * fifth) % 1)
            r = 2.3 + 0.0 * k
            return C + r * np.array([math.cos(ang), math.sin(ang), 0])

        names = ["C", "G", "D", "A", "E", "B", "F♯", "C♯", "G♯", "D♯", "A♯", "E♯", "B♯"]

        def draw():
            t = self.G()
            g = VGroup()
            base = smooth01((t - 50.1) / 1.0)
            g.add(Circle(radius=2.3, color=DIM, stroke_width=1).move_to(C).set_stroke(opacity=0.35 * base))
            for k in range(13):
                op = smooth01((t - on[k]) / 0.3)
                if op <= 0:
                    continue
                if k > 0:
                    g.add(Line(P(k - 1), P(k), stroke_width=1.6, color=BLUE).set_opacity(0.45 * op))
                col = RED if k == 12 else (GOLD if k == 0 else INK)
                g.add(Dot(P(k), radius=0.09, color=col).set_opacity(op))
                lp = C + (P(k) - C) * (1.33 if k == 12 else 1.17)
                g.add(Text(names[k], font=FONT, font_size=30, color=col).move_to(lp).set_opacity(op))
            k_now = sum(1 for x in on if x <= t) - 1
            if 1 <= k_now <= 12 and t < 61.9:
                c_ = k_now * (1200 * math.log2(1.5) - 700)
                g.add(Text(f"+{c_:.2f} ¢", font=FONT, font_size=26, color=RED if k_now == 12 else DIM,
                           slant=ITALIC).move_to(C).set_opacity(smooth01((t - on[k_now]) / 0.3) * (1 - smooth01((t - 61.5) / 0.4))))
            # Euler's map, the x3 row: the same steps laid out straight. It never comes back.
            rop = smooth01((t - 50.3) / 0.8)
            if rop > 0:
                RX = lambda k: 1.0 + 0.483 * k
                RY = 2.55
                g.add(Text("Euler's map: × 3, again and again", font=FONT, font_size=24, color=BLUE, slant=ITALIC)
                      .move_to([3.9, 3.35, 0]).set_opacity(rop))
                for k in range(13):
                    op = smooth01((t - on[k]) / 0.3) * rop
                    if op <= 0: continue
                    col = RED if k == 12 else (GOLD if k == 0 else INK)
                    if k > 0:
                        fl = math.exp(-max(0, t - on[k]) * 2.5)
                        g.add(Line([RX(k - 1), RY, 0], [RX(k), RY, 0], color=BLUE, stroke_width=2 + 5 * fl).set_stroke(opacity=(0.5 + 0.5 * fl) * op))
                    g.add(Dot([RX(k), RY, 0], radius=0.07, color=col).set_opacity(op))
                    g.add(Text(names[k], font=FONT, font_size=19, color=col).move_to([RX(k), RY + 0.3, 0]).set_opacity(op))
                if t >= on[12]:
                    e = smooth01((t - on[12]) / 0.6)
                    g.add(Text("B♯ is not C", font=FONT, font_size=22, color=RED, slant=ITALIC).move_to([RX(12) - 0.6, RY - 0.4, 0]).set_opacity(e))
            gap = smooth01((t - 61.8) / 1.2)
            if gap > 0:
                a0 = math.pi / 2; a1 = math.pi / 2 - 2 * math.pi * ((12 * fifth) % 1)
                arc = Arc(radius=2.3, start_angle=a1, angle=a0 - a1, color=RED, stroke_width=7).shift(C)
                g.add(arc.set_stroke(opacity=gap))
                g.add(Text("23.46 cents", font=FONT, font_size=28, color=RED, slant=ITALIC).move_to(C + [2.2, 2.95, 0]).set_opacity(gap))
            bop = window(t, 62.5, 69.6, 1.0)
            if bop > 0:
                wop = window(t, 64.75, 69.6, 0.5)          # the drawn wave waits for the two bars to leave
                xs = np.linspace(1.9, 6.8, 700)
                tt = (xs - 1.9) / 4.9 * 1.4 + (t - 62.5) * 0.3
                env = np.cos(2 * np.pi * 3.57 * tt / 2) 
                ys = 0.45 + 1.1 * env * np.sin(2 * np.pi * 34 * tt)
                w = VMobject(stroke_width=1.8, stroke_color=GOLD).set_points_as_corners([np.array([x, y, 0]) for x, y in zip(xs, ys)])
                g.add(w.set_stroke(opacity=0.85 * wop))
                env_ = math.sin(math.pi * min(max((t - 62.5) / 7.2, 0), 1)) ** 2
                bt = abs(math.cos(math.pi * 261.63 * (3 ** 12 / 2 ** 19 - 1) * (t - 62.5)))
                g.add(Circle(radius=0.16 + 0.34 * bt, color=GOLD, stroke_width=2.5).move_to(P(0)).set_stroke(opacity=bop * env_ * (0.3 + 0.7 * bt)))
                g.add(Text("C against B♯: the gap, as a wobble", font=FONT, font_size=24, color=GOLD, slant=ITALIC).move_to([4.35, -1.15, 0]).set_opacity(wop))
            return g
        def stacks():                                # 12 blocks of x3 against 19 blocks of x2, lengths in log scale
            t = self.G(); g = VGroup(); b = window(t, 61.3, 64.8, 0.4)
            if b <= 0.01:
                return g
            X0, L = 2.1, 4.4; YB, YG, hh = 0.95, 0.45, 0.28
            for j in range(12):
                o_ = smooth01((t - 61.3 - 0.1 * j) / 0.15) * b
                if o_ > 0:
                    g.add(Rectangle(width=L / 12 * 0.94, height=hh, stroke_width=0).set_fill(BLUE, opacity=0.85 * o_)
                          .move_to([X0 + L / 12 * (j + 0.5), YB, 0]))
            wg = L / (12 * math.log2(3))
            for j in range(19):
                o_ = smooth01((t - 61.35 - 0.066 * j) / 0.15) * b
                if o_ > 0:
                    g.add(Rectangle(width=wg * 0.9, height=hh, stroke_width=0).set_fill(GOLD, opacity=0.85 * o_)
                          .move_to([X0 + wg * (j + 0.5), YG, 0]))
            g.add(Text("3 × 3 × … × 3  (12 times) = 531 441", font=FONT, font_size=20, color=BLUE).move_to([X0 + L / 2, YB + 0.33, 0]).set_opacity(b))
            g.add(Text("2 × 2 × … × 2  (19 times) = 524 288", font=FONT, font_size=20, color=GOLD).move_to([X0 + L / 2, YG - 0.33, 0]).set_opacity(b))
            z = smooth01((t - 62.9) / 0.5) * b
            if z > 0:                                # magnified x150: the blue bar sticks out by the gap
                E = X0 + L; Mc = np.array([E - 0.3, -0.75, 0]); R = 0.62; zm = 150
                over = (12 * math.log2(3) - 19) * wg * zm
                g.add(Circle(radius=0.12, color=INK, stroke_width=1.2).move_to([E, (YB + YG) / 2, 0]).set_stroke(opacity=0.7 * z))
                g.add(Line([E, (YB + YG) / 2 - 0.12, 0], Mc + [0, R, 0], color=INK, stroke_width=1).set_stroke(opacity=0.5 * z))
                g.add(Circle(radius=R, color=INK, stroke_width=1.2).move_to(Mc).set_stroke(opacity=0.7 * z))
                ex_ = Mc[0] - 0.25
                g.add(Line([Mc[0] - R * 0.95, Mc[1] + 0.17, 0], [ex_ + over, Mc[1] + 0.17, 0], color=BLUE, stroke_width=10).set_stroke(opacity=0.85 * z))
                g.add(Line([Mc[0] - R * 0.95, Mc[1] - 0.17, 0], [ex_, Mc[1] - 0.17, 0], color=GOLD, stroke_width=10).set_stroke(opacity=0.85 * z))
                g.add(Line([ex_, Mc[1] + 0.3, 0], [ex_, Mc[1] - 0.3, 0], color=RED, stroke_width=1.5).set_stroke(opacity=z))
                g.add(Text("the gap: 23.46 ¢", font=FONT, font_size=22, color=RED, slant=ITALIC).next_to(Mc, LEFT, buff=R + 0.15).set_opacity(z))
            return g
        self.add(redraw(stacks))
        self.add(redraw(draw))


# ---------------------------------------------------------------- S3P (plays between S2 and S3)
class SH(Timed):
    """Da capo (long version, right after S2): the low A-flat of S1 again, and what the ear took for one note is drawn:
    the spectrum of the soundtrack itself, frame by frame, laid over the keys it belongs to. Then a chord, pure and then
    tempered: where two overtones meet they land together, or they miss by 13.7 cents and beat."""
    HA_, HD_ = CUES.get('rep1_span', [459.0, 42.0])
    START, DUR = HA_, HD_
    FALL = True
    FALL_GAIN = 3.0
    PROG = ("da capo", [2.6, 3.6, 0], HA_ + 0.6, HA_ + 6.0)
    BASE = -2.45
    MORPH_IN = (('circle', [-4.6, -0.9, 0], 0.14), ('line', [-7.0, -2.45, 0], [7.0, -2.45, 0]))   # home opens into the axis
    MORPH_OUT = ('circle', [-4.6, -0.9, 0], 0.14)                                                 # and closes again
    CAPS = [("The low A♭ from the start, once more. It was never one note.", HA_ + 1.4, HA_ + 7.2),
            ("Its 2, 3, 4, 5… all sound at once: the series from before, inside one key.", HA_ + 7.6, HA_ + 13.6),
            ("The 1 itself is barely there. Your ear fills it in.", HA_ + 14.0, HA_ + 17.8),
            ("A chord in pure tuning: where two overtones meet, they land on the same pitch.", HA_ + 18.6, HA_ + 27.2),
            ("Piano tuning: they miss by 14 cents, and the sound throbs four times a second.", HA_ + 28.0, HA_ + 35.4),
            ("The piano accepts this small miss. Watch what it buys.", HA_ + 35.8, HA_ + 41.0)]

    def build(self):
        HA = self.HA_; B = self.BASE; HS, FLOOR = 2.9, 54.0
        z = np.load(os.path.join(HERE, 'data', 'sh_spec.npz'))
        DB, BAND, GRID = z['db'].astype(float), z['band'], z['grid']
        XS = np.array([kb_x(m) for m in GRID]); NFR = len(DB)
        T1, T2, T3 = CUES['rep1_marks']
        yv = lambda d: B + HS * np.clip((d + FLOOR) / FLOOR, 0, 1)
        HCOL = {1: GOLD, 2: GOLD, 3: BLUE, 4: GOLD, 5: GREEN, 6: BLUE, 7: RED, 8: GOLD}
        MEET = 71.863                        # 5 x Ab2 = 519.1 Hz (= 2 x C4 in pure tuning)

        def draw():
            t = self.G(); g = VGroup()
            k = min(NFR - 1, max(0, int(round(self.t * 30))))
            base = smooth01((t - HA - 1.0) / 0.6) * (1 - smooth01((t - HA - 40.4) / 0.8))
            if base < 0.005:
                return g
            g.add(Line([XS[0], B, 0], [XS[-1], B, 0], color=DIM, stroke_width=1.2).set_stroke(opacity=0.7 * base))
            ys = yv(DB[k])
            pts = [np.array([x, y, 0]) for x, y in zip(XS[::2], ys[::2])]
            g.add(VMobject(stroke_width=1.8, stroke_color=INK).set_points_as_corners(pts).set_stroke(opacity=0.9 * base))
            # part A: the overtones of A-flat 1, numbered where the piano's own peaks are
            la = base * smooth01((t - HA - 7.6) / 0.5) * (1 - smooth01((t - T2 + 0.4) / 0.5))
            if la > 0.005:
                for h in range(1, 9):
                    a = smooth01((t - HA - 8.0 - 0.45 * h) / 0.4) if h > 1 else smooth01((t - HA - 14.2) / 0.5)
                    if a <= 0: continue
                    p = 32 + 12 * math.log2(h); x = kb_x(p)
                    j = int(round((p - 21) / 0.05)); top = ys[max(0, j - 6):j + 7].max()
                    col = HCOL[h]
                    g.add(Rectangle(width=KB_W * 0.5, height=0.07, stroke_width=0).set_fill(col, opacity=0.9 * la * a)
                          .move_to([x, KB_TOP + 0.06, 0]))
                    g.add(Text(str(h), font=FONT, font_size=24, color=col).move_to([x, max(top, B) + 0.28, 0]).set_opacity(la * a))
                    if h == 7:
                        LY7 = B + HS + 0.45            # above every peak, with a thread down to the 7
                        g.add(Text("between the keys", font=FONT, font_size=18, color=RED, slant=ITALIC)
                              .move_to([x, LY7, 0]).set_opacity(0.85 * la * a))
                        g.add(Line([x, LY7 - 0.16, 0], [x, max(top, B) + 0.48, 0], color=RED, stroke_width=1)
                              .set_stroke(opacity=0.45 * la * a))
            # part B: the place where 5 x Ab2 meets 2 x C4, and its loudness over the last two seconds
            lb = base * smooth01((t - T2 - 0.6) / 0.5)
            if lb > 0.005:
                et = smooth01((t - T3) / 0.3)
                col = GOLD if et < 0.5 else RED
                x = kb_x(MEET); j = int(round((MEET - 21) / 0.05)); top = max(ys[j - 4:j + 5].max(), B)
                g.add(Circle(radius=0.16, color=col, stroke_width=2).move_to([x, top, 0]).set_stroke(opacity=lb))
                LY = B + HS + 0.55
                g.add(Line([x, top + 0.18, 0], [x, LY - 0.2, 0], color=col, stroke_width=1).set_stroke(opacity=0.5 * lb))
                txt = "5 × A♭2 = 2 × C4 ≈ 519 Hz" if et < 0.5 else "5 × A♭2 ≈ 519 Hz,  2 × C4 ≈ 523 Hz"
                g.add(Text(txt, font=FONT, font_size=22, color=col).move_to([x, LY, 0]).set_opacity(lb))
                X0, X1, Y0, Y1 = 2.6, 6.4, 1.55, 2.75
                g.add(Text("how loud 519 Hz is, last 2 seconds", font=FONT, font_size=17, color=DIM, slant=ITALIC)
                      .move_to([(X0 + X1) / 2, Y1 + 0.3, 0]).set_opacity(0.9 * lb))
                g.add(Line([X0, Y0, 0], [X1, Y0, 0], color=DIM, stroke_width=1).set_stroke(opacity=0.5 * lb))
                k0 = max(int(round((T2 - HA) * 30)) + 6, k - 60); ks = np.arange(k0, k + 1)   # from just after the chord's attack
                if len(ks) > 1:
                    top_ = BAND[ks].max()
                    bv = np.clip((BAND[ks] - top_ + 24) / 24, 0, 1)     # 24 dB tall, top = loudest in view
                    pts = [np.array([X1 - (X1 - X0) * (k - q) / 60, Y0 + (Y1 - Y0) * b_, 0]) for q, b_ in zip(ks, bv)]
                    g.add(VMobject(stroke_width=2, stroke_color=col).set_points_as_corners(pts).set_stroke(opacity=lb))
            return g
        self.add(redraw(draw))


class S3P(Timed):
    MORPH_IN = (('circle', [-4.6, -0.9, 0], 0.14), ('circle', [-2.2, 0.45, 0], 2.3))   # ... grows into the circle
    MORPH_OUT = ('circle', [-2.2, 0.45, 0], 2.3)
    """The circle as a pianist plays it: downhill by fifths, ordinary (tempered) tuning, and it closes.
    Authored at PA..PA+18 on the timeline; soundtrack.py splices this stretch in at 50 s."""
    PA_, PD_ = CUES['pianist_span']
    START, DUR = PA_, PD_
    CAPS = [("This is how a pianist walks the circle: down, one fifth at a time.", PA_ + 0.6, PA_ + 6.4),
            ("Inside the chords, two voices slide down half a step at a time.", PA_ + 6.8, PA_ + 13.6),
            ("Twelve steps, and you are home. The circle closes.", PA_ + 14.0, PA_ + 17.5)]

    def build(self):
        on = CUES['pianist']; VL = CUES['pianist_voices']; st = self.START
        C = np.array([-2.2, 0.45, 0])
        P = lambda k: C + 2.3 * np.array([math.cos(math.pi / 2 + 2 * math.pi * 7 * k / 12),
                                          math.sin(math.pi / 2 + 2 * math.pi * 7 * k / 12), 0])
        names = ["C", "F", "B♭", "E♭", "A♭", "D♭", "G♭", "B", "E", "A", "D", "G", "C"]
        X = lambda k: 1.25 + 0.45 * k
        Y = lambda p: -0.2 + (p - 59) * 0.13

        def draw():
            t = self.G(); g = VGroup()
            base = smooth01((t - st) / 1.0)
            g.add(Circle(radius=2.3, color=DIM, stroke_width=1).move_to(C).set_stroke(opacity=0.35 * base))
            k_now = sum(1 for x in on if x <= t) - 1
            for k in range(13):
                op = smooth01((t - on[k]) / 0.3)
                if op <= 0: continue
                if k > 0:
                    g.add(Line(P(k - 1), P(k), stroke_width=1.6, color=INK).set_opacity(0.4 * op))
                col = GOLD if k in (0, 12) else INK
                if k < 12:
                    g.add(Dot(P(k), radius=0.09, color=col).set_opacity(op))
                    g.add(Text(names[k], font=FONT, font_size=30, color=col).move_to(C + (P(k) - C) * 1.17).set_opacity(op))
            if 0 <= k_now < 12:
                lab = names[k_now] + "7"
                g.add(Text(lab, font=FONT, font_size=34, color=DIM).move_to(C)
                      .set_opacity(smooth01((t - on[k_now]) / 0.25) * (1 - smooth01((t - on[12] + 0.2) / 0.3))))
            if t >= on[12]:
                e = smooth01((t - on[12]) / 0.5); fl = math.exp(-(t - on[12]) * 1.5)
                g.add(Circle(radius=0.14 + 0.35 * fl, color=GOLD, stroke_width=3).move_to(P(0)).set_stroke(opacity=e * (0.4 + 0.6 * fl)))
                g.add(Text("C = C", font=FONT, font_size=34, color=GOLD, slant=ITALIC).move_to(C).set_opacity(e))
            # the three inner voices, drawn as lines: they slide down, a half step at a time
            rop = smooth01((t - st - 0.3) / 0.8)
            if rop > 0:
                g.add(Text("inside the chords: the voices", font=FONT, font_size=24, color=INK, slant=ITALIC)
                      .move_to([3.95, 3.35, 0]).set_opacity(rop))
                for j in range(3):
                    for k in range(13):
                        op = smooth01((t - on[k]) / 0.3) * rop
                        if op <= 0: continue
                        y = Y(VL[k][j]); col = GOLD if k == 12 else (INK if j < 2 else DIM)
                        if k > 0:
                            fl = math.exp(-max(0, t - on[k]) * 2.5)
                            g.add(Line([X(k - 1), Y(VL[k - 1][j]), 0], [X(k), y, 0], color=INK if j < 2 else DIM,
                                       stroke_width=(1.6 + 3 * fl) * (1 if j < 2 else 0.7)).set_stroke(opacity=(0.45 + 0.4 * fl) * op))
                        g.add(Dot([X(k), y, 0], radius=0.06, color=col).set_opacity(op))
            if k_now >= 1:                               # each piano fifth is 1.955 cents narrower than a pure 3/2
                hid = 1.955 * min(k_now, 12); fl = math.exp(-max(0.0, t - on[k_now]) * 2.0)
                col_ = GOLD if k_now >= 12 else RED
                g.add(Text(f"each piano fifth: 1.96 ¢ narrow", font=FONT, font_size=22, color=DIM, slant=ITALIC)
                          .move_to([3.95, -1.75, 0]).set_opacity(base))
                g.add(Text(f"gap hidden so far: {hid:.2f} ¢" + ("  = the whole gap" if k_now >= 12 else ""), font=FONT, font_size=26,
                           color=col_).scale(1 + 0.12 * fl).move_to([3.95, -2.2, 0]).set_opacity(base))
                if k_now < 12:
                    g.add(Text("−1.96 ¢", font=FONT, font_size=20, color=RED).move_to(C + (P(k_now) - C) * 0.8)
                          .set_opacity(base * fl))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- S4
class S4(Timed):
    MORPH_IN = (('circle', [-2.2, 0.45, 0], 2.3), ('circle', [0, -0.2, 0], 0.8))      # the circle shrinks into the key
    MORPH_OUT = ('circle', [-4.5, -0.2, 0], 0.8)
    HAND_OUT = ([1.0, -2.7, 0], [1.0, 3.9, 0])   # the critical line runs through S4-S6
    START, DUR = 70.0, 26.0
    CAPS = [("1821. Beethoven, by now deaf, writes one A twice, tied, again and again.", 70.9, 76.6),
            ("A tie says: don't strike again. His fingers, 4 then 3, say: strike again, softer.", 77.1, 82.6),
            ("Count our notes. The primes among them land with no simple rule.", 83.0, 88.2),
            ("An even count is a stair built from evenly spaced waves.", 88.6, 92.2),
            ("The primes' stair needs other waves. In 1859, Riemann found them: one per zero.", 92.5, 95.9)]

    def build(self):
        tch = CUES['touches']                      # one A, re-struck 23 times; the count n lights gold when prime
        NT = len(tch)
        isp = lambda n: n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))

        # a small staff: the tied A with fingering 4-3 (A4 = second space of a treble staff)
        SX, SY, SP = 0.0, 2.05, 0.17
        def staff():
            t = self.G()
            op = window(t, 70.8, 89.5, 0.9)
            g = VGroup()
            if op <= 0:
                return g
            for k in range(5):
                g.add(Line([SX - 1.5, SY + k * SP, 0], [SX + 1.5, SY + k * SP, 0], color=DIM, stroke_width=1.2).set_opacity(0.7 * op))
            i_ = max([k for k, b in enumerate(tch) if b <= t], default=-1)
            for j, x in enumerate((SX - 0.45, SX + 0.45)):
                hit = math.exp(-(t - tch[i_]) * 4) if i_ >= 0 and i_ % 2 == j else 0
                col = interpolate_color(ManimColor(INK), ManimColor(GOLD), hit)
                y = SY + 1.5 * SP
                head = Ellipse(width=0.25, height=0.18, color=col, fill_opacity=1, stroke_width=0).rotate(0.35).move_to([x, y, 0])
                g.add(head.set_opacity(op))
                g.add(Line([x + 0.11, y + 0.02, 0], [x + 0.11, y + 0.62, 0], color=col, stroke_width=2).set_opacity(op))
                g.add(Text("43"[j], font=FONT, font_size=24, color=col).move_to([x, SY + 4 * SP + 0.42, 0]).set_opacity(op))
            g.add(ArcBetweenPoints([SX - 0.38, SY + 1.5 * SP - 0.17, 0], [SX + 0.38, SY + 1.5 * SP - 0.17, 0], angle=0.9,
                                   color=INK, stroke_width=2).set_opacity(op))
            return g
        self.add(redraw(staff))

        # on the right: each strike n is the n-th term of zeta's series at the first zero, s = 1/2 + 14.1347 i:
        # an arrow n^(-1/2) long (each strike softer), turned by -14.1347 * log n (the same A, turned a little more
        # each time). Chained, the arrows circle 0, because zeta is 0 there. They orbit it, never land on it: the
        # partial sums do not converge on this line (the loop slowly widens, like sqrt(n)), so the text says "circle".
        T1 = 14.134725141734693
        S_ = [0j]
        for n_ in range(1, NT + 1):
            S_.append(S_[-1] + n_ ** complex(-0.5, -T1))
        assert abs(S_[-1] - S_[1]) > 0.5 and all(abs(z) < 0.45 for z in S_[4:]), "the strikes should circle 0"
        PX, PY, PS = 3.6, 0.45, 3.6                 # where 0 sits on screen, and the scale
        P_ = lambda z: np.array([PX + PS * z.real, PY + PS * z.imag, 0])
        def panel():
            t = self.G(); g = VGroup()
            op = window(t, 70.9, 89.6, 0.9)
            if op <= 0:
                return g
            g.add(Line(P_(-0.12), P_(0.12), color=DIM, stroke_width=1.2).set_stroke(opacity=0.7 * op))
            g.add(Line(P_(-0.12j), P_(0.12j), color=DIM, stroke_width=1.2).set_stroke(opacity=0.7 * op))
            g.add(Text("0", font=FONT, font_size=20, color=DIM).move_to(P_(-0.05 - 0.06j)).set_opacity(op))
            i_ = max([k for k, b in enumerate(tch) if b <= t], default=-1)
            for k in range(i_ + 1):
                n_ = k + 1
                u = smooth01((t - tch[k]) / 0.18)
                z0, z1 = S_[k], S_[k] + (S_[k + 1] - S_[k]) * u
                pr_ = isp(n_); fresh = math.exp(-(t - tch[k]) * 3)
                col = GOLD if pr_ else INK
                g.add(Line(P_(z0), P_(z1), color=col, stroke_width=2.4 if pr_ else 1.6)
                      .set_stroke(opacity=op * ((0.95 if pr_ else 0.55) + 0.4 * fresh)))
                if pr_:
                    g.add(Dot(P_(S_[k + 1]), radius=0.04, color=GOLD).set_opacity(op * u))
            if i_ >= 0:
                hit = math.exp(-(t - tch[i_]) * 4)
                tip = P_(S_[i_ + 1])
                g.add(Dot(tip, radius=0.1 + 0.12 * hit, color=GOLD).set_opacity(op * 0.25 * hit))
                g.add(Dot(tip, radius=0.06, color=interpolate_color(ManimColor(INK), ManimColor(GOLD), hit)).set_opacity(op))
                for k_ in range(max(0, i_ - 1), i_ + 1):   # the thread: each strike's arrow tip, down to its A
                    self.thread_at(g, t, tch[k_], P_(S_[k_ + 1]), GOLD if isp(k_ + 1) else INK, pick=lambda e: e[2] == 69, op=op)
            lab = window(t, 72.0, 89.6, 0.8)
            for j, l_ in enumerate(("strike n: an arrow 1/√n long,", "turned by 14.13 · log n")):
                g.add(Text(l_, font=FONT, font_size=17, color=DIM, slant=ITALIC).move_to([0, PY - 1.65 - 0.3 * j, 0])
                      .align_to([7.05, 0, 0], RIGHT).set_opacity(op * lab))
            end = window(t, tch[-1] + 0.4, 89.6, 0.8)
            g.add(Circle(radius=0.09 + 0.05 * end, color=GOLD, stroke_width=1.6).move_to(P_(0j)).set_stroke(opacity=op * end))
            g.add(Text("they circle 0: the first zero of ζ", font=FONT, font_size=20, color=GOLD, slant=ITALIC)
                  .move_to([0, PY - 2.3, 0]).align_to([7.05, 0, 0], RIGHT).set_opacity(op * end))
            return g
        self.add(redraw(panel))
        SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
        def fac(n):
            out, p = [], 2
            while n > 1:
                e = 0
                while n % p == 0:
                    n //= p; e += 1
                if e:
                    out.append(str(p) + (str(e).translate(SUP) if e > 1 else ""))
                p += 1
            return " · ".join(out)

        def draw():
            t = self.G()
            g = VGroup()
            move = smooth01((t - 89.5) / 4.0)
            cen = np.array([-4.5 * move, -0.2, 0])
            base = smooth01((t - 70.6) / 1.0)
            i = max([k for k, b in enumerate(tch) if b <= t], default=-1)
            n = i + 1
            kick = math.exp(-(t - tch[i]) * 5) if i >= 0 else 0
            pk = kick if isp(n) else 0
            g.add(Circle(radius=0.8 + 0.1 * kick + 0.08 * pk, color=GOLD, stroke_width=3).move_to(cen).set_stroke(opacity=base))
            g.add(Dot(cen, radius=0.66 + 0.08 * kick, color=GOLD).set_opacity(base * (0.15 + 0.2 * kick + 0.35 * pk)))
            if n >= 1:
                col = GOLD if isp(n) else DIM
                g.add(Text(str(n), font=FONT, font_size=64, color=col).move_to(cen).set_opacity(base * (1 - move)))
                if n > 1 and not isp(n):                 # not prime: made of primes
                    g.add(Text("= " + fac(n), font=FONT, font_size=28, color=DIM).move_to(cen).align_to(cen + [1.05, 0, 0], LEFT)
                          .set_opacity(base * (1 - move) * (0.55 + 0.45 * kick)))
            # the count on a line: every touch leaves a grey tick, a prime count a gold dot - even pulse, uneven primes
            nop = base * (1 - move)
            if nop > 0.01:
                XL = lambda m: -3.3 + 6.6 * (m - 1) / (NT - 1)
                yl = -1.75
                g.add(Line([XL(1) - 0.2, yl, 0], [XL(NT) + 0.2, yl, 0], color=DIM, stroke_width=1.2).set_stroke(opacity=0.5 * nop))
                for k, b in enumerate(tch):
                    if t < b:
                        break
                    m = k + 1
                    h_ = math.exp(-(t - b) * 3)
                    if isp(m):
                        g.add(Dot([XL(m), yl, 0], radius=0.075 + 0.07 * h_, color=GOLD).set_opacity(nop))
                        g.add(Text(str(m), font=FONT, font_size=20, color=GOLD).move_to([XL(m), yl - 0.32, 0]).set_opacity(nop * 0.9))
                    else:
                        g.add(Line([XL(m), yl - 0.08, 0], [XL(m), yl + 0.08, 0], color=INK, stroke_width=1.4).set_stroke(opacity=nop * (0.35 + 0.5 * h_)))
            for k, b in enumerate(tch):
                age = t - b
                if 0 <= age < 2.5:
                    pr_ = isp(k + 1)
                    r = 0.85 + (1.2 if pr_ else 0.6) * (age / 2.5) ** 0.7
                    g.add(Circle(radius=r, color=GOLD, stroke_width=2.2 if pr_ else 1.1).move_to(cen)
                          .set_stroke(opacity=(0.6 if pr_ else 0.2) * (1 - age / 2.5) * (1 - move)))
            # the bridge: an even count is built from evenly spaced waves 1, 2, 3...; the primes' stair needs the
            # zeros' heights instead. Nine even ticks appear, then slide to the first nine zeros.
            ZY = lambda gm: -2.4 + (gm - 10) / 45 * 5.6
            cop = window(t, 89.6, 94.0, 0.7)
            if cop > 0:
                lx = 1.0
                sl = smooth01((t - 92.5) / 1.4)
                g0, g8 = ZEROS[0], ZEROS[8]
                for k in range(9):
                    ye = ZY(g0 + k * (g8 - g0) / 8)
                    y = ye + (ZY(ZEROS[k]) - ye) * sl
                    tin = smooth01((t - 89.8 - 0.14 * k) / 0.4)
                    g.add(Line([lx - 0.22, y, 0], [lx + 0.22, y, 0], color=INK if sl < 0.5 else GOLD, stroke_width=2)
                          .set_stroke(opacity=cop * tin))
                    g.add(Text(str(k + 1), font=FONT, font_size=20, color=DIM).move_to([0, y, 0]).align_to([lx - 0.35, 0, 0], RIGHT)
                          .set_opacity(cop * tin * (1 - sl) * 0.9))
                g.add(Text("evenly spaced", font=FONT, font_size=20, color=DIM, slant=ITALIC).move_to([lx, ZY(g8) + 0.42, 0])
                      .set_opacity(cop * smooth01((t - 90.2) / 0.6) * (1 - smooth01((t - 92.3) / 0.5))))
            # critical line emerges
            lop = smooth01((t - 91.0) / 2.0)
            if lop > 0:
                lx = 1.0
                g.add(Line([lx, -2.7, 0], [lx, 3.9, 0], color=GOLD, stroke_width=2).set_opacity(0.8 * lop))
                g.add(Text("ζ(s) = 0  ·  Re(s) = ½", font=FONT, font_size=26, color=GOLD).move_to([lx + 2.1, 3.55, 0]).set_opacity(lop))
                for zi, gm in enumerate(ZEROS[:9]):
                    y = -2.4 + (gm - 10) / 45 * 5.6
                    op = smooth01((t - 93.3 - 0.12 * zi) / 0.5)
                    g.add(Dot([lx, y, 0], radius=0.075, color=INK).set_opacity(op))
                    g.add(Text(f"½ + {gm:.2f} i", font=FONT, font_size=22, color=DIM).move_to([lx + 1.35, y, 0]).set_opacity(op * 0.9))
                    if 0 < op < 1:
                        g.add(Line(cen, [lx, y, 0], stroke_width=1, color=GOLD).set_opacity(0.4 * (1 - op)))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- SZ (plays between S4 and S5)
class SZ(Timed):
    MORPH_IN = (('circle', [-4.5, -0.2, 0], 0.8), ('circle', [-0.2, 0.1, 0], 0.13))   # ... and the key's ring becomes 0
    MORPH_HOLD = 0.4
    """zeta(1/2 + it) as t climbs the golden line: the path it draws on the plane passes through 0 at each zero,
    and each zero sounds the next note of the theme. Authored after S5's stretch; soundtrack.py splices it in at 96 s."""
    ZA_, ZD_, T0, T1, S0, S1 = CUES.get('zeta_span', [300.0, 23.0, 8.0, 45.0, 4.0, 19.5])
    START, DUR = ZA_, ZD_
    HAND_IN = ([1.0, -2.7, 0], [1.0, 3.9, 0], [-5.9, -2.7, 0], [-5.9, 3.7, 0])
    LONG_ = 'SR' in CUES.get('order', [])
    HAND_OUT = None if LONG_ else ([-5.9, -2.7, 0], [-5.9, 3.7, 0])
    NO_VEIL = LONG_          # long version: the line and its zeros stay; the first zero's wave unrolls into S5's curve
    CAPS = [("Riemann's ζ: one factor for every prime.", ZA_ + 0.4, ZA_ + 3.7),
            ("ζ takes each point of the golden line to a point on the right.", ZA_ + 4.0, ZA_ + 9.0),
            ("When the path hits 0, ζ has a zero. Each zero sounds a note.", ZA_ + 9.4, ZA_ + 14.6),
            ("Higher zero, higher note: the tune of the next scene.", ZA_ + 14.9, ZA_ + 18.7),
            ("Riemann's intuition: all these zeros lie on this one line.", ZA_ + 19.0, ZA_ + 22.7)]

    def build(self):
        D = np.load(os.path.join(HERE, 'data', 'zeta_line.npy'))
        tt, re_, im_ = D[:, 0], D[:, 1], D[:, 2]
        st = self.START; LX = -5.9
        Y = lambda g: -2.5 + (g - 10) / 62 * 5.9                     # same heights as S5's zero dots
        tnow = lambda T: self.T0 + (self.T1 - self.T0) * min(max((T - st - self.S0) / (self.S1 - self.S0), 0), 1)
        O = np.array([-0.2, 0.1, 0]); K = 1.4
        P = lambda r, i: O + K * np.array([r, i, 0])
        PTS = np.c_[O[0] + K * re_, O[1] + K * im_, np.zeros(len(tt))]
        Z = [z for z in ZEROS if z <= self.T1]
        names = ["E♭", "B♭", "D♭", "F♭", "G♭", "A♭", "A", "B♭"]
        hits = CUES.get('zeta_hits', [st + self.S0 + (z - self.T0) * (self.S1 - self.S0) / (self.T1 - self.T0) for z in Z])
        LG = self.LONG_
        if LG:   # S5's axes (log x), and the first zero's wave there: -2 Re(x^rho / rho), rho = 1/2 + 14.13 i
            U0, U1 = CUES['ping_u']; NU = 900; uu = np.linspace(U0, U1, NU); xx_ = np.exp(uu)
            X0, X1, YS, H, SM = -4.3, 6.6, -0.55, 3.55, 60.0
            xs = X0 + (uu - U0) / (U1 - U0) * (X1 - X0); SYv = lambda v: YS + v / SM * H
            main = xx_ - math.log(2 * math.pi) - 0.5 * np.log(1 - xx_ ** -2.0)
            r0 = 0.5 + 1j * ZEROS[0]
            term0 = -2 * np.real(np.exp(r0 * uu) / r0) * math.exp(-3 * (ZEROS[0] / ZEROS[-1]) ** 2)
            EX = CUES.get('zwave_ex', 7.0)
            W0, W1 = st + self.DUR - 2.3, st + self.DUR - 0.3          # the wave unrolls, left to right
            lift = [-2.5 + (gm - 10) / 62 * 5.9 for gm in ZEROS[:16]]

        def draw():
            T = self.G(); g = VGroup()
            out = 1 - smooth01((T - (st + self.DUR - (3.2 if LG else 0.8))) / (1.0 if LG else 0.6))
            keep = 1.0 if LG else out                  # long version: the line and the zero dots stay for S5
            if LG and T >= W0 - 0.8:
                ax = smooth01((T - (W0 - 0.8)) / 0.8)
                g.add(Line([X0, YS, 0], [X1, YS, 0], color=DIM, stroke_width=1.2).set_stroke(opacity=ax))
                fr = (T - W0) / (W1 - W0)
                R = np.clip((fr * 1.25 * (X1 - X0) - (xs - X0)) / (0.25 * (X1 - X0)), 0, 1) if T > W0 else np.zeros(NU)
                R = R * R * (3 - 2 * R)
                cv = np.clip(SYv(main + EX * term0 * R), SYv(0) - 0.3, SYv(SM) + 0.3)   # as S5 clips it
                g.add(VMobject(stroke_width=2.4, stroke_color=INK).set_points_as_corners(
                    [np.array([a_, b_, 0]) for a_, b_ in zip(xs, cv)]).set_stroke(opacity=ax))
                if 0 < fr < 1.25:                       # the wave front, in gold
                    m_ = (R > 0.02) & (R < 0.98)
                    if m_.sum() > 2:
                        g.add(VMobject(stroke_width=3.2, stroke_color=GOLD).set_points_as_corners(
                            [np.array([a_, b_, 0]) for a_, b_ in zip(xs[m_], cv[m_])]).set_stroke(opacity=0.9 * ax))
                    g.add(Line([LX + 0.08, Y(ZEROS[0]), 0], [X0, cv[0], 0], color=GOLD, stroke_width=1.4).set_stroke(opacity=0.5 * ax * (1 - smooth01(fr - 0.2))))
                for i_ in range(8, 16):                 # S5's next eight zeros, not lit yet
                    g.add(Dot([LX, lift[i_], 0], radius=0.05, color=DIM).set_opacity(0.5 * ax))
            lb = smooth01((T - st - 0.3) / 1.0) * keep
            dk = smooth01((T - st - 3.0) / 1.0); base = dk * out
            eu = window(T, st + 0.3, st + 3.8, 0.5)
            if eu > 0.01:                               # Euler's product, one factor per prime, in that prime's colour
                parts = [("ζ(s)  =  ", INK), ("1/(1−2⁻ˢ)", GOLD), (" · ", DIM), ("1/(1−3⁻ˢ)", BLUE), (" · ", DIM),
                         ("1/(1−5⁻ˢ)", GREEN), (" · ", DIM), ("1/(1−7⁻ˢ)", RED), (" · · ·", DIM)]
                row = VGroup(*[Text(a, font=FONT, font_size=40, color=c) for a, c in parts]).arrange(RIGHT, buff=0.08)
                row.scale_to_fit_width(min(row.width, 10.5)).move_to([0.6, 0.9, 0])
                g.add(row.set_opacity(eu))
            if lb <= 0.01:
                return g
            tn = tnow(T)
            g.add(Line([LX, -2.7, 0], [LX, 3.7, 0], color=GOLD, stroke_width=2.4).set_stroke(opacity=0.85 * lb))
            g.add(Text("½ + i·t", font=FONT, font_size=22, color=DIM, slant=ITALIC).move_to([LX + 0.8, 3.55, 0]).set_opacity(lb * out))
            zo = smooth01((T - st - 1.1) / 0.6) * out                     # the 0 arrives with the ring that becomes it
            g.add(Circle(radius=0.13, color=INK, stroke_width=1.6).move_to(O).set_stroke(opacity=0.8 * zo))   # the target: 0
            g.add(Text("0", font=FONT, font_size=24, color=INK).move_to(O + np.array([-0.3, -0.3, 0])).set_opacity(zo))
            if dk <= 0.01:
                return g
            # the plane: axes through 0
            g.add(Line(P(-0.7, 0), P(3.3, 0), color=DIM, stroke_width=1).set_stroke(opacity=0.5 * base))
            g.add(Line(P(0, -1.8), P(0, 2.3), color=DIM, stroke_width=1).set_stroke(opacity=0.5 * base))

            g.add(Text("where ζ sends it", font=FONT, font_size=22, color=DIM, slant=ITALIC).move_to(P(1.4, 2.45)).set_opacity(base))
            for i_, h_ in enumerate(hits):                # the thread: each zero the path meets, down to its note
                if i_ < len(Z): self.thread_at(g, T, h_, [LX, Y(Z[i_]), 0], GOLD, op=base)
            n = int(np.searchsorted(tt, tn))
            if n >= 2:
                path = VMobject().set_points_as_corners(PTS[:n:2] if n > 4 else PTS[:n])
                g.add(path.set_stroke(INK, width=2, opacity=0.6 * base))
                tail = PTS[max(0, n - 120):n:2]
                if len(tail) >= 2:
                    g.add(VMobject().set_points_as_corners(tail).set_stroke(GOLD, width=3.2, opacity=0.9 * base))
            cur = PTS[min(n, len(tt) - 1)]
            here = np.array([LX, Y(tn), 0])
            if T < st + self.S1 + 0.3:
                g.add(DashedLine(here, cur, color=DIM, stroke_width=1, dash_length=0.08).set_stroke(opacity=0.35 * base))
            g.add(Dot(here, radius=0.075, color=INK).set_opacity(base))
            g.add(Dot(cur, radius=0.075, color=GOLD).set_opacity(base))
            ly = -9.0
            for k, (z, h) in enumerate(zip(Z, hits)):
                if T < h:
                    continue
                fl = math.exp(-(T - h) * 2.2)
                y = Y(z); yl = max(y, ly + 0.3); ly = yl          # labels keep their distance; a thin lead marks the dot
                if yl - y > 0.02:
                    g.add(Line([LX + 0.08, y, 0], [LX + 0.2, yl, 0], color=DIM, stroke_width=1).set_stroke(opacity=0.6 * base))
                if LG and k > 0:                          # fading into S5's unlit dots
                    q_ = 1 - out
                    g.add(Dot([LX, y, 0], radius=0.06 + 0.06 * fl - 0.01 * q_, color=interpolate_color(ManimColor(GOLD), ManimColor(DIM), q_)).set_opacity(dk * (1 - 0.5 * q_)))
                elif LG:                                  # the first zero stays gold: its wave is coming
                    pz = math.exp(-max(0, T - W0) * 2.0) * (T >= W0)
                    g.add(Dot([LX, y, 0], radius=0.07 + 0.05 * fl + 0.05 * pz, color=GOLD).set_opacity(dk))
                    if pz > 0.02:
                        g.add(Circle(radius=0.08 + 0.4 * (1 - pz), color=GOLD, stroke_width=2).move_to([LX, y, 0]).set_stroke(opacity=pz))
                else:
                    g.add(Dot([LX, y, 0], radius=0.06 + 0.06 * fl, color=GOLD).set_opacity(base))
                g.add(Text(f"{z:.2f}", font=FONT, font_size=19, color=INK).move_to([LX + 0.6, yl, 0]).set_opacity(base * out * (0.6 + 0.4 * fl)))
                if k < len(names):
                    g.add(Text(names[k], font=FONT, font_size=19, color=GOLD).move_to([LX + 1.17, yl, 0]).set_opacity(base * out * (0.6 + 0.4 * fl)))
                if fl > 0.02:
                    g.add(Dot(O, radius=0.13, color=GOLD).set_opacity(base * fl))
                    g.add(Circle(radius=0.08 + 0.55 * (1 - fl), color=GOLD, stroke_width=2).move_to(O).set_stroke(opacity=base * fl))
                    g.add(Circle(radius=0.08 + 0.4 * (1 - fl), color=GOLD, stroke_width=2).move_to([LX, y, 0]).set_stroke(opacity=base * fl))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- S5
class S5(Timed):
    PROG = ("after Op. 110 · Arioso", [2.6, 3.6, 0], 96.6, 102.5)
    LONG_ = 'SR' in CUES.get('order', [])
    HAND_IN = None if LONG_ else ([-5.9, -2.7, 0], [-5.9, 3.7, 0], [-5.9, -2.7, 0], [-5.9, 3.7, 0])   # SZ hands over the same line
    HAND_OUT = None if LONG_ else ([-5.9, -2.7, 0], [-5.9, 3.7, 0])
    NO_VEIL = LONG_          # long version: the stair unbends from log x to x and runs straight into the Arioso
    START, DUR = 96.0, 48.0
    SC = CUES.get('s5_scale', 1.0)
    CAPS = [("Each dot is a place where ζ is zero. Each one gives a wave.", 96.8, 102.6),
            ("Add more waves, and the curve turns into stairs.", 103.0, 109.7),
            ("Every step is a prime, or a prime's power, like 4 or 9.", 110.2, 115.4),
            ("Each prime sings a ratio of the chord: ×p in major, ÷p in minor.", 116.2, 122.6),
            ("Each prime keeps its own beat. Where one plays alone, the stair steps up.", 123.4, 128.6),
            ("Bigger primes sing too, mostly between the piano's keys.", 128.9, 132.0 if LONG_ else 134.4)]
    if LONG_:   # the first zero's wave came in from SZ: say what the dot's height has to do with it
        CAPS[0] = ("Each zero gives a wave. The higher the zero, the faster its wave.", 96.8, 102.6)
    if LONG_:   # (not in the reading-time holds: S5's last seconds keep their tempo, the pulse lands on the Arioso)
        CAPS = CAPS + [("The primes' ritardando: going back down, the steps spread apart.", 132.3, 136.0)]

    def build(self):
        U0, U1 = CUES['ping_u']
        PT0, PDUR = CUES['ping_t0'], CUES['ping_dur']
        pings = {int(k): v for k, v in CUES['pings'].items()}
        NU = 900
        u = np.linspace(U0, U1, NU); x = np.exp(u)
        w = np.exp(-3 * (ZEROS / ZEROS[-1]) ** 2)
        rho = 0.5 + 1j * ZEROS
        terms = -2 * np.real(np.exp(np.outer(rho, u)) / rho[:, None]) * w[:, None]
        cum = np.vstack([np.zeros(NU), np.cumsum(terms, axis=0)])
        main = x - math.log(2 * math.pi) - 0.5 * np.log(1 - x ** -2.0)
        pp = []
        for p in range(2, 61):
            if all(p % q for q in range(2, int(p ** .5) + 1)):
                k = p
                while k <= 60:
                    pp.append((k, p)); k *= p
        stair = np.array([sum(math.log(p) for k, p in pp if k <= xx) for xx in x])
        spikes = -(np.cos(np.outer(ZEROS, u)) * w[:, None]).sum(0)
        spikes = np.clip(spikes / np.abs(spikes).max(), -0.15, 1)
        _uu = np.linspace(0.55, 4.1, 3000)          # the breath the Arioso follows (same sum as the score)
        _S = -(np.exp(-(ZEROS / 60) ** 2)[:, None] * np.cos(np.outer(ZEROS, _uu))).sum(0); _S = np.clip(_S / _S.max(), 0, 1)
        X0, X1 = -4.3, 6.6
        YS, H = -0.55, 3.55
        SM = 60.0
        xs0 = X0 + (u - U0) / (U1 - U0) * (X1 - X0)
        XP0 = lambda v: X0 + (math.log(v) - U0) / (U1 - U0) * (X1 - X0)
        SY0_ = lambda v: YS + v / SM * H
        # long version: log x unbends into x, onto the Arioso's own axes (SR: x at 0.198 per unit, y at 0.085 from -2.2)
        UNB = CUES.get('unbend') if self.LONG_ else None
        XN = lambda v: -5.9 + v * 0.198
        rho5 = 0.5 + 1j * ZEROS[:512]; w5 = np.exp(-3 * (ZEROS[:512] / ZEROS[511]) ** 2)
        sr_curve = main_sr = None
        if UNB:
            sr_curve = x - math.log(2 * math.pi) - 0.5 * np.log(1 - x ** -2.0) + (-2 * np.real(np.exp(np.outer(rho5, u)) / rho5[:, None]) * w5[:, None]).sum(0)
        DESC = CUES.get('descent') if UNB else None   # the way back: [prime, authored time], 59 down to 2
        def dflash(k, t):                             # a step lights again as the count comes back down through it
            if not DESC: return 0.0
            for p_, tp_ in DESC:
                if p_ == k: return math.exp(-max(0, t - tp_) * 4) * (t >= tp_)
            return 0.0
        mk = [0.0]                                   # the unbending, 0 -> 1, set each frame
        XP = lambda v: XP0(v) + mk[0] * (XN(v) - XP0(v))
        SY = lambda v: SY0_(v) + mk[0] * (-2.2 + 0.085 * v - SY0_(v))
        LX = -5.9
        EXZ = CUES.get('zwave_ex', 7.0) - 1
        an = CUES['arioso_notes']
        steps = [1, 2, 4, 8, 16, 32, 64]
        ptime = lambda k: PT0 + PDUR * (math.log(k) - U0) / (U1 - U0)

        def Nof(t):
            if t < an[0]: return 0
            if t < an[6]:
                i = max(j for j in range(7) if an[j] <= t)
                return steps[i]
            return int(min(600, 64 * math.exp((t - an[6]) / (110.1 - an[6]) * math.log(600 / 64))))

        def draw():
            t = self.G()
            g = VGroup()
            mk[0] = mm = smooth01((t - UNB[0]) / (UNB[1] - UNB[0])) if UNB else 0.0
            om = 1 - mm                                     # what only belongs to log x fades as it unbends
            xs = xs0 + mm * (XN(x) - xs0)
            L_ = lambda a_, b_: a_ + mm * (b_ - a_)
            base = 1.0 if UNB else smooth01((t - 96.1) / 1.0) * (1 - smooth01((t - 134.6) / 1.0))   # long: SZ left it all on screen
            g.add(Line([LX, L_(-2.7, -2.3), 0], [LX, L_(3.7, 3.2), 0], color=GOLD, stroke_width=2).set_stroke(opacity=0.8 * base))
            g.add(Line([L_(X0, LX), L_(YS, -2.2), 0], [L_(X1, XN(61)), L_(YS, -2.2), 0], color=DIM, stroke_width=1.2).set_stroke(opacity=base))
            if mm > 0:
                for v in range(10, 61, 10):
                    g.add(Text(str(v), font=FONT, font_size=18, color=DIM).move_to([XN(v), -2.45, 0]).set_opacity(0.8 * base * mm))
                g.add(Text("x", font=FONT, font_size=24, color=DIM, slant=ITALIC).move_to([XN(61) + 0.2, -2.25, 0]).set_opacity(base * mm))
            N = Nof(t)
            for i, gm in enumerate(ZEROS[:16]):
                y = L_(-2.5 + (gm - 10) / 62 * 5.9, -2.0 + (gm - 10) / 62 * 4.9)
                lit = i < N
                j = 0 if i == 0 else max(jj for jj in range(7) if steps[jj - 1 if jj else 0] <= i) if i < 64 else -1
                new = math.exp(-max(0, t - an[j]) * 2.5) * (t >= an[j]) if j >= 0 else 0
                if UNB and i == 0 and t < an[0]:       # still sending its wave (SZ)
                    g.add(Dot([LX, y, 0], radius=0.07, color=GOLD)); continue
                g.add(Dot([LX, y, 0], radius=(0.07 if lit else 0.05) + 0.07 * new * lit, color=GOLD if new > 0.2 and lit else (INK if lit else DIM)).set_opacity(base * (1 if lit else 0.5)))
            g.add(Text(f"{N} zero{'s' if N != 1 else ''} of ζ", font=FONT, font_size=26, color=DIM).move_to([LX + 1.2, 3.75, 0]).set_opacity(base * om * smooth01((t - 96.1) / 1.0)))
            if N > 16:
                g.add(Text(f"+ {N - 16} more, higher", font=FONT, font_size=20, color=DIM, slant=ITALIC).move_to([LX + 1.2, 3.38, 0]).set_opacity(base * om))
            # target staircase (faint)
            sv = SY(stair)
            g.add(VMobject(stroke_width=2, stroke_color=GOLD).set_points_as_corners(
                [np.array([xx, yy, 0]) for xx, yy in zip(xs, sv)]).set_stroke(opacity=L_(0.5, 0.45) * base * smooth01((t - 97.5) / 2)))
            # approximation with N zeros (unbending, it becomes the Arioso's own curve, 512 zeros)
            av = main + cum[N]
            if UNB and t < 98.0:                     # SZ's exaggerated wave of the first zero settles to its true size
                av = av + (EXZ * (1 - smooth01((t - 96.0) / 1.6)) + (1 if N == 0 else 0)) * cum[1]
            if mm > 0: av = av + mm * (sr_curve - av)
            approx = np.clip(SY(av), SY(0) - 0.3 * om, SY(SM) + 0.3)
            bright = 1 + 0.6 * max([math.exp(-max(0, t - a_) * 3) * (t >= a_) for a_ in an[:7]] + [0])
            g.add(VMobject(stroke_width=L_(2.4 * bright, 2.6), stroke_color=INK).set_points_as_corners(
                [np.array([xx, yy, 0]) for xx, yy in zip(xs, approx)]).set_stroke(opacity=base))
            # small spike strip (what the ear hears)
            sop = smooth01((t - 109.0) / 1.5) * base * om
            if sop > 0:
                SY0 = -2.45
                br = float(np.interp(U0 + (U1 - U0) * (t - PT0) / PDUR, _uu, _S)) if PT0 <= t < PT0 + PDUR else 0.0
                g.add(VMobject(stroke_width=1.4 + 2.2 * br, stroke_color=RED).set_points_as_corners(
                    [np.array([xx, SY0 + 0.75 * yy, 0]) for xx, yy in zip(xs, spikes)]).set_stroke(opacity=(0.45 + 0.5 * br) * sop))
            if t >= PT0:
                ph = min(1, (t - PT0) / PDUR)
                px = X0 + ph * (X1 - X0)
                g.add(Line([px, -2.6, 0], [px, YS + H + 0.2, 0], color=GOLD, stroke_width=1.2).set_stroke(opacity=0.5 * base * (ph < 1) * om))
                for k, p in pp:
                    tp = ptime(k)
                    if t < tp or k > 59: continue
                    age = t - tp
                    flash = math.exp(-age * 3)
                    isprime = (k == p)
                    xk = XP(k)
                    top = SY(sum(math.log(q) for kk, q in pp if kk <= k))
                    if isprime:
                        df = dflash(k, t)
                        if df > 0.01: flash = 0.0          # the climb's flash is long gone; this is the way back
                        g.add(Dot([xk, top, 0], radius=0.045 + 0.09 * flash, color=RED).set_opacity(base * om))
                        self.thread_at(g, t, tp, [xk, top, 0], RED, op=base * om)   # the thread: the prime's step, down to its note
                        g.add(Text(str(k), font=FONT, font_size=L_(24 + 12 * flash, 17) + 11 * df, color=RED).move_to([xk + L_(-0.18, -0.04), top + 0.3, 0]).set_opacity(base))
                        nl = CUES.get('prime_names', {}).get(str(k)) or (UNDER_OF(k) + (' · no key' if k == 11 else ''))
                        keep = 1.0 if k <= 7 else smooth01(1.15 - age)   # past 7 the names come and go: too close to sit together
                        keep *= om * smooth01((t - 116.2) / 0.8)   # names only once the caption says what they are
                        if keep > 0: g.add(Text(nl, font=FONT, font_size=(17 if k <= 11 else 15) + 9 * flash, color=GOLD, slant=ITALIC).move_to([xk + 0.1, top + 0.68, 0]).set_opacity(base * keep * (0.55 + 0.45 * flash)))
                    else:
                        g.add(Text(str(k), font=FONT, font_size=L_(19, 14), color=DIM).move_to([xk + L_(-0.16, 0.1), top + L_(0.25, 0.2), 0]).set_opacity(0.8 * base))
                # the sieve as a drum part: one lane per prime (2, 3, 5, 7, then the bigger ones together)
                LN = [2, 3, 5, 7, 0]
                for j, q in enumerate(LN):
                    yl = YS - 0.26 - 0.2 * j; col = PCOL.get(q, DIM)
                    g.add(Line([X0, yl, 0], [X1, yl, 0], color=col, stroke_width=0.6).set_stroke(opacity=0.25 * base * om))
                    g.add(Text(str(q) if q else "11+", font=FONT, font_size=18, color=col).move_to([X0 - 0.36, yl, 0]).set_opacity(0.8 * base * om))
                for n in range(2, 61):
                    tn = ptime(n)
                    if t < tn: continue
                    fl = math.exp(-(t - tn) * 3)
                    fs = [q for q in range(2, n + 1) if n % q == 0 and all(q % r for r in range(2, int(q ** .5) + 1))]
                    for q in fs:
                        j = LN.index(q) if q <= 7 else 4
                        born = q == n
                        pos = [XP0(n), YS - 0.26 - 0.2 * j, 0]
                        g.add(Dot(pos, radius=(0.042 if born else 0.026) + 0.05 * fl, color=PCOL.get(q, INK))
                              .set_opacity(base * om * (0.55 + 0.45 * fl)))
                        if born and fl > 0.03:
                            g.add(Circle(radius=0.05 + 0.3 * (1 - fl), color=PCOL.get(q, INK), stroke_width=1.5).move_to(pos).set_stroke(opacity=base * om * fl))
            if DESC and t >= DESC[0][1] - 0.05:          # a light walks back down the stair, step by step
                tops = [(p_, tp_, XP(p_), SY(sum(math.log(q) for kk, q in pp if kk <= p_))) for p_, tp_ in DESC]
                j = max([i_ for i_, d_ in enumerate(tops) if d_[1] <= t] + [0])
                p_, tp_, xa, ya = tops[j]
                if j + 1 < len(tops):
                    _, tq_, xb, yb = tops[j + 1]
                    f_ = smooth01((t - tp_) / max(0.05, 0.7 * (tq_ - tp_)))
                    xa, ya = xa + f_ * (xb - xa), ya + f_ * (yb - ya)
                g.add(Dot([xa, ya, 0], radius=0.11, color=GOLD).set_opacity(0.35 * base))
                g.add(Dot([xa, ya, 0], radius=0.06, color=GOLD).set_opacity(0.95 * base))
            g.add(Text("log x", font=FONT, font_size=24, color=DIM, slant=ITALIC).move_to([X1 - 0.2, YS - 0.3, 0]).set_opacity(base * om))
            g.add(Text("all the waves, added", font=FONT, font_size=20, color=RED, slant=ITALIC).move_to([X0 + 1.2, -2.0, 0]).set_opacity(0.8 * base * om))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- SV (long version only)
class SV(Timed):
    VA_, VD_ = CUES.get('var_span', [305.0, 65.0])
    START, DUR = VA_, VD_
    PROG = ("variations on the sieve, after Op. 111", [2.6, 3.6, 0], VA_ + 0.6, VA_ + 8.6)
    NO_VEIL = True           # SR's primes land in this grid; at the end the grid's first 30 become the signs of SI
    CAPS = [("The zeros' theme, slowly. Then four variations: one more prime each time.", VA_ + 1.0, VA_ + 9.6),
            ("Count, and let 2 play every second number. What's left over is odd.", VA_ + 10.2, VA_ + 20.8),
            ("Add 3: it knocks out 9 and 15. 2 and 3 meet every 6.", VA_ + 21.4, VA_ + 33.0),
            ("Add 5. All three meet at 30: the whole chord.", VA_ + 33.6, VA_ + 46.3),
            ("Add 7. Up to 120, every number left over but 1 is a prime.", VA_ + 46.9, VA_ + 63.4)]

    def build(self):
        VA, VD = self.VA_, self.VD_
        vs = CUES['vars']                                   # [active primes, N, count length, start]
        cell = lambda n: (-5.0 + ((n - 1) % 12) * 0.98, 2.85 - ((n - 1) // 12) * 0.6)
        XN = lambda n: -5.9 + n * 0.198
        YB, STP = -2.1, 0.13
        new_ = lambda n, act: n > 1 and not any(n % p == 0 for p in act if p < n)   # nothing smaller plays it
        PR60 = [p for p in range(2, 61) if all(p % q for q in range(2, int(p ** .5) + 1))]
        pi_pts = [np.array([XN(1), YB, 0])]
        for k_, p in enumerate(PR60):
            pi_pts += [np.array([XN(p), YB + k_ * STP, 0]), np.array([XN(p), YB + (k_ + 1) * STP, 0])]
        pi_pts.append(np.array([XN(60), YB + len(PR60) * STP, 0]))
        def factors(n):                                  # with repeats: 12 -> 2, 2, 3
            out_, m_, p = [], n, 2
            while m_ > 1:
                while m_ % p == 0: out_.append(p); m_ //= p
                p += 1
            return out_
        SIX = lambda k: -5.6 + 11.2 * k / 32               # SI's sign row (x up to 32)
        B0 = VA + VD - 2.4                                 # the bridge into SI: its last 2.4 s

        def draw():
            t = self.G()
            g = VGroup()
            base = smooth01((t - VA - 0.2) / 1.0)
            br = smooth01((t - B0) / 1.8)                  # 0 -> 1: the grid's 1..30 fly to SI's row
            gone = 1 - smooth01((t - B0 + 0.3) / 0.7)      # stair, axis, legend, 31..60 leave first
            g.add(Line([-5.9, -2.7, 0], [-5.9, 3.7, 0], color=GOLD, stroke_width=2).set_stroke(opacity=0.8))
            g.add(Line([-5.9, YB, 0], [6.1, YB, 0], color=DIM, stroke_width=1.0).set_stroke(opacity=0.6 * gone))
            g.add(VMobject(stroke_width=1.4, stroke_color=GOLD).set_points_as_corners(pi_pts).set_stroke(
                opacity=gone * (0.25 + 0.65 * (1 - smooth01((t - VA - 0.4) / 1.6)))))   # SR's stair, now the target
            if t < VA + 2.2:                               # SR's primes, landed in their squares
                for p in PR60:
                    x, y = cell(p)
                    g.add(Text(str(p), font=FONT, font_size=22, color=RED).move_to([x, y, 0]).set_opacity(1 - smooth01((t - VA - 0.4) / 1.6)))
            if br > 0:                                     # each number takes all its primes along, repeats included
                for n in range(1, 31):
                    x, y = cell(n); f_ = smooth01((br - 0.3 * (n / 30)) / 0.7)
                    p_ = np.array([x + (SIX(n) - x) * f_, y + (3.3 - y) * f_, 0])
                    g.add(Text(str(n), font=FONT, font_size=22 - 9 * f_, color=interpolate_color(ManimColor(INK), ManimColor(DIM), f_)).move_to(p_).set_opacity(0.9))
                    fs = factors(n); dy = -0.25 + (0.25 - 0.35) * f_
                    for j, p in enumerate(fs):
                        g.add(Dot(p_ + np.array([0.08 * (j - (len(fs) - 1) / 2), dy, 0]), radius=0.034,
                                  color=PCOL.get(p, INK)).set_opacity(0.95))
            base0, base = base, base * gone
            cur = max(i for i in range(len(vs)) if t >= vs[i][3] - 0.3 or i == 0)
            act, N, Q, s0 = vs[cur]
            end_ = s0 + max(N, 8) * Q                       # this variation's last count; a held breath follows
            nxt = vs[cur + 1] if cur < len(vs) - 1 else None
            vis = 1.0 if nxt is None else 1 - smooth01((t - end_ - 0.2) / max(0.3, nxt[3] - 0.5 - end_))
            for j, q in enumerate((2, 3, 5, 7)):            # which primes are playing; the next one lights with its note
                on_ = q in act
                cm = nxt is not None and q in nxt[0] and not on_
                a_ = smooth01((t - end_ - 0.35) / 0.3) if cm else 0.0
                fl_ = math.exp(-max(0.0, t - end_ - 0.35) * 3) * a_
                g.add(Text(str(q), font=FONT, font_size=30 + 10 * fl_, color=PCOL[q] if (on_ or a_ > 0.5) else DIM)
                      .move_to([-5.3 + 0.45 * j, 3.6, 0]).set_opacity(base * (1.0 if on_ else 0.25 + 0.75 * a_)))
            for n in range(1, 61):
                if n <= 30 and br > 0: continue
                x, y = cell(n)
                tn = s0 + (n - 1) * Q
                base = base0 if n <= 30 else base0 * gone
                if cur == 0 or n > N or t < tn:
                    g.add(Text(str(n), font=FONT, font_size=22, color=DIM).move_to([x, y, 0]).set_opacity(0.22 * base))
                    continue
                fl = math.exp(-(t - tn) * 4)
                hit = [p for p in act if n % p == 0]
                left = n > 1 and not hit
                prime = n in act or (left and len(act) == 4)
                col = RED if prime else (INK if left or n == 1 else DIM)
                g.add(Text(str(n), font=FONT, font_size=22 + 8 * fl, color=col).move_to([x, y, 0]).set_opacity(base * vis * (1.0 if prime or left else 0.75)))
                for j, p in enumerate(hit):
                    g.add(Dot([x + 0.13 * (j - (len(hit) - 1) / 2), y - 0.25, 0], radius=0.034 + 0.03 * fl, color=PCOL[p]).set_opacity(base * vis))
                if left:
                    self.thread_at(g, t, tn, [x, y - 0.25, 0], RED if prime else GOLD, op=base * vis)   # survivors only, not a web
                    g.add(Circle(radius=0.25, color=RED if prime else GOLD, stroke_width=1.3 + 1.5 * fl).move_to([x, y, 0]).set_stroke(opacity=base * vis * (0.55 + 0.45 * fl)))
            # one stair per variation: a step for every number nothing smaller plays; the old ones stay, fainter,
            # and each new prime pulls the stair down, until with 2, 3, 5, 7 it is the primes' own stair
            for k in range(1, cur + 1):
                a_, N_, Q_, s_ = vs[k]
                upto = N_ if k < cur else min(N_, int((t - s_) / Q_) + 1)
                if upto < 1: continue
                pts, h = [np.array([XN(1), YB, 0])], 0
                for n in range(2, upto + 1):
                    if new_(n, a_):
                        pts += [np.array([XN(n), YB + h * STP, 0]), np.array([XN(n), YB + (h + 1) * STP, 0])]; h += 1
                pts.append(np.array([XN(upto), YB + h * STP, 0]))
                last = k == cur
                colr = GOLD if (last and len(a_) == 4) else (INK if last else DIM)
                g.add(VMobject(stroke_width=2.2 if last else 1.4, stroke_color=colr).set_points_as_corners(pts).set_stroke(opacity=base * (0.9 if last else 0.4)))
                if last:
                    lab = "the primes, counted" if len(a_) == 4 else "left over, counted"
                    g.add(Text(f"{h}", font=FONT, font_size=22, color=colr).move_to([XN(upto) + 0.3, YB + h * STP + 0.2, 0]).set_opacity(base))
                    g.add(Text(lab, font=FONT, font_size=18, color=DIM, slant=ITALIC).move_to([-4.7, YB - 0.22, 0]).set_opacity(base))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- S6
class S6(Timed):
    MORPH_OUT = ('circle', [0, -1.7, 0], 0.3)
    START, DUR = 136.0, 40.0
    LONG_ = 'SI' in CUES.get('order', [])
    PROG = ("the fugue, the right way up" if LONG_ else "a fugue on the zeros, after Op. 110", [2.6, 3.6, 0], 136.5, 142.0)
    HAND_IN = ((([-5.6, 0.4, 0], [5.6, 0.4, 0]) if LONG_ else ([-5.9, -2.7, 0], [-5.9, 3.7, 0]))
               + ([-4.6, -2.55, 0], [-4.6, 3.85, 0]))   # the previous scene's line becomes Re = 1/2
    CAPS = [("The zeros' theme, the right way up.", 136.7, 139.2),
            ("Suppose one zero stepped off the line. Its note would grow too loud. Hear it?", 139.4, 143.8),
            ("The proof builds one number, a theta lift at a time.", 144.1, 148.6),
            ("Calculus pushes it down. But it is a whole number, not 0: at least 1.", 148.9, 153.6),
            ("With a zero off the line, it falls below 1. No whole number fits there.", 153.9, 159.4),
            ("So no zero can leave the line.", 159.7, 162.3),
            ("Every zero in the strip is on the line.", 162.6, 167.8),
            ("Nov 2026: a mathematician and an AI. A computer checked every line.", 168.0, 171.9),
            ("Days later, another team with AI: over 200 times shorter.", 172.2, 175.6)]

    def build(self):
        VZ = CUES['vise']; NOTES = sorted(VZ['notes']); NT_ = np.array([n[0] for n in NOTES])
        ENT = [e[0] for e in VZ['entries']]; CR, (B0, B1), LAND, FIN = VZ['crash'], VZ['back'], VZ['land'], VZ['fin']
        (O0, O1) = VZ['off']
        SX, W = -4.6, 1.6                      # the strip: Re 0..1, the line Re = 1/2 at SX
        ZS = list(ZEROS[:14])
        ZY = lambda gm: -2.3 + (gm - 10) / 52 * 5.9
        KOFF = 3                               # the 4th zero steps off: its note is the theme's A
        GX0, GX1 = -0.5, 4.2; GXC = (GX0 + GX1) / 2
        GV = lambda v: -2.1 + v * 1.25         # the vise: values 0 .. 3.2
        LEV = [2.6, 2.3, 2.02, 1.77, 1.55, 1.36, 1.2]
        def off(t): return float(np.interp(t, [O0, O1, B0, B1], [0, 1, 1, 0]))
        def ceil(t):
            c = 3.2
            for e, l in zip(ENT, LEV):
                if t >= e: c += (l - c) * smooth01((t - e) / 0.35)
            if t >= CR - 0.25: c += (0.62 - c) * smooth01((t - CR + 0.25) / 0.25)
            if t >= B0: c += (1.45 - c) * smooth01((t - B0) / (B1 - B0))
            if t >= LAND: c += (1.13 - c) * smooth01((t - LAND) / 0.5)      # on the line: it rests on the number
            return c
        assert LEV[-1] > 1 > 0.62 and len(LEV) == len(ENT)

        def draw():
            t = self.G()
            g = VGroup()
            base = smooth01((t - 136.1) / 1.0)
            out = 1 - smooth01((t - 167.6) / 0.8)
            v = base * out
            o = off(t); beta = 0.5 + 0.28 * o
            nk = sum(1 for e in ENT if t >= e)
            pz = lambda k: np.array([SX, ZY(ZS[k]), 0])
            prog = np.array([SX + (beta - 0.5) * 2 * W, ZY(ZS[KOFF]), 0]); twin = np.array([SX - (beta - 0.5) * 2 * W, ZY(ZS[KOFF]), 0])
            fin6 = smooth01((t - FIN) / 0.3) * math.exp(-max(0.0, t - FIN) * 1.2)
            if v > 0.005:
                strip = Rectangle(width=2 * W, height=6.4, stroke_width=1, color=DIM).move_to([SX, 0.65, 0])
                strip.set_fill(BLUE, opacity=0.05 * v).set_stroke(opacity=0.6 * v)
                g.add(strip)
                for x_, tx in ((SX - W, "0"), (SX, "½"), (SX + W, "1")):
                    g.add(Text(tx, font=FONT, font_size=22, color=GOLD if tx == "½" else DIM).move_to([x_, -2.78, 0]).set_opacity(v))
                g.add(Line([SX, -2.55, 0], [SX, 3.85, 0], color=GOLD, stroke_width=2.5 * (1 + 2.5 * fin6)).set_stroke(opacity=v))
                for k, gm in enumerate(ZS):
                    if k == KOFF and o > 0.01:
                        continue
                    sing = max([math.exp(-(t - n_[0]) * 4) for n_ in NOTES if n_[3] == k and n_[2] in ('theme', 'off', 'home') and 0 <= t - n_[0] < 1] + [0])
                    g.add(Dot(pz(k), radius=0.05 + 0.05 * sing, color=GOLD if k < 8 else INK).set_opacity(v * (0.95 if k < 8 else 0.6)))
                if o > 0.01:                                   # the zero off the line: it swells (x^beta); its mirror fades
                    gr = 1 + 0.12 * nk if t < CR + 0.1 else 1.84
                    col = interpolate_color(ManimColor(GOLD), ManimColor(RED), min(1.0, o * 1.5))
                    g.add(DashedLine(twin, prog, color=RED, stroke_width=1.2).set_stroke(opacity=0.45 * v * o))
                    g.add(Dot(prog, radius=0.06 + 0.11 * o * gr, color=col).set_opacity(v))
                    g.add(Circle(radius=0.08 * o / (1 + 0.25 * nk), color=RED, stroke_width=1.5).move_to(twin).set_stroke(opacity=0.85 * v * o))
                    lab = v * smooth01((o - 0.3) / 0.5)
                    g.add(Text("off the line: its note, A", font=FONT, font_size=20, color=RED, slant=ITALIC)
                          .next_to(prog, RIGHT, buff=0.2 + 0.11 * o * gr).set_opacity(lab))
                    g.add(Text("its mirror", font=FONT, font_size=18, color=RED, slant=ITALIC).next_to(twin, LEFT, buff=0.15).set_opacity(0.8 * lab))
            # the vise
            va = smooth01((t - 141.8) / 1.0) * out
            if va > 0.005:
                g.add(Rectangle(width=GX1 - GX0, height=GV(1) - GV(0), stroke_width=0).set_fill("#2a1e24", opacity=va).move_to([GXC, (GV(0) + GV(1)) / 2, 0]))
                g.add(Text("no whole number here", font=FONT, font_size=20, color=DIM, slant=ITALIC).move_to([GXC, (GV(0) + GV(1)) / 2, 0]).set_opacity(va))
                g.add(Line([GX0, GV(0), 0], [GX1, GV(0), 0], color=DIM, stroke_width=1.2).set_stroke(opacity=va))
                g.add(Line([GX0, GV(1), 0], [GX1, GV(1), 0], color=INK, stroke_width=4).set_stroke(opacity=va))
                g.add(Text("0", font=FONT, font_size=22, color=DIM).move_to([GX0 - 0.25, GV(0), 0]).set_opacity(va))
                g.add(Text("1", font=FONT, font_size=26, color=INK).move_to([GX0 - 0.25, GV(1), 0]).set_opacity(va))
                g.add(Text("floor: a whole number, not 0", font=FONT, font_size=18, color=INK, slant=ITALIC)
                      .move_to([0, GV(1) - 0.24, 0]).align_to([GX1 + 0.25, 0, 0], LEFT).set_opacity(0.8 * va))
                c = ceil(t); yc = GV(c); cc = RED if c < 1 else BLUE
                hit = max([math.exp(-(t - e) * 4) for e in ENT if t >= e] + [0])
                g.add(Rectangle(width=GX1 - GX0, height=0.13, stroke_width=0).set_fill(cc, opacity=0.85 * va).move_to([GXC, yc + 0.065, 0]))
                if hit > 0.02 and t < CR:
                    g.add(Rectangle(width=GX1 - GX0, height=0.13, color=GOLD, stroke_width=2.5).move_to([GXC, yc + 0.065, 0]).set_stroke(opacity=hit * va))
                g.add(Text("ceiling: what calculus allows", font=FONT, font_size=18, color=cc, slant=ITALIC)
                      .move_to([0, max(yc, GV(1)) + 0.3, 0]).align_to([GX1 + 0.25, 0, 0], LEFT).set_opacity(0.8 * va))
                if nk:
                    g.add(Text(f"theta lifts: {nk}", font=FONT, font_size=22, color=GOLD, slant=ITALIC).move_to([GXC, GV(3.2) + 0.45, 0])
                          .set_opacity(va * (1 - window(t, CR, LAND, 0.3))))
                vis = 1.0 if t < CR else smooth01((t - (B1 - 0.6)) / 0.6)
                g.add(Dot([GXC, GV(1) + 0.17, 0], radius=0.15, color=GOLD).set_opacity(va * vis))
                cr = window(t, CR - 0.04, B0 + 0.3, 0.15)
                if cr > 0:
                    g.add(Rectangle(width=GX1 - GX0 + 0.12, height=GV(1.7) - GV(0) + 0.1, color=RED, stroke_width=3.5)
                          .move_to([GXC, (GV(1.7) + GV(0)) / 2, 0]).set_stroke(opacity=cr))
                    g.add(Text("no room", font=FONT, font_size=34, color=RED).move_to([GXC, GV(1.7) + 0.35, 0]).set_opacity(cr))
                g.add(Text("the shape of the proof, not its numbers", font=FONT, font_size=16, color=DIM, slant=ITALIC)
                      .move_to([GXC, GV(0) - 0.3, 0]).set_opacity(0.85 * va))
            if fin6 > 0.01:
                g.add(Rectangle(width=16, height=9, stroke_width=0).set_fill(GOLD, opacity=0.16 * fin6))
            # threads: every note from where it comes from, down to its key
            i0, i1 = int(np.searchsorted(NT_, t - 0.6)), int(np.searchsorted(NT_, t + 0.01))
            for t0, mm, kind, k in NOTES[i0:i1]:
                if kind == 'theme': pos, col, w_ = pz(k), GOLD, 1.6
                elif kind in ('off', 'home'): pos, col, w_ = prog, RED, 1.6 + 0.35 * nk
                elif kind == 'twin': pos, col, w_ = twin, RED, 1.0
                elif kind == 'pedal': pos, col, w_ = np.array([GXC, GV(1), 0]), INK, 1.4
                elif kind == 'crash': pos, col, w_ = np.array([GXC, GV(ceil(t)), 0]), RED, 2.2
                else: pos, col, w_ = np.array([SX, 0.65, 0]), GOLD, 1.8
                if kind == 'pedal' and va < 0.02:      # the floor's thread only once the floor is drawn
                    continue
                self.thread(g, t, t0, mm, pos, col, op=out * (va if kind == 'pedal' else 1), width=w_, life=0.9 if kind in ('crash', 'fin') else 0.5)
            fin = smooth01((t - 168.2) / 0.9)
            if fin > 0:
                x_ = smooth01((t - 171.8) / 0.4)
                g.add(Text("20 · XI · 2026", font=FONT, font_size=64, color=INK).move_to([0, 1.75, 0]).set_opacity(fin * (1 - x_)))
                g.add(Text("25 · XI · 2026", font=FONT, font_size=64, color=INK).move_to([0, 1.75, 0]).set_opacity(fin * x_))
                g.add(Text("Levent Alpöge, with Claude", font=FONT, font_size=28, color=DIM, slant=ITALIC).move_to([0, 0.95, 0]).set_opacity(fin * (1 - x_)))
                g.add(Text("Luke Sernau and team, with Claude", font=FONT, font_size=28, color=DIM, slant=ITALIC).move_to([0, 0.95, 0]).set_opacity(fin * x_))
                hc, hcents = CUES['home_chorale'], CUES['home_cents']
                cn = hcents[0]
                for j in range(1, len(hc)):
                    cn += (hcents[j] - hcents[j - 1]) * smooth01((t - hc[j]) / 0.45)
                k = (hcents[0] - cn) / hcents[0]
                lines = int(round(math.exp(math.log(17_000_000) + (math.log(76_149) - math.log(17_000_000)) * k)))
                g.add(Text(f"{lines:,} lines of Lean", font=FONT, font_size=40, color=GOLD).move_to([0, 0.1, 0]).set_opacity(fin))
                g.add(Text("Re(s) = ½", font=FONT, font_size=34, color=DIM, slant=ITALIC).move_to([0, -0.9, 0]).set_opacity(fin * smooth01((t - 171) / 1)))
                home = smooth01((t - hc[-1]) / 0.5)
                if home > 0:
                    g.add(Circle(radius=0.3 + 2.2 * home, color=GOLD, stroke_width=2).move_to([0, -1.7, 0]).set_stroke(opacity=0.5 * (1 - home)))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- SR (long version only, after the fugue)
class SR(Timed):
    RA_, RD_ = CUES.get('rep_span', [367.0, 48.0])
    START, DUR = RA_, RD_
    PROG = ("after Op. 110 · Arioso, ermattet", [2.6, 3.6, 0], RA_ + 0.6, RA_ + 8.6)
    HAND_IN = None           # S5 has already unbent its stair into this one: the picture runs straight on
    NO_VEIL = True           # and runs straight into the variations: the primes fly from their steps to the sieve's grid
    CAPS = [("The Arioso once more, a half step lower, and tired.", RA_ + 0.9, RA_ + 4.6),
            ("The hum under it is the zeros of ζ: each one a tone, higher for a higher zero.", RA_ + 4.9, RA_ + 8.9),
            ("Take the zeros away, half of them at a time: the steps wear down.", RA_ + 9.2, RA_ + 19.8),
            ("With no zeros left, only a smooth slope remains.", RA_ + 20.6, RA_ + 27.6),
            ("Give them back. Each chord doubles them; listen to the stair.", RA_ + 28.6, RA_ + 37.0),
            ("The stair is back: a step at every prime, and at every prime's power.", RA_ + 37.4, RA_ + 45.6)]

    def build(self):
        RA = self.RA_
        notes, chords = CUES['rep_notes'], CUES['rep_chords']
        # the hum (soundtrack.py): 512 zeros, each a tone from RA+1 on, gone when its half is taken away.
        # Here each is a faint gold grain, higher for a higher zero, as bright as its tone is loud.
        ZR = ZEROS[:512]; NZ = len(ZR)
        NK = {k: (2 ** (10 - k) if k <= 10 else 0) for k in range(2, len(notes))}
        t_in = RA + 1.0 + 3.5 * (np.arange(NZ) / NZ) ** 0.7
        t_off = np.array([min(notes[k] for k in NK if NK[k] <= i) for i in range(NZ)]) + 0.5
        fin = 1.8 + 3.0 * np.arange(NZ) / NZ
        amp = np.exp(-3 * (ZR / ZR[-1]) ** 2) / np.abs(0.5 + 1j * ZR); lum = (amp / amp[0]) ** 0.25
        rng = np.random.default_rng(7)
        gx = rng.uniform(-6.8, 6.8, NZ); gy = -2.3 + 5.9 * (ZR - ZR[0]) / (ZR[-1] - ZR[0])
        grains = VGroup(*[Dot([gx[i], gy[i], 0], radius=0.03, color=GOLD) for i in range(NZ)])

        def dust(m):
            t = self.G()
            env = np.clip((t - t_in) / fin, 0, 1) ** 2 * np.clip((t_off - t) / 0.5, 0, 1)
            tw = 0.75 + 0.25 * np.cos(0.9 * ZR / ZR[0] * t + np.arange(NZ))
            op = 0.75 * env * lum * tw
            for d_, o_ in zip(m, op):
                d_.set_opacity(float(o_))
        grains.add_updater(dust); dust(grains)
        self.add(grains)
        XN = lambda v: -5.9 + v * 0.198
        YB, SY = -2.2, 0.085
        x = np.linspace(1.5, 60.0, 1400)
        rho = 0.5 + 1j * ZEROS[:512]
        w = np.exp(-3 * (ZEROS[:512] / ZEROS[511]) ** 2)
        terms = -2 * np.real(np.exp(np.outer(rho, np.log(x))) / rho[:, None]) * w[:, None]
        cum = np.vstack([np.zeros(len(x)), np.cumsum(terms, axis=0)])
        main = x - math.log(2 * math.pi) - 0.5 * np.log(1 - x ** -2.0)
        pp = []
        for p in range(2, 61):
            if all(p % q for q in range(2, int(p ** .5) + 1)):
                k = p
                while k <= 60:
                    pp.append((k, p)); k *= p
        psi = lambda v: sum(math.log(p) for k, p in pp if k <= v)
        stair = np.array([psi(v) for v in x])
        xs = XN(x)
        LX = -5.9

        def level(t):                                   # (N before, N after, blend) at time t
            seq = [(RA - 1, 512)]
            for k, tn in enumerate(notes):
                if k >= 2: seq.append((tn, 2 ** (10 - k) if k <= 10 else 0))
            for j, tc in enumerate(chords): seq.append((tc, 2 ** j))
            prev, cur, at = 512, 512, -1e9
            for a, n_ in seq:
                if t >= a: prev, cur, at = cur, n_, a
            return prev, cur, smooth01((t - at) / 0.35)

        def draw():
            t = self.G()
            g = VGroup()
            # into the variations: the powers' steps flatten and every prime's step becomes 1 (psi -> pi, on the
            # sieve's scale), then each prime flies up to its square in the sieve's grid
            pf = smooth01((t - RA - 45.6) / 1.2); fly = smooth01((t - RA - 46.9) / 1.1)
            base = 1 - smooth01((t - RA - 45.4) / 0.8)    # what belongs to the zeros only
            fin = smooth01((t - RA - 0.5) / 1.6)          # only the new words fade in
            YV, STV = -2.1, 0.13                          # SV's axis and step
            g.add(Line([LX, YB - 0.1 - 0.4 * pf, 0], [LX, 3.2 + 0.5 * pf, 0], color=GOLD, stroke_width=2).set_stroke(opacity=0.8))
            g.add(Line([LX, YB + 0.1 * pf, 0], [XN(61) + (6.1 - XN(61)) * pf, YB + 0.1 * pf, 0], color=DIM, stroke_width=1.2 - 0.2 * pf).set_stroke(opacity=1 - 0.4 * pf))
            sy_ = lambda v, ps: (1 - pf) * (YB + SY * ps) + pf * (YV + STV * sum(1 for k_, p_ in pp if k_ == p_ and k_ <= v))
            g.add(VMobject(stroke_width=2 + 0.2 * pf, stroke_color=GOLD).set_points_as_corners(
                [np.array([a, sy_(v, b), 0]) for a, v, b in zip(xs, x, stair)]).set_stroke(opacity=0.45 + 0.45 * pf))
            if pf > 0:
                for kk, p in pp:
                    if kk != p: continue
                    c_ = np.array([-5.0 + ((p - 1) % 12) * 0.98, 2.85 - ((p - 1) // 12) * 0.6, 0])
                    a_ = np.array([XN(p) - 0.04, sy_(p, psi(p)) + 0.3, 0])
                    f_ = smooth01((fly - 0.25 * (p / 60)) / 0.75)   # small primes leave first
                    g.add(Text(str(p), font=FONT, font_size=17 + 5 * f_, color=RED).move_to(a_ + (c_ - a_) * f_).set_opacity(pf))
            if base < 0.005: return g
            n0, n1, k = level(t)
            N = n1 if k > 0.5 else n0
            for v in range(10, 61, 10):
                g.add(Text(str(v), font=FONT, font_size=18, color=DIM).move_to([XN(v), YB - 0.25, 0]).set_opacity(0.8 * base))
            # the zeros on the gold line (the first 16), lit while they are in
            for i, gm in enumerate(ZEROS[:16]):
                y = YB + 0.2 + (gm - 10) / 62 * 4.9
                lit = i < N
                g.add(Dot([LX, y, 0], radius=0.07 if lit else 0.05, color=INK if lit else DIM).set_opacity(base * (1 if lit else 0.45)))
            g.add(Text(f"{N} zero{'s' if N != 1 else ''} of ζ", font=FONT, font_size=26, color=DIM).move_to([LX + 1.3, 3.55, 0]).set_opacity(base * fin))
            # the stair itself, faint, and the curve the zeros build
            curve = main + cum[n0] + (cum[n1] - cum[n0]) * k
            g.add(VMobject(stroke_width=2.6, stroke_color=INK).set_points_as_corners(
                [np.array([a, YB + SY * b, 0]) for a, b in zip(xs, curve)]).set_stroke(opacity=base))
            # where the steps are: primes in red, their powers dim, once the curve is sharp enough to show them
            sharp = smooth01((math.log2(max(N, 1)) - 6) / 2.5) if N > 0 else 0.0
            if sharp > 0.01:
                for kk, p in pp:
                    top = YB + SY * psi(kk)
                    if kk == p:
                        if pf > 0: continue
                        g.add(Text(str(kk), font=FONT, font_size=17, color=RED).move_to([XN(kk) - 0.04, top + 0.3, 0]).set_opacity(base * sharp))
                    else:
                        g.add(Text(str(kk), font=FONT, font_size=14, color=DIM).move_to([XN(kk) + 0.1, top + 0.2, 0]).set_opacity(0.8 * base * sharp))
            dsc = CUES.get('descent')               # the light that walked down S5's stair: from 3 onto 2, on the first chord
            if dsc and t < RA + 3.0:
                t3, t2 = [RA + 1.2 * (tp_ - 136.0) for p_, tp_ in dsc[-2:]]
                f_ = smooth01((t - t3) / (0.7 * (t2 - t3)))
                xa, ya = XN(3) + f_ * (XN(2) - XN(3)), YB + SY * (psi(3) + f_ * (psi(2) - psi(3)))
                lf = 1 - smooth01((t - t2 - 0.6) / 1.6)
                fl = math.exp(-max(0, t - t2) * 4) * (t >= t2)
                g.add(Dot([xa, ya, 0], radius=0.11 + 0.08 * fl, color=GOLD).set_opacity(0.35 * base * lf))
                g.add(Dot([xa, ya, 0], radius=0.06, color=GOLD).set_opacity(0.95 * base * lf))
            sw = CUES.get('rep_sweep')
            runs = CUES.get('rep_runs', []); RJ = {r[2] for r in runs}
            for r0, rd, _j in runs:                      # the last chords: the steps on the piano, x running with sqrt(x)
                ph = (t - r0) / rd
                if 0 <= ph <= 1:
                    xc = XN((math.sqrt(2) + (math.sqrt(60) - math.sqrt(2)) * ph) ** 2)
                    g.add(Line([xc, YB, 0], [xc, 3.0, 0], color=GOLD, stroke_width=1.4).set_stroke(opacity=0.6 * base))
            for tp, kk, p_, _j in CUES.get('rep_primes', []):   # each step, down to its note (the k-th harmonic of G1)
                if 0 <= t - tp < 0.5:
                    pos = [XN(kk), YB + SY * psi(kk), 0]
                    fl = math.exp(-(t - tp) * 5)
                    g.add(Dot(pos, radius=0.05 + 0.1 * fl, color=PCOL.get(p_, RED)).set_opacity(base))
                    self.thread_at(g, t, tp, pos, PCOL.get(p_, RED), op=base * (1.0 if kk == p_ else 0.55))
            if sw:
                for j_, tc in enumerate(chords):
                    if j_ in RJ: continue
                    ph = (t - tc - 0.05) / sw[2]
                    if 0 <= ph <= 1:
                        xc = XN(sw[0] + (sw[1] - sw[0]) * ph)
                        g.add(Line([xc, YB, 0], [xc, 3.0, 0], color=GOLD, stroke_width=1.4).set_stroke(opacity=0.6 * base))
            g.add(Text("x", font=FONT, font_size=24, color=DIM, slant=ITALIC).move_to([XN(61) + 0.2, YB - 0.05, 0]).set_opacity(base))
            g.add(Text("gold: the stair  ·  white: what the zeros build", font=FONT, font_size=20, color=GOLD, slant=ITALIC)
                  .move_to([XN(42), YB + 0.45, 0]).set_opacity(0.8 * base * smooth01((t - notes[2] - 0.3) / 0.8)))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- SI (long version only, after SR)
class SI(Timed):
    IA_, ID_ = CUES.get('inv_span', [417.0, 44.0])
    START, DUR = IA_, ID_
    PROG = ("after Op. 110 · the fugue, inverted", [2.6, 3.75, 0], IA_ + 0.6, IA_ + 6.6)
    MORPH_IN = (('line', [-5.9, -2.7, 0], [-5.9, 3.7, 0]), ('line', [-5.6, 0.4, 0], [5.6, 0.4, 0]))   # the sieve's line lies down
    HAND_OUT = ([-5.6, 0.4, 0], [5.6, 0.4, 0])        # and stands up again as S6's critical line
    NO_VEIL = True                                    # one fugue: upside down here, the right way up in S6
    CAPS = [("A fugue on the zeros, upside down: every step of its theme falls.", IA_ + 0.9, IA_ + 6.8),
            ("1/ζ signs each number: odd count of primes −1, even +1, a prime twice 0.", IA_ + 7.2, IA_ + 13.6),
            ("Count, adding the signs as you go: +1 steps up, −1 steps down. Listen.", IA_ + 14.0, IA_ + 22.2),
            ("Too fast to hear one by one now: the steps blur into a trill.", IA_ + 22.6, IA_ + 27.4),
            ("Every zero on the line means: this walk never climbs past √x by more than a hair.", IA_ + 27.8, IA_ + 32.6),
            ("And only the ceiling matters: if the walk stays under it, the floor follows (Landau).", IA_ + 33.0, IA_ + 37.8),
            ("Not a hard ceiling, though. Far out, it does cross √x (Odlyzko and te Riele, 1985).", IA_ + 38.2, IA_ + 42.8),
            ("If a zero left the line, the walk would break through by far more than a hair. Could one?", IA_ + 43.2, IA_ + 48.4)]

    def build(self):
        IA = self.IA_
        T0, DW, NM = CUES['inv_walk']; NM = int(NM)
        mu = np.ones(NM + 1, int); mu[0] = 0; isp = np.ones(NM + 1, bool)
        for p in range(2, NM + 1):
            if isp[p]:
                isp[2 * p::p] = False; mu[p::p] *= -1; mu[p * p::p * p] = 0
        M = np.cumsum(mu)
        X0, X1, Y0, H = -5.6, 5.6, 0.4, 2.4
        SGN = {1: ("+", GOLD), -1: ("−", BLUE), 0: ("0", DIM)}
        def factors(n):                                  # with repeats, as SV's grid handed them over
            out_, m_, p = [], n, 2
            while m_ > 1:
                while m_ % p == 0: out_.append(p); m_ //= p
                p += 1
            return out_
        FAC = {k: factors(k) for k in range(1, 31)}

        def draw():
            t = self.G(); g = VGroup()
            end_ = 1 - smooth01((t - IA - 47.6) / 0.8)
            base = smooth01((t - IA - 1.2) / 1.0) * end_
            n = 0 if t < T0 else min(NM, int(NM ** min(1.0, (t - T0) / DW) + 1e-9))
            xm = max(32.0, 1.12 * n)
            XN = lambda v: X0 + (X1 - X0) * v / xm
            sg_op = end_ * (1 - smooth01((xm - 34) / 8))
            if sg_op > 0.005:          # the numbers 1..30 from the sieve, with their primes; each set of primes becomes a sign
                for k in range(1, 31):
                    a = smooth01((t - IA - 7.6 - 0.16 * k) / 0.3)
                    s_, col = SGN[int(mu[k])]
                    lit = 1.0 if n >= k or t < T0 else 0.55
                    if a > 0:
                        g.add(Text(s_, font=FONT, font_size=22, color=col).move_to([XN(k), 2.95, 0]).set_opacity(sg_op * a * lit))
                    if a < 1:
                        fs = FAC[k]
                        for j, p in enumerate(fs):
                            g.add(Dot([XN(k) + 0.08 * (j - (len(fs) - 1) / 2) * (1 - a), 2.95, 0], radius=0.034,
                                      color=PCOL.get(p, INK)).set_opacity(0.95 * sg_op * (1 - a)))
                    g.add(Text(str(k), font=FONT, font_size=13, color=DIM).move_to([XN(k), 3.3, 0]).set_opacity(0.9 * sg_op))
            if base < 0.005:
                return g
            YN = lambda m_: Y0 + H * m_ / math.sqrt(xm)
            g.add(Line([X0, Y0, 0], [X1, Y0, 0], color=DIM, stroke_width=1.5).set_stroke(opacity=0.8 * base))
            vs = np.linspace(0, 1, 160)
            ceil_ = smooth01((t - IA - 33.0) / 1.2)       # only the ceiling matters: the floor dims, the ceiling holds
            for sg in (1, -1):         # +-sqrt(x): the same shape at every zoom (x times k, height times sqrt k)
                op_ = 0.85 + 0.15 * ceil_ if sg > 0 else 0.85 - 0.6 * ceil_
                g.add(VMobject(stroke_width=2 + 1.2 * ceil_ * (sg > 0), stroke_color=GOLD).set_points_as_corners(
                    [np.array([X0 + (X1 - X0) * v, Y0 + sg * H * math.sqrt(v), 0]) for v in vs]).set_stroke(opacity=op_ * base))
            g.add(Text("√x", font=FONT, font_size=28, color=GOLD).move_to([X1 + 0.35, Y0 + H, 0]).set_opacity(base))
            g.add(Text("−√x", font=FONT, font_size=28, color=GOLD).move_to([X1 + 0.4, Y0 - H, 0]).set_opacity(base))
            tk = [m_ * 10 ** e for e in range(5) for m_ in (1, 2, 5) if 0.12 <= m_ * 10 ** e / xm <= 0.97]
            for v in tk[-3:]:
                g.add(Line([XN(v), Y0 - 0.07, 0], [XN(v), Y0 + 0.07, 0], color=DIM, stroke_width=1.5).set_stroke(opacity=base))
                g.add(Text(f"{v:,}", font=FONT, font_size=18, color=DIM).move_to([XN(v), -2.13, 0]).set_opacity(base))
                g.add(DashedLine([XN(v), -1.98, 0], [XN(v), Y0 - 0.1, 0], color=DIM, stroke_width=1, dash_length=0.05).set_stroke(opacity=0.25 * base))
            if n >= 1:
                if n <= 1200:
                    ks = np.arange(1, n + 1)
                    xs = np.c_[ks, ks + 1].ravel()[:-1]; ys = np.repeat(M[1:n + 1], 2)[:-1]
                else:
                    ks = np.unique(np.linspace(1, n, 1200).astype(int)); xs, ys = ks, M[ks]
                pts = [np.array([XN(a_), YN(b_), 0]) for a_, b_ in zip(xs, ys)]
                if len(pts) > 1:
                    g.add(VMobject(stroke_width=2.2, stroke_color=INK).set_points_as_corners(pts).set_stroke(opacity=base))
                g.add(Dot([XN(n), YN(M[n]), 0], radius=0.06, color=INK).set_opacity(base))
                g.add(Text(f"x = {n:,}", font=FONT, font_size=22, color=DIM, slant=ITALIC).move_to([X0 + 0.9, Y0 + H + 0.1, 0])
                      .set_opacity(base * smooth01((xm - 40) / 6)))
            lg = base * smooth01((t - T0 - 0.5) / 0.8)
            if lg > 0.005:
                g.add(Text("white: the running total of the signs  ·  gold: ±√x", font=FONT, font_size=19, color=GOLD,
                           slant=ITALIC).move_to([2.4, -2.45, 0]).set_opacity(0.8 * lg))
            return g
        self.add(redraw(draw))


# ---------------------------------------------------------------- S7
class S7(Timed):
    MORPH_IN = (('circle', [0, -1.7, 0], 0.3), ('line', [1.0, -2.6, 0], [1.0, 4.1, 0]))  # the ring unrolls into the line of zeros
    LAST = True
    START, DUR = 176.0, 24.0
    PROG = ("after Op. 111", [-3.5, 3.5, 0], 183.4, 189.0)
    CAPS = [("Beethoven heard these sonatas only in his head.", 176.6, 181.6),
            ("Riemann never saw his intuition proved. It took 167 years.", 182.0, 186.6),
            ("The AI that helped prove it has never heard a note.", 187.0, 190.5),
            ("A person and a machine: neither could do it alone.", 190.8, 193.2)]

    def build(self):
        zs = ZEROS[:220]

        def draw():
            t = self.G()
            g = VGroup()
            a = smooth01((t - 176.1) / 1.2) * (1 - smooth01((t - 189.0) / 2.5))
            if a > 0.005:
                scroll = (t - 176) * 0.55
                g.add(Line([1.0, -2.6, 0], [1.0, 4.1, 0], color=GOLD, stroke_width=1.5).set_stroke(opacity=0.55 * a))
                for i, gm in enumerate(zs):
                    y = -2.6 + ((gm * 0.075 - scroll) % 7.0)
                    if y > 4.05: continue
                    tw = 0.55 + 0.45 * math.sin(t * (1.3 + (i % 7) * 0.4) + i)
                    trill = 1 + 0.8 * window(t, 176.8, 183.0, 0.5) * (0.5 + 0.5 * math.sin(t * 25 + i * 1.7))
                    edge = min(1, (y + 2.6) / 0.6, (4.05 - y) / 0.6)
                    hi = 0.0
                    for j_, at_ in enumerate(CUES['arietta']):
                        if i % 6 == j_ and t >= at_:
                            hi = max(hi, math.exp(-(t - at_) * 1.2))
                    if hi > 0.02:
                        g.add(Dot([1.0, y, 0], radius=0.08 + 0.14 * hi, color=GOLD).set_opacity(a * edge * 0.3 * hi))
                    g.add(Dot([1.0, y, 0], radius=(0.035 + 0.04 * hi) * trill, color=GOLD if hi > 0.3 else INK).set_opacity(a * tw * edge))
            out_ = 1 - smooth01((t - 201.0) / 1.0)          # the string stays to the last frame, under the title
            if t > 189.4 and out_ > 0:
                # the film in one line: a string -> its notes are whole numbers -> the new ones are primes -> the zeros set their rhythm.
                # Then the string gathers it all back (left to right, each piece sinking into it) and stretches under the title:
                # the string's own note, A-flat, is the key of the piece.
                Y = 0.45
                st = [189.6, 190.5, 191.4, 192.3]
                gather = [smooth01((t - (195.0 + 0.4 * j)) / 0.9) for j in range(4)]   # 0: labels, 1: numbers, 2: primes, 3: zeros
                op = [smooth01((t - s_) / 0.7) * out_ for s_ in st]
                p7 = math.exp(-max(0, t - 194.6) * 1.0) * (t >= 194.6)
                pl = math.exp(-max(0, t - CUES['last_one']) * 0.9) * (t >= CUES['last_one'])
                k0 = smooth01((t - 195.0) / 2.4)                     # the string stretches from its corner to the middle
                xl, xr = -6.4 + 2.8 * k0, -4.0 + 7.6 * k0
                swallow = sum(math.exp(-max(0.0, t - (195.6 + 0.4 * j)) * 2.5) * (t >= 195.6 + 0.4 * j) for j in range(1, 4))
                calm = 1 - 0.75 * smooth01((t - 196.8) / 1.6)
                if op[0] > 0:
                    xs = np.linspace(xl, xr, 160)
                    amp = 0.22 * (0.6 + 0.4 * math.sin(t * 2.0)) * (1 + pl + 0.8 * swallow) * calm * (2.4 / (xr - xl)) ** 0.3
                    ys = Y + amp * np.sin(np.pi * (xs - xl) / (xr - xl)) * math.cos(t * 9)
                    g.add(VMobject(stroke_width=2.4 + 0.8 * k0, stroke_color=GOLD).set_points_smoothly([np.array([x, y, 0]) for x, y in zip(xs, ys)]).set_stroke(opacity=op[0]))
                    g.add(Text("a string", font=FONT, font_size=22, color=DIM, slant=ITALIC).move_to([-5.2, Y - 0.75, 0]).set_opacity(op[0] * (1 - gather[0])))
                def sink(x, y, j):                                    # a piece slides down into the string and is gone
                    s_ = gather[j]
                    return [x, y + (Y - y) * s_, 0], 1 - s_, 1 - 0.6 * s_
                if op[1] > 0:
                    for k in range(1, 9):
                        p_, o_, sc_ = sink(-3.1 + 0.32 * (k - 1), Y + 0.0, 1)
                        if o_ > 0.01: g.add(Text(str(k), font=FONT, font_size=30, color=INK).scale(sc_).move_to(p_).set_opacity(op[1] * o_))
                    g.add(Text("its notes: whole numbers", font=FONT, font_size=22, color=DIM, slant=ITALIC).move_to([-1.8, Y - 0.75, 0]).set_opacity(op[1] * (1 - gather[0])))
                if op[2] > 0:
                    for j, q in enumerate((2, 3, 5, 7)):
                        sc = 1 + 0.5 * (p7 if q == 7 else 0)
                        p_, o_, sc_ = sink(0.85 + 0.5 * j, Y, 2)
                        if o_ > 0.01: g.add(Text(str(q), font=FONT, font_size=34, color=PCOL[q]).scale(sc * sc_).move_to(p_).set_opacity(op[2] * o_))
                    g.add(Text("the new ones: primes", font=FONT, font_size=22, color=DIM, slant=ITALIC).move_to([1.5, Y - 0.75, 0]).set_opacity(op[2] * (1 - gather[0])))
                if op[3] > 0:
                    s3 = gather[3]; xz = 4.85 - 1.25 * s3
                    g.add(Line([xz, Y - 0.45 * (1 - s3), 0], [xz, Y + 0.65 * (1 - s3) + 0.001, 0], color=GOLD, stroke_width=1.5).set_stroke(opacity=0.6 * op[3] * (1 - s3)))
                    for j in range(6):
                        g.add(Dot([xz, Y + (-0.35 + 0.19 * j) * (1 - s3), 0], radius=0.045, color=GOLD).set_opacity(op[3] * (1 - s3)))
                    g.add(Text("their rhythm: the zeros", font=FONT, font_size=22, color=DIM, slant=ITALIC).move_to([4.85, Y - 0.75, 0]).set_opacity(op[3] * (1 - gather[0])))
                for x_, i_ in ((-3.6, 1), (0.05, 2), (3.4, 3)):
                    g.add(Text("→", font=FONT, font_size=30, color=DIM).move_to([x_, Y, 0]).set_opacity(op[i_] * (1 - gather[min(3, i_)])))
            return g
        self.add(redraw(draw))
        self.label("It was in every string, all along.", [0, -2.0, 0], size=46, a=193.4, b=199.0, italic=True, f=1.0)
        self.label("SPARKS OF THE PRIMES", [0, 2.45, 0], size=24, color=DIM, a=196.4, b=201.5, f=1.0)
        self.label("FANTASIA No. 1", [0, 1.25, 0], size=44, color=GOLD, a=196.4, b=201.5, f=1.0)
        self.label("in A-flat minor", [0, -0.25, 0], size=32, color=GOLD, a=197.2, b=201.5, italic=True, f=1.0)
        self.label("music and film: Bruno Cavalcanti with Claude  ·  v1.0", [0, -3.05, 0], size=24, color=DIM, a=197.6, b=201.5, italic=True, f=1.0)

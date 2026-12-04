"""Opening (sketch): the film opens on the image it closes on.

The gold string sounds its A-flat; the title enters on the string's own harmonics 2, 3 and 5, one per prime pulse,
and on harmonic 7 (the note between the keys) the string lies down where the Prelude's string 0..1 begins.
Pulse: 1, 2, 3, 5, 7 (the primes, after the one). Render: manim -qh opening.py S0 ; audio: python opening.py (render.sh does both)
"""
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OPEN = 8.0                       # seconds before the Prelude
T0, PULSE = 0.6, 0.85            # harmonic n sounds at T0 + PULSE * (n - 1)
HARM = {1: 'Ab1', 2: 'Ab2', 3: 'Eb3', 5: 'C4@-13.7', 7: 'Gb4@-31.2'}   # just intonation: 5/4 and 7/4 off the keys
AT = {n: T0 + PULSE * (n - 1) for n in HARM}
Y, XL, XR = 0.45, -3.6, 3.6      # where the closing title leaves the string
MOVE = (6.4, 7.7)                # the string lies down on the Prelude's 0..1
TITLE_OUT = (6.0, 7.0)
GAIN = 3.06                      # matches the mastered soundtrack's opening loudness (about -17 dB); measured 4 Dec 2026

assert [n for n in HARM if n > 1] == [2, 3, 5, 7] and AT[7] < MOVE[0] + 0.1


def audio():
    sys.path.insert(0, HERE)
    import sampler
    from music21 import pitch
    ev = []
    for n, names in HARM.items():
        for nm in names.split():
            nm, _, c = nm.partition('@')
            v = 44 if n == 1 else (34, 30, 28, 30)[[2, 3, 5, 7].index(n)]
            ev.append((AT[n], 6.0 if n == 1 else 2.6, pitch.Pitch(nm.replace('b', '-') if len(nm) > 2 else nm).midi, v, float(c or 0)))
    ev.append((AT[1], 6.0, pitch.Pitch('A-2').midi, 30, 0.0))        # the string's octave under it, softly
    sig = sampler.render_events(ev, [(0.3, 6.2)], OPEN + 3.0) * GAIN
    import soundfile as sf
    sf.write(os.path.join(HERE, 'out', 'opening.wav'), sig, 44100)
    print('opening.wav', sig.shape, 'peak %.2f' % abs(sig).max())


if __name__ == '__main__' and 'manim' not in sys.argv[0]:
    audio(); sys.exit()

from scenes import *             # noqa: E402  (frame, colours, fonts, helpers)


class S0(Scene):
    def construct(self):
        self.camera.frame_center = FRAME_C
        self.t = 0.0
        self.add_updater(lambda dt: setattr(self, 't', self.t + dt))

        def draw():
            t = self.t
            g = VGroup()
            mv = smooth01((t - MOVE[0]) / (MOVE[1] - MOVE[0]))
            xl, xr, y0 = XL + (-3.2 - XL) * mv, XR + (0.0 - XR) * mv, Y * (1 - mv)
            appear = smooth01((t - (AT[1] - 0.35)) / 0.5)
            fade = 1 - smooth01((t - (OPEN - 0.6)) / 0.5)     # hands over to the Prelude, which plucks it again at 1.2 s
            # each harmonic rings in its own mode: n loops on the string
            amp = {1: 0.22, 2: 0.13, 3: 0.10, 5: 0.07, 7: 0.06}
            xs = np.linspace(0, 1, 240)
            ys = np.zeros_like(xs)
            for n, a0 in amp.items():
                if t >= AT[n]:
                    age = t - AT[n]
                    dk = 0.55 if n == 1 else 1.1
                    ys += a0 * math.exp(-age * dk) * np.sin(n * np.pi * xs) * math.cos(2 * np.pi * (1.3 + 0.25 * math.log2(n)) * age)
            ys *= (1 - 0.7 * mv)
            if appear * fade > 0.005:
                pts = [np.array([xl + (xr - xl) * u, y0 + v, 0]) for u, v in zip(xs, ys)]
                g.add(VMobject(stroke_width=2.4 + 0.8 * (1 - mv), stroke_color=GOLD).set_points_smoothly(pts).set_stroke(opacity=appear * fade))
                for n in (2, 3, 5, 7):                       # a soft light on each node, while that harmonic rings
                    if t >= AT[n]:
                        e = math.exp(-(t - AT[n]) * 1.6) * fade
                        for k in range(1, n):
                            if e > 0.02:
                                g.add(Dot([xl + (xr - xl) * k / n, y0, 0], radius=0.035, color=GOLD).set_opacity(0.9 * e))
            # the Prelude's number line comes up under the string as it lies down
            nl = smooth01((t - MOVE[0] - 0.4) / 0.9)
            if nl > 0.005:
                g.add(Line([-7.5, 0, 0], [7.5, 0, 0], stroke_width=2, color=DIM).set_stroke(opacity=nl * fade))
            return g

        self.add(redraw(draw))
        out = lambda a: (lambda m: m.set_opacity(smooth01((self.t - a) / 0.6) * (1 - smooth01((self.t - TITLE_OUT[0]) / (TITLE_OUT[1] - TITLE_OUT[0])))))
        for text, pos, size, col, a, it in (("SPARKS OF THE PRIMES", [0, 2.45, 0], 24, DIM, AT[2], False),
                                            ("FANTASIA No. 1", [0, 1.25, 0], 44, GOLD, AT[3], False),
                                            ("in A-flat minor", [0, -0.25, 0], 32, GOLD, AT[5], True)):
            m = Text(text, font=FONT, font_size=size, color=col, slant=ITALIC if it else NORMAL).move_to(pos).set_opacity(0)
            m.add_updater(out(a))
            self.add(m)
        self.wait(OPEN)

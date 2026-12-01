"""Rubato: where a caption needs reading time the film's tempo eases a little slower, never stopping.
Picture and sound share one map from mix time m (the soundtrack's clock) to real time w = W(m),
built from a tempo curve r(m) >= 1 (real seconds per mix second) written by holds.py."""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 0.01


class Warp:
    def __init__(self, tempo):
        self.grid = np.arange(-2.0, 600.0, STEP)
        r = np.ones_like(self.grid)
        for sp in tempo or []:              # {'m0': start, 'extra': [r-1 sampled every STEP]}
            i0 = int(round((sp['m0'] - self.grid[0]) / STEP)); ex = np.asarray(sp['extra'], dtype=float)
            r[i0:i0 + len(ex)] += ex
        self.wgrid = np.concatenate([[self.grid[0]], self.grid[0] + np.cumsum((r[:-1] + r[1:]) / 2) * STEP])

    def W(self, m):
        r = np.interp(m, self.grid, self.wgrid)
        return float(r) if np.ndim(r) == 0 else r

    def inv(self, w):
        r = np.interp(w, self.wgrid, self.grid)
        return float(r) if np.ndim(r) == 0 else r


def load():
    p = os.path.join(HERE, 'data', 'holds.json')
    d = json.load(open(p)) if os.path.exists(p) else {}
    return d if isinstance(d, dict) else {}

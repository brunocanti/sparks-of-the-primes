# The moon drum: notes of a round moon vs a moon whose rim carries the primes' wobble (psi(x) - x).
import json, os, sys, time
import numpy as np
from numpy import pi
import scipy.sparse as sp, scipy.sparse.linalg as sla
from scipy.special import jn_zeros
HERE = os.path.dirname(os.path.abspath(__file__))

def isprime(n): return n > 1 and all(n % d for d in range(2, int(n ** .5) + 1))
def psi(v): return sum(np.log(p) * int(np.floor(np.log(v) / np.log(p) + 1e-12)) for p in range(2, int(v) + 1) if isprime(p))

XMAX, AMP = 50.0, .16
def rim(th):                                 # angle -> radius: the stair's wobble psi(x) - x wrapped once round
    x = 2 + (XMAX - 2) * (np.mod(th + pi / 2, 2 * pi) / (2 * pi))
    w = np.array([psi(v) - v for v in np.atleast_1d(x)])
    return 1 + AMP * w / 4.0

def grid_modes(rfun, N=300, L=1.32, k=420):
    xs = np.linspace(-L, L, N); h = xs[1] - xs[0]
    X, Y = np.meshgrid(xs, xs)
    R, TH = np.hypot(X, Y), np.arctan2(Y, X)
    thu = np.linspace(-pi, pi, 4001); ru = rfun(thu)
    inside = R < np.interp(TH, thu, ru)
    idx = -np.ones(X.shape, int); idx[inside] = np.arange(inside.sum())
    n = inside.sum(); rows, cols, vals = [], [], []
    I, J = np.nonzero(inside)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ii, jj = I + di, J + dj
        ok = inside[ii, jj]
        rows += list(idx[I[ok], J[ok]]); cols += list(idx[ii[ok], jj[ok]]); vals += [-1.0] * ok.sum()
    rows += list(range(n)); cols += list(range(n)); vals += [4.0] * n
    A = sp.csr_matrix((vals, (rows, cols)), shape=(n, n)) / h ** 2
    ev, V = sla.eigsh(A, k=k, sigma=0, which='LM')
    o = np.argsort(ev); return ev[o], V[:, o], inside, xs

def unfold(E, skip=20):
    E = np.sort(E)[skip:]; Nn = np.arange(len(E)) + skip
    c = np.polyfit(np.sqrt(E), Nn, 3)
    s = np.diff(np.polyval(c, np.sqrt(E))); return s / s.mean()

def small(s, a=.3): return float((s < a).mean())

if __name__ == '__main__':
    t = time.time()
    # round moon, exact: Dirichlet disk notes are Bessel zeros j_{m,n}^2, each distinct one counted once
    E = []
    for m in range(0, 60):
        E += list(jn_zeros(m, 30) ** 2)
    E = np.sort(E); E = E[E < 1600]
    sd = unfold(E, 5)
    ev, V, inside, xs = grid_modes(rim)
    sq = unfold(ev)
    Z = np.array(json.load(open(os.path.join(os.path.dirname(HERE), 'a-flat-minor', 'data', 'zeros.json'))), float)
    g = Z[:1000]; sz = np.diff(g) * np.log(g[1:] / 2 / pi) / 2 / pi; sz /= sz.mean()
    print(f'levels: disk {len(E)}  moon {len(ev)}   {time.time()-t:.1f}s')
    for name, s in (('round', sd), ('primes moon', sq), ('zeta', sz)):
        print(f'{name:12s} gaps<0.3: {small(s):.3f}  gaps<0.15: {small(s,.15):.3f}  n={len(s)}')
    print('poisson .259/.139   GOE .068/.018   GUE ~.024/.003')
    np.savez(os.path.join(HERE, 'data', 'moon_drum.npz'), ev=ev, V=V[:, :120], inside=inside, xs=xs, sd=sd, sq=sq, sz=sz)

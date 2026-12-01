"""Recompute the first 600 nontrivial zeta zeros (imaginary parts) -> data/zeros.npy (~1.5 min)."""
import mpmath, numpy as np, os
mpmath.mp.dps = 15
z = [float(mpmath.zetazero(n).imag) for n in range(1, 601)]
np.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'zeros.npy'), np.array(z))
print('ok', z[:3], z[-1])

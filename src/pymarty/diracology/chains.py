"""Gamma-matrix building blocks and chains of the Dirac algebra."""

from pymarty._pymarty import diracology as _core

DiracExpr = _core.DiracExpr
FierzBasis = _core.FierzBasis
D = _core.D
I = _core.I  # noqa: E741  (the imaginary unit, named as in the C++ API)
g = _core.g
eps = _core.eps
gamma = _core.gamma
gamma5 = _core.gamma5
P_L = _core.P_L
P_R = _core.P_R
C = _core.C
current = _core.current
trace = _core.trace

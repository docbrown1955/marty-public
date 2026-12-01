"""Dirac algebra: gamma matrices, traces, projections and Fierz identities.

Build the building blocks with ``g()``, ``eps()``, ``gamma()``, ``gamma5()``,
``P_L()``, ``P_R()`` and ``C()``, then combine them with the operators.
``current()`` and ``trace()`` take a chain of gamma matrices, and
``single_fierz()`` and ``double_fierz()`` rearrange two currents.

Indices are integers and accept any object with ``__index__``. Coefficients
are ``int``, ``float``, ``fractions.Fraction`` or a ``pymarty.symbolic``
expression. ``D`` is the symbolic dimension of the Minkowski metric and ``I``
the imaginary unit.

Simplification works on expressions inside a current: a bare gamma matrix,
``gamma5()`` or projector that is not part of ``current([...])`` cannot be
converted and raises ``RuntimeError``. ``order()`` is applied repeatedly until
it reaches a fixed point, so ``e.order().order() == e.order()``.

``DiracExpr`` compares canonically with ``==``, so it is unhashable.

>>> from pymarty.diracology import current, gamma5, trace
>>> current([gamma5(), gamma5()], 0, 1).simplify() == current([], 0, 1)
True
>>> trace([]) == 4
True
"""

from pymarty.diracology.chains import (
    P_L,
    P_R,
    C,
    D,
    I,
    current,
    eps,
    g,
    gamma,
    gamma5,
    trace,
)
from pymarty.diracology.dirac_expr import DiracExpr
from pymarty.diracology.fierz import double_fierz, single_fierz
from pymarty.diracology.fierz_basis import FierzBasis
from pymarty.diracology.fierz_result import FierzResult
from pymarty.diracology.options import (
    epsilon_index_ordering,
    set_symbolic_dimension,
    symbolic_dimension,
)

__all__ = [
    "C",
    "D",
    "DiracExpr",
    "FierzBasis",
    "FierzResult",
    "I",
    "P_L",
    "P_R",
    "current",
    "double_fierz",
    "eps",
    "epsilon_index_ordering",
    "g",
    "gamma",
    "gamma5",
    "set_symbolic_dimension",
    "single_fierz",
    "symbolic_dimension",
    "trace",
]

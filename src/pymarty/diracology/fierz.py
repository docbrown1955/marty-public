"""Fierz rearrangements of two Dirac currents."""

from typing import NamedTuple

from pymarty._pymarty import diracology as _core
from pymarty.diracology.chains import DiracExpr, FierzBasis


class FierzResult(NamedTuple):
    """Result of a Fierz rearrangement of two currents.

    ``rhs`` is the rearranged product and ``lhs`` the product of the two
    currents before rearrangement.
    """

    rhs: DiracExpr
    lhs: DiracExpr


def single_fierz(
    chain1: DiracExpr,
    chain2: DiracExpr,
    basis: FierzBasis = FierzBasis.CHIRAL,
) -> FierzResult:
    """Single Fierz rearrangement of two currents.

    >>> from pymarty.diracology import FierzBasis, current, gamma, single_fierz
    >>> left = current([gamma(0)], 1, 2)
    >>> right = current([gamma(0)], 3, 4)
    >>> single_fierz(left, right, FierzBasis.STANDARD).lhs == left * right
    True
    """
    return FierzResult(*_core.single_fierz(chain1, chain2, basis))


def double_fierz(
    chain1: DiracExpr,
    chain2: DiracExpr,
    basis: FierzBasis = FierzBasis.CHIRAL,
) -> FierzResult:
    """Double Fierz rearrangement of two currents, with the same result as
    :func:`single_fierz`.

    >>> from pymarty.diracology import current, double_fierz, gamma
    >>> left = current([gamma(0)], 1, 2)
    >>> right = current([gamma(0)], 3, 4)
    >>> double_fierz(left, right).lhs == left * right
    True
    """
    return FierzResult(*_core.double_fierz(chain1, chain2, basis))

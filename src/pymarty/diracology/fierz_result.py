"""Result of a Fierz rearrangement of two Dirac currents."""

from typing import NamedTuple

from pymarty.diracology.dirac_expr import DiracExpr


class FierzResult(NamedTuple):
    """Result of a Fierz rearrangement of two currents.

    ``rhs`` is the rearranged product and ``lhs`` the product of the two
    currents before rearrangement.
    """

    rhs: DiracExpr
    lhs: DiracExpr

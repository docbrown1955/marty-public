from typing import NamedTuple

from pymarty.diracology.dirac_expr import DiracExpr

class FierzResult(NamedTuple):
    rhs: DiracExpr
    lhs: DiracExpr

from pymarty.diracology.dirac_expr import DiracExpr
from pymarty.diracology.fierz_basis import FierzBasis
from pymarty.diracology.fierz_result import FierzResult

def single_fierz(
    chain1: DiracExpr,
    chain2: DiracExpr,
    basis: FierzBasis = ...,
) -> FierzResult: ...
def double_fierz(
    chain1: DiracExpr,
    chain2: DiracExpr,
    basis: FierzBasis = ...,
) -> FierzResult: ...

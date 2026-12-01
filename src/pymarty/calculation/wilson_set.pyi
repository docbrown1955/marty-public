from collections.abc import Sequence

from pymarty.symbolic.expr import Expr

class WilsonSet:
    def coefficient(self, operators: Sequence[Expr]) -> Expr: ...
    def display(self, latex: bool = False) -> str: ...

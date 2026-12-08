from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.diagram import Diagram
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.diracology.dirac_expr import DiracExpr
from pymarty.group_theory import Decomposition, Group, Irrep
from pymarty.modeling.model import Model
from pymarty.simulation.library import GeneratedLibrary
from pymarty.symbolic.expr import Expr

Displayable = (
    Model
    | Amplitude
    | Diagram
    | FeynmanRules
    | Expr
    | DiracExpr
    | Group
    | Irrep
    | Decomposition
    | GeneratedLibrary
)

def display(
    *objs: Displayable | str,
    sep: str = "\\ ",
    latex: bool | None = None,
    expand: bool = True,
    relabel: bool = True,
) -> None: ...

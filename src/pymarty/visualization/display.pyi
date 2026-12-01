from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.diagram import Diagram
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.modeling.model import Model
from pymarty.symbolic.expr import Expr

def display(
    obj: Model | Amplitude | Diagram | FeynmanRules | Expr,
    *,
    latex: bool | None = None,
    expand: bool = True,
    relabel: bool = True,
) -> None: ...

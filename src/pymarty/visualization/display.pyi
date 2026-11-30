from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.modeling.model import Model
from pymarty.symbolic.expr import Expr

def display(
    obj: Model | Amplitude | FeynmanRules | Expr,
    *,
    latex: bool | None = None,
    per_diagram: bool = False,
    expand: bool = True,
    relabel: bool = True,
) -> None: ...

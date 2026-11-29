from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.modeling.model import Model

def latex(
    obj: Model | Amplitude | FeynmanRules, *, per_diagram: bool = False
) -> str: ...
def render_png(
    obj: Model | Amplitude | FeynmanRules, *, per_diagram: bool = False
) -> bytes: ...

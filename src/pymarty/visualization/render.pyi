from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.diagram import Diagram
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.modeling.model import Model

def latex(obj: Model | Amplitude | Diagram | FeynmanRules) -> str: ...
def render_png(obj: Model | Amplitude | Diagram | FeynmanRules) -> bytes: ...

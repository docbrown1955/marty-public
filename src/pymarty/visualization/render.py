"""LaTeX and PNG rendering of models, amplitudes and Feynman rules."""

from __future__ import annotations

from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.diagram import Diagram
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.errors import MartyTypeError
from pymarty.modeling.model import Model
from pymarty.visualization.visualization import visualization as _viz


def latex(obj: Model | Amplitude | Diagram | FeynmanRules) -> str:
    """Standalone LaTeX document of a model, an amplitude, a diagram or Feynman rules.

    An amplitude gives every diagram, each followed by its own expression. A
    diagram gives that diagram and its expression alone. Feynman rules give
    one block per rule, and a model its gauge group, particles and Lagrangian.
    """
    if isinstance(obj, Model):
        return _viz.model_latex(obj)
    if isinstance(obj, FeynmanRules):
        return _viz.rules_latex(obj)
    if isinstance(obj, Amplitude):
        return _viz.amplitude_latex(obj._native)
    if isinstance(obj, Diagram):
        return _viz.diagram_latex(obj._native, obj.index)
    raise MartyTypeError(
        "expected a Model, calculation.Amplitude, calculation.Diagram or "
        f"FeynmanRules, not {type(obj).__name__}"
    )


def render_png(obj: Model | Amplitude | Diagram | FeynmanRules) -> bytes:
    """PNG bytes of the LaTeX document of ``obj``, e.g. for ``IPython.display.Image``.

    Requires ``pdflatex`` and ``gs`` on the PATH. Raises ``MartyStateError``
    when one of them is missing or LaTeX fails.
    """
    return _viz.render_png(latex(obj))

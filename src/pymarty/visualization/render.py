"""LaTeX and PNG rendering of models, amplitudes and Feynman rules."""

from __future__ import annotations

from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.errors import MartyTypeError
from pymarty.modeling.model import Model
from pymarty.visualization.visualization import visualization as _viz


def latex(obj: Model | Amplitude | FeynmanRules, *, per_diagram: bool = False) -> str:
    """Standalone LaTeX document of a model, an amplitude or Feynman rules.

    An amplitude gives its full equation followed by every diagram. With
    ``per_diagram``, each diagram is followed by its own expression. Feynman
    rules give one block per rule, and a model its gauge group, particles and
    Lagrangian.
    """
    if per_diagram and not isinstance(obj, Amplitude):
        raise MartyTypeError("per_diagram applies to an Amplitude only")
    if isinstance(obj, Model):
        return _viz.model_latex(obj)
    if isinstance(obj, FeynmanRules):
        return _viz.rules_latex(obj)
    if isinstance(obj, Amplitude):
        return _viz.amplitude_latex(obj._native, per_diagram)
    raise MartyTypeError(
        "expected a Model, calculation.Amplitude or FeynmanRules, "
        f"not {type(obj).__name__}"
    )


def render_png(
    obj: Model | Amplitude | FeynmanRules, *, per_diagram: bool = False
) -> bytes:
    """PNG bytes of the LaTeX document of ``obj``, e.g. for ``IPython.display.Image``.

    Requires ``latex`` and ``dvipng`` on the PATH. Raises ``MartyStateError``
    when one of them is missing or LaTeX fails.
    """
    return _viz.render_png(latex(obj, per_diagram=per_diagram))

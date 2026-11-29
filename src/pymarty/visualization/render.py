"""LaTeX and PNG rendering of amplitudes and Feynman rules."""

from __future__ import annotations

from typing import Any

from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.errors import MartyTypeError
from pymarty.visualization.visualization import visualization as _viz


def _native(obj: Amplitude | FeynmanRules) -> Any:
    if isinstance(obj, Amplitude):
        return obj._native
    if isinstance(obj, FeynmanRules):
        return obj
    raise MartyTypeError(
        f"expected a calculation.Amplitude or FeynmanRules, not {type(obj).__name__}"
    )


def latex(obj: Amplitude | FeynmanRules) -> str:
    """Standalone LaTeX document drawing the diagrams of an amplitude.

    For Feynman rules, the document holds one block per rule.
    """
    if isinstance(obj, FeynmanRules):
        return _viz.rules_latex(obj)
    return _viz.diagrams_latex(_native(obj))


def render_png(obj: Amplitude | FeynmanRules) -> bytes:
    """PNG bytes of the LaTeX document of ``obj``, e.g. for ``IPython.display.Image``.

    Requires ``latex`` and ``dvipng`` on the PATH. Raises ``MartyStateError``
    when one of them is missing or LaTeX fails.
    """
    return _viz.render_png(latex(obj))

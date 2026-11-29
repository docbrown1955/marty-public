"""LaTeX and PNG rendering of amplitudes and Feynman rules."""

from __future__ import annotations

from typing import Any

from pymarty._pymarty import calculation as _core
from pymarty.calculation import Amplitude, FeynmanRules
from pymarty.errors import MartyTypeError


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
        return _core.visualization.rules_latex(obj)
    return _core.visualization.diagrams_latex(_native(obj))


def render_png(obj: Amplitude | FeynmanRules) -> bytes:
    """PNG bytes of the LaTeX document of ``obj``, e.g. for ``IPython.display.Image``.

    Requires ``latex`` and ``dvipng`` on the PATH. Raises ``MartyStateError``
    when one of them is missing or LaTeX fails.
    """
    return _core.visualization.render_png(latex(obj))

"""Display of models, amplitudes and Feynman rules, like MARTY's C++ ``Display``.

In a notebook the LaTeX rendering is shown by default; elsewhere the text
form is printed, as the C++ ``Display`` does in a terminal.
"""

from __future__ import annotations

import warnings

from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.errors import MartyStateError, MartyTypeError
from pymarty.modeling.model import Model
from pymarty.symbolic.expr import Expr
from pymarty.visualization.render import render_png


def _in_notebook() -> bool:
    try:
        from IPython import get_ipython
    except ImportError:
        return False
    shell = get_ipython()
    return shell is not None and "IPKernelApp" in shell.config


def _text(obj: Model | Amplitude | FeynmanRules | Expr) -> str:
    if isinstance(obj, FeynmanRules):
        return "\n".join(f"({index}) : {obj.str(index)}" for index in range(len(obj)))
    if isinstance(obj, Amplitude):
        return obj.display()
    return str(obj)


def _expr_latex(expr: Expr, *, expand: bool, relabel: bool) -> str:
    if expand:
        expr = expr.evaluate()
    if relabel:
        expr = expr.relabel_indices()
    return expr.to_latex()


def display(
    obj: Model | Amplitude | FeynmanRules | Expr,
    *,
    latex: bool | None = None,
    per_diagram: bool = False,
    expand: bool = True,
    relabel: bool = True,
) -> None:
    """Shows a model, an amplitude, Feynman rules or a symbolic expression.

    ``latex`` shows the LaTeX rendering, and defaults to True inside a
    notebook. Models, amplitudes and rules are rendered as a PNG image, which
    needs a LaTeX installation; an expression is shown as a MathJax formula.
    ``per_diagram`` gives each diagram with its expression, for an amplitude.
    For an expression, ``expand`` expands the abbreviations and ``relabel``
    renames its indices, both by default.
    When LaTeX cannot be rendered, the text form is printed with a warning.
    The text form ignores ``per_diagram``, ``expand`` and ``relabel``.
    """
    if per_diagram and not isinstance(obj, Amplitude):
        raise MartyTypeError("per_diagram applies to an Amplitude only")
    if latex is None:
        latex = _in_notebook()
    if latex:
        try:
            from IPython.display import Image, Math
            from IPython.display import display as show_image
        except ImportError:
            warnings.warn(
                "IPython is not installed; printing the text form.", stacklevel=2
            )
        else:
            if isinstance(obj, Expr):
                show_image(Math(_expr_latex(obj, expand=expand, relabel=relabel)))
                return
            try:
                png = render_png(obj, per_diagram=per_diagram)
            except MartyStateError as error:
                warnings.warn(
                    f"LaTeX rendering unavailable, printing the text form: {error}",
                    stacklevel=2,
                )
            else:
                show_image(Image(data=png, format="png"))
                return
    print(_text(obj))

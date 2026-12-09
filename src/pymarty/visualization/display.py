"""Display of models, amplitudes and Feynman rules, like MARTY's C++ ``Display``.

In a notebook the LaTeX rendering is shown by default; elsewhere the text
form is printed, as the C++ ``Display`` does in a terminal.
"""

from __future__ import annotations

import html
import warnings

from pymarty.calculation import Amplitude, FeynmanRules
from pymarty.calculation.diagram import Diagram
from pymarty.diracology import DiracExpr
from pymarty.errors import MartyStateError
from pymarty.group_theory import Decomposition, Group, Irrep
from pymarty.modeling import Model
from pymarty.simulation.library import GeneratedLibrary, binding_documentation
from pymarty.symbolic import EvalMode, Expr
from pymarty.visualization.render import render_png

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


def _in_notebook() -> bool:
    try:
        from IPython import get_ipython
    except ImportError:
        return False
    shell = get_ipython()
    return shell is not None and "IPKernelApp" in shell.config


def _text(obj: Displayable | str) -> str:
    if isinstance(obj, FeynmanRules):
        return "\n".join(f"({index}) : {obj.str(index)}" for index in range(len(obj)))
    if isinstance(obj, Amplitude):
        return obj.display()
    if isinstance(obj, Diagram):
        return str(obj.expression)
    if isinstance(obj, GeneratedLibrary):
        return binding_documentation(obj)
    return str(obj)


def _group_latex(group: Group) -> str:
    family, _, rest = group.name.partition("(")
    return f"\\mathrm{{{family}}}({rest}" if rest else f"\\mathrm{{{family}}}"


def _irrep_latex(irrep: Irrep) -> str:
    if irrep.group.is_u1:
        return str(irrep.charge)
    label = str(irrep.dim)
    conjugate = irrep.conjugate()
    # Of a conjugate pair, the one with the larger highest weight is unbarred.
    if conjugate != irrep and irrep.highest_weight < conjugate.highest_weight:
        return f"\\bar{{{label}}}"
    return label


def _decomposition_latex(decomposition: Decomposition) -> str:
    terms = []
    for irrep, multiplicity in sorted(decomposition.items(), key=lambda item: item[0]):
        terms.extend(multiplicity * [_irrep_latex(irrep)])
    return " \\oplus ".join(terms)


def _expr_latex(expr: Expr, *, expand: bool, relabel: bool) -> str:
    if expand:
        expr = expr.evaluate(mode=EvalMode.Abbreviation)
    if relabel:
        expr = expr.relabel_indices()
    return expr.to_latex()


def display(
    *objs: Displayable | str,
    sep: str = "\\ ",
    latex: bool | None = None,
    expand: bool = True,
    relabel: bool = True,
) -> None:
    """Shows models, amplitudes, diagrams, Feynman rules, expressions and groups.

    ``latex`` shows the LaTeX rendering, and defaults to True inside a
    notebook. Expressions, Dirac expressions and strings are joined by ``sep``
    into one formula, and a string is inserted as LaTeX as it is, so words go
    in ``\\text{...}``. Models, amplitudes, diagrams and rules are rendered as
    a PNG image, which needs a LaTeX installation, and split the formulas
    around them. An amplitude shows every diagram, each with its expression; a
    diagram, such as ``amplitude[0]``, shows only that one. For an expression,
    ``expand`` expands the abbreviations and ``relabel`` renames its indices,
    both by default; they do not apply to a Dirac expression.
    A group is shown by its name, an irrep by its dimension (its charge for
    U(1)) with a ``\\bar`` on the conjugate of a complex pair, and a
    decomposition as a sum of irreps with ``\\oplus``, prefixed by the
    multiplicity when it is not 1.
    A generated library is shown by the documentation of its binding, as HTML
    in a notebook.
    When LaTeX cannot be rendered, the text form is printed with a warning.
    The text form ignores ``expand`` and ``relabel``, and joins the objects by
    ``sep``.
    """
    if latex is None:
        latex = _in_notebook()
    if not latex:
        print(*(_text(obj) for obj in objs), sep=sep)
        return
    try:
        from IPython.display import HTML, Image, Math
        from IPython.display import display as show
    except ImportError:
        warnings.warn("IPython is not installed; printing the text form.", stacklevel=2)
        print(*(_text(obj) for obj in objs), sep=sep)
        return
    else:
        formula: list[str] = []

        def flush() -> None:
            if formula:
                show(Math(sep.join(formula)))
                formula.clear()

        for obj in objs:
            if isinstance(obj, str):
                formula.append(obj)
            elif isinstance(obj, Group):
                formula.append(_group_latex(obj))
            elif isinstance(obj, Irrep):
                formula.append(_irrep_latex(obj))
            elif isinstance(obj, Decomposition):
                formula.append(_decomposition_latex(obj))
            elif isinstance(obj, DiracExpr):
                formula.append(obj.to_latex())
            elif isinstance(obj, Expr):
                formula.append(_expr_latex(obj, expand=expand, relabel=relabel))
            elif isinstance(obj, GeneratedLibrary):
                flush()
                doc = html.escape(binding_documentation(obj))
                show(HTML(f"<pre>{doc}</pre>"))
            else:
                flush()
                try:
                    png = render_png(obj)
                except MartyStateError as error:
                    warnings.warn(
                        f"LaTeX rendering unavailable, printing the text form: {error}",
                        stacklevel=2,
                    )
                    print(_text(obj))
                else:
                    show(Image(data=png, format="png"))
        flush()

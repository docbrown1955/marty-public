"""Global conventions of the Dirac algebra: dimension and epsilon ordering."""

from pymarty._pymarty import diracology as _core
from pymarty.diracology.epsilon_index_ordering import EpsilonIndexOrdering
from pymarty.diracology.symbolic_dimension import SymbolicDimension


def symbolic_dimension(*, keep: bool) -> SymbolicDimension:
    """Context manager setting the dimension convention for a block.

    ``keep=True`` keeps evanescent operators symbolic; ``keep=False`` evaluates
    epsilon contractions in 4 dimensions. The metric trace ``g(mu, mu)`` stays ``D``.
    The previous convention is restored on exit, also on exception.

    >>> from pymarty.diracology import g, symbolic_dimension
    >>> with symbolic_dimension(keep=False):
    ...     g(0, 0) == 4
    True
    """
    return SymbolicDimension(keep)


def epsilon_index_ordering(*, order: bool) -> EpsilonIndexOrdering:
    """Context manager setting whether epsilon indices are ordered in products.

    The option is global, as in the C++ API (``sgl::option::orderEspilonIndices``).
    It is needed to reproduce the Chisholm identities, where the reference
    expressions are written with ``order=False``. The previous setting is
    restored on exit, also on exception.

    >>> from pymarty.diracology import epsilon_index_ordering
    >>> with epsilon_index_ordering(order=False):
    ...     pass
    """
    return EpsilonIndexOrdering(order)


def set_symbolic_dimension(*, keep_symbolic: bool) -> None:
    """Sets the dimension convention until it is changed again.

    Prefer :func:`symbolic_dimension`, which restores the previous convention.
    """
    _core.set_symbolic_dimension(keep_symbolic)

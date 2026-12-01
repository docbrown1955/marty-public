"""One Feynman diagram of an amplitude."""

from __future__ import annotations

from pymarty.calculation._native import NativeAmplitude
from pymarty.symbolic.expr import Expr


class Diagram:
    """One Feynman diagram of an amplitude.

    ``particles`` is the tuple of the particle names it contains and
    ``expression`` its symbolic value.
    """

    def __init__(self, native: NativeAmplitude, index: int) -> None:
        self._native = native
        self._index = index

    @property
    def index(self) -> int:
        """Position of the diagram in its amplitude."""
        return self._index

    @property
    def particles(self) -> tuple[str, ...]:
        """Names of the particles of the diagram, each listed once."""
        return tuple(self._native.diagram_particles(self._index))

    @property
    def mediators(self) -> tuple[str, ...]:
        """Names of the mediator particles of the diagram, each listed once."""
        return tuple(self._native.diagram_mediators(self._index))

    @property
    def expression(self) -> Expr:
        """Symbolic value of the diagram."""
        return self._native.diagram_expression(self._index)

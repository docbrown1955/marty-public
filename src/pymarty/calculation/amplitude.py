"""Amplitude of external legs: a sum of Feynman diagrams."""

from __future__ import annotations

from collections.abc import Callable

from pymarty.calculation._native import NativeAmplitude
from pymarty.calculation.diagram import Diagram


class Amplitude:
    """Amplitude of external legs: a sum of Feynman diagrams.

    Returned by ``compute_amplitude``. Its diagrams are read with ``diagrams``.
    """

    def __init__(self, native: NativeAmplitude) -> None:
        self._native = native

    @property
    def diagrams(self) -> tuple[Diagram, ...]:
        """Diagrams of the amplitude, in order."""
        return tuple(
            Diagram(self._native, index)
            for index in range(self._native.diagram_count())
        )

    def __len__(self) -> int:
        """Number of diagrams of the amplitude."""
        return self._native.diagram_count()

    def __getitem__(self, index: int) -> Diagram:
        """Diagram at ``index``, in the order of ``diagrams``."""
        return self.diagrams[index]

    def filter(self, predicate: Callable[[Diagram], bool]) -> Amplitude:
        """Copy of the amplitude keeping only the diagrams where the predicate holds.

        The amplitude itself is not changed. Use it to build subsets, then
        pass them to ``compute_squared_amplitude``.
        """
        keep = [diagram.index for diagram in self.diagrams if predicate(diagram)]
        return Amplitude(self._native.select(keep))

    def display(self) -> str:
        """Printed form of every diagram expression, one per line."""
        return self._native.display()

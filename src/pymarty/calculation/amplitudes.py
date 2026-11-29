"""Amplitudes, their diagrams, and squared amplitudes."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from pymarty._pymarty import Expr
from pymarty._pymarty import calculation as _core
from pymarty.calculation._checks import _check_finalized, _check_particle_names
from pymarty.calculation.feynman_rules import Order
from pymarty.calculation.options import FeynOptions
from pymarty.calculation.particles import Insertion, _particles_of


class Diagram:
    """One Feynman diagram of an amplitude.

    ``particles`` is the tuple of the particle names it contains and
    ``expression`` its symbolic value.
    """

    def __init__(self, native: _core.Amplitude, index: int) -> None:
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


class Amplitude:
    """Amplitude of external legs: a sum of Feynman diagrams.

    Returned by ``compute_amplitude``. Its diagrams are read with ``diagrams``.
    """

    def __init__(self, native: _core.Amplitude) -> None:
        self._native = native

    @property
    def diagrams(self) -> tuple[Diagram, ...]:
        """Diagrams of the amplitude, in order."""
        return tuple(
            Diagram(self._native, index)
            for index in range(self._native.diagram_count())
        )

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


def compute_amplitude(
    model: Any,
    order: Order,
    insertions: Sequence[Insertion],
    kinematics: Sequence[int] | None = None,
    options: FeynOptions | None = None,
) -> Amplitude:
    """Tree-level or one-loop amplitude of the external legs of a finalized model.

    ``kinematics`` gives one distinct positive momentum index per insertion,
    in the order of ``insertions``; ``None`` keeps the default indices
    ``1, ..., N``. Explicit momentum tensors are not supported yet.

    >>> from pymarty.calculation import Order, compute_amplitude, incoming, outgoing
    >>> compute_amplitude.__name__
    'compute_amplitude'
    """
    _check_finalized(model)
    options = options or FeynOptions()
    _check_particle_names(
        model,
        [item.field.particle for item in insertions]
        + [particle for item in options.filters for particle in item.particles],
    )
    legs = [
        (
            item.field.particle,
            item.incoming,
            item.field.antiparticle,
            item.field.chirality,
        )
        for item in insertions
    ]
    native = _core.compute_amplitude(
        model,
        order,
        legs,
        list(kinematics) if kinematics is not None else [],
        options.topology or "",
        _particles_of(options.filters, "force"),
        _particles_of(options.filters, "forbid"),
        _particles_of(options.filters, "disable"),
        list(options.fermion_order),
    )
    return Amplitude(native)


def compute_squared_amplitude(
    model: Any, amplitude: Amplitude, other: Amplitude | None = None
) -> Expr:
    """Squared amplitude, summed over the spins and polarizations.

    With ``other``, returns the interference term of ``amplitude`` and
    ``other``.

    >>> from pymarty.calculation import compute_squared_amplitude
    >>> compute_squared_amplitude.__name__
    'compute_squared_amplitude'
    """
    _check_finalized(model)
    if other is None:
        return _core.compute_squared_amplitude(model, amplitude._native)
    return _core.compute_squared_amplitude(model, amplitude._native, other._native)


def select_diagrams(
    amplitude: Amplitude, predicate: Callable[[Diagram], bool]
) -> list[Diagram]:
    """Diagrams of the amplitude for which the predicate is true.

    The amplitude itself is not changed.

    >>> from pymarty.calculation import select_diagrams
    >>> select_diagrams.__name__
    'select_diagrams'
    """
    return [diagram for diagram in amplitude.diagrams if predicate(diagram)]

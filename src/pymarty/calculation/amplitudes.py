"""Amplitudes of external legs and their squared amplitudes."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from pymarty.calculation import _native
from pymarty.calculation._checks import _check_finalized, _check_particle_names
from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.diagram import Diagram
from pymarty.calculation.feyn_options import FeynOptions
from pymarty.calculation.insertion import Insertion
from pymarty.calculation.order import Order
from pymarty.calculation.particles import _particles_of
from pymarty.symbolic.expr import Expr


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
    native = _native.compute_amplitude(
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
        return _native.compute_squared_amplitude(model, amplitude._native)
    return _native.compute_squared_amplitude(model, amplitude._native, other._native)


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

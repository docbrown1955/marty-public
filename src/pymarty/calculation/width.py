"""Decay widths of a particle."""

from __future__ import annotations

from typing import Any

from pymarty._pymarty import Expr
from pymarty._pymarty import calculation as _core
from pymarty.calculation._checks import _check_finalized, _check_particle_names
from pymarty.calculation.feynman_rules import Order
from pymarty.calculation.options import FeynOptions
from pymarty.calculation.particles import ParticleRef, _particles_of


def compute_width(
    model: Any,
    particle: ParticleRef,
    order: Order = Order.TREE,
    options: FeynOptions | None = None,
) -> Expr:
    """Total decay width of ``particle``, summed over its two-body decays.

    Zero for a massless particle. The options select diagrams and interactions
    as in ``compute_amplitude``.

    >>> from pymarty.calculation import compute_width
    >>> compute_width.__name__
    'compute_width'
    """
    _check_finalized(model)
    options = options or FeynOptions()
    _check_particle_names(
        model,
        [particle] + [p for item in options.filters for p in item.particles],
    )
    return _core.compute_width(
        model,
        order,
        particle,
        options.topology or "",
        _particles_of(options.filters, "force"),
        _particles_of(options.filters, "forbid"),
        _particles_of(options.filters, "disable"),
        list(options.fermion_order),
    )

"""Options of an amplitude: topology, particle filters and fermion order."""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence

from pymarty.calculation.particle_filter import ParticleFilter


@dataclasses.dataclass(frozen=True)
class FeynOptions:
    """Options of an amplitude: a topology, particle filters and fermion order.

    ``topology`` is a name such as ``"box"`` or several names separated by
    ``"|"``; ``None`` means any topology. ``fermion_order`` is a permutation of
    the 0-based leg positions; empty keeps the default order.
    """

    topology: str | None = None
    filters: Sequence[ParticleFilter] = ()
    fermion_order: Sequence[int] = ()

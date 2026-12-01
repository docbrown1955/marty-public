import dataclasses
from collections.abc import Sequence

from pymarty.calculation.particle_filter import ParticleFilter

@dataclasses.dataclass(frozen=True)
class FeynOptions:
    topology: str | None = None
    filters: Sequence[ParticleFilter] = ()
    fermion_order: Sequence[int] = ()

import dataclasses
from typing import Any

@dataclasses.dataclass(frozen=True)
class ParticleFilter:
    kind: str
    particles: tuple[Any, ...]

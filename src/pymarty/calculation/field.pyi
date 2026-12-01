import dataclasses
from typing import Any

@dataclasses.dataclass(frozen=True)
class Field:
    particle: Any
    antiparticle: bool = False
    chirality: str = "dirac"

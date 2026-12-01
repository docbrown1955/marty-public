"""A particle, optionally antiparticle or Weyl component, to be inserted."""

from __future__ import annotations

import dataclasses
from typing import Any


@dataclasses.dataclass(frozen=True)
class Field:
    """A particle, optionally antiparticle or Weyl component, to be inserted.

    Build it with ``anti``, ``left`` or ``right`` rather than directly.
    """

    particle: Any
    antiparticle: bool = False
    chirality: str = "dirac"

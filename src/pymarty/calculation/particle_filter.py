"""Filter on the particles of the diagrams or of the interactions."""

from __future__ import annotations

import dataclasses
from typing import Any


@dataclasses.dataclass(frozen=True)
class ParticleFilter:
    """Filter on the particles of the diagrams or of the interactions.

    ``kind`` is ``"force"`` (diagrams must contain the particles), ``"forbid"``
    (diagrams must not contain them) or ``"disable"`` (interactions with them
    are removed before the diagrams are built).
    """

    kind: str
    particles: tuple[Any, ...]

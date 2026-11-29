"""External leg of an amplitude: a field, incoming or outgoing."""

from __future__ import annotations

import dataclasses

from pymarty.calculation.field import Field


@dataclasses.dataclass(frozen=True)
class Insertion:
    """External leg of an amplitude: a field, incoming or outgoing.

    Build it with ``incoming`` or ``outgoing``.
    """

    field: Field
    incoming: bool

"""Argument checks shared by the calculation functions."""

from __future__ import annotations

import difflib
from collections.abc import Sequence
from typing import Any

from pymarty.errors import MartyLookupError, MartyStateError


def _check_finalized(model: Any) -> None:
    if not model.is_finalized():
        raise MartyStateError("the model must be finalized before a calculation")


def _check_particle_names(model: Any, names: Sequence[Any]) -> None:
    """Raises MartyLookupError for a name that is not a particle, with close matches."""
    known = [particle.name for particle in model.particles]
    for name in names:
        if not isinstance(name, str) or name in known:
            continue
        close = difflib.get_close_matches(name, known, n=3)
        hint = f"; did you mean {', '.join(close)}?" if close else ""
        raise MartyLookupError(f'no particle named "{name}"{hint}')

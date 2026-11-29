"""Diagram file export of an amplitude, read by GRAFED."""

from __future__ import annotations

from typing import Any

from pymarty._pymarty import calculation as _core
from pymarty.calculation import Amplitude
from pymarty.errors import MartyTypeError


def _amplitude_native(amplitude: Amplitude) -> Any:
    if not isinstance(amplitude, Amplitude):
        raise MartyTypeError(
            f"expected a calculation.Amplitude, not {type(amplitude).__name__}"
        )
    return amplitude._native


def export_json(amplitude: Amplitude) -> str:
    """Diagram file of an amplitude, in the format read by GRAFED."""
    return _core.visualization.diagrams_json(_amplitude_native(amplitude))


def save(amplitude: Amplitude, path: str) -> None:
    """Writes the diagram file of an amplitude to ``path``, owner-readable only."""
    _core.visualization.save_diagrams(_amplitude_native(amplitude), str(path))

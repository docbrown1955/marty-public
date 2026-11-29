"""Options of an amplitude and global MARTY flags."""

from __future__ import annotations

import contextlib
import dataclasses
from collections.abc import Iterator, Sequence

from pymarty._pymarty import calculation as _core
from pymarty.calculation.particles import ParticleFilter
from pymarty.errors import MartyTypeError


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


@contextlib.contextmanager
def set_options(**flags: bool) -> Iterator[None]:
    """Sets global MARTY flags for a ``with`` block, then restores them.

    Names are snake_case versions of the C++ option names. Unknown names raise
    ``MartyValueError`` listing the valid ones.

    >>> from pymarty.calculation import set_options
    >>> with set_options(print_errors=False):
    ...     pass
    """
    for name, value in flags.items():
        if not isinstance(value, bool):
            raise MartyTypeError(f"option {name!r} takes a bool")
    previous = {name: _core.get_option(name) for name in flags}
    try:
        for name, value in flags.items():
            _core.set_option(name, value)
        yield
    finally:
        for name, value in previous.items():
            _core.set_option(name, value)

"""Global MARTY flags, set for the duration of a ``with`` block."""

from __future__ import annotations

import contextlib
from collections.abc import Iterator

from pymarty.calculation import _native
from pymarty.errors import MartyTypeError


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
    previous = {name: _native.get_option(name) for name in flags}
    try:
        for name, value in flags.items():
            _native.set_option(name, value)
        yield
    finally:
        for name, value in previous.items():
            _native.set_option(name, value)

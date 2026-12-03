"""Notebook display of the C++ progress bars.

In a terminal, a progress bar overwrites its line with a carriage return.
A notebook receives each C++ write as a separate output message, so the
carriage return cannot overwrite the previous line. Here each bar gets one
display area that is updated in place until the bar is complete.
"""

import html
from typing import Any

from pymarty import _pymarty

_handles: dict[int, Any] = {}


def _show(identifier: int, line: str, last: bool) -> None:
    """Create or update the display area of one progress bar."""
    from IPython.display import HTML, display

    content = HTML(f"<pre>{html.escape(line)}</pre>")
    handle = _handles.get(identifier)
    if handle is None:
        _handles[identifier] = display(content, display_id=True)
    else:
        handle.update(content)
    if last:
        _handles.pop(identifier, None)


def install() -> None:
    """Route the C++ progress bars to the notebook display."""
    _pymarty._debug.set_progress_hook(_show)


def is_notebook() -> bool:
    """Return True when running inside an IPython kernel (e.g. Jupyter)."""
    try:
        from IPython.core.getipython import get_ipython
    except ImportError:
        return False
    shell = get_ipython()
    return shell is not None and type(shell).__name__ == "ZMQInteractiveShell"

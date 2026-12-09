"""Generation, compilation and calls of standalone MARTY libraries.

- ``generate(name, functions, path=...)`` writes and builds a C library, and
  returns a ``GeneratedLibrary``.
- ``GeneratedLibrary.open(path, name)`` reopens a library built earlier.
- ``GeneratedLibrary`` gives access to ``get_params()``, ``get_function(name)``
  and ``update_spectrum(params)``.
"""

from pymarty.simulation.lha import read_lha
from pymarty.simulation.library import GeneratedLibrary, generate

__all__ = ["GeneratedLibrary", "generate", "read_lha"]

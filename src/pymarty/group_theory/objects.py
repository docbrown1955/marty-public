"""Group, irrep and decomposition types of the core."""

from collections.abc import Mapping

from pymarty._pymarty import group_theory as _core

Group = _core.Group
Irrep = _core.Irrep
Decomposition = _core.Decomposition

# A Decomposition is a read-only mapping from irreps to multiplicities.
Mapping.register(Decomposition)

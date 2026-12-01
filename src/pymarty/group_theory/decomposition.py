"""Tensor product of irreps, as a read-only mapping to multiplicities."""

from collections.abc import Mapping

from pymarty._pymarty import group_theory as _core

Decomposition = _core.Decomposition

# A Decomposition is a read-only mapping from irreps to multiplicities.
Mapping.register(Decomposition)

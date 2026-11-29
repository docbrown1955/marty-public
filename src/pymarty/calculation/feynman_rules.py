"""Feynman rules of a finalized model."""

from __future__ import annotations

from typing import Any

from pymarty._pymarty import calculation as _core
from pymarty.calculation._checks import _check_finalized

Order = _core.Order
FeynmanRules = _core.FeynmanRules


def compute_feynman_rules(model: Any) -> FeynmanRules:
    """Feynman rules of a finalized model, as a read-only view.

    ``len`` gives the number of rules; ``rules.str(i)`` and ``rules.latex(i)``
    print the rule at index ``i``.
    """
    _check_finalized(model)
    return _core.compute_feynman_rules(model)

"""Computation of the Feynman rules of a finalized model."""

from __future__ import annotations

from typing import Any

from pymarty.calculation import _native
from pymarty.calculation._checks import _check_finalized
from pymarty.calculation.feynman_rules import FeynmanRules


def compute_feynman_rules(model: Any) -> FeynmanRules:
    """Feynman rules of a finalized model, as a read-only view.

    ``len`` gives the number of rules; ``rules.str(i)`` and ``rules.latex(i)``
    print the rule at index ``i``.
    """
    _check_finalized(model)
    return _native.compute_feynman_rules(model)

"""Dirac tensors with explicit Lorentz and Dirac indices."""

from pymarty._pymarty import modeling as _core

dirac_gamma = _core.dirac_gamma
dirac_gamma5 = _core.dirac_gamma5
dirac_sigma = _core.dirac_sigma
dirac_P_L = _core.dirac_P_L
dirac_P_R = _core.dirac_P_R
dirac_C = _core.dirac_C

__all__ = [
    "dirac_C",
    "dirac_P_L",
    "dirac_P_R",
    "dirac_gamma",
    "dirac_gamma5",
    "dirac_sigma",
]

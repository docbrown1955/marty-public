"""Wilson coefficients and dipole and dimension-6 operator coefficients."""

from __future__ import annotations

from typing import Any

from pymarty.calculation import _native
from pymarty.calculation._checks import _check_finalized
from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.wilson_set import WilsonSet
from pymarty.symbolic.expr import Expr


def wilson_coefficients(
    model: Any,
    amplitude: Amplitude,
    operator_coefficient: Expr | None = None,
    *,
    dedicated_matching: bool = False,
) -> WilsonSet:
    """Wilson coefficients of a one-loop amplitude, by operator.

    ``operator_coefficient`` multiplies every operator (default 1). Read a
    coefficient with ``WilsonSet.coefficient``; the chromomagnetic operators
    come from ``chromo_magnetic_operator``.

    ``dedicated_matching`` selects the model's one-loop matching on the
    amplitude's insertions (boxes and penguins for four external fermions),
    as the C++ calculation does. It requires a fermion order in the options.

    >>> from pymarty.calculation import wilson_coefficients
    >>> wilson_coefficients.__name__
    'wilson_coefficients'
    """
    _check_finalized(model)
    factor = operator_coefficient if operator_coefficient is not None else Expr(1)
    return _native.wilson_coefficients(
        model, amplitude._native, factor, dedicated_matching
    )


def chromo_magnetic_operator(
    model: Any, wilsons: WilsonSet, coupling: str
) -> list[Expr]:
    """Operators of the chromomagnetic dipole with the given Dirac coupling.

    ``coupling`` is one of S, P, L, R, V, A, VL, VR, T, TA, TL or TR.
    """
    _check_finalized(model)
    return _native.chromo_magnetic_operator(model, wilsons, coupling)


def chromo_magnetic_coefficient(model: Any, wilsons: WilsonSet, coupling: str) -> Expr:
    """Coefficient of the chromomagnetic dipole with the given Dirac coupling.

    Sum of the Wilson coefficients matching the chromomagnetic operator of
    ``coupling`` (S, P, L, R, V, A, VL, VR, T, TA, TL or TR), computed in one
    step from ``wilsons``. Prefer it to ``WilsonSet.coefficient`` applied to
    ``chromo_magnetic_operator``, which loses the operator prefactors.
    """
    _check_finalized(model)
    return _native.chromo_magnetic_coefficient(model, wilsons, coupling)


def dimension6_coefficient(
    model: Any,
    wilsons: WilsonSet,
    left: str,
    right: str,
    *,
    color_group: str = "",
    color_coupling: str = "Id",
) -> Expr:
    """Coefficient of the dimension-6 operator built from two Dirac couplings.

    ``left`` and ``right`` are Dirac couplings as in ``chromo_magnetic_coefficient``
    (S, P, L, R, V, A, VL, VR, T, TA, TL or TR). The result sums the Wilson
    coefficients of the operator, computed in one step from ``wilsons``.

    ``color_group`` names the gauge group of a color structure, and
    ``color_coupling`` is Id, Generator, Crossed or InvCrossed. An empty
    ``color_group`` (the default) means no color structure.

    >>> from pymarty.calculation import dimension6_coefficient
    >>> dimension6_coefficient.__name__
    'dimension6_coefficient'
    """
    _check_finalized(model)
    return _native.dimension6_coefficient(
        model, wilsons, left, right, color_group, color_coupling
    )

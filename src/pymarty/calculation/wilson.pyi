from typing import Any

from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.wilson_set import WilsonSet
from pymarty.symbolic.expr import Expr

def wilson_coefficients(
    model: Any,
    amplitude: Amplitude,
    operator_coefficient: Expr | None = None,
    *,
    dedicated_matching: bool = False,
) -> WilsonSet: ...
def chromo_magnetic_operator(
    model: Any, wilsons: WilsonSet, coupling: str
) -> list[Expr]: ...
def chromo_magnetic_coefficient(
    model: Any, wilsons: WilsonSet, coupling: str
) -> Expr: ...
def dimension6_coefficient(
    model: Any,
    wilsons: WilsonSet,
    left: str,
    right: str,
    *,
    color_group: str = "",
    color_coupling: str = "Id",
) -> Expr: ...

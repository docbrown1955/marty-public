from collections.abc import Sequence
from typing import overload

from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.calculation.order import Order
from pymarty.calculation.wilson_set import WilsonSet
from pymarty.symbolic.expr import Expr

class NativeAmplitude:
    def diagram_count(self) -> int: ...
    def display(self) -> str: ...
    def diagram_particles(self, index: int) -> list[str]: ...
    def diagram_mediators(self, index: int) -> list[str]: ...
    def select(self, indices: Sequence[int]) -> NativeAmplitude: ...
    def diagram_expression(self, index: int) -> Expr: ...

def compute_feynman_rules(model: object) -> FeynmanRules: ...
def compute_amplitude(
    model: object,
    order: Order,
    legs: Sequence[tuple[object, bool, bool, str]],
    kinematics: Sequence[int] = ...,
    topology: str = "",
    force: Sequence[object] = ...,
    forbid: Sequence[object] = ...,
    disable: Sequence[object] = ...,
    fermion_order: Sequence[int] = ...,
) -> NativeAmplitude: ...
@overload
def compute_squared_amplitude(model: object, amplitude: NativeAmplitude) -> Expr: ...
@overload
def compute_squared_amplitude(
    model: object, left: NativeAmplitude, right: NativeAmplitude
) -> Expr: ...
def compute_width(
    model: object,
    order: Order,
    particle: object,
    topology: str = "",
    force: Sequence[object] = (),
    forbid: Sequence[object] = (),
    disable: Sequence[object] = (),
    fermion_order: Sequence[int] = (),
) -> Expr: ...
def wilson_coefficients(
    model: object,
    amplitude: NativeAmplitude,
    operator_coefficient: Expr,
    dedicated_matching: bool = False,
) -> WilsonSet: ...
def chromo_magnetic_operator(
    model: object, wilsons: WilsonSet, coupling: str
) -> list[Expr]: ...
def chromo_magnetic_coefficient(
    model: object, wilsons: WilsonSet, coupling: str
) -> Expr: ...
def dimension6_coefficient(
    model: object,
    wilsons: WilsonSet,
    left: str,
    right: str,
    color_group: str = "",
    color_coupling: str = "Id",
) -> Expr: ...
def option_names() -> list[str]: ...
def get_option(name: str) -> bool: ...
def set_option(name: str, value: bool) -> None: ...

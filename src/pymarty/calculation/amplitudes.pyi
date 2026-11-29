from collections.abc import Callable, Sequence
from typing import Any

from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.diagram import Diagram
from pymarty.calculation.feyn_options import FeynOptions
from pymarty.calculation.insertion import Insertion
from pymarty.calculation.order import Order
from pymarty.symbolic.expr import Expr

def compute_amplitude(
    model: Any,
    order: Order,
    insertions: Sequence[Insertion],
    kinematics: Sequence[int] | None = None,
    options: FeynOptions | None = None,
) -> Amplitude: ...
def compute_squared_amplitude(
    model: Any, amplitude: Amplitude, other: Amplitude | None = None
) -> Expr: ...
def select_diagrams(
    amplitude: Amplitude, predicate: Callable[[Diagram], bool]
) -> list[Diagram]: ...

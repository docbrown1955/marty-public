from typing import Any

from pymarty.calculation.feyn_options import FeynOptions
from pymarty.calculation.order import Order
from pymarty.calculation.particles import ParticleRef
from pymarty.symbolic.expr import Expr

def compute_width(
    model: Any,
    particle: ParticleRef,
    order: Order = ...,
    options: FeynOptions | None = None,
) -> Expr: ...

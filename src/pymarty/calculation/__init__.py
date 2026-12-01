"""Tree-level calculation: Feynman rules, amplitudes and squared amplitudes.

The calculation takes a finalized model as its first argument; ``Model`` itself
gains no calculation methods. ``compute_amplitude`` takes insertions built with
``incoming``, ``outgoing``, ``anti``, ``left`` and ``right``, and an optional
``FeynOptions`` made of a topology and particle filters. ``select_diagrams``
applies a Python predicate to the diagrams of an amplitude. ``set_options``
sets the global MARTY flags for the duration of a ``with`` block.
"""

from pymarty.calculation.amplitude import Amplitude
from pymarty.calculation.amplitudes import (
    compute_amplitude,
    compute_squared_amplitude,
    select_diagrams,
)
from pymarty.calculation.diagram import Diagram
from pymarty.calculation.feyn_options import FeynOptions
from pymarty.calculation.feynman_rules import FeynmanRules
from pymarty.calculation.field import Field
from pymarty.calculation.insertion import Insertion
from pymarty.calculation.options import set_options
from pymarty.calculation.order import Order
from pymarty.calculation.particle_filter import ParticleFilter
from pymarty.calculation.particles import (
    ParticleRef,
    anti,
    disable_particles,
    forbid_particles,
    force_particle,
    incoming,
    left,
    outgoing,
    right,
)
from pymarty.calculation.rules import compute_feynman_rules
from pymarty.calculation.width import compute_width
from pymarty.calculation.wilson import (
    chromo_magnetic_coefficient,
    chromo_magnetic_operator,
    dimension6_coefficient,
    wilson_coefficients,
)
from pymarty.calculation.wilson_set import WilsonSet

__all__ = [
    "Amplitude",
    "Diagram",
    "FeynOptions",
    "FeynmanRules",
    "Field",
    "Insertion",
    "Order",
    "ParticleFilter",
    "ParticleRef",
    "WilsonSet",
    "anti",
    "chromo_magnetic_coefficient",
    "chromo_magnetic_operator",
    "compute_amplitude",
    "compute_feynman_rules",
    "compute_squared_amplitude",
    "compute_width",
    "dimension6_coefficient",
    "disable_particles",
    "forbid_particles",
    "force_particle",
    "incoming",
    "left",
    "outgoing",
    "right",
    "select_diagrams",
    "set_options",
    "wilson_coefficients",
]

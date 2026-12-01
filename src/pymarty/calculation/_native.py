"""Functions and native amplitude class of the core calculation, as runtime aliases."""

from pymarty._pymarty import calculation as _core

NativeAmplitude = _core.Amplitude
compute_feynman_rules = _core.compute_feynman_rules
compute_amplitude = _core.compute_amplitude
compute_squared_amplitude = _core.compute_squared_amplitude
compute_width = _core.compute_width
wilson_coefficients = _core.wilson_coefficients
chromo_magnetic_operator = _core.chromo_magnetic_operator
chromo_magnetic_coefficient = _core.chromo_magnetic_coefficient
dimension6_coefficient = _core.dimension6_coefficient
option_names = _core.option_names
get_option = _core.get_option
set_option = _core.set_option

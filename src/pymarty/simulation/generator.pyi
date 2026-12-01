from pymarty.calculation.order import Order
from pymarty.modeling.model import Model
from pymarty.symbolic.expr import Expr

class Generator:
    def __init__(self, name: str, directory: str) -> None: ...
    @property
    def library_directory(self) -> str: ...
    def add_include_path(self, path: str) -> None: ...
    def add_library_path(self, path: str) -> None: ...
    def add_function(self, name: str, expr: Expr) -> None: ...
    def add_spectrum(self, model: Model) -> None:
        """Add the mass, width and diagonalization functions of ``model``.

        Only once.
        """
    def compute_model_widths(self, model: Model, order: Order) -> None:
        """Compute the widths of ``model`` at ``order``.

        The widths are added as ``Gamma_<particle>``.
        """
    def set_quadruple_precision(self, enabled: bool) -> None:
        """Compute the C internals in quadruple precision.

        Requires a quad build of MARTY.
        """
    def print_sources(self) -> None: ...
    def build(self, n_jobs: int, make: str) -> None: ...

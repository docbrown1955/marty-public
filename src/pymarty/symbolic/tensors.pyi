from collections.abc import Sequence

from pymarty.symbolic.complex_property import ComplexProperty
from pymarty.symbolic.expr import Expr
from pymarty.symbolic.index import Index
from pymarty.symbolic.space import Space
from pymarty.symbolic.tensor import Tensor
from pymarty.symbolic.tensor_field import TensorField

def tensor(
    name: str,
    spaces: Sequence[Space],
    *,
    symmetric: object = False,
    antisymmetric: object = False,
    complex_property: ComplexProperty = ...,
) -> Tensor: ...
def tensor_field(
    name: str, point_space: Space, spaces: Sequence[Space] = ...
) -> TensorField: ...
def diagonal_tensor(name: str, space: Space, diagonal: Sequence[Expr]) -> Tensor: ...
def unitary_tensor(
    name: str, space: Space, rows: Sequence[Sequence[Expr]]
) -> Tensor: ...
def matrix_tensor(
    name: str, space: Space, rows: Sequence[Sequence[Expr]]
) -> Tensor: ...
def delta(i: Index, j: Index) -> Expr: ...
def metric(i: Index, j: Index) -> Expr: ...
def epsilon(*indices: Index) -> Expr: ...

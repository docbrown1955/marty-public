"""Symbolic expressions: numbers, symbols, operators and elementary functions.

Build expressions with ``variable()`` and ``constant()``, with the operators and
with the functions of this module (``sqrt``, ``exp``, ``log``, ``sin``, ...).
The ``Expr`` methods transform expressions: ``expand()``, ``factor()``,
``collect()``, ``diff()``, ``replace()`` and ``evaluate()``.

Indices and tensors: ``Space`` creates indices, ``tensor()`` creates tensors,
and ``delta``, ``metric`` and ``epsilon`` are the built-in tensors.
``diagonal_tensor()`` builds a rank-2 tensor from its diagonal entries,
``unitary_tensor()`` a rank-2 tensor from its matrix entries, and
``matrix_tensor()`` a rank-2 tensor from a general matrix, zeros included.
``tensor_field()`` and ``tensor_derivative()`` build tensor fields and their
derivatives with respect to a point tensor.
``Expr.relabel_indices()`` renames the indices of an expression. ``Minkowski`` and
``Euclid_R2``, ``Euclid_R3``, ``Euclid_R4`` are predefined spaces.

Constants: ``I`` (imaginary unit), ``pi``, ``e`` and ``infinity``.
Errors are described in ``pymarty.errors``.

>>> from pymarty import symbolic
>>> x = symbolic.variable("x")
>>> symbolic.sqrt(4) == 2
True
"""

from pymarty.symbolic.algorithms import (
    all_of_leafs,
    all_of_nodes,
    any_of_leafs,
    any_of_nodes,
    distribute_if,
    expand_if,
    find_if_leaf,
    find_if_node,
    visit_each_node_cut,
    visit_first_of_leaf,
    visit_first_of_node,
)
from pymarty.symbolic.complex_property import ComplexProperty
from pymarty.symbolic.constants import I, e, infinity, pi
from pymarty.symbolic.eval_mode import EvalMode
from pymarty.symbolic.expr import Expr, constant, make_abbreviation, variable
from pymarty.symbolic.expr_type import ExprType
from pymarty.symbolic.functions import (
    abs,
    acos,
    acosh,
    argument,
    asin,
    asinh,
    atan,
    atanh,
    cos,
    cosh,
    exp,
    log,
    modulus,
    sin,
    sinh,
    sqrt,
    tan,
    tanh,
)
from pymarty.symbolic.index import DEFAULT_INDEX_NAMES, Index
from pymarty.symbolic.index_type import IndexType
from pymarty.symbolic.primary_type import PrimaryType
from pymarty.symbolic.space import Euclid_R2, Euclid_R3, Euclid_R4, Minkowski, Space
from pymarty.symbolic.tensor import Tensor
from pymarty.symbolic.tensor_derivative import TensorDerivative, tensor_derivative
from pymarty.symbolic.tensor_field import TensorField
from pymarty.symbolic.tensors import (
    delta,
    diagonal_tensor,
    epsilon,
    matrix_tensor,
    metric,
    tensor,
    tensor_field,
    unitary_tensor,
)

__all__ = [
    "DEFAULT_INDEX_NAMES",
    "ComplexProperty",
    "EvalMode",
    "Euclid_R2",
    "Euclid_R3",
    "Euclid_R4",
    "I",
    "Expr",
    "ExprType",
    "Index",
    "IndexType",
    "Minkowski",
    "PrimaryType",
    "Space",
    "Tensor",
    "TensorDerivative",
    "TensorField",
    "abs",
    "acos",
    "acosh",
    "all_of_leafs",
    "all_of_nodes",
    "any_of_leafs",
    "any_of_nodes",
    "argument",
    "asin",
    "asinh",
    "atan",
    "atanh",
    "constant",
    "cos",
    "cosh",
    "delta",
    "diagonal_tensor",
    "matrix_tensor",
    "unitary_tensor",
    "distribute_if",
    "e",
    "epsilon",
    "exp",
    "expand_if",
    "find_if_leaf",
    "find_if_node",
    "infinity",
    "log",
    "make_abbreviation",
    "metric",
    "modulus",
    "pi",
    "sin",
    "sinh",
    "sqrt",
    "tan",
    "tanh",
    "tensor",
    "tensor_derivative",
    "tensor_field",
    "variable",
    "visit_each_node_cut",
    "visit_first_of_leaf",
    "visit_first_of_node",
]

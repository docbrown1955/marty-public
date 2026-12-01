from pymarty.symbolic.expr import Expr
from pymarty.symbolic.index import Index
from pymarty.symbolic.space import Space
from pymarty.symbolic.tensor import Tensor

class TensorDerivative:
    def __call__(self, index: Index, point: Tensor) -> Expr: ...

def tensor_derivative(name: str, space: Space) -> TensorDerivative: ...

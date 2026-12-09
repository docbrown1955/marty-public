from collections.abc import Callable, Mapping
from pathlib import Path
from types import ModuleType
from typing import Any

from pymarty.modeling import Model
from pymarty.simulation.generator import Generator
from pymarty.symbolic.expr import Expr

class GeneratedLibrary:
    def __init__(
        self, name: str, directory: str | Path, generator: Generator | None = None
    ) -> None: ...
    @classmethod
    def open(
        cls, path: str | Path, name: str, *, load_py: bool = True
    ) -> GeneratedLibrary: ...
    @property
    def name(self) -> str: ...
    @property
    def directory(self) -> Path: ...
    @property
    def shared_object(self) -> Path: ...
    def build(self, n_jobs: int = 1) -> None: ...
    def load(self) -> ModuleType: ...
    def get_params(self) -> Any: ...
    def get_function(self, name: str) -> Callable[..., Any]: ...
    def update_spectrum(self, params: Any) -> Any: ...

def binding_documentation(library: GeneratedLibrary) -> str: ...
def generate(
    name: str,
    functions: Mapping[str, Expr],
    *,
    model: Model | None = None,
    path: str | Path,
    include_path: str | None = None,
    quadruple_precision: bool = False,
    generate_spectrum: bool = False,  # Requires model to be not None
    build: bool = True,
    n_jobs: int = 1,
    load_py: bool = True,  # Requires build
) -> GeneratedLibrary: ...

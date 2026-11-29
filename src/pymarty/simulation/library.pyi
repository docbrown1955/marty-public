from collections.abc import Mapping
from pathlib import Path
from types import ModuleType

from pymarty.simulation.generator import Generator
from pymarty.symbolic.expr import Expr

class Library:
    def __init__(self, name: str, generator: Generator) -> None: ...
    @property
    def name(self) -> str: ...
    @property
    def directory(self) -> Path: ...
    @property
    def shared_object(self) -> Path: ...
    def build(self, n_jobs: int = 1) -> None: ...
    def load(self) -> ModuleType: ...

def generate(
    name: str,
    functions: Mapping[str, Expr],
    *,
    path: str | Path,
    include_path: str | None = None,
    quadruple_precision: bool = False,
) -> Library: ...

import dataclasses

from pymarty.calculation.field import Field

@dataclasses.dataclass(frozen=True)
class Insertion:
    field: Field
    incoming: bool

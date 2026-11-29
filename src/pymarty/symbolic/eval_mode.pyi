import enum

class EvalMode(enum.Enum):
    Base = 0
    Literal = 1
    Numerical = 2
    Indicial = 3
    Abbreviation = 4
    All = 15

    def __or__(self, other: EvalMode) -> EvalMode: ...
    def __and__(self, other: EvalMode) -> EvalMode: ...

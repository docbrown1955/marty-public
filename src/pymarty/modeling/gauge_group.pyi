from pymarty.group_theory.group import Group

class GaugeGroup:
    def __init__(
        self,
        group: Group,
        name: str,
        boson_name: str | None = None,
        coupling: str | None = None,
    ) -> None: ...
    @property
    def group(self) -> Group: ...
    @property
    def name(self) -> str: ...
    @property
    def boson_name(self) -> str: ...
    @property
    def coupling(self) -> str: ...

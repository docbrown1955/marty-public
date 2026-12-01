class Config:
    def __init__(
        self,
        include_path: str = "",
        library_path: str = "",
        cxx: str = "",
        make: str = "",
        grafed: str = "",
        package_data: str = "",
    ) -> None: ...
    @property
    def include_path(self) -> str: ...
    @property
    def library_path(self) -> str: ...
    @property
    def cxx(self) -> str: ...
    @property
    def make(self) -> str: ...
    @property
    def grafed(self) -> str: ...
    quad_available: bool

def resolve(
    *,
    include_path: str | None = None,
    library_path: str | None = None,
    cxx: str | None = None,
    make: str | None = None,
    grafed: str | None = None,
) -> Config: ...

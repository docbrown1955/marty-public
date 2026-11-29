import os

def read_lha(
    path: str | os.PathLike[str],
) -> dict[str, dict[tuple[int, ...], float]]: ...

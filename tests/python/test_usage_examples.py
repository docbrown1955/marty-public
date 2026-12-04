"""Executes the notebooks of ``usage_examples/python``, cell by cell.

A notebook that raises in any cell fails the test, so the notebooks stay runnable
with the current API. The kernel is the interpreter running pytest, which the
CTest entry points at the build tree through ``PYTHONPATH``.
"""

from pathlib import Path

import pytest

nbformat = pytest.importorskip("nbformat")
nbclient = pytest.importorskip("nbclient")

pytestmark = pytest.mark.wheel

NOTEBOOKS = Path(__file__).resolve().parents[2] / "usage_examples" / "python"


@pytest.mark.usage_example
@pytest.mark.parametrize(
    "notebook",
    sorted(NOTEBOOKS.glob("*.ipynb")),
    ids=lambda p: p.stem,
)
def test_notebook_executes(notebook: Path) -> None:
    nb = nbformat.read(notebook, as_version=4)
    client = nbclient.NotebookClient(
        nb,
        timeout=600,
        kernel_name="python3",
        resources={"metadata": {"path": str(notebook.parent)}},
    )
    client.execute()

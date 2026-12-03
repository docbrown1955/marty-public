"""Tests for ``pymarty.visualization``: diagram export, LaTeX and GRAFED."""

import os
import re
import stat
from collections.abc import Sequence
from pathlib import Path
from typing import cast

import pytest
from pymarty.modeling.models.qed import QED

from pymarty.calculation import (
    Amplitude,
    Diagram,
    Order,
    compute_amplitude,
    compute_feynman_rules,
    incoming,
    outgoing,
)
from pymarty.diracology import current, gamma
from pymarty.errors import MartyStateError, MartyTypeError, MartyValueError
from pymarty.visualization import (
    display,
    export_json,
    grafed,
    latex,
    render_png,
    save,
    show,
)

PSI = "\\psi"


def _sequence(amplitude: Amplitude) -> Sequence[Diagram]:
    # amplitude.pyi omits the sequence methods that amplitude.py implements.
    return cast("Sequence[Diagram]", amplitude)


@pytest.fixture(scope="module")
def compton() -> Amplitude:
    model = QED()
    return compute_amplitude(
        model,
        Order.TREE,
        [incoming(PSI), incoming("A"), outgoing(PSI), outgoing("A")],
    )


def _fake_grafed(directory: Path, body: str) -> Path:
    script = directory / "grafed-gui"
    script.write_text("#!/bin/sh\n" + body + "\n")
    script.chmod(0o755)
    return script


def test_saved_diagram_file_is_readable_by_the_owner_only(
    compton: Amplitude, tmp_path: Path
) -> None:
    target = tmp_path / "diagrams.json"
    save(compton, str(target))
    assert '"diagrams"' in target.read_text()
    assert stat.S_IMODE(os.stat(target).st_mode) == 0o600


def test_latex_is_a_standalone_tikz_document(compton: Amplitude) -> None:
    document = latex(compton)
    assert "\\documentclass" in document
    assert "tikzpicture" in document


def test_feynman_rules_have_a_latex_document() -> None:
    document = latex(compute_feynman_rules(QED()))
    assert "\\documentclass" in document


def test_model_summary_prints_particle_names_as_math() -> None:
    document = latex(QED())
    assert "$\\psi^{*}$" in document
    assert "\\textbackslash" not in document


def test_lagrangian_derivatives_show_only_the_minkowski_index() -> None:
    document = latex(QED())
    assert re.search(
        r"\\overline\{\\psi\}\\gamma\^\{(\\\w+)\}\\partial_\{\1\}\\psi", document
    )
    assert "(X)" not in document


def test_display_without_latex_prints_the_text_form(
    compton: Amplitude, capsys: pytest.CaptureFixture[str]
) -> None:
    display(compton, latex=False)
    assert capsys.readouterr().out.strip() == compton.display().strip()


def test_display_of_a_dirac_expr_without_latex_prints_the_text_form(
    capsys: pytest.CaptureFixture[str],
) -> None:
    display(gamma(0), latex=False)
    assert capsys.readouterr().out.strip() == str(gamma(0)).strip()


def test_display_of_a_dirac_expr_shows_its_latex_as_a_formula(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ipy_display = pytest.importorskip("IPython.display")
    shown: list[object] = []
    monkeypatch.setattr(ipy_display, "display", shown.append)
    expr = current([gamma(0), gamma(1)], 1, 2)
    display(expr, latex=True)
    assert len(shown) == 1
    assert isinstance(shown[0], ipy_display.Math)
    assert shown[0].data == expr.to_latex()
    assert "\\gamma" in shown[0].data


def test_display_of_a_dirac_gamma_matrix_is_a_gamma_formula(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ipy_display = pytest.importorskip("IPython.display")
    shown: list[object] = []
    monkeypatch.setattr(ipy_display, "display", shown.append)
    display(gamma(0), latex=True)
    assert isinstance(shown[0], ipy_display.Math)
    assert shown[0].data == gamma(0).to_latex()
    assert shown[0].data.startswith("\\gamma^{")


def test_amplitude_is_a_sequence_of_diagrams(compton: Amplitude) -> None:
    seq = _sequence(compton)
    assert len(seq) == len(compton.diagrams) > 1
    assert seq[0].index == 0
    with pytest.raises(IndexError):
        seq[len(seq)]


def test_latex_of_one_diagram_has_only_that_diagram(compton: Amplitude) -> None:
    single = latex(_sequence(compton)[0])
    assert "Diagram $1$" in single
    assert "Diagram $2$" not in single
    full = latex(compton)
    assert "Diagram $2$" in full


def test_display_of_one_diagram_without_latex_prints_its_expression(
    compton: Amplitude, capsys: pytest.CaptureFixture[str]
) -> None:
    first = _sequence(compton)[0]
    display(first, latex=False)
    assert capsys.readouterr().out.strip() == str(first.expression).strip()


def test_display_of_a_diagram_is_a_single_block_for_render(compton: Amplitude) -> None:
    assert latex(_sequence(compton)[1]).count("\\begin{align*}") == 1


def test_export_refuses_non_amplitudes() -> None:
    with pytest.raises(MartyTypeError):
        export_json("not an amplitude")  # type: ignore[arg-type]


def test_explicit_grafed_path_must_be_executable(tmp_path: Path) -> None:
    not_executable = tmp_path / "grafed-gui"
    not_executable.write_text("")
    with pytest.raises(MartyValueError):
        grafed.find(not_executable)


def test_grafed_is_found_from_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = _fake_grafed(tmp_path, "exit 0")
    monkeypatch.setenv("MARTY_GRAFED", str(script))
    assert grafed.find() == str(script)
    assert grafed.is_available()


def test_show_passes_the_diagram_file_and_returns_the_exit_status(
    compton: Amplitude, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The fake viewer exits 3 only when it receives a non-empty file.
    script = _fake_grafed(tmp_path, '[ -s "$1" ] && exit 3\nexit 4')
    monkeypatch.setenv("MARTY_GRAFED", str(script))
    assert show(compton, wait=True) == 3


def test_show_without_grafed_is_a_state_error(
    compton: Amplitude, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # The build-tree fallback would find a real GUI and open a window, so the
    # lookup is stubbed out rather than relying on PATH alone.
    monkeypatch.delenv("MARTY_GRAFED", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(grafed, "find", lambda path=None: None)
    with pytest.raises(MartyStateError):
        show(compton)


def test_render_png_without_latex_is_a_state_error(
    compton: Amplitude, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(MartyStateError):
        render_png(compton)

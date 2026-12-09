"""Tests of pymarty.simulation: generation, build and load of standalone libraries."""

import dataclasses
import importlib.util
import inspect
import math
import os
import sys
from pathlib import Path
from types import ModuleType

import pytest
from pymarty.modeling.models.sm import SM
from pymarty.modeling.models.zmumu import Zmumu

from pymarty import _globals, simulation
from pymarty.calculation import (
    Order,
    anti,
    compute_amplitude,
    compute_squared_amplitude,
    incoming,
    outgoing,
)
from pymarty.errors import MartyStateError, MartyValueError
from pymarty.simulation.generator import Generator
from pymarty.symbolic import ComplexProperty, constant
from pymarty.visualization import display


def test_invalid_library_name_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(MartyValueError):
        simulation.generate("1bad", {"f": constant("x")}, path=tmp_path)


def test_generate_without_build_leaves_the_library_unbuilt(tmp_path: Path) -> None:
    lib = simulation.generate(
        "unbuilt", {"f": constant("x")}, path=tmp_path, build=False, load_py=False
    )
    with pytest.raises(MartyStateError):
        lib.load()
    with pytest.raises(MartyStateError):
        lib.get_params()
    with pytest.raises(MartyStateError):
        lib.get_function("f")
    with pytest.raises(MartyStateError):
        lib.update_spectrum(None)


def test_load_py_requires_build(tmp_path: Path) -> None:
    with pytest.raises(MartyValueError):
        simulation.generate("nobuild", {"f": constant("x")}, path=tmp_path, build=False)


def test_open_requires_a_built_library(tmp_path: Path) -> None:
    simulation.generate(
        "notbuilt", {"f": constant("x")}, path=tmp_path, build=False, load_py=False
    )
    with pytest.raises(MartyStateError):
        simulation.GeneratedLibrary.open(tmp_path, "notbuilt")


def test_display_prints_the_binding_documentation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lib = simulation.generate(
        "documented", {"f": constant("x")}, path=tmp_path, build=False, load_py=False
    )
    display(lib, latex=False)
    out = capsys.readouterr().out
    assert "Python binding of the MARTY library documented" in out
    assert "Functions" in out and "f(params" in out


def test_display_renders_html_in_a_notebook(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    lib = simulation.generate(
        "notebooked", {"f": constant("x")}, path=tmp_path, build=False, load_py=False
    )
    shown: list[object] = []
    ipython_display = ModuleType("IPython.display")
    ipython_display.HTML = lambda text: ("HTML", text)  # type: ignore[attr-defined]
    ipython_display.Image = ipython_display.Math = None  # type: ignore[attr-defined]
    ipython_display.display = shown.append  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "IPython", ModuleType("IPython"))
    monkeypatch.setitem(sys.modules, "IPython.display", ipython_display)

    display(lib, latex=True)

    assert capsys.readouterr().out == ""
    assert len(shown) == 1
    result = shown[0]
    assert isinstance(result, tuple) and len(result) == 2
    kind, text = result
    assert isinstance(text, str)
    assert kind == "HTML" and text.startswith("<pre>") and "Functions" in text


@pytest.mark.needs_compiler
def test_generated_library_gives_access_to_its_functions(tmp_path: Path) -> None:
    x, y = constant("x"), constant("y")
    lib = simulation.generate("api_toy", {"f": x * y + 2 * x}, path=tmp_path, n_jobs=2)

    params = lib.get_params()
    params.x, params.y = 2.0, 3.0
    assert lib.get_function("f")(params) == pytest.approx(10.0)
    with pytest.raises(MartyValueError):
        lib.get_function("missing")
    with pytest.raises(MartyStateError):
        lib.update_spectrum(params)

    reopened = simulation.GeneratedLibrary.open(tmp_path, "api_toy", load_py=False)
    assert reopened.get_function("f")(x=2.0, y=3.0) == pytest.approx(10.0)


@pytest.mark.needs_compiler
@pytest.mark.slow
def test_built_library_matches_symbolic_values(tmp_path: Path) -> None:
    x, y = constant("x"), constant("y")
    toy = simulation.generate(
        "toy", {"f": x * y + 2 * x}, path=tmp_path, n_jobs=2
    ).load()
    assert toy.f(x=2.0, y=3.0) == pytest.approx(10.0)
    # The generated binding is standalone: it raises ValueError, not MartyValueError.
    with pytest.raises(ValueError):
        toy.f(x=2.0)


@pytest.mark.needs_compiler
@pytest.mark.slow
def test_squared_amplitude_expression_is_generated(tmp_path: Path) -> None:
    model = Zmumu()
    legs = [incoming("e"), incoming(anti("e")), outgoing("mu"), outgoing(anti("mu"))]
    m2 = compute_squared_amplitude(model, compute_amplitude(model, Order.TREE, legs))

    binding = simulation.generate(
        "m2_scalar", {"M2": m2}, path=tmp_path, n_jobs=2
    ).load()

    parameters = inspect.signature(binding.M2).parameters
    assert {"aL", "aR", "M_Z", "G_Z", "s_12"} <= set(parameters)
    assert isinstance(binding.M2(**{name: 1.0 for name in parameters}), complex)


@pytest.mark.needs_compiler
def test_complex_parameter_is_passed_as_complex(tmp_path: Path) -> None:
    x = constant("x")
    z = constant("z", complex_property=ComplexProperty.Complex)
    binding = simulation.generate(
        "complexwrap", {"f": x * z}, path=tmp_path, n_jobs=2
    ).load()
    assert binding.f(x=2.0, z=1.0 + 2.0j) == pytest.approx(2.0 + 4.0j)


def _load_binding(generator: Generator, name: str) -> ModuleType:
    binding = Path(generator.library_directory) / "src" / "py" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, binding)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sm_generator(tmp_path: Path, name: str) -> Generator:
    generator = Generator(name, str(tmp_path))
    generator.add_include_path(_globals.resolve().include_path)
    for library_dir in filter(None, _globals.resolve().library_path.split(os.pathsep)):
        generator.add_library_path(library_dir)
    return generator


def test_spectrum_sources_are_written(tmp_path: Path) -> None:
    # Diagonalization data is computed with the widths; without it, the spectrum
    # has no mass or diagonalization functions and cspectrum.c is not written.
    model = SM()
    generator = _sm_generator(tmp_path, "sm_spectrum")
    generator.compute_model_widths(model, Order.TREE)
    generator.add_spectrum(model)
    generator.print_sources()

    sources = Path(generator.library_directory) / "src" / "c"
    assert (sources / "cspectrum.c").is_file()
    assert (sources / "cdiagonalization.c").is_file()


def test_spectrum_can_be_added_only_once(tmp_path: Path) -> None:
    generator = _sm_generator(tmp_path, "sm_twice")
    generator.add_spectrum(SM())
    with pytest.raises(MartyStateError):
        generator.add_spectrum(SM())


@pytest.mark.needs_compiler
@pytest.mark.slow
def test_model_widths_build_and_evaluate(tmp_path: Path) -> None:
    library_path = _globals.resolve().library_path
    if not library_path:
        pytest.skip("no LoopTools library path configured")

    model = SM()
    generator = _sm_generator(tmp_path, "sm_widths")
    for library_dir in filter(None, library_path.split(os.pathsep)):
        generator.add_library_path(library_dir)
    generator.compute_model_widths(model, Order.TREE)
    generator.add_spectrum(model)
    generator.print_sources()
    generator.build(2, _globals.resolve().make)

    binding = _load_binding(generator, "sm_widths")
    parameters = inspect.signature(binding.Gamma_Z).parameters
    value = binding.Gamma_Z(**{name: 1.0 for name in parameters})
    assert isinstance(value, complex)
    assert math.isfinite(value.real)


@pytest.mark.needs_compiler
@pytest.mark.slow
def test_update_spectrum_sets_masses_in_place(tmp_path: Path) -> None:
    library_path = _globals.resolve().library_path
    if not library_path:
        pytest.skip("no LoopTools library path configured")

    model = SM()
    generator = _sm_generator(tmp_path, "sm_update")
    for library_dir in filter(None, library_path.split(os.pathsep)):
        generator.add_library_path(library_dir)
    generator.compute_model_widths(model, Order.TREE)
    generator.add_spectrum(model)
    generator.print_sources()
    generator.build(2, _globals.resolve().make)

    binding = _load_binding(generator, "sm_update")
    params = binding.Params(**{f.name: 1.0 for f in dataclasses.fields(binding.Params)})
    binding.updateSpectrum(params)
    assert math.isfinite(params.Gamma_Z)
    assert params.Gamma_Z != 1.0

    params.m_e = None
    with pytest.raises(ValueError, match="'m_e' is not set"):
        binding.updateSpectrum(params)


@pytest.mark.needs_compiler
@pytest.mark.slow
@pytest.mark.quad
@pytest.mark.skipif(
    not _globals.Config.quad_available,
    reason="MARTY was built without quadruple precision",
)
def test_quadruple_option_is_written_to_makefile(tmp_path: Path) -> None:
    x, y = constant("x"), constant("y")
    expr = x * y + 2 * x

    double_gen = _sm_generator(tmp_path, "toy_double")
    double_gen.add_function("f", expr)
    double_gen.print_sources()
    double_dir = Path(double_gen.library_directory)
    assert "QUAD ?= 0" in (double_dir / "Makefile").read_text()

    quad_gen = _sm_generator(tmp_path, "toy_quad")
    quad_gen.set_quadruple_precision(True)
    quad_gen.add_function("f", expr)

    quad_gen.print_sources()
    quad_dir = Path(quad_gen.library_directory)
    assert "QUAD ?= 1" in (quad_dir / "Makefile").read_text()

    quad_gen.build(2, _globals.resolve().make)
    binding = _load_binding(quad_gen, "toy_quad")
    assert binding.f(x=2.0, y=3.0) == pytest.approx(10.0)

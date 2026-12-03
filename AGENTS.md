# AGENTS.md

Guidance for AI coding agents and new contributors working on MARTY.

## What the project is

MARTY is a C++ code generator for perturbative calculations in Beyond-the-Standard-Model
physics. A model is written in C++ (particles, gauge groups, Lagrangian, symmetry breaking).
MARTY then computes Feynman rules, diagrams, amplitudes, squared amplitudes, decay widths and
Wilson coefficients symbolically, and writes them as a standalone C++ library.

Repository layout:

| Path | Role |
|------|------|
| `src/csl/` | CSL, the computer algebra system (symbolic expressions, tensors, simplification, numerical library generation) |
| `src/marty/` | MARTY proper: QFT models, Feynman rules, diagrams, amplitudes, Wilson coefficients, SGL (Dirac algebra), UFO export, LHA input |
| `src/marty-plugins/` | Separate libraries that depend on MARTY (currently the Boltzmann solver data exporter) |
| `src/grafed/` | GRAFED, the Qt 5 GUI to draw and display Feynman diagrams |
| `src/doc/` | Doxygen configuration for CSL and MARTY |
| `src/pymarty/` | The Python package `pymarty`, with its pybind11 extension sources in `cpp_binding/` |
| `builtin_models/cpp/` | Built-in C++ models (`marty/models/`, include prefix kept) and shared model headers |
| `builtin_models/python/` | Python ports of the built-in models, copied into the package at build time |
| `tests/cpp/` | Google Test unit, integration and API tests, and physics system tests |
| `tests/python/` | pytest suite for pymarty, and its tools (`tests/python/tools/`) |
| `usage_examples/cpp/` | Stand-alone sample programs using the MARTY API |
| `usage_examples/python/` | Python usage examples |
| `third-party/` | Vendored LoopTools (Fortran) used for one-loop integrals |
| `docs/` | Project website, manuals, talks, past releases, and developer documentation |

Language: C++23 (GNU compilers, GCC 11 or newer, with matching `gfortran`). Build: CMake 3.22+.

## Documentation map

- Architecture: [functionalities and code map](docs/architecture/functionalities.md) (pipeline,
  source files per step), [build system and test suites](docs/architecture/build-and-tests.md)
- Reading order: this file, then `functionalities.md`, then the `OVERVIEW.md` of the folder you
  work in, then the Doxygen pages for exact class interfaces
- Python binding plan (pymarty): [docs/architecture/pymarty/README.md](docs/architecture/pymarty/README.md)
- How pymarty phases are run (subagent roles, gates, files):
  [docs/architecture/pymarty/process/README.md](docs/architecture/pymarty/process/README.md)
- User manual: `docs/website/doc/marty-manual.pdf`; CSL manual: `docs/website/doc/csl-manual.pdf`
- Generated API docs: `docs/website/doc/marty/html/`, `docs/website/doc/csl/html/`
- Getting started example: `usage_examples/cpp/gettingStarted.cpp`
- Installation and dependencies: [README.md](README.md)
- Contribution workflow: [CONTRIBUTING.md](CONTRIBUTING.md)

Start from the overview closest to your change: [src/csl/OVERVIEW.md](src/csl/OVERVIEW.md),
[src/marty/OVERVIEW.md](src/marty/OVERVIEW.md), [src/marty-plugins/OVERVIEW.md](src/marty-plugins/OVERVIEW.md),
or [tests/README.md](tests/README.md).

## Working rules for agents

- Respect the layering: CSL must not depend on MARTY; MARTY must not depend on its plugins;
  GRAFED is only reached through `Show()` (a `system()` call).
- Build out of tree (`mkdir build && cd build && cmake .. && make`), and run `ctest` before
  declaring a change done. Use `ctest -L units` (or `integration`, `api`) for a faster loop.
- Tests are slow, especially the system tests (very slow in Debug builds). Run only the tests
  relevant to your change (for example a single target such as `test_latex.x`, or
  `ctest -R <name>`), and avoid the full suite unless it is really needed.
- Every test carries a scope label: `units`, `integration`, `api` or `system`. Python tests also carry
  `python`; select C++ tests with `-LE python` (GoogleTest labels cannot hold two values, see
  `tests/cpp/CMakeLists.txt`). Use `ctest -LE system -j 12` for the quick set. Run the `system` label
  (`ctest -L system`) only when the user agrees, or when your change touches the tests themselves or core
  functionality that can change their results. Otherwise run a single named system test with
  `ctest -R <name>`, and list the system tests a change affects in the PR description.
- Test programs compare numbers against reference files in `tests/cpp/system/data/output/`. Do not
  edit reference data to make a test pass unless the physics change is intended and explained.
- Do not edit generated or third-party content: `build/`, `third-party/LoopTools-2.16/`, and the
  Doxygen HTML under `docs/website/doc/`.
- Keep the Doxygen mainpages intact: `src/csl/README.md` and `src/marty/README.md` are used as
  the Doxygen main pages (`USE_MDFILE_AS_MAINPAGE`). Developer notes for those folders go in
  `OVERVIEW.md`.
- Code style: `.clang-format` at the repository root. Comment only code that needs
  clarification.

## Python binding (pymarty)

- Layout: extension `_pymarty` built from `src/pymarty/cpp_binding/module.cpp` and
  `src/pymarty/cpp_binding/symbolic.cpp` (pybind11); Python package in `src/pymarty/` (wrappers
  `symbolic.py`, `config.py`, `errors.py`; stubs `_pymarty.pyi`, `symbolic.pyi`, `py.typed`). The
  build copies the package to `<build>/python/pymarty/`.
- Build: configure with `-DMARTY_BUILD_PYTHON=ON -DPython_EXECUTABLE=<venv python>` (venv with pytest),
  then `cmake --build . --target _pymarty -j`. Source builds only; wheels are not published.
- Tests (from the build directory): `ctest -LE system -j 12` runs the quick set (all `cpp`, `python`,
  `units`, `integration`, `api` tests except the slow ones). Use `ctest -L python -LE system` for the Python quick set only. The Python tests are one CTest entry per
  file, defined in `tests/python/CMakeLists.txt`. Labels: `python;api` for quick files, `python;system`
  for `tests/python/system/` and for the `-m slow` half of files that mix both. Direct pytest from the
  repository root: `PYTHONPATH=<build>/python <venv>/bin/python -m pytest tests/python -m "not slow"`.
- Gates (from the repository root): `ruff check src/pymarty tests/python builtin_models/python`,
  `ruff format --check src/pymarty tests/python builtin_models/python`,
  `MYPYPATH=<build>/python mypy --strict --explicit-package-bases src/pymarty tests/python`
  (the `MYPYPATH` points mypy at the built package, which CI's lint venv does not install).
  Parity: `PYTHONPATH=<build>/python <venv>/bin/python tests/python/tools/check_parity.py` from the repo root.
  C++ format: `clang-format --dry-run --Werror` on the edited `src/pymarty/cpp_binding/*.cpp`.
- Docstrings: every public class, function and property has a docstring. Examples use `>>>` and are
  executed by `tests/python/symbolic/test_docstrings.py`; keep them correct.
- Names: keep the C++ names internally; the Python names are `infinity` (C++ `oo`) and `replace`
  (C++ `subs`). Do not write `oo` or `subs` in Python docs. Printed output is CSL text (`INF`).
- Tensor derivatives: `d(mu, X)` is a derivative element; it is applied with `Expr.__call__` only
  (`d(mu, X)(operand)`). Calling any other expression raises `MartyTypeError`.
- Layering: CSL must not depend on MARTY. The facade `src/csl/api/` must not include MARTY headers.
- Stub sync: `_pymarty.pyi`, `symbolic.pyi` and `symbolic.py` must agree when a binding changes.
- `Expr.depends_on` follows CSL: variables may depend on each other, so a variable absent from a sum
  still reports `True`. Use a `constant()` to get `False`.

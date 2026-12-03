# Build system and test suites

## 1. Build overview

The project is a single CMake project (`CMakeLists.txt`, minimum CMake 3.22, C++23). The
top-level `src/CMakeLists.txt` adds these subprojects:

| Subdirectory | Produces |
|--------------|----------|
| `src/csl` | `csl` (shared), `csl-static` (static), `csl-core` (object library) |
| `src/marty` | `marty` (shared), `marty-static` (static), and object libraries for `core`, `models`, `sgl`, `ufo`, `lha`, `api` |
| `src/marty/lha` | `marty-lha` (shared), `marty-lha-static` |
| `src/marty-plugins/boltzmann-solver` | `marty-boltzmann-solver` (shared), `marty-boltzmann-solver-static` |
| `src/grafed` | `grafed-gui` (executable) |
| `src/doc` | Doxygen targets for CSL and MARTY |
| `examples` | one `<name>.x` executable per sample (`gettingStarted.x`, `sample2HDM.x`, ...) |
| `tests` | Google Test executables (`*.x`) and system-test executables |

Object libraries let the shared and static libraries share the same compiled code.

### Dependencies

Compile time:
- GSL and GSL CBLAS (`find_package(GSL REQUIRED)`).
- Qt 5 for GRAFED (skipped with `-DMARTY_BUILD_GRAFED_GUI=OFF`, default `ON`).
- Fortran compiler for LoopTools (`third-party/LoopTools-2.16`, built by the `third-party/` CMake).
- GNU compilers (`gcc`, `g++`, `gfortran`) of the same major version, at least 11. Quadruple
  precision is only enabled with GNU compilers.

Run time (for GRAFED and generated code):
- `latex`, `lualatex`, `dvipng` (LaTeX labels in diagrams) and `convert` (ImageMagick).
- Missing `lualatex`, `dvipng` or `convert` is a configure error, unless
  `-DMARTY_REQUIRE_LATEX_TOOLS=OFF` is given (default `ON`).

Test-only: Google Test v1.15.2 is fetched with `FetchContent` in `tests/CMakeLists.txt`.

### Compile definitions

The build defines `MARTY_CXX`, `MARTY_CC`, `MARTY_FC` (the compilers used) and
`MARTY_INSTALL_PATH`. MARTY uses them at run time to compile the libraries it generates.
`-DMARTY_BUILD_PYTHON=ON` (default `OFF`) also builds the `pymarty` extension under `python/`
(needs pybind11 and Python 3.10; see `docs/architecture/pymarty/`).
Build types: `Release` (default, `-O3`) and `Debug`. Coverage is a separate option,
`-DENABLE_COVERAGE=ON`, which adds gcov flags on top of the build type and enables
`tests/CodeCoverage.cmake`.

## 2. Typical commands

```bash
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=<prefix>
make -j <n_jobs>
ctest -j <n_jobs> --output-on-failure
make install
```

Documentation: `make doc` builds the Doxygen pages for CSL and MARTY (`doc-csl` and `doc-marty`
build one each). `make update-doc` builds them and copies the HTML into `docs/doc/csl/html`,
`docs/doc/marty/html` and `docs/doc/common`, so those committed files change when it runs.

### Coverage

Coverage is an option, not a build type. Configure a Debug build with it, then build a report
target:

```bash
cmake .. -DCMAKE_BUILD_TYPE=Debug -DENABLE_COVERAGE=ON
make coverage_combined     # all suites in one run, report in coverage_combined/index.html
make coverage_units        # one suite (also coverage_integration, coverage_system)
```

Each target resets the counters, runs its tests with `ctest`, and writes an HTML report to
`build/coverage_<target>/`. It needs `gcov`, `lcov` and `genhtml`. The per-suite targets reset
the counters, so their reports do not add up. Use `coverage_combined` for a single merged report.

## 3. Test suites

Tests are declared in `tests/CMakeLists.txt`, which includes four subfolders. Every test target
links `marty` and is given `MARTY_LIBRARY_PATH` and `MARTY_INCLUDE_PATH`.

| Suite | Location | Mechanism | CTest label |
|-------|----------|-----------|-------------|
| Units | `tests/cpp/units/` | gtest executables, `SETUP_GTEST_TARGET` + `gtest_discover_tests` | `units` |
| Integration | `tests/cpp/integration/` | gtest executables (flavour groups, gauge couplings, gamma API) | `integration` |
| API | `tests/cpp/api/` | gtest executables for the Python-facing C++ layer (`mty::api`, error and session handling), added with `ADD_API_TEST(name)` | `api` |
| System | `tests/cpp/system/` | Physics programs (`src/*.cpp`) run from the source folder and compared with reference outputs in `data/output` | `system` |

Notes:

- **Units** cover CSL (numbers, literals, equality, the init sanitiser) and a few MARTY
  parameters (SM parameter definitions) and the Boltzmann-solver quantum numbers.
- **Integration** tests exercise full model calculations, the gamma API, Majorana loop simplification, conjugation relative signs and the NLepto library build.
- **System** tests are full physics computations (Wilson coefficients, widths, LHA reading). Each one is registered by `ADD_SYSTEM_TEST(name, file)`, runs from
  `tests/cpp/system`, and has a cleanup test that removes `libs/<name>`. Results are compared with
  `src/comparedata.h` within a tolerance. Quadruple-precision tests are only added when the
  feature is enabled.
- The generated test libraries and the coverage build are both driven from CTest labels, so
  `ctest -L units` (or `integration`, `system`) runs one suite.

## 4. Continuous integration

`.github/workflows/ci.yml` is the only workflow. It runs in two stages:

- Build and test: one job per C++ toolchain (Ubuntu 24.04 with GCC 14, Ubuntu 22.04 with
  GCC 11, and Ubuntu 24.04 with Clang 18). The C++ jobs run `ctest -LE python`. The
  `build-and-package` job (GCC 12) runs `ctest -LE python`, then `ctest -L python` (the
  Python system tests), so the two selectors together cover every test. It also runs the
  Python tests, lint, the `cmake --install` bundle, and the wheel build (cp310).
- Package tests: `package-tests-cpp` runs a selection of the installed executables from the
  bundle, and `package-tests-python` installs the wheel in a clean venv and runs a selection
  of Python tests plus the usage notebooks. The sanitizer and manylinux wheel jobs are separate.

Each job installs the dependencies, runs `cmake`, `make` and `ctest --output-on-failure`. The
`.devcontainer/ubuntu22_gcc11/` folder provides an Ubuntu 22.04 image (GCC 11) with the README dependencies for development.
`.devcontainer/ubuntu24_gcc14/` provides the matching Ubuntu 24.04 image with GCC 14, the toolchain of the first CI job.
Both can be selected from VS Code's "Reopen in Container" command.

## 5. Adding a test

- API test: add `tests/cpp/api/src/<name>.cpp` and call `ADD_API_TEST(<name>)` in
  `tests/cpp/api/CMakeLists.txt`. With `MARTY_BUILD_PYTHON=ON`, the Python tests are registered
  by `src/pymarty/CMakeLists.txt` under the label `python`.
- Unit or integration test: add `src/<name>.cpp` next to the existing ones and call
  `SETUP_MARTY_TEST_TARGET` and `SETUP_GTEST_TARGET` (follow the pattern of
  `tests/cpp/integration/CMakeLists.txt`).
- System test: add the program under `tests/cpp/system/src/`, add a reference output file under
  `tests/cpp/system/data/output/`, and register it with `ADD_SYSTEM_TEST`.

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

### Install tests

The `install` label marks tests that must also pass from an installed bundle. Labels are
applied with `set_tests_properties` from a separate CTest include file, because the
`LABELS` argument of `gtest_discover_tests` only keeps its first value.

- Selected integration tests (`test_library_targets`, `test_nlepto`) carry `install`.
- `tests/cpp/install/src/test_install_dependencies.cpp` holds end-to-end tests on one shared
  model (a cubic scalar `phi` with coupling `g`, and a scalar `chi` with mass `2 m_1`, coupled
  through `h`). Each test generates a library with MARTY, compiles and runs it, then checks one
  number:
  - `install_quad`: quadruple-precision cancellation (`setQuadruplePrecision`, needs `quadmath.h`).
    Skipped when MARTY was built without quadruple precision (non-GNU compilers, such as Clang).
  - `install_gsl`: the mass `m_chi` computed by `generateSpectrum` (needs GSL).
  - `install_loop`: the tree-level squared amplitude (asserted, value 4.5 for `h = 3`; the
    factor 1/2 is the combinatorial factor of the two identical `chi` legs) and the one-loop
    squared amplitude (asserted to a reference value at `m_chi = 2`).
  - `install_combined`: one-loop in quadruple precision, with `m_chi` taken from the spectrum.
    It starts from `m_chi = 6`, so it matches the reference only if `updateSpectrum` runs.
  The one-loop value uses the LoopTools 3-point function and needs gfortran's runtime.
  They run from the build tree as well as from the bundle; `defineLibPath` picks the paths.
- At configure time, `tests/cpp/CMakeLists.txt` records every `install` test in
  `build/tests/cpp/install_tests.cmake`. The `MARTY_TESTS` install step runs
  `cmake/InstallTests.cmake`, which writes `share/marty/tests/CTestTestfile.cmake` into the
  bundle. Its paths point at `bin/tests` and `lib`, and each test receives
  `MARTY_INSTALL_PREFIX`, `MARTY_LIBRARY_PATH` and `MARTY_INCLUDE_PATH`.
- Run from an installed bundle, with no build tree or CMake configuration:
  `env -u LD_LIBRARY_PATH ctest --test-dir <prefix>/share/marty/tests -L install -L cpp --no-tests=error`.
  Only C++ tests are registered in the install registry, so there is no Python label here.
  `--no-tests=error` makes the command fail when the selection is empty, so a broken bundle
  cannot pass silently.
- Limitation: the generated file uses absolute paths, so the bundle must be unpacked at the
  same path it was installed to. CI stages it at `$RUNNER_TEMP/bundle` for this reason.
- Dependency headers in the `MARTY_DEPENDENCIES` component: GSL (`include/gsl`) and
  `quadmath.h`. gfortran headers are not installed, because only its shared library is
  needed. The bundler copies each shared library under its versioned name and adds an
  unversioned `.so` symlink (`libgsl.so`, `libquadmath.so`, `libgfortran.so`), so the generated
  libraries link with `-lgsl`, `-lquadmath` and `-lgfortran`.
- Not yet covered: the `system` tests do not carry `install` (they are registered with plain
  `add_test`, not through the install registry). `package-tests-cpp` still runs three system
  programs directly from the bundle.

## 4. Continuous integration

`.github/workflows/ci.yml` is the only workflow. It runs in two stages:

- Build and test: `build_gcc14` and `build_clang18` (Ubuntu 24.04, GCC 14 and Clang 18) and
  `build_gcc11_package` (Ubuntu 22.04, GCC 11). Each builds C++ and Python and runs
  `ctest -LE python` (all C++ tests, including system tests) and `ctest -L python -LE system`
  (Python tests without the system tests). Only `build_gcc11_package` runs the Python system
  tests (`ctest -L python`). It also runs lint, the `cmake --install` bundle, and the wheel
  build (cp310). `sanitizers-cpp` runs the C++ API tests under ASan/UBSan with Python off.
  The former manylinux wheel job was removed.
- Package tests: `package-tests-cpp` runs
  `ctest --test-dir $RUNNER_TEMP/bundle/share/marty/tests -L install -L cpp --no-tests=error` on
  the unpacked bundle. The installed system programs are not run in CI.
  `package-tests-python` installs the wheel in a clean venv and runs a selection of Python tests
  plus the usage notebooks. It does not run the bundle's C++ install tests, which the C++ job
  already covers. The sanitizer and manylinux wheel jobs are separate.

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

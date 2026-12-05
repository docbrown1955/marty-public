# 10 - CI split and C++ bundle: investigations and decisions

Status log for the branch `pymarty-packaging-and-ci`. It records what was
investigated, what changed, what was verified, and what is still open. Docker
images and the release process are out of scope.

## 1. Failing GitHub Actions (before this work)

- `python.yml`, job `wheel`: GSL was not found in the manylinux image.
  Fix: `CIBW_BEFORE_ALL: yum install -y gsl-devel gcc-gfortran`. Not validated
  locally (no Docker).
- `python.yml`, job `sanitizers`: `ctest -L api` also selected the Python API
  tests, which need `pymarty._pymarty`, and that module is not built in that
  job. Fix: `-L api -LE python`.
- `python.yml`, job `build and python tests`: six ruff errors stopped the job
  before the lint steps ran. Fixed with `ruff check --fix` and `ruff format`.
- `c-cpp.yml` passes. The master "pages build" failure is GitHub-managed.

## 2. Typing gate

- `tests/python/**` was annotated until `mypy --strict --explicit-package-bases
  src/pymarty tests/python` passes. No `# type: ignore` was added.
- IPython helpers (`HTML`, `display`, `get_ipython`) are untyped. The
  `[[tool.mypy.overrides]]` entry in `pyproject.toml` disables
  `disallow_untyped_calls` for `_progress`. Mypy names the module
  `src.pymarty._progress` when it checks `src/`, so the override lists both
  names. Using only `pymarty._progress` silently did nothing.

## 3. CTest labels for GoogleTest (C++ `api`/`units` selection)

- Symptom: `ctest -L api` selected no C++ tests.
- Cause: CMake 3.22.1 writes `gtest_discover_tests(... PROPERTIES LABELS
  "cpp;api")` as an unquoted `set_tests_properties(... LABELS cpp api)`. The
  second label becomes a separate, ignored property key, so only `cpp` applies.
- Tried and rejected: escaping `\;`, and quoting. Neither survived the
  generated file.
- Fix: `gtest_discover_tests(... LABELS "${LABEL}")` with a single scope label.
  Python tests keep `python`, so C++ tests are selected with `-LE python`.
  Verified: `ctest -N -L api` lists 41 tests, `ctest -N -LE python` lists 437.
- The `system` tests set labels with `set_tests_properties` after the test is
  added, so they still carry `cpp;system`.

## 4. Bundling runtime dependencies in `cmake --install`

Goal: the install prefix runs MARTY with no system GSL, gfortran, quadmath, or
LoopTools.

- LoopTools: `third-party/LoopTools-2.16/CMakeLists.txt` links the gfortran
  `-shared` libraries with `-Wl,-rpath,'$$ORIGIN'`. `$ORIGIN` written as is
  inside a Makefile recipe is expanded by make (`$O` is a variable), so the
  `$$` is required.
- Shared targets: `src/marty/CMakeLists.txt` and `src/csl/CMakeLists.txt` add
  `LINKER:--no-as-needed`. With `--as-needed`, the linker dropped
  `libgslcblas` from `libmarty`'s NEEDED list. The loader then searched
  `/lib/x86_64-linux-gnu` instead of the bundle. Checked with `LD_DEBUG=libs`.
- `cmake/BundleRuntimeDependencies.cmake`: `file(GET_RUNTIME_DEPENDENCIES)`
  on `MARTY_BUNDLE_LIBRARIES` (marty, csl, marty-lha, boltzmann solver, and
  both LoopTools libraries). Its `PRE_EXCLUDE_REGEXES` drop the C/C++ runtime
  (`ld-linux`, `libc`, `libm`, `libdl`, `libpthread`, `librt`, `libgcc_s`,
  `libstdc++`), which the target system must provide. Copied libraries keep
  their symlink chains. Result: `libgfortran`, `libquadmath`, `libgsl`,
  `libgslcblas` and LoopTools are in `lib/`.
- RPATH: top-level `CMakeLists.txt` sets `CMAKE_INSTALL_RPATH "$ORIGIN"`. The
  installed test executables use `$ORIGIN/../../lib` (`bin/tests` is two levels
  below the prefix). An earlier `$ORIGIN/../lib` pointed to `bin/lib`, and a
  stale build-tree RUNPATH hid this until the executable was relinked.
- Verified: after `cmake --install` into one prefix, `bin/tests/test_equality.x`
  runs without `LD_LIBRARY_PATH` (5 of 5 tests pass).

## 5. Install components

| Component | Content | Default |
|-----------|---------|---------|
| `MARTY_SHARED` | `libmarty`, `libcsl`, `libmarty-lha`, `libmarty-boltzmann-solver`, `marty-gamma-api`, headers of `csl`, `marty`, `marty-plugins`, and the built-in model headers | yes |
| `MARTY_DEPENDENCIES` | bundled GSL, gfortran, quadmath, gslcblas, LoopTools `.so` | yes |
| `MARTY_TESTS` | GoogleTest executables: unit and API tests in `bin/tests`, system tests in `bin/tests/system` | no (`EXCLUDE_FROM_ALL`) |
| `MARTY_STATIC` | static MARTY and LoopTools `.a` | no (`EXCLUDE_FROM_ALL`) |

Decisions to confirm:

- Headers are in `MARTY_SHARED`. Without them the default install cannot be
  used for C++ development. The install rule is limited to the C++ source
  packages (`src/csl`, `src/marty`, `src/marty-plugins`). The earlier rule on
  `src/` also copied `.mypy_cache`, `pymarty`, and `doc`.
- `grafed-gui` is not bundled (Qt dependency). It stays in `bin` when enabled.
- GoogleTest is not installed: `INSTALL_GTEST OFF` in `tests/cpp/CMakeLists.txt`.
- `cmake --install --component MARTY_TESTS` installs only the executables that
  were built. CI builds everything before installing.
- `EXCLUDE_FROM_ALL` on the test and static install rules means a full
  `cmake --install` (no `--component`) skips them. scikit-build-core runs that
  full install, so the wheel never contains test executables. Verified on a
  fresh prefix: the full install has no `bin/tests`; the `MARTY_TESTS` install
  has 40 unit and API executables in `bin/tests` and 25 system executables in
  `bin/tests/system`.
- The system tests moved from `bin/tests` to `bin/tests/system`. The unit loop in
  CI runs `bin/tests/*.x`, so keeping the slow system tests in `bin/tests` would
  have run them in the unit step.

## 6. CI split (`.github/workflows/ci.yml`)

1. `build_gcc14`, `build_clang18` and `build_gcc11_package`: build C++ and Python, run all C++
   tests (`ctest -LE python`, including the system tests) and the Python tests
   (`ctest -L python -LE system`). Only `build_gcc11_package` (GCC 11, the oldest toolchain)
   runs the Python system tests (`ctest -L python`). `build_gcc11_package` then runs the parity
   check, ruff and mypy gates, then the C++ bundle
   (`marty-bundle.tar.gz` from the three components) and the Python wheel
   (`python -m build --wheel`). Both go in the `packages` artifact. The two test
   selectors are complementary, so together they cover every test.
2. `package-tests-cpp` unpacks the bundle to `$RUNNER_TEMP/bundle` and runs
   `ctest --test-dir "$RUNNER_TEMP/bundle/share/marty/tests" -L install -L cpp --no-tests=error`
   (the install-labelled C++ tests, see [build-and-tests.md](../../build-and-tests.md)). The
   `--no-tests=error` flag makes an empty selection fail; before it, CTest printed
   "No tests were found!!!" and the step still passed. The installed system programs in
   `bin/tests/system` are not run in CI: they are not in the install registry, so they need
   an explicit list, which was removed.
   The "No tests were found" failure had a second cause, found from the step's diagnostic
   output: the install generator (`cmake/InstallTests.cmake`) and the build-tree labels file
   (`tests/cpp/CMakeLists.txt`) took the test name with its `[=[ ]=]` delimiters, so
   `set_tests_properties` named a test that does not exist and the labels were never applied.
   The name regex now strips the delimiters. `ctest -N` listed all 17 tests while the labelled
   selection was empty, which is what pointed to the labels.
3. `package-tests-python` unpacks the bundle, installs the wheel in a clean venv and runs
   `pytest tests/python -m "wheel and not slow"`. The selection is a `wheel` pytest marker
   (set with `pytestmark` in the test file, registered in `pyproject.toml`), not a file list.
   Current members: `test_ewgauge.py`, `test_numbers.py`, and `test_usage_examples.py`, which
   executes both notebooks in `usage_examples/python`.
4. `sanitizers-cpp` runs the C++ API tests under ASan/UBSan (Python off, GCC 11).
5. The manylinux `wheel` (cibuildwheel) job was removed for now. The full system tests run
   on every CI run through the build jobs, so the former `manual-system` job was removed.

Decisions and verified behaviour:

- Headers are installed into both `MARTY_SHARED` and `MARTY_STATIC` (root
  `CMakeLists.txt`, `foreach` loop over the two components).
- LoopTools' `clooptools.h` is installed with `MARTY_DEPENDENCIES` (shared) and
  with `MARTY_STATIC` (static). Generated libraries include it, so without it
  `libs/<name>` fails to compile from an install.
- System tests are relocatable. `testutility.h` `defineLibPath` reads
  `MARTY_LIBRARY_PATH` and `MARTY_INCLUDE_PATH` first and falls back to the
  build-tree macros. Executables go to `bin/tests` with RPATH `$ORIGIN/../../lib`.
  `data` and `libsrc` go to `share/marty/tests/system`. Tests write `libs/`
  relative to the cwd, so run them from a writable copy of that directory.
  Executables are in `bin/tests/system`, so the RPATH is `$ORIGIN/../../../lib`.
  Verified: `FItests.x`, `test_lha_reader.x`, `Zmumu.x` pass from a fresh prefix.
- `marty-lha` has an empty `INSTALL_RPATH`. It has no RUNPATH to rewrite, so
  `file(RPATH_CHANGE)` would otherwise fail during install.
- `package-tests-cpp` runs the install-labelled ctest from the bundle (integration
  tests and the end-to-end dependency tests, see
  [build-and-tests.md](../../build-and-tests.md)), then the three system tests from
  `bin/tests/system` against a copy of the bundle's share directory.
- Notebook dependencies (`nbclient`, `nbformat`, `ipykernel`, `numpy`,
  `matplotlib`) are declared in the `test` extra of `pyproject.toml`. The
  `package-tests-python` job installs `"${wheel}[test]"`. Rejected alternatives:
  an explicit pip line in CI (duplicates the list) and `requirements.txt`
  (not used by the packaging). `test_usage_examples.py` runs the notebooks under
  `-m "not slow"`, so no separate `nbclient` step is needed.
- The lint venv does not install pymarty. `mypy` therefore needs
  `MYPYPATH=build/python` to resolve `pymarty`, or it reports about 350
  `import-not-found` errors. `_square` in `builtin_models/python/sm_2idm.py` is
  annotated so the copied model passes `--strict`.
- `pyproject.toml` `[tool.cibuildwheel] build` is `cp310-manylinux_x86_64` only,
  matching the `wheel` job's `CIBW_BUILD`.
- The YAML was validated with `yaml.safe_load` (six jobs parse).

Still open, not validated in CI:

- The wheel must contain the MARTY shared libraries (`scikit-build-core` install
  of the extension links them). This has not been checked against a built wheel.
- The Python tests in `package-tests-python` run from the checkout. They must
  import the installed wheel, not `src/pymarty`. The `cd` plus import check
  does not prove this for pytest.

## 7. Open decisions

- Python wheel versions: decided to build cp310 only for now. The F5 plan (Q3)
  still asks for cp310 to cp313; widen `[tool.cibuildwheel] build` later.
- Are `doctor` and the process-wide mutex from F5 in scope? Current default: no.
- The F5 notices file for GPL/LGPL libraries (F5 Q6c) is not written.

## 8. Remaining work

- Installed system tests (section 6, open points).
- Wheel contents check and the cibuildwheel GSL step (not run locally).
- `pymarty.__version__` equal to the MARTY version.
- Notices file.

## 9. Local verification commands

```
cmake --build build --target <needed targets>
cmake --install build --prefix <dir> --component MARTY_SHARED
cmake --install build --prefix <dir> --component MARTY_DEPENDENCIES
cmake --install build --prefix <dir> --component MARTY_TESTS
env -u LD_LIBRARY_PATH <dir>/bin/tests/test_equality.x
ctest --test-dir build -N -L api -LE python
.venv/bin/ruff check src/pymarty tests/python builtin_models/python
.venv/bin/ruff format --check src/pymarty tests/python builtin_models/python
MYPYPATH=build/python .venv/bin/mypy --strict --explicit-package-bases src/pymarty tests/python
```

The local `.venv` has a stale `pymarty` installed in `site-packages`. It causes
a CMake warning in `tests/python/CMakeLists.txt:21`. Uninstall it to silence the
warning.

## CI iteration on PR #95

- The `python` workflow runs on pushes to `master`/`pymarty`, and on `pull_request`
  (`opened`, `reopened`, `ready_for_review`, `synchronize`) into `master`. The
  branch `pymarty-packaging-and-ci` is not in the push list: its PR run already
  covers each commit, and a push trigger would run CI twice per push. The
  `pull_request` types list replaces GitHub's defaults, so `opened` and `reopened`
  are listed explicitly.
- GitHub rejects duplicate keys in a workflow (for example two `workflow_dispatch:`
  under `on:`). PyYAML and Psych accept them silently, so check with a
  duplicate-key-aware loader before pushing.
- `manylinux wheel` failed in `auditwheel repair`: `libooptools.so` not located.
  Cause: `cmake/BundleRuntimeDependencies.cmake` copied the build-tree
  `libmarty.so` and `libooptools.so` over the installed files. That restored the
  build RUNPATH (`/tmp/.../build:`) on `libmarty.so`, so auditwheel could not
  resolve its LoopTools dependency inside the wheel. The fix skips dependencies
  that MARTY installs itself. Verified with `cmake --install` into a fresh prefix:
  every MARTY library has RUNPATH `$ORIGIN`, and `ldd` resolves GSL, gfortran,
  quadmath and LoopTools inside the prefix.
- The wheel contains `pymarty/_data/lib/libooptools.so` and the GSL, gfortran and
  quadmath runtime libraries (checked on a local `pip wheel` build).
- Run `47119441189` to `47120523503`: the notebook test failed with "no collectors"
  (`importorskip` skipped the module because `nbclient` was missing), then with
  `ModuleNotFoundError: numpy`. Resolved by the `test` extra (see section 6).
- Run `47120534382` lint: `ruff format` flagged `src/pymarty/visualization/display.py`,
  and `mypy` reported `attr-defined` on `shown[0].data` in
  `tests/python/calculation/test_visualization.py`. Fixed with a formatter run and
  an `isinstance` assertion.
- Run `47124611521` (`756c1b69`): C++ API tests, Python tests, and the manylinux
  wheel passed. Lint failed in mypy only (about 350 `import-not-found`), so the
  bundle, wheel and package-test jobs were skipped. Fixed with `MYPYPATH` and
  the `_square` annotation in `b6852e74`.
- Run `47128865422` (`b6852e74`): lint, API tests (ASan), wheel, and the C++
  bundle build passed. `package tests (C++ bundle)` failed in the installed unit
  loop: `looptools_c_only`, `looptools_cpp`, `spectrum_c_only` and `spectrum_cpp`
  in `test_library_targets.cpp`. Cause: the test used the compile-time
  `MARTY_LIBRARY_PATH`/`MARTY_INCLUDE_PATH` macros, which point to the build tree,
  so `-looptools` and `clooptools.h` were not found in the bundle. Fix: the test
  reads the `MARTY_LIBRARY_PATH`/`MARTY_INCLUDE_PATH` environment variables first
  (as `testutility.h` does), falling back to the macros. The build tree keeps
  `libooptools.so` one level above `MARTY_LIBRARY_PATH`, so the test links both
  directories. The `installed unit and API tests` step exports both variables.
  Verified locally: 11/11 pass against an install-like prefix and 11/11 in the
  build tree.
- `tests/cpp/system/CMakeLists.txt`: `INSTALL_RPATH` for system tests installed
  in `bin/tests/system` was `$ORIGIN/../../lib`, which resolves to `bin/lib`. It is
  now `$ORIGIN/../../../lib`. Checked with `readelf` and `ldd` in an install prefix.
- Stale runs from earlier commits may still be listed as in progress. They have to
  be cancelled in the Actions UI, because the tooling cannot cancel them.
- Python wheel job (run `47128865422`, job `144350663929`): it sat `in_progress`
  in the wheel test step, with no `timeout-minutes`. Logs cannot be read until a
  job ends. A clean venv with the wheel ran the same quick set in about 13 minutes:
  502 passed, 5 failed, 1 error. All failures were
  `MartyBuildError: MARTY include directory not found`, in `simulation/test_library.py`,
  `test_usage_examples.py::test_notebook_executes[getting_started]` (cell 12,
  `simulation.generate`) and one `system/test_gg_to_tt.py` error.
  Cause: the C++ `Config::resolve` (`src/marty/api/common/config.h`) accepted a
  package-data include root only if it contained `marty.h` at its top level. The
  install puts the headers under `include/marty/core/`, so the wheel's
  `pymarty/_data/include` was rejected. Fix: the sentinel is now
  `marty/core/marty.h`, which exists in the source tree and in the install. The
  `test_config_api.cpp` fixture was updated to match. Verified: 4/4 config API
  tests pass, and `Config(package_data=<wheel _data>)` resolves to
  `_data/include` and `_data/lib`.
- `package-tests-python` now has `timeout-minutes: 60`, so a stuck run fails instead
  of running for the default six hours.

### Run 47140814019 (commit 6feb93f3): Python config test

- The one failing quick test was `pymarty.pytest.test_config`. Its
  `make_package_data` helper still wrote `include/marty.h`. Fixed to write
  `include/marty/core/marty.h`, matching the C++ fixture.
- The local `.venv` held a stale installed `pymarty` (from Dec 2) that shadowed
  the build tree. Uninstalled it. `tests/python/CMakeLists.txt` already warns about this.
- `pymarty.pytest.calculation.test_visualization` failed in the quick set. The
  test `test_show_without_grafed_is_a_state_error` only cleared `PATH` and
  `MARTY_GRAFED`, but `findGrafed` also falls back to the compiled-in
  `MTY_GRAFED_INSTALL_BIN`. That found a real `grafed-gui` and launched a GUI window.
  The test now stubs `grafed.find` so no window opens.

### Installed bundle: LoopTools header not found (run 47136126977)

- Failing job: `package tests (C++ bundle)`. `test_nlepto.x` builds a generated
  library with `make`, and the include path came only from the compile-time
  `MARTY_INCLUDE_PATH` (the source `src/`).
- Cause: `src/clooptools.h` is git-ignored (`src/.gitignore`) and only exists
  after a local build. The installed copy is `include/clooptools.h`, under
  `MARTY_DEPENDENCIES`. The test also ignored the `MARTY_*_PATH` environment
  variables that the CI job exports.
- Fix: `tests/cpp/integration/src/test_nlepto.cpp` now reads
  `MARTY_LIBRARY_PATH` and `MARTY_INCLUDE_PATH` first, with the compiled-in
  macros as fallback, the same order as `tests/cpp/system/src/testutility.h`.
- Verified locally: `ctest -R nlepto` passes from the build tree.

### One workflow file (`ci.yml`)

- `c-cpp.yml` (the C++ toolchain matrix: GCC 14, GCC 11, Clang 18) and `python.yml`
  built the same C++ library on every PR into `master`. They are merged into
  `.github/workflows/ci.yml`, with every existing job kept unchanged. `python.yml`
  was renamed with `git mv` so its history follows the file.
- Earlier entries in this log that name `python.yml` or `c-cpp.yml` describe the
  files at the time; the jobs now live in `ci.yml`.
- Triggers are the same in the one file: push to `master` and `pymarty`; pull request
  into `master` with `opened`, `reopened`, `ready_for_review` and `synchronize`;
  `workflow_dispatch`. The branch `pymarty-packaging-and-ci` is not in the push list,
  since its PR run covers each commit.
- The README CI badge points at `ci.yml`.
- Check any branch protection rule that requires the old check names: they were
  `build-and-test-ubuntu-*` (from `c-cpp.yml`) and `build and python tests` (from `python.yml`).
  The check names are now prefixed with the workflow name `ci`.

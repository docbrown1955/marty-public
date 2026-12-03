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
| `MARTY_TESTS` | GoogleTest executables in `bin/tests` | no |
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

## 6. CI split (`.github/workflows/python.yml`)

1. `build-and-package`: build, C++ API tests (`-L api -LE python`), Python
   tests (`-L python`), ruff and mypy gates, then the C++ bundle
   (`marty-bundle.tar.gz` from the three components) and the Python wheel
   (`python -m build --wheel`). Both go in the `packages` artifact.
2. `package-tests-cpp` runs the installed gtest executables from the unpacked
   bundle.
3. `package-tests-python` installs the wheel in a clean venv, runs
   `tests/python -m "not slow"` and executes `usage_examples/python/getting_started.ipynb`
   with `nbclient`.
4. `sanitizers` runs the C++ API tests under ASan/UBSan (Python off).
5. `wheel` (cibuildwheel) and `manual-system` are unchanged apart from the
   wheel's GSL install step.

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
  Verified: `FItests.x`, `test_lha_reader.x`, `Zmumu.x` pass from a fresh prefix.
- `marty-lha` has an empty `INSTALL_RPATH`. It has no RUNPATH to rewrite, so
  `file(RPATH_CHANGE)` would otherwise fail during install.
- `package-tests-cpp` runs the installed gtest executables, then the three
  system tests above from a copy of the bundle's share directory.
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
.venv/bin/mypy --strict --explicit-package-bases src/pymarty tests/python
```

The local `.venv` has a stale `pymarty` installed in `site-packages`. It causes
a CMake warning in `tests/python/CMakeLists.txt:21`. Uninstall it to silence the
warning.

## CI iteration on PR #95

- The `python` workflow only runs on pushes to `master`/`pymarty`, and on
  `pull_request` `ready_for_review`. The branch `pymarty-packaging-and-ci` is
  added to the push list (and `workflow_dispatch` is enabled) while iterating.
  Decide whether to keep it before merge.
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

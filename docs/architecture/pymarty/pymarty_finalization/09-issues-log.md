# pymarty finalization: issues log

Issues noticed while finishing the `updateSpectrum` port and the full test run.
Not fixed in that change unless stated.

## Build hygiene

- **Stale LTO archives after a header change (fixed by rebuild).** Editing
  `src/csl/librarygenerator.h` (adding `cParamFields`) changed the class layout.
  The rebuilt `_pymarty` then ignored `setPythonLibrary(true)` and `setCppLibrary(false)`,
  and crashed with a Bus error or Segmentation fault. Link failed with
  `lto1: internal compiler error: resolution sub id ... not in object file`.
  Fix that worked: delete the static archives (`libcsl-static.a`, `libmarty-static.a`,
  `libmarty-lha-static.a`, `libmarty-boltzmann-solver-static.a`) and relink.
- **Truncated object during a parallel build.** `ranlib` reported `file truncated` for
  `gthdm.cpp.o`. A rerun of the build fixed it.
- **Silent LTO link failure.** `cmake --build --target _pymarty` once returned
  `Error 1` after `26 LTRANS jobs` with no diagnostic. Running
  `build/python/CMakeFiles/_pymarty.dir/link.txt` by hand succeeded. A 0-byte `.so` can also be left behind.
  Check the `.so` size (about 12 MB) after linking.

## Test environment

- **Stale pymarty in `.venv`.** `.venv/lib/python3.10/site-packages/pymarty` is a
  non-editable copy that shadows `build/python`. Test and notebook runs need the
  `sys.meta_path` cleanup and `build/python` first on `sys.path`.
- **Editable finder beats `PYTHONPATH` in ctest.** `.venv/.../_editable_skbc_pymarty.pth`
  installs a meta-path finder that imports the stale site-packages `pymarty` even with
  `PYTHONPATH=build/python`. Under ctest this makes `pymarty.pytest.symbolic.test_tensor_fields`
  and `pymarty.pytest.simulation.test_library.slow` fail (old LaTeX, no `updateSpectrum`).
  They pass through `/tmp`-style wrappers that strip the finder. Fix: reinstall or remove the
  editable install in `.venv`, then rerun ctest.
- **Stale C++ test binaries after header changes.** `test_library_targets.x` was built before
  `librarygenerator.h` changed and aborted with "stack smashing detected". `make -j12` relinks it.
  Always run a full `make` after header edits before ctest.
- **`eta_eta_e_e` squared amplitude is slow.** `test_sm_triplet.py`
  (`test_amplitude_and_squared_amplitude_are_symbolic[eta_eta_e_e]`) takes about 11.5 minutes
  and looks hung. It passes; the symbolic squared amplitude of the 4-scalar one-loop process is
  the cost. Candidate for a simplification or a smaller test.
- **`looptools_cpp` flake under load.** It fails when the machine is busy and passes alone.

## API and design notes

- **`updateSpectrum` takes the params object.** The generated signature is
  `updateSpectrum(params) -> params` and it writes results in place. It cannot be called
  with no argument, because the results go into a `Params` instance.
- **Required spectrum inputs.** Only the diagonalisation dependencies and the parameters of
  each mass expression are required. Other unset fields default to zero. Unsetting `m_e`
  raises `ValueError`.
- **Mass expressions have no Python function in SM.** They are C-only, so
  `Gamma_*` are reached through `updateSpectrum` and not as Python callables.

## Lint (pre-existing, not from this change)

`ruff check src/pymarty tests/python builtin_models/python` reports 6 errors:

- `src/pymarty/_pymarty.pyi:1`: UP035, import `Callable` from `collections.abc`.
- `src/pymarty/simulation/library.py:8`: I001, import block unsorted.
- `src/pymarty/simulation/library.py:100` and `:121`: E501, lines over 88 characters.
- `src/pymarty/simulation/library.pyi:1`: I001.
- `src/pymarty/visualization/display.py:7`: I001.

`ruff format --check` also flags `src/pymarty/simulation/library.py`. Fixing them is a
separate change; `ruff check --fix` and `ruff format` cover most of them.

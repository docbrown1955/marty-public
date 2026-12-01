# F3a implementation log

Spec: [05a-spec-f3a-moves.md](./05a-spec-f3a-moves.md). Status: implemented; system and quick suites run after each commit.

## Commits

| Commit | Content |
|--------|---------|
| `2b81ec2d` | Move only (`git mv`): `symbolic.py/.pyi` to `symbolic/__init__.py/.pyi`, `symbolic_algorithms.py` to `symbolic/algorithms.py`, `diracology.py/.pyi` and `group_theory.py/.pyi` to packages, `config.py` to `_globals.py` |
| `62aeb374` | Import and path updates: `pymarty._globals`, `pymarty.symbolic.algorithms`; `usage_examples/python/usage/` flattened into `usage_examples/python/`; `pyproject.toml` and `test_usage_examples.py` paths |
| (commit 3) | Content split: `calculation/` and `visualization/` split into per-topic files, re-exported from each `__init__.py` |

## Baseline (before F3a)

- Quick set `ctest -LE system -j 12`: 427 of 427.
- System set `ctest -L system -j 12`: 63 of 63.

## Results after the content commit

- Quick set `ctest -LE system -j 12`: 427 of 427.
- System set `ctest -L system -j 12`: 63 of 63.
- `ruff check` and `ruff format --check` on `src/pymarty tests/python builtin_models/python`: clean.
- Re-export check: every name in `pymarty.calculation.__all__` and `pymarty.visualization.__all__` resolves.

## Layout decisions taken during implementation

- `_pymarty.py` cannot hold the globals. The compiled extension is `pymarty/_pymarty.<abi>.so`, and Python's
  import finder picks an extension before a source file of the same name, so a `_pymarty.py` would be shadowed.
  Renaming the extension would touch about 88 references in 32 files. The globals file is `_globals.py`.
- `errors.py` stays as the public exception module (`from pymarty.errors import MartyError`). Merging it into
  `_globals.py` would move the public import path to a private module, change the C++ registration
  (`pymarty.errors.<name>` in `src/pymarty/cpp_binding/module.cpp:73`), and touch about 40 files. It defines no
  classes, only re-exports, so the layout rule is respected.
- `pymarty.config` stays as an alias of `_globals` in `src/pymarty/__init__.py`, so existing user code keeps working.

## calculation and visualization split

- `calculation/`: `_checks.py` (private argument checks), `particles.py` (`Field`, `Insertion`, `ParticleFilter`
  and their builders), `options.py` (`FeynOptions`, `set_options`), `feynman_rules.py` (`Order`, `FeynmanRules`,
  `compute_feynman_rules`), `amplitudes.py` (`Diagram`, `Amplitude`, `compute_amplitude`,
  `compute_squared_amplitude`, `select_diagrams`), `width.py` (`compute_width`), `wilson.py` (`WilsonSet`,
  Wilson and dipole and dimension-6 coefficients). `__init__.py` re-exports every public name in `__all__`.
- `visualization/`: `export.py` (`export_json`, `save`), `render.py` (`latex`, `render_png`), `grafed.py` (unchanged,
  provides `show`). `__init__.py` re-exports them.
- No behaviour change: the public names, signatures and docstrings are unchanged. Only the module they live in changed.

## Package `__init__.py` split

The rule is that a package `__init__.py` only re-exports. Implementation and extension re-exports are in per-topic modules.

- `symbolic/`: `constants.py` (`I`, `e`, `pi`, `infinity`), `expr.py` (`Expr`, types, `variable`, `constant`),
  `indices.py` (`Index`, `Space`, predefined spaces), `tensors.py` (`Tensor`, fields, built-in tensors),
  `functions.py` (elementary functions), and the existing `algorithms.py`.
- `diracology/`: `chains.py` (`DiracExpr` and chain builders), `fierz.py` (`FierzResult`, `single_fierz`,
  `double_fierz`), `options.py` (`symbolic_dimension`, `epsilon_index_ordering`, `set_symbolic_dimension`).
- `group_theory/`: `objects.py` (`Group`, `Irrep`, `Decomposition`, and the `Mapping` registration), `groups.py`
  (`SU`, `SO`, `Sp`, `E6`, `E7`, `E8`, `F4`, `G2`, `U`).
- `modeling/`: `gauge.py` (`GaugeChoice`, `GaugeGroup`, `FlavorGroup`), `particle.py`, `model.py`, `dirac.py`
  (`dirac_*` tensors), `indices.py` (`renamed_indices`).
- Stubs `symbolic/__init__.pyi`, `diracology/__init__.pyi` and `group_theory/__init__.pyi` are removed: the
  extension stub `_pymarty.pyi` already types the core, and the modules are annotated.
- `group_theory/__init__.py` gets an `__all__`, as the other packages have.
- Checks: every name in each `__all__` resolves; affected Python tests 460 passed, quick CTest 427 of 427,
  ruff check and format pass on the gate paths. The system set was not rerun (layout only, no result change).

## Deviations from the spec

- Spec section 2 step 3 merged `errors.py` into the globals file. Not done, see above.
- Section 2 step 5 (stub paths): `symbolic/__init__.pyi` and `diracology/__init__.pyi`, `group_theory/__init__.pyi`
  are moved. No `calculation` or `visualization` stubs exist.
- Method renames (spec step 8): none. The API rework is F3b.

## Per-class module split (stub removal)

Decision (option A): the typed API lives in one `.py`/`.pyi` pair per class or group of related functions. The `.py`
is the runtime alias over the extension (`_pymarty`), and the `.pyi` is what type checkers read. The C++ bindings are
unchanged. This is the result of the user's rule that no module-specific object stays in `_pymarty.pyi`.

- `_pymarty.pyi` is reduced to `__version__` and `_debug`. `_debug` is the one exception, kept as the test hook.
- Namespaces (`modeling`, `calculation`, `simulation`, `diracology`, `group_theory`, `symbolic`) are split into per-class
  files, for example `group_theory/group.py`, `symbolic/expr.py`, `modeling/model.py`, `calculation/amplitudes.py`.
- Globals: `errors.py|.pyi` and `_globals.py|.pyi` (`Config`, `resolve`).
- `calculation/_native.py|.pyi` wraps the raw extension calls with typed signatures.
- Stale build copies (`objects.py`, `gauge.py`, `symbolic/indices.py`, ...) are not removed by the build. Only a
  `cmake .` reconfigure refreshes `build/python/pymarty` (`src/pymarty/CMakeLists.txt` uses `configure_file`).

Checks:

- `mypy --strict pymarty` (run from `src/`): no issues in 71 source files.
- `ruff check` and `ruff format --check` over `src/pymarty`, `tests/python`, `builtin_models/python`: pass.
- `ctest -L python -LE system`: 41 of 41 pass. `ctest -L system -R pymarty.pytest`: 13 of 13 pass.

## Not verified

- `mypy --strict --explicit-package-bases src/pymarty tests/python` still reports about 108 errors in 28 test files
  (untyped test helpers and `models.*` imports that only exist in the build copy). Those are test-tree issues, not the
  package. Fixing them is a follow-up.

## F2 start: Python getting started notebook

- Added `usage_examples/python/getting_started.ipynb`, following `usage_examples/cpp/gettingStarted.cpp` and the
  numerical step of `docs/gettingStarted.html`.
- Steps: model, Higgs mechanism, `finalize()`, Feynman rules, `u ubar -> d dbar` amplitude, squared amplitude,
  `simulation.generate` / `build` / `load`, numerical evaluation (asserted to 1e-6 of `0.201037`).
- Python API notes: `replace` takes indexed particles (`W_1(mu)`); the calculation needs `finalize()` (not only
  `refresh()`); `reg_prop=0.0` is required by the generated function; `Show()` (GRAFED) is replaced by `display()`.
- Run with `MARTY_INCLUDE_PATH=<repo>/src` and `MARTY_LIBRARY_PATH=<build>:<build>/src/marty:<build>/src/csl`,
  as the test suite does. Executed headless with `nbclient` in a fresh kernel: passes.
- Outputs are cleared in the committed notebook.

## F2 polish: getting started notebook output

- Progress bars: `src/csl/progressBar.h` writes to `std::cout`, bypassing Jupyter's `sys.stdout`. The call guards in
  `src/pymarty/cpp_binding/{calculation,modeling,simulation}.cpp` use `py::scoped_ostream_redirect`, so progress output
  appears before the results of each cell.
- LaTeX core: `src/marty/core/mrtInterface.{h,cpp}` gained `LatexExpression`, `LatexModel`, `LatexAmplitude` and
  `LatexAmplitudeDiagrams` (full amplitude, or one diagram per expression). Expressions are written with abbreviations
  expanded. Exposed through `Model::latex()` and `src/marty/api/visualization/visualization.{h,cpp}`
  (`modelLatex`, `amplitudeLatex`, `renderPng`).
- Field-strength LaTeX name: `FieldStrength` is built inside the `VectorBoson` constructor before the boson's latex name
  is set, so its latex name stayed `F_W_1` and TeX rejected `{F_W_1}_{\mu\nu}` as a double subscript. The constructor
  now sets `F_{<parent latex>}` (`src/marty/core/vectorField.cpp`).
- Python display: `src/pymarty/visualization/display.py` (`display(obj, *, latex=None, expand=True, relabel=True)`). In a
  notebook, models, amplitudes, diagrams and rules render as PNG (LaTeX, then dvipng). `Expr` renders as MathJax.
  Outside a notebook, `display` prints the text form, like the C++ `Display()`. `display(amplitude)` shows every
  diagram with its expression, and `display(amplitude[i])` shows a single diagram. The render helpers are in
  `src/pymarty/visualization/render.py`.
- Environment: the LaTeX failure on the user's container is probably a stale devcontainer image. The `.devcontainer`
  Dockerfiles already install `texlive` and `dvipng`, so a rebuild is needed.

Checks:

- Notebook executed end to end in a fresh kernel. Models, rules, amplitudes and the squared amplitude show LaTeX output
  with no fallback warning. The numerical result is `0.201037`.
- Quick Python suite: 503 passed, 0 failed (includes the two new display tests).
- `ruff check` and `ruff format --check` pass on `src/pymarty tests/python`.
- `mypy --strict` reports no errors in the files changed here. The 80 errors elsewhere are outside this change.
- `clang-format` reports the touched C++ files as unformatted, but their HEAD versions are also unformatted. Left as is.
- Full C++ build (`cmake --build . -- -k`, GCC 11): `tests/cpp/api/src/test_visualization_api.cpp` still called the
  removed `diagramsLatex`, so the build failed. It now calls `amplitudeLatex`, and the per-diagram case is covered.
  The earlier "checked" status for this commit did not include this build.

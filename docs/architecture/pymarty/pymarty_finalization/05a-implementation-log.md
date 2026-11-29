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

## Deviations from the spec

- Spec section 2 step 3 merged `errors.py` into the globals file. Not done, see above.
- Section 2 step 5 (stub paths): `symbolic/__init__.pyi` and `diracology/__init__.pyi`, `group_theory/__init__.pyi`
  are moved. No `calculation` or `visualization` stubs exist.
- Method renames (spec step 8): none. The API rework is F3b.

## Not verified

- `mypy --strict` baseline: the error count with the build tree on the path was 74 errors in 19 files, and it was
  not compared against an earlier baseline. The remaining errors are outside the moved modules.

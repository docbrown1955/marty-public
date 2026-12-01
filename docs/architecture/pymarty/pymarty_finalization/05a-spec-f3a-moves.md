Status: DRAFT (not frozen; awaiting G1 approval)
Updated: 2026-11-28
Author: main agent (orchestrator)
Depends on: F1
Runs before: F2 (usage examples need the final paths and names)

# F3a spec: layout moves and renames

Scope: move files to the layout in [USER_FEEDBACK.md](../USER_FEEDBACK.md) "Repository layout", and rename
existing names that the layout makes inconsistent. No behaviour change, no API redesign. This is reviewed
as a move: same tests, same counts, same outputs. The API rework (namespace classes, typing, error and
output conventions) is in [05b-spec-f3b-api.md](./05b-spec-f3b-api.md), after F2.

Source: [USER_FEEDBACK.md](../USER_FEEDBACK.md) "Repository layout" and "Usage examples",
[01-inventory.md](./01-inventory.md) sections A and C.

## 1. Decisions

To be recorded in [02-questions.md](./02-questions.md) before G1:

- **Layout rules (user decision):**
  - `src/pymarty/_pymarty.py` holds the simple global items: errors, config, version and global helpers.
    `config.py` and `errors.py` are merged into it.
  - Every other module is a package with its own folder: `symbolic/`, `group_theory/`, `diracology/`,
    `calculation/`, `simulation/`, `modeling/`, `visualization/`, `testing/`.
  - Inside a package, classes or related groups of functions live in separate files without a leading
    underscore (for example `simulation/library.py`, `simulation/lha.py`). Do not use a single `_<module>.py`
    for a whole package.
  - Every public symbol of a package is re-exported from that package's `__init__.py`.
  - `symbolic_algorithms.py` moves into `symbolic/`, and is imported in `symbolic/__init__.py`.
  - The USER_FEEDBACK names `_diracology_.py` and `_calculation_.py` are not used, since the rule above replaces them.
  - Open point 1 is resolved by this rule.
- **Module shape:** this spec moves each module into its package. It does not remove the namespace classes; they
  stay until F3b, so existing import paths keep working during F2.
- **Renames:** only renames that the new layout requires (file and module names). Method renames are limited
  to existing names that are inconsistent with the conventions in [01-inventory.md](./01-inventory.md) section C.
  Each rename is listed in `05a-renames.md` before the change, with the old name kept as an alias until F3b
  (deprecation policy from F5).
- **Usage examples folder (user decision):** `usage_examples/python/usage/` is flattened. Its per-module
  examples move up into `usage_examples/python/`, and the `usage/` folder and its `__pycache__` are removed.
  `tests/python/test_usage_examples.py:51` is updated to the flat path. The content change belongs to F2.
- **Spelling:** the USER_FEEDBACK path `usage_exampels/python/` is a typo for `usage_examples/python/`. Use the
  correct spelling.

## 2. Steps

1. Inventory the current tree and record it in `05a-implementation-log.md` (file list, module names, import
   paths used by tests, notebooks and examples). Verify with `git ls-files src/pymarty tests/python usage_examples`.
2. Write `05a-renames.md`: each rename, old name, new name, callers (`grep` result), alias kept. Human check.
3. Move `src/pymarty/*.py` into the packages of section 1, applying the layout rules (merge `config.py` and
   `errors.py` into `_pymarty.py`; split multi-class files into separate non-underscore files). Use `git mv`
   so history follows the files.
4. Update every import path in `src/pymarty`, `tests/python`, `usage_examples/python` and the notebooks.
   `src/pymarty/__init__.py` keeps exporting the same names as before.
5. Update the stub files (`_pymarty.pyi`, `symbolic.pyi`, `diracology.pyi`, `group_theory.pyi`,
   `modeling/__init__.pyi`) to the new paths. Stub sync rule from AGENTS.md: `_pymarty.pyi`, `symbolic.pyi`
   and `symbolic.py` must agree.
6. Update `src/pymarty/CMakeLists.txt` and `tests/python/CMakeLists.txt` for the new file paths. The Python test
   wiring stays in `tests/python/CMakeLists.txt`.
7. Flatten `usage_examples/python/usage/` into `usage_examples/python/` with `git mv`, remove the `usage/`
   folder and its `__pycache__`, and point `tests/python/test_usage_examples.py` at the flat path.
8. Apply the renames from `05a-renames.md`, with aliases.

## 3. Verification

- Same test counts as the F1 baseline: `ctest -LE system -j 12` gives 427 of 427, and `ctest -L system -j 12`
  gives 63 of 63. Any change in count is a failure.
- `ruff check src/pymarty tests/python builtin_models/python` and `ruff format --check` on the same paths.
- `mypy --strict --explicit-package-bases src/pymarty tests/python`: error count not higher than the baseline
  recorded in `05a-implementation-log.md`.
- `tests/python/tools/check_parity.py` from the repo root gives the same result as before.
- Import check from a fresh build folder with no editable install in `.venv`:
  `python -c "import pymarty; from pymarty.symbolic import Expr"`.
- `git log --follow` shows history for every moved file.

## 4. Acceptance

- The tree matches the USER_FEEDBACK layout, apart from open points 1 and 2.
- No file outside the moved set changes behaviour: the diff is moves, import paths, stub paths, CMake paths and
  the listed renames.
- All suites green, not skipped, with the counts in section 3.
- Commit split: one commit for `git mv` moves (move only), then one for import and path updates, then one for
  renames. The move commit is made before any content change.

## 5. Out of scope

- Removing the namespace classes, typing work, error and output conventions (F3b).
- Usage example content and notebooks (F2).
- Docs (F4), packaging (F5), new features (F6).

## Open points

1. Resolved: placement rules in section 1 (user decision).
2. Resolved: `usage_examples/python/usage/` is flattened into `usage_examples/python/` (user decision).

## Amendments

- Amendment 1 (implementation): `errors.py` is not merged into the globals file. Public exceptions stay at
  `pymarty.errors`, which is a re-export, and the C++ registration names stay unchanged. The globals file is
  `_globals.py`, since `_pymarty.py` would be shadowed by the compiled extension. Details in
  [05a-implementation-log.md](./05a-implementation-log.md).

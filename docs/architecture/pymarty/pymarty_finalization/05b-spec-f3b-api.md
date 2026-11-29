Status: DRAFT (not frozen; revised after the F2 gate)
Updated: 2026-11-28
Author: main agent (orchestrator)
Depends on: F3a, F2

# F3b spec: API rework

Scope: rework the public Python API after the layout moves (F3a) and the usage examples (F2) are
reviewed. This step changes public names, structure and error and output behaviour, so it is reviewed
as an API surface. Source: [USER_FEEDBACK.md](../USER_FEEDBACK.md) "API design",
[01-inventory.md](./01-inventory.md) section C, phase 8 WP8.1 and acceptance criteria 3 and 4.

## 1. Decisions

To be recorded in [02-questions.md](./02-questions.md) before G1 of F3b:

- **Namespace classes:** remove the five classes `group_theory`, `modeling`, `calculation`, `simulation`,
  `diracology` declared in `src/pymarty/_pymarty.pyi` (lines 362, 435, 703, 812, 846 before the F3a move).
  The package layout from F3a provides the namespace. Removal is an API change, so it needs the deprecation
  path from F5.
- **Module shape:** F3a already uses packages. F3b confirms that every module has the same shape: `__init__.py`
  for imports and `_<name>.py` for definitions.
- **Naming and errors:** keep `infinity` (C++ `oo`) and `replace` (C++ `subs`), as in AGENTS.md. Check every
  public error type in `src/pymarty/errors.py` against one convention. The aliases kept by F3a are removed here
  or kept with a deprecation warning, per F5.
- **Visualisation (answer Q6d):** the API states which functions need GRAFED, Qt 5 or LaTeX tools, and which
  work without them. `visualization.latex()` needs no tool; `render_png` needs latex and dvipng; `show` and
  `grafed` need `grafed-gui`. The message and docstring of each case match this list.

## 2. Steps

1. Measure the baseline: `mypy --strict` error count on the package, the tests and the tools (phase 7 says 74,
   not re-verified). Record it in `05b-implementation-log.md`.
2. Remove the namespace classes and their stub entries. Update every caller (tests, notebooks, examples) to the
   module form. Stub sync rule from AGENTS.md: `_pymarty.pyi`, `symbolic.pyi` and `symbolic.py` must agree.
3. Duplication audit: list each Python builder that duplicates a C++ model (phase 4 log, line 120) and check the
   thin layer rule from `python-porting-rules`. Remove the duplicates that the port does not need.
4. Typing: bring `mypy --strict` to zero errors on the package, the tests and the tools. No `Any` in public
   signatures except documented duck-typed protocols (phase 8 criterion 3).
5. Output conventions: `__repr__`, `_repr_latex_` and printed CSL text (`INF` per AGENTS.md) follow one rule.
6. Error conventions: every public error is a `Marty*` class with one rule for when it is raised.
7. Visualisation messages: align them with section 1, so a missing tool is reported with the feature name and
   the install hint, and no import fails because a tool is absent.
8. Remove the aliases kept by F3a, or keep them with a deprecation warning (decision in section 1).

## 3. Verification

- `mypy --strict --explicit-package-bases src/pymarty tests/python` at zero errors, or the baseline, if the
  decision is to accept it, recorded as an amendment.
- `ruff check` and `ruff format --check` on `src/pymarty tests/python builtin_models/python`.
- Full Python quick suite: `ctest -L python -LE system -j 12` from the build folder, with the count compared to F3a.
- `tests/python/tools/check_parity.py` from the repo root.
- Docstring examples executed by `tests/python/symbolic/test_docstrings.py`.
- Usage examples run as part of the test suite (F2 contract), and all still return 0.
- Tests for the visualisation messages: with `grafed-gui` and LaTeX absent, `import pymarty` and `latex()` still work.

## 4. Acceptance

- No namespace class remains in any stub or public module.
- `mypy --strict` is clean (criterion 3).
- The optional-dependency behaviour (Q6d) is stated in the docstring of each visualisation function and tested.
- A short API surface table (module, public names, optional tools) is written in `05b-api-surface.md` for F4.

## 5. Out of scope

- New features and ports (F6). Wilson API refactor (F6, Q7).
- Packaging, `doctor` and the wheel (F5).
- Documentation pages (F4), except the docstrings themselves.

## Open points

- Whether the namespace removal needs a compatibility shim for `pymarty.modeling.models`. D1 keeps this path,
  so no shim is expected.
- The duplication audit may find C++ models that F1 moved (D2). Decide case by case.

## Amendments

(none)

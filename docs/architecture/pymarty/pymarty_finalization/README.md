# pymarty finalization: plan after phase 7

Status: plan only (2026-11-28). No code changed by this work. Decisions are pending in
[02-questions.md](./02-questions.md).

This folder merges three sources into one work plan:

- [phase-8-polish-release.md](../phase-8-polish-release.md): stubs, docs, notebooks, `doctor`, wheels, release.
- [USER_FEEDBACK.md](../USER_FEEDBACK.md): layout, usage examples, API consistency, docs, delivery.
- Remaining work recorded in phases 4 to 7 (phase 7 spec "Remaining work", phase 4 and 5 "deferred" sections,
  and the `todo/` notes).

The evidence and status of every item are in [01-inventory.md](./01-inventory.md).

## Order of work

The order follows the "Proposed Process" of [USER_FEEDBACK.md](../USER_FEEDBACK.md), with gap filling
moved after the API polish, as requested. Each step is a separate PR and ends with a human review gate.

| Step | Work | Depends on | Gate |
|------|------|-----------|------|
| F1 | Restructure the layout (move only, no behaviour change): `src/pymarty`, `tests/python`, `usage_examples/`, `builtin_models/`, `dep/` to `third-party/` | none | all suites green after the move, same test counts |
| F3a | Layout moves and renames (move only, no behaviour change): per-module packages under `src/pymarty`, `usage_examples/python/usage/` duplicate removed, renames required by the layout | F1 | all suites green, same test counts, move commit reviewed |
| F2 | Usage examples: fewer, richer examples; all examples as notebooks (Q5), every example run in CI, C++ and Python | F3a | human review of the examples |
| F3b | API rework: remove namespace classes from the stubs, typing (`mypy --strict` clean), naming, error and output conventions, C++/Python duplication audit | F3a, F2 | human review of the API surface |
| F4 | Documentation: user guide (install, getting started, module pages from docstrings with executed examples) and a developer page listing remaining gaps | F3b | human review |
| F5 | Delivery: wheel matrix, `doctor`, versioning and deprecation policy, licences and notices, wheel test CI, release rehearsal, local development path | F1, F4 | release rehearsal log |
| F6 | Gap filling: phase 7 remaining items, deferred ports (FItests, MSSM family, Bgenesis, freeQuarkAmplitudes, gm2SM, BsMixing, wilsons_GTHDM), inline diagrams, concurrency | F3b (API stable) | per-item acceptance from the phase documents |

Why F6 is last: gap filling adds public API (Wilson operators, LHA, MSSM, spectra). Doing it after F3
means the new functions follow the polished conventions instead of being retrofitted.

## Scope cut

Phase 8 items that are not needed for a first release are marked "optional" in the inventory (GIL release,
cooperative cancellation, inline diagrams). They are done only if the answers in
[02-questions.md](./02-questions.md) include them.

## Artefacts

- [01-inventory.md](./01-inventory.md): consolidated remaining work, with status and `file:line` evidence.
- [02-questions.md](./02-questions.md): decisions needed from the user before F1 to F5 are specified.
- Specs, one per step, following [../process/README.md](../process/README.md):
  - [03-spec.md](./03-spec.md): F1, READY, awaiting G1 approval.
  - [05a-spec-f3a-moves.md](./05a-spec-f3a-moves.md): F3a, DRAFT, awaiting G1 approval.
  - [05b-spec-f3b-api.md](./05b-spec-f3b-api.md): F3b, DRAFT, runs after F2.
  - [04-spec-f2-examples.md](./04-spec-f2-examples.md), [06-spec-f4-docs.md](./06-spec-f4-docs.md), [07-spec-f5-delivery.md](./07-spec-f5-delivery.md),
    [08-spec-f6-gaps.md](./08-spec-f6-gaps.md): DRAFT. Not frozen. Each is revised after the previous gate.

## Progress log

- 2026-11-28, F1 moves: done (`178a14e4`, `8fa7e27f`, `3071d486`, `d5c74cd9`, `023b05ad`, `7c68081a`).
  - Python tests are defined in `tests/python/CMakeLists.txt`, one CTest entry per pytest file, labelled
    `python` plus `api` or `system`. Files with `mark.slow` are split into a not-slow entry and a `.slow` entry.
  - C++ tests carry the `cpp` label. Every test has a language label (`cpp`/`python`) and a scope label
    (`units`, `integration`, `api`, `system`). See [AGENTS.md](../../../../AGENTS.md).
- 2026-11-28, F3a layout: done (`2b81ec2d` move, `62aeb374` paths and usage flatten, content commit
  splitting `calculation/` and `visualization/`). Details in [05a-implementation-log.md](./05a-implementation-log.md).
  - Quick set 427 of 427, system set 63 of 63 after the content commit.
  - Deviation: `errors.py` is not merged into the globals file (public path `pymarty.errors` kept). The globals file
    is `_globals.py`, because `_pymarty.py` would be shadowed by the compiled extension.
  - Follow-up commit: `__init__.py` files of `symbolic`, `diracology`, `group_theory` and `modeling` are re-export
    only, and each class or function group has its own module. Quick set 427 of 427.
  - F3a closed by the user after the per-class layout was approved (one `.py`/`.pyi` pair per class or function group).
  - Next: F2 (usage examples), then F3b (API rework).
- LoopTools: a rename of the vendored outputs to `liblooptools*` was reverted (`ee0925e2`). `-looptools`
  links `libooptools.so` correctly. The vendored code is unchanged.
- Test-run fixes:
  - `97f57567`: c9 relied on `set_mu`. The `simulation::Generator` constructor now adds the LoopTools includes
    (`src/marty/api/simulation/simulation.cpp`).
  - `9c6fc250`: the `system` label is run only when agreed or when a change touches the tests or core
    functionality, not on every run.
  - `c8b35f2f`: system tests passed the joined `library_path` straight to `add_library_path`, so the
    Makefile got colon-separated `-L` entries and `-looptools` failed to link. Fixed by splitting on
    `os.pathsep`. Also fixed a missing `add_function` in the quad test.
- Verified 2026-11-28: `ctest -L system -j 12` gives 63 of 63, and `ctest -LE system -j 12` gives 427 of 427.
- Gotchas for future runs:
  - A scikit-build editable install in `.venv` overrides `PYTHONPATH` and imports a stale copy. Uninstall it.
  - After changing Python detection, clear the stale cache with `cmake -U '*Python*' -U '_Python*' -U 'pybind11*'`,
    then pass `-DPython_EXECUTABLE=<venv python>`.
- F2 (usage examples) started: `usage_examples/python/getting_started.ipynb` mirrors `gettingStarted.cpp` and the
  website's numerical step, and runs top to bottom (squared amplitude `0.2010369`, website `0.201037`). Outputs are
  cleared in the committed notebook (G1 choice, see [04-spec-f2-examples.md](./04-spec-f2-examples.md)). The C++
  example is unchanged. Waiting for the user's review before the other examples.
- F2 polish (getting started): progress bars now print before results; model, amplitude (full and per-diagram) and
  rules render as LaTeX (PNG) in notebooks through `pymarty.visualization.display`; the field-strength LaTeX name bug
  (double subscript) is fixed. Details in [05a-implementation-log.md](./05a-implementation-log.md).
  Waiting for the user's review of the notebook.
- Pending amendments (recorded, not started):
  - Remove the duplicate `usage/` folder in the Python usage examples.
  - Apply the pymarty API restructuring from [USER_FEEDBACK.md](../USER_FEEDBACK.md).

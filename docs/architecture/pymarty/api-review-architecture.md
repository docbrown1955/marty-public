# pymarty API review, part 2: how the modules fit together

Status: review only (2026-11-30), companion of [api-review.md](api-review.md), which reviews each module
on its own. This page looks at the seams: shared concepts, duplicated mechanisms, cross-cutting policies and
the dependency structure. Findings marked **[verified]** were reproduced with throw-away probes on the
development build. Nothing was changed.

## 1. Summary

The modules are individually coherent, but they were built one phase at a time and the seams show. The
same *idea* is expressed several ways, and each cross-cutting policy (output, errors, global state, naming,
equality, display) is implemented per module instead of once. The root cause is the same for most items:
**the policies are conventions in a document, not mechanisms in code**. Where a mechanism exists
(`Session`, the error translator, `coerce`) it is not applied uniformly.

Six big-picture findings, in order of importance:

1. **Two parallel worlds for Dirac algebra** (`DiracExpr` versus `Expr` with Dirac indices) with no bridge (section 3.1).
2. **Output capture is opt-in per function**, so large amounts of core output escape Python (section 4.1).
3. **`Session` (the global-state guard) protects `modeling` only**, not `symbolic`, `group_theory`, `diracology` (section 4.2).
4. **The input grammar of the same concept differs per module**: representations, indices, particles, groups, numbers (section 3.2).
5. **Four layers per name, with three hand-maintained copies of each signature** (C++ API, binding, stub, docs), plus the model ports (section 5).
6. **The declared dependency graph and the real one differ** (section 6).

## 2. The architecture as built

```
 core (CSL, MARTY)           src/csl, src/marty            (global state, printing, exit paths)
        |
 C++ facade                  src/csl/api, src/marty/api    ~6600 lines, typed handles + typed errors
        |
 pybind11 bindings           src/pymarty/cpp_binding       ~4500 lines, coercion, redirect, docstrings
        |
 Python shims                src/pymarty/<module>          ~2300 lines: 40 alias files, wrappers, dataclasses
        |
 stubs (.pyi)                hand written, one per .py
        |
 built-in models, examples   builtin_models/python, usage_examples/python
```

The facade is a genuine boundary: plain data in and out, typed errors, handles that keep parents alive.
That part of the plan worked. The Python shim layer is where the policies should be centralised, and it is
mostly empty (alias files), so each policy ended up in whichever binding file needed it first.

## 3. Shared concepts: one idea, several shapes

### 3.1 Dirac algebra has two representations (high)

| | `pymarty.diracology` | `pymarty.modeling` (`dirac_*`), `Model.generate_dirac_index` |
|-|----------------------|---------------------------------------------------------------|
| Object | `DiracExpr` | `Expr` with Dirac `Index` objects |
| Gamma | `gamma(mu)`, `g(mu, nu)`, `eps(...)` | `dirac_gamma(mu, a, b)` |
| Indices | plain `int` | `Index` objects of a space |
| Chiral projectors | `P_L()`, `P_R()` | `dirac_P_L(a, b)`, `dirac_P_R(a, b)` |
| Identity of the object | opaque, compared canonically | symbolic tensor, structural |

**[verified]** `Expr(diracology.D)` raises `ValueError: cannot convert value to Expr`; `x * gamma(0)` returns
a `DiracExpr` (a coefficient absorbed into the Dirac object), so mixing is one-way. There is no conversion
in either direction. A user who builds an interaction term with `dirac_gamma`, computes an amplitude, and
then wants to simplify a chain from it with `diracology` cannot; the result of `compute_squared_amplitude`
is an `Expr` holding the traces already evaluated. Both representations exist in the C++ core (SGL and the
CSL gamma tensors), so this is inherited, but the Python API is the place to hide it:

- Document the two representations in one place (the `diracology` docstring only says "named apart").
- Provide `DiracExpr.to_expr(indices)` and `diracology.from_expr(expr)` for the common cases (a chain
  with open Dirac indices), or state that they are intentionally disjoint and why.
- Name them to make the relation obvious: `modeling.dirac_gamma` and `diracology.gamma` look like two spellings
  of one function, and they are not.

Side effect: `diracology.I` and `diracology.D` shadow `symbolic.I` with another type (api-review D2). If
`DiracExpr` accepted `symbolic.I`/`symbolic.variable("D")` coefficients, the duplicate constants would go.

### 3.2 The input grammar of one concept differs per module

| Concept | Where it appears | Accepted forms today |
|---------|------------------|----------------------|
| Representation / irrep | `Group.irrep(*labels)`, `Particle.set_rep(group, value)`, `add_*(gauge_rep={...})` | `*labels` (Dynkin or charge); `list`/`tuple` of labels, `int` (charge **or** single label depending on the group), `Fraction`; strings refused with a message. The grammar is implemented twice: `group_theory.cpp` and `modeling.cpp` (`setRep`, `toLabels`) |
| Particle | `Model.particle(str)`, `gather_mass(str)`, `add_bosonic_mass(Particle)`, `incoming(str \| Particle \| Field)`, `Model.replace(Particle ...)`, `ParticleFilter(particles: tuple[Any, ...])` | name **or** object, depending on the function |
| Gauge or flavor group | `GaugeGroup(group: Group, name, ...)`, `break_gauge_symmetry(str)`, `Particle.irrep(str)`, `generate_index(group: str, ...)` | the *name* chosen at `GaugeGroup` creation is the key everywhere afterwards; `GaugeGroup` objects are never accepted back |
| Index | `Space.index(name)`, `Model.generate_index(group, field)`, `Model.generate_minkowski_index`, `generate_dirac_index`, `diracology` `int` indices, `Expr.index(i)` | four creation paths; int in `diracology`, `Index` objects elsewhere |
| Number | `symbolic` coercion (`int`, `Fraction`, `float`, `complex`, `__marty_expr__`); `modeling` takes `Expr` only; `diracology` coefficients (`int`, `float`, `Fraction`, `Expr`); `group_theory` charges (`int`, `Fraction`) | three coercion policies (api-review 5.3) |
| Expression container | `Expr`, `Tensor` (not an `Expr`, **[verified]** `isinstance(T, Expr)` is `False`), `TensorField`, `TensorDerivative`, `DiracExpr` | five types, converted by calling (`T(mu)`), no common protocol |

What is missing is a **small set of coercion helpers used by every binding**: `as_expr`, `as_particle`,
`as_group`, `as_index`, `as_rep`. Today `coerce`/`tryAsExpr` exist in `symbolic.cpp` and
`symbolic_bridge.h` exports only index conversion to `modeling`. Exporting the whole set from a shared header
(`symbolic_bridge.h` is the natural place) removes the divergent behaviours and halves the size of the
`modeling` binding's argument handling.

### 3.3 One concept, two names

| Concept | Names |
|---------|-------|
| Metric tensor | `symbolic.metric`, `diracology.g` |
| Levi-Civita | `symbolic.epsilon`, `diracology.eps` |
| Dirac gamma | `diracology.gamma`, `modeling.dirac_gamma`, `Model.get_generator` for gauge generators (a different object, same verb family) |
| Imaginary unit | `symbolic.I`, `diracology.I` |
| Dimension | `dim` (Expr, Group, Irrep, FlavorGroup), `dimension` (Space) |
| Length of a sequence of results | `len(rules)` (no iteration), `len(amplitude)` (no iteration, stub missing), `len(decomposition)` (mapping) |
| Text / LaTeX of an object | `str()`, `to_latex()` (Expr, DiracExpr), `Amplitude.display()` (returns str), `visualization.latex(obj)`, `FeynmanRules.latex(i)`, `Model.__str__` |
| "Display" | `visualization.display(obj)` (prints), `Amplitude.display()` (returns), `display_*` options |
| Option / switch | `set_options(**flags)`, `symbolic_dimension(keep=)`, `set_symbolic_dimension(keep_symbolic=)`, `epsilon_index_ordering(order=)`, `generate(quadruple_precision=)`, `Generator.set_quadruple_precision` |

Some of these are deliberate (the `diracology` shorthand); the review request is to make every one a
*documented* decision. A single "Vocabulary" table in `api-conventions.md` (same content as the table
above, with the chosen spelling) would do it, and the `pymarty` package docstring should link to it.

## 4. Cross-cutting policies that are not centralised

### 4.1 Output (high) [verified]

Convention: "legacy C++ code that prints to `std::cout` is wrapped by an output redirect so text goes through
`sys.stdout`". The implementation is `py::call_guard<py::scoped_ostream_redirect>()` written by hand on
selected bindings (8 guards: 6 in `calculation.cpp`, 1 in `modeling.cpp`, 1 in `simulation.cpp`, plus
one redirect in `module.cpp`). Everything else escapes:

| Call | Prints | Captured by `contextlib.redirect_stdout`? |
|------|--------|-------------------------------------------|
| `SM()` (the Python SM model, 696 bytes: "Dirac fermion embedding for ...") | yes | **no** |
| `modeling.dirac_gamma(mu, mu, mu)` (bad indices) | the whole gamma tensor, then an `IndexError` text | **no** |
| `symbolic.tensor(...)(a, a)` | `a_1 a_1`, and an `RuntimeError in testContraction` on stderr | **no** |
| `group_theory.U(1).fundamental()` | core error text on stderr | **no** |
| `compute_amplitude`, `compute_squared_amplitude`, `compute_width` | progress bars, "Squaring amplitude ..." | yes |

Consequences: noise in notebooks that cannot be captured, and tests that cannot assert on output. The
exception raised by `dirac_gamma` is `MartyLookupError` with the message `IndexError`: the core error is
translated to the wrong class and its text is lost to stdout.

Fix once, at module scope: install the redirect as the default `call_guard` for every bound function
(a helper `def_guarded(...)`, or a wrapper in the binding macros), or redirect at file-descriptor level in
`Session`. Then decide the policy for *what* is printed: by default nothing from the library, with
`verbose` exposed on the compute functions, and progress bars behind the notebook hook as today. The
option names already exist (`verbose_amplitude`, `show_diagrams`, `print_errors`), but there are 45 of them,
global, and the quiet setting is not the default (api-review C9).

### 4.2 Global state (`Session`) (high)

Convention: "an API function must leave `Model::current`, `mty::option::*`, `csl::option::*` and the 4D
flag as it found them". The mechanism is `mty::api::Session` (`src/marty/api/common/session.h`), which
snapshots all flags and sets `printErrors = false`. Its use across the C++ facade:

| Facade file | `Session` references |
|-------------|----------------------|
| `marty/api/modeling/modeling.cpp` | 63 |
| `marty/api/modeling/feynmanRules.cpp` | 6 |
| `marty/api/calculation/calculation.cpp` | 4 |
| `marty/api/visualization/visualization.cpp` | 3 |
| `marty/api/simulation/simulation.cpp` | 2 |
| `csl/api/*` (symbolic), `marty/api/group_theory`, `marty/api/diracology` | **0** |

The zero rows explain two observed behaviours: the core error text printed to stderr in `symbolic` and
`group_theory` (the guard that turns `printErrors` off is not active there), and the three module-specific
state switches (`symbolic_dimension`, `epsilon_index_ordering`, `set_options`) living in three modules.
The CSL layer cannot use `Session` as it is (CSL must not depend on MARTY), so the guard needs a CSL-level
twin (`csl::api::Session`) that the MARTY one extends. Then every binding entry point, in every module,
runs under the same guard by construction (the `call_guard` of 4.1 can install both).

User-facing counterpart: one `pymarty.options(...)` context manager (api-review 3.4) that sets flags of any
module and restores them, rather than three.

### 4.3 Errors

The hierarchy is the best-centralised policy: one translator, one set of classes. Three leaks remain,
all at the seams:

- pybind errors (`cast_error`, `type_error`) bypass it (`RuntimeError`, signature dumps).
- Core error enums are mapped to a class by the facade; `dirac_gamma` shows a mapping to the wrong class
  (`MartyLookupError("IndexError")`). A table "core error kind -> `Marty*` class" in `error.h`, with a test
  that exercises each row, would make the mapping auditable.
- Python-side checks (`_check_finalized`, `_check_particle_names`) duplicate checks that the facade makes or
  should make; two sources of truth for the same message.

### 4.4 Equality, hash, repr, display

See api-review 3.1 and 3.2. At the architecture level: each binding file declares its own
`.def("__repr__")`/`__eq__`/`__hash__` (or forgets). A shared helper (`bindValueType<T>(cls)` that adds
`__eq__`, `__hash__`, `__repr__`, `_repr_latex_` from a trait) would apply the rule uniformly.
Notebook detection exists twice (`display._in_notebook`, `_progress.is_notebook`).

## 5. Duplication inventory

| # | What is duplicated | Copies | Risk | Suggested direction |
|---|--------------------|--------|------|---------------------|
| 1 | Signature of each public function | C++ header doc comment, binding `.def` + docstring, hand-written `.pyi`, docs (`phase-N`, `unported-features.md`), usage example | Stubs already drifted (`Amplitude` stub, enums, `library.pyi`) | Generate stubs from the binding; keep the doc comment as the only prose source; add a drift check to CI (api-review 4.2) |
| 2 | Representation grammar | `group_theory.cpp`, `modeling.cpp` (`setRep`, `toLabels`) | The two accept different forms (`Group.irrep(1, 0)` versus `set_rep("C", (1, 0))` versus `gauge_rep={"C": (1, 0)}`) | One `as_rep(group, value)` in the bridge header |
| 3 | Number/expression coercion | `symbolic.cpp` (`coerce`), `diracology.cpp` (coefficients), `group_theory.cpp` (charges), `modeling` (none) | Different results for the same input | Shared coercion header |
| 4 | Option mechanism | `Session`, `set_options`, `symbolic_dimension`, `epsilon_index_ordering`, `quadruple_precision` | Policy per module (4.2) | One options facade over `Session` |
| 5 | Output redirect | 8 hand-placed `call_guard`s | Escapes (4.1) | Default guard |
| 6 | Latex/text rendering | `Expr.to_latex`, `DiracExpr.to_latex`, `visualization.latex` (type switch), `FeynmanRules.latex(i)`, `Amplitude.display()`, `Model.__str__` | Five entry points | `to_latex()` on every displayable; `visualization` calls it |
| 7 | Native alias modules | ~40 `X = _core.X` files, each with a `.pyi` | Plumbing; changes touch four files | Generated stubs, fewer files (api-review 4.2) |
| 8 | Python versus C++ algorithms | `symbolic/algorithms.py` (400 lines) versus `csl::AnyOfLeafs` etc. | Divergence when CSL changes | Traversal primitive in C++, algebra in CSL |
| 9 | Python versus C++ models | `builtin_models/python/*.py` (1960 lines) transcribe `builtin_models/cpp/marty/models/*.cpp` | Two sources of truth for the physics; only the SM is checked numerically (system tests), the rest by parity assertions | Keep as a *test of the API* (their stated purpose), but not as a second distribution of the models unless a drift test compares Lagrangian terms or Feynman rules with the C++ model |
| 10 | Notebook detection | `display._in_notebook`, `_progress.is_notebook` | Two heuristics | One helper |
| 11 | Dirac algebra | SGL (`DiracExpr`), CSL tensors (`dirac_*`) | Two worlds (3.1) | Bridge or document |
| 12 | Native `Amplitude` | C++ handle, `NativeAmplitude` (`calculation.cpp`), Python `Amplitude` wrapper with index-based `Diagram(native, i)` | Three representations of one object; `select`, `diagram_*` methods exist only to feed the wrapper | Bind `Amplitude` and `Diagram` directly with `__len__`, `__iter__`, `__getitem__`, and drop the wrapper |
| 13 | Tests of the facade | `tests/cpp/api` (7 files) and `tests/python` (7259 lines) test the same behaviours | Intended (parity markers); costs a double update | Keep, but generate the parity list instead of `parity_sources.txt` |
| 14 | Config discovery | `Config` (C++ `config.h`, 290 lines), `_globals.resolve`, `visualization.grafed.find` (own search order), `Library.build` (`make`) | `GRAFED` lookup uses `MARTY_GRAFED`, PATH, prefix: a separate implementation from `Config.grafed` | `grafed.find` should call `config.resolve().grafed` |

Items 1, 4, 5 and 12 are the ones that make the codebase hard to change; 2, 3 and 10 are cheap and remove
visible inconsistencies.

## 6. Layering and dependency structure

Declared in [README.md](README.md) section 2 versus actual imports of the Python packages (measured):

| Package | Declared "may depend on" | Actual Python imports | Actual native dependency |
|---------|--------------------------|-----------------------|--------------------------|
| `symbolic` | nothing | nothing | CSL facade |
| `group_theory` | nothing | nothing | MARTY facade |
| `diracology` | nothing | nothing | SGL |
| `modeling` | symbolic, group_theory | none (alias files) | symbolic, group_theory (inside `modeling.cpp`) |
| `calculation` | modeling, symbolic | `errors`, `modeling`, `symbolic` | modeling |
| `simulation` | symbolic, calculation (optional) | `errors`, **`modeling`**, `symbolic` | symbolic, modeling (spectrum), `calculation.Order` |
| `visualization` | calculation | `calculation`, `errors`, `modeling`, `symbolic` | `_pymarty.calculation.visualization` (native namespace inside `calculation`) |

Observations:

- `simulation` imports `modeling` at import time though the declaration says it does not, and
  `visualization` is built on a native namespace that lives in `calculation`. Both are cosmetic, but they
  mean `import pymarty.simulation` pulls the whole model-building stack.
- `modeling.cpp` includes `symbolic_bridge.h`; there is no equivalent for group or particle coercion, so
  `modeling` re-implements what it needs (section 5, item 2).
- The independence test (`group_theory` and `diracology` importable alone) is a good guard and could be
  extended: `symbolic` importable alone, `simulation` importable without `modeling`.
- Type-checking dependencies: there is no `TYPE_CHECKING` import anywhere (0 occurrences), which is why
  `calculation` types `model: Any`. With a `TYPE_CHECKING` import the layering can stay light at run
  time and precise for type checkers.

## 7. What a coherent end state looks like

A user-visible rule set short enough to put in the package docstring:

1. **Names, not codes.** Strings are names; codes are enums (`Chirality`, `Order`, ...), all UPPER_CASE.
2. **Every function that takes a particle, group, expression or number accepts the object or its natural
   Python form** (`"e"` or `Particle`; `2` or `Expr`; `Fraction` or `Expr`).
3. **Every value type has `==`, `hash`, `repr`**, and every displayable has `to_latex()` and
   `_repr_latex_`.
4. **The library never prints** unless `verbose` is requested, and everything it prints goes through
   `sys.stdout`.
5. **Global switches are context managers**, set through one `pymarty.options(...)`.
6. **Results are objects with collection protocols**, not index-based accessors (`rules`, `amplitude`,
   `diagrams`).
7. **Errors are `Marty*` classes** with a message naming the argument; nothing leaks from pybind or the core.

Mechanisms that enforce them, each implemented once:

| Rule | Mechanism | Where |
|------|-----------|-------|
| 2 | `as_expr`, `as_particle`, `as_group`, `as_index`, `as_rep`, `as_number` | shared header next to `symbolic_bridge.h` |
| 3 | `bindValueType` helper | `cpp_binding` |
| 4, 5 | default `call_guard` (redirect + `Session`), `csl::api::Session` | binding macro, `csl/api` |
| 7 | translator for `cast_error`/`type_error`; error-kind table | `module.cpp`, `error.h` |
| 1 | native enums | bindings |
| 6 | bind `Amplitude`, `FeynmanRules`, `Diagram` directly | `calculation.cpp` |
| all | drift tests: stubs versus runtime, conventions versus behaviour (a table-driven test that calls every public function with a wrong type and checks for `MartyTypeError` and empty captured output) | `tests/python` |

The last row matters most for the long run: the conventions in `api-conventions.md` are currently
verified function by function by humans. A table-driven conformance test (every public callable, every
bad-argument class, output capture, state restoration, `repr` presence, `==`/`hash` consistency) turns each
rule into a regression test, and would have caught almost every cross-module finding of this review.

## 8. Suggested order (cross-module work only)

1. **Mechanisms first** (no API break): default redirect, `csl::api::Session`, error translator for pybind
   errors, shared coercion header, `bindValueType`. These fix 4.1, 4.2, 4.3 and most of 3.2.
2. **Conformance test and stub drift check** (no API break): lock the mechanisms in.
3. **Bridge or document the Dirac worlds** (3.1).
4. **API breaks, together** (api-review section 8, P1): enums, string codes, option context manager,
   collection protocols, vocabulary table.
5. **Duplication clean-up** (section 5, items 7, 8, 9, 12, 14) once the API is stable.

Steps 1 and 2 are the highest value per line of code, and neither changes a public signature.

## 9. Questions for the maintainer

1. Is `csl::api::Session` (a CSL-level guard) acceptable, or should the global state be reset at the MARTY
   boundary only (and `symbolic` stay unguarded)?
2. Should the Python built-in models be a supported distribution of the models, or only a test of the API
   (section 5, item 9)? The answer decides whether a drift test against the C++ models is required.
3. Is a bridge between `DiracExpr` and `Expr` wanted, or are the two worlds meant to stay separate?
4. Should the library be quiet by default (section 4.1)? It changes the C++ behaviour seen from Python only.

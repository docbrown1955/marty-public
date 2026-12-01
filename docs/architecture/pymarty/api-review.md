# pymarty API review: consistency, usability, thinness, maintainability

Status: review only (2026-11-30). No source file was changed. Findings were checked by reading
`src/pymarty/`, `src/pymarty/cpp_binding/`, the stubs and the usage examples, and by running throw-away
probes against the development build (`.venv`, Python 3.10). Items marked **[verified]** were
reproduced; the probe is described in the text.

A second part, [api-review-architecture.md](api-review-architecture.md), covers the seams between modules
(shared concepts, duplication, cross-cutting policies, layering).

Inputs: the questions in [USER_FEEDBACK.md](USER_FEEDBACK.md) ("API design: duplication, consistency"),
the rules in [api-conventions.md](api-conventions.md) and [python-porting-rules.md](python-porting-rules.md),
and the generated-library notebook cell shared with the review request.

## 1. Verdict

The foundation is good. The error hierarchy, the duck-typed number and expression coercion, the
immutable-value model for expressions, the context managers that restore global state, the keyword-only
options, `Fraction` for exact results, and the docstring discipline (executed doctests, few undocumented
public names) are all above what is usual for a first release. `symbolic`, `group_theory` and
`diracology` are close to publishable.

The weaker half is everything built on `modeling`: that API is the most-used one by users and the one
that most clearly stops following the conventions the first half established. The main weaknesses are:

1. **Identity and equality are inconsistent**: `variable("x") != variable("x")`, particles never compare
   equal, and the built-in models need a private registry to work around it (section 3.1, 4.1).
2. **Stringly-typed physics**: chirality, filters, Lagrangian kinds, Dirac couplings, renaming and
   LaTeX names are strings with ad hoc micro-syntax (section 5.2).
3. **Enums are not Python enums** and use two naming styles (section 5.1).
4. **Duck typing stops at the `symbolic` boundary**: `modeling` and `calculation` leak raw pybind
   errors on perfectly reasonable inputs (section 5.3).
5. **The "thin layer" rule is followed for logic but not for plumbing**: about 40 one-line
   re-export modules plus hand-written `.pyi` files that already drifted from the runtime (section 6).
6. **Quality gates are red** (section 7).

Priorities are in section 8. Section 2 is the module-by-module review, section 3 to 6 the cross-cutting
analysis.

## 2. Module-by-module review

Rating per module: **A** good as is, **B** good with small fixes, **C** needs rework before a stable
release.

| Module | Rating | One-line summary |
|--------|--------|------------------|
| `symbolic` | B | Rich and well documented; identity semantics of symbols and a few shadowed names are the main issues |
| `group_theory` | B | Small and clean; surprising non-standard normalisation, two parallel constructors |
| `diracology` | B | Good operator syntax; inconsistent kwarg names, `I` clash, ambiguous `gamma(mu, nu)` |
| `modeling` | C | Largest surface, least consistent: defaults, string/object mix, no equality, no duplicate check |
| `calculation` | C | Works, but index-based C-style objects, string codes, a composition bug and flattened options |
| `simulation` | B | Clear three-step workflow; module dependencies, stateful `Library`, generated `Params` pitfall |
| `visualization` | B | Useful, but type-switch dispatch and two meanings of `display` |
| `errors`, `config`, `testing`, package root | B | Errors are exemplary; `pymarty.config` is not importable |

### 2.1 `pymarty.symbolic` (B)

Strengths

- Arithmetic mixes `int`, `Fraction`, `float`, `complex`, NumPy scalars and `__marty_expr__` objects
  (`np.float64(2) * x` and `np.int64(3) + x` both work **[verified]**). `bool` and `str` are refused
  explicitly, which avoids silent `True == 1` mistakes.
- `evaluate(mapping, /, *, mode, **by_name)` accepts both `{x: 2}` and `x=2`; `expand`, `factor`,
  `collect`, `diff`, `replace` return new objects. `Expr` is immutable, `__eq__` returns `bool`.
- `float(x)` on an expression with free symbols raises a clear `MartyValueError`
  ("numeric value: free symbols remain: x").
- Property-style accessors (`free_indices`, `args`, `is_real`, ...) are uniform.

Issues

- **S1, symbol identity (high).** `variable("x") == variable("x")` is `False` and their hashes differ;
  `constant("x")` likewise **[verified]**. This is documented in the docstring, and it mirrors CSL, but it
  is the first thing a new user trips on (rebuilding `x` in a second cell, a helper function, a test).
  The proof that the API is wrong for users is
  [builtin_models/python/_symbols.py](../../../builtin_models/python/_symbols.py): every built-in model
  needs a private by-name registry, "as the C++ models declare each parameter once". Recommendation:
  keep `variable()`/`constant()` as the always-new constructors, and add an interned lookup (for example
  `symbol(name, ...)` or `constant(name, ..., reuse=True)`), or make equality of two symbols with the same
  name and properties true. If the registry stays in user space it should at least be public and documented.
- **S2, shadowed names.** `symbolic.abs`, `symbolic.e` and `symbolic.I` shadow built-in or very common
  names, and `abs(x)` (the Python built-in) raises `TypeError: bad operand type for abs()` **[verified]**
  while `symbolic.abs(x)` works. Add `Expr.__abs__` (cheap, removes the surprise); consider not exporting
  `e` at package level (`from pymarty.symbolic import *` clobbers any variable named `e`).
- **S3, vocabulary collisions.** `Expr.index(i)` returns the i-th index of an expression while
  `Space.index(name)` creates an index; `Expr.dim`/`Group.dim`/`Irrep.dim`/`FlavorGroup.dim` versus
  `Space.dimension`; `Index.flipped()` is a method, whereas every other query on `Index` is a property
  **[verified]** (`flipped` printed as a bound method). Pick `dim` or `dimension` and apply it everywhere.
- **S4, missing `__repr__`/`__str__` on `Index`, `Space`, `Tensor`, `TensorField`** (all print as
  `<pymarty._pymarty.Index object at 0x...>`) **[verified]**; `Space.name` of `Minkowski` is `"Minko"`
  (the C++ name leaks). An index printed in a notebook should show `mu_5`, like the expressions that contain
  it.
- **S5, error quality on index misuse.** `T(a, a)` with the same covariant index prints
  `RuntimeError in testContraction (.../src/csl/index.cpp l. 234).` to the process stream and raises
  `MartyValueError("tensor element: runtime error in the computer algebra system")` **[verified]**. The
  message should name the tensor and the index, and nothing should be printed by the core (convention 6).
- **S6, hashing is partial** (symbols and numbers hashable, compound expressions not, `structural_key()`
  as the escape). This is documented and defensible; it is the right call given structural equality.
- **S7, `args` order.** `(x + y).args == (y, x)` **[verified]**: order follows CSL's canonical order, not the
  construction order. Document it where `args` is described, since users will index into it.
- **S8, thinness.** [algorithms.py](../../../src/pymarty/symbolic/algorithms.py) (401 lines) reimplements CSL
  callback algorithms in Python. The nine search and visit helpers are pure traversal (about 150 lines) and
  fit the "callback exception" of the porting rules. `distribute_if` and `expand_if` (about 190 lines)
  rebuild sums, products and powers: that is algebra, and it is the code most likely to diverge from CSL when
  CSL changes. Prefer an `Expr` traversal primitive in C++ (`Expr.map`/`transform(predicate_fn)` taking a
  Python callable, with the GIL held) and implement both on top of it, or move them to CSL.
- **S9, API surface of factories.** `tensor`, `diagonal_tensor`, `unitary_tensor`, `matrix_tensor`,
  `tensor_field`, `tensor_derivative` are six constructors with overlapping meaning (a rank-2 tensor from
  entries). Consider one `tensor(name, spaces, *, values=None, ...)` plus helpers, or keep them but group
  them in the docs by "which one do I need".

### 2.2 `pymarty.group_theory` (B)

Strengths: `Irrep` is immutable and hashable (hash is consistent with `==` **[verified]**), `r1 * r2`
returns a read-only mapping that compares equal to a plain `dict` **[verified]**, `~r` conjugates, exact
`Fraction` results, constructor argument checks with precise messages ("SU(3) irreps take 2 Dynkin labels,
got 3").

Issues

- **G1, normalisation (high).** `SU(3).fundamental().casimir == Fraction(4, 9)` and
  `.dynkin_index == Fraction(1, 6)` **[verified]**, against the textbook 4/3 and 1/2. The module docstring
  explains the core convention, but a physicist reading `casimir` expects the standard value, and the
  docstring itself says the numbers "are not comparable across algebras". Either expose the standard
  normalisation (a fixed rescaling per algebra, done in C++), or rename the properties so that nobody
  can mistake them (`core_casimir`), and keep the standard ones under the plain name.
- **G2, two constructors.** `SU(3)` and `Group.su(3)` both exist; the stub exposes `Group.su/so/sp/...` as
  static methods, but the module docstring only documents the functions. Likewise `group.tensor_product(a, b)`
  and `a * b`. Keep one canonical spelling in the docs; make the other private or remove it.
- **G3, `U(n)` accepts only `n == 1`.** `U(2)` raises `MartyValueError` **[verified]**. A `U1()` constructor
  (or `U(1)` only) states the limitation in the signature. `U(1).fundamental()` raises
  `MartyNotImplementedError` whose message is the core one, including a source path and line
  ("NotImplementedError in function getDefiningRep() (file /workspaces/.../semiSimpleAlgebra.cpp l.693)"),
  and the same text is also printed to stderr at the time of the call **[verified]**. Message and
  printing should follow the API conventions (no paths, nothing printed).
- **G4, small API gaps.** `Group.irrep(*labels)` is typed `*labels: Any`; a `Sequence[int] | Fraction`
  overload per group kind would give the type checker something to work with. `Irrep.charge` raises for
  non-U(1) irreps instead of returning `None`; `Group.is_u1` exists only to guard it. `Group.dim` is the
  dimension of the algebra (8 for SU(3)); `Group.dimension`/`dim` should say so in the docstring (15 public
  names of this module have no docstring: `Group.dim`, `Irrep.casimir`, ...).
- **G5, layering.** The module is independent of the rest of the package, as the conventions require.

### 2.3 `pymarty.diracology` (B)

Strengths: expression syntax (`gamma(0) * gamma(1)`, `trace([...])`, `current(chain, i, j)`), a
`NamedTuple` result for Fierz, context managers that restore state, equality that is canonical
(`DiracExpr` is deliberately unhashable, documented).

Issues

- **D1, inconsistent keywords.** `symbolic_dimension(*, keep: bool)` but
  `set_symbolic_dimension(*, keep_symbolic: bool)`; `epsilon_index_ordering(*, order: bool)`. Three related
  switches, three styles. Use one name per concept (`keep_symbolic` everywhere) and one pattern (see 4.4).
- **D2, `diracology.I` versus `symbolic.I`.** Same name, different type (`DiracExpr` versus `Expr`)
  **[verified]**. `from pymarty.symbolic import *; from pymarty.diracology import *` silently swaps one for
  the other. Mixed expressions work through coercion (`d.D * x`, `d.D + 1`, `d.I * 2` **[verified]**), so
  the Dirac `I` and `D` may not need to be exported at all if `symbolic.I` coerces.
- **D3, ambiguous constructor.** `gamma(0, 1)` prints `[m0 , m1]` while `gamma(0) * gamma(1)` prints
  `[m0]*[m1]` **[verified]**: it is a chain element, not an antisymmetrised `gamma^{mu nu}`. The docstring
  should say which, or the two-argument form should be removed in favour of the product.
- **D4, naming.** `current(chain, i_left, i_right)` builds an open spinor chain; "current" is a physics
  word with a narrower meaning. `g(mu, nu)` is the metric (`symbolic.metric` also exists); `eps` versus
  `symbolic.epsilon`; `modeling.dirac_gamma` versus `diracology.gamma`. The split is documented, but a
  user has to learn four spellings for one object. A table in the module docstring would settle it.
- **D5, errors.** Passing a string index gives the raw pybind signature dump
  (`current(): incompatible function arguments. ...`) **[verified]**. Acceptable for a TypeError, but see 5.3.
- **D6, thinness.** `chains.py` and `fierz.py` are ideal: pure aliasing plus one `NamedTuple` wrapper.
  `FierzResult(*_core.single_fierz(...))` could be avoided by having the binding return the tuple type.

### 2.4 `pymarty.modeling` (C)

This module has by far the largest surface (`Model` alone has about 40 public methods, plus `Particle`,
`GaugeGroup`, `FlavorGroup`) and is where most users will spend their time.

Strengths: `Model(gauge=[...], flavor=[...])` plus `add_*` with keyword-only representations is readable;
`finalize()` is idempotent and later mutation raises a clear `MartyStateError`; `lagrangian_terms("x")`
lists the valid kinds in its error; `Particle.mass` is a property with a setter.

Issues

- **M1, duplicate particle names are accepted (high) [verified].** Adding `"e"` twice yields
  `['A_em', 'c_A_em', 'e', 'e_L', 'e_R', 'e', 'e_L', 'e_R']`; `model.particle("e")` is then ambiguous.
  Refuse in C++ with `MartyValueError`. The same check protects `rename_particle`.
- **M2, no equality or hash on `Particle`, `Model`, `GaugeGroup`, `FlavorGroup`, `Index`, `Space`
  (high) [verified].** `model.particle("A") == model.particle("A")` is `False`, `model.particles[0] is
  model.particles[0]` is `False`, and `particle in model` raises `TypeError` instead of answering
  (only names are accepted). Particles are the natural dictionary keys and set members of every
  analysis script. Give wrappers value semantics (equal when they refer to the same core object, hash by
  that identity), and let `in` accept either a name or a `Particle`.
- **M3, string versus object parameters.** `model.particle(name: str)`, `gather_mass(particle: str)`,
  `break_gauge_symmetry(group: str)`, `generate_index(group: str, field: str)`, `vector_space(flavor: str)`
  take names; `add_bosonic_mass(field: Particle)`, `add_ghost_boson(name, vector_boson: Particle)`,
  `birotate_fields(list[Particle])` take objects; `replace(old: Expr | Tensor | Particle, ...)` takes three
  kinds; `rotate_fields` has three overloads, one with `list[str]`. Accept `str | Particle` (and
  `str | GaugeGroup`) everywhere through one coercion helper, the way `calculation.incoming` already does.
- **M4, inconsistent builder defaults.** `self_conjugate` defaults to `False` for `add_dirac_fermion`,
  `True` for `add_scalar_boson` and `add_vector_boson`, and does not exist for `add_majorana_fermion`;
  `add_weyl_fermion` has no `mass` or `width`; `width` is on some builders only; `mass` is on others.
  Each default is defensible, but together they force the user to consult the signature every time.
  Document the matrix in the module docstring, or make `mass`/`width` uniform.
- **M5, leaking internals.** `initialize_terms` (on four builders), `add_particle(particle, *,
  initialize_terms)`, `Particle.generate_similar_particle`, `Model.add_similar_particle`,
  `set_rep`, `set_fundamental_flavor_rep`, `set_conjugated_ghost_boson`, `add_ghost_boson`,
  `promote_to_goldstone`, `refresh`, `collect_terms`. These exist because the C++ model-building workflow is
  stateful. A user-facing subset should be documented as the supported API, and the rest should be marked as
  advanced (underscore, or a `model.advanced` namespace). The 300-line Python SM port
  ([builtin_models/python/sm.py](../../../builtin_models/python/sm.py)) shows the real cost: it is a transcription of C++
  with `model.replace(model.particle("H_1"), Gp())` steps that rely on the core's generated names
  (`H_1`, `W_1`, `c_W_1`). Generated names should be discoverable (`break_gauge_symmetry` could return the
  new particles).
- **M6, the `"name;latex"` micro-syntax.** Names such as `"mu_L;\\mu_L"`, `"c_Wp ; c_{+}"` and the QED
  particle named `"\\psi"` (whose name is a LaTeX command, and therefore the lookup key and the text in error
  messages) **[verified]**. A string that is parsed for `;` is a trap (whitespace handling differs between
  entries in the same file). Prefer `add_dirac_fermion("psi", latex=r"\psi")`.
- **M7, sentinel strings.** `renaming: object = "default"` in `break_gauge_symmetry` and
  `break_flavor_symmetry`: the "no renaming" default is a magic string and the type is `object`. Use
  `renaming: Mapping[str, Sequence[str]] | None = None`.
- **M8, raw type errors.** `add_scalar_boson("S", mass=2)` raises
  `RuntimeError: Unable to cast Python instance of type <class 'int'> to C++ type 'csl::api::ExprHandle'`;
  `particle.mass = 3` raises a pybind `TypeError` signature dump; `add_term("x")` the same **[verified]**.
  `symbolic` coerces all of these. Route `mass`, `width`, `add_term`, `replace`, `rotate_fields` through
  the same `coerce` (already available in `symbolic.cpp`), so a zero mass can be written `0`.
- **M9, empty-string for absence.** `GaugeGroup(group, name).boson_name` and `.coupling` return `""` when
  not given **[verified]** (`None` is accepted by the constructor but never returned). Return `None`, or
  return the resolved default name, which is what the user wants to read.
- **M10, method versus property.** `Particle.is_self_conjugate()`, `Model.is_finalized()` are methods;
  `Expr.is_real` and the like are properties; `Particle.mass` is a property but `set_self_conjugate`,
  `set_gauge_choice`, `set_rep` are setters. Use properties (`is_self_conjugate`, `is_finalized`,
  `gauge_choice`) consistently.
- **M11, missing display protocol.** `Model` has `str()`/`repr()` but the `str` is a 300-character wall of
  the core's printer. `FlavorGroup` and `GaugeGroup` print as default objects **[verified]**.
- **M12, thinness.** The module is a pure alias module on the Python side (every file is five lines of
  `Model = _core.Model`), so all of the above lives in `modeling.cpp` (954 lines) and the stub
  `model.pyi` (200 lines, maintained by hand).

### 2.5 `pymarty.calculation` (C)

Strengths: `compute_amplitude(model, Order.TREE, [incoming(...), ...])` reads well; filters and
topology as a frozen `FeynOptions`; `_check_particle_names` gives a "did you mean" hint
(the best error message in the package); `set_options` restores global flags on exit.

Issues

- **C1, composition bug (high) [verified].** `anti(left("\\psi"))` returns
  `Field(particle=Field(...), antiparticle=True)`, a nested field; passing it to `compute_amplitude`
  raises `RuntimeError: Unable to cast Python instance of type Field to C++ type std::string`. Both
  `anti(left(x))` and `left(anti(x))` are silently wrong or fail. Make `anti`, `left`, `right` combine
  (`dataclasses.replace` on a `Field` argument) or make `Field` immutable-with-builders
  (`Field("e").anti().left()`).
- **C2, string codes.** `Field.chirality: str` (`"dirac"`, `"left"`, `"right"`) while
  `Model.add_weyl_fermion(chirality="L" | "R")` uses a different alphabet **[verified]** in the same
  package; `ParticleFilter.kind` is `"force" | "forbid" | "disable"`; the Wilson API takes
  `"S" | "P" | "L" | "R" | "V" | "A" | "VL" | "VR" | "T" | "TA" | "TL" | "TR"` and
  `"Id" | "Generator" | "Crossed" | "InvCrossed"`; `FeynOptions.topology` is a `|`-separated string.
  Use enums (`Chirality`, `DiracCoupling`, `ColorStructure`) or `Literal[...]` types at minimum, so the
  stub documents the choices and a typo fails at the call site with the list of valid values (as
  `set_options` already does).
- **C3, index-based, C-style objects.** `FeynmanRules` is not iterable: `rules.str(i)`,
  `rules.latex(i)`, `rules.vertex_particles(i)`, `rules.vertex_expression(i)` **[verified]**.
  `Diagram(native, index)` stores the parent and an index, and `Amplitude.__getitem__` builds a tuple of
  every `Diagram` to return one. Expose a `Rule`/`Vertex` object (with `str`, `latex`, `particles`,
  `expression`) and iterate on `FeynmanRules`. Add `Amplitude.__iter__` and a cached `diagrams`.
- **C4, two ways to filter.** `Amplitude.filter(pred) -> Amplitude` and `select_diagrams(amp, pred) ->
  list[Diagram]` do overlapping work. Keep the first, drop the second (it is a one-line list
  comprehension).
- **C5, free functions versus the documented plan.** [api-conventions.md](api-conventions.md) section 2
  says "C++ `computeAmplitude` becomes `Model.amplitude(...)`", but the implementation uses
  `compute_amplitude(model, ...)` and the usage example insists "Model itself gains no calculation
  methods". Either is fine; what is missing is one decision recorded in the conventions. A free function
  taking `model` first also forces the `model: Any` annotation in four signatures
  (`ParticleRef = Any`): the type checker cannot help.
- **C6, flattening in the Python layer.** `compute_amplitude` and `compute_width` destructure
  `FeynOptions` into six native arguments (`topology`, `force`, `forbid`, `disable`, `fermion_order`
  and the legs tuples) and duplicate the same 8 lines. `_particles_of`, `_check_finalized` and
  `_check_particle_names` are Python-side validation that C++ also partly performs
  (the builders already raise `MartyStateError: ... model is finalized` from C++, so the check probably
  exists there too; verify). Pass `FeynOptions` through to a
  single native struct and do the checks once, in C++ where the error type and the particle list live.
- **C7, positional `kinematics`.** `compute_amplitude(model, order, insertions, kinematics=None,
  options=None)` puts a rarely used argument before the common one; `options` should be keyword-only.
- **C8, weak doctests.** The examples of `compute_amplitude`, `compute_squared_amplitude`,
  `select_diagrams`, `wilson_coefficients`, `compute_width` and `dimension6_coefficient` only assert
  `f.__name__ == "f"`. They test nothing and teach nothing. Use a small QED example (it takes a few
  milliseconds **[verified]**) in at least `compute_amplitude` and `compute_squared_amplitude`.
- **C9, noise.** `compute_amplitude` prints `Expanding Lagrangian ... Progress : [====...` to stdout
  (455 characters for Compton in QED) **[verified]**. It can be silenced with
  `set_options(verbose_amplitude=False)`, but not by default, and the 45 flags are exposed under a flat
  `**flags: bool` where only the C++ source tells what `search_abreviations` (sic) does. Make the quiet
  mode the default for library use, or provide `verbose=` on the compute functions, and expose the flags that
  matter as documented keywords (the rest under `advanced`).
- **C10, `Wilson` functions take `model` and a `WilsonSet`.** `chromo_magnetic_operator(model, wilsons, c)`:
  the set already knows its model. Method form (`wilsons.chromo_magnetic_coefficient("L")`) reads better and
  drops the model argument and the `_check_finalized` call.
- **C11, result quality (not API).** `compute_width` returns an un-simplified `Boolean(condition: ...)` with
  `abs(1/4*m^2)^(1/2)`; users will want `simplify()` or a documented "assume positive mass" option.

### 2.6 `pymarty.simulation` (B)

Strengths: `generate` -> `build` -> `load` is easy to explain; `Library.shared_object`, `.directory`
are `pathlib.Path`; `read_lha` returns plain dictionaries; the generated binding raises `ValueError`
with the parameter name.

Issues

- **L1, generated `Params` pitfall (shared notebook).** The attached cell begins
  `params = toy_lib.Params` (no call) and then assigns `params.M_W = ...`. `Params` is a `@dataclass`
  (see [librarygenerator_python.cpp](../../../src/csl/librarygenerator_python.cpp)), so this mutates class
  attributes, which are shared by every user of the library in the process; it works only because
  `getattr(Params, name)` also finds them. Make that misuse impossible: give `Params` `__slots__` and no
  class-level defaults (a `__init__` that sets `None`), or generate a factory function; document
  `toy_lib.Params()` in the example. The comment in the cell (`# Should be replaced by updateSpectrum()`)
  suggests the same user confusion about the spectrum workflow: `generate(..., generate_spectrum=True)`
  is the only mention in the docs.
- **L2, `model` and `generate_spectrum` are coupled.** `generate(model=m)` alone does nothing; the
  combination raises later. Make `generate_spectrum=True` implied by `model` (or take `spectrum=model`).
  `Generator.compute_model_widths` exists but is unreachable from `generate()`.
- **L3, stateful `Library`.** `load()` requires `build()` in the same object (`_built` flag), so an
  already built library on disk cannot be reopened in a new session. Add `Library.open(path, name)` (or
  have `load()` check the file). `build()` resets `_module` but the previously `exec`'d module keeps its
  `ctypes.CDLL` handle, so a rebuilt `.so` is not reloaded (a known `dlopen` limit; document it).
- **L4, `load()` returns an untyped `ModuleType`.** The user loses completion and checking on the
  functions that are the whole point. Emit a `.pyi` next to the generated binding (the generator already
  knows the names and types).
- **L5, layering.** `library.py` imports `pymarty.modeling.Model` at import time, but the README table lists
  `simulation` as depending on `symbolic` and optionally `calculation`. Import under `TYPE_CHECKING`. The
  stub `library.pyi` imports `Model` from `pymarty.simulation`, which does not exist (mypy error).
- **L6, private references in public docs.** `include_path` documents `pymarty._globals.resolve`, and
  the docstring mentions `Config.quad_available`; refer to `pymarty.config`.
- **L7, `generate(...)` returns after writing files** and `path` is mandatory keyword-only: good. A
  `tempfile`-based default would shorten the "hello world" (the usage example needs a `TemporaryDirectory`).

### 2.7 `pymarty.visualization` (B)

Strengths: `render_png`, `latex`, `export_json`, `grafed.find/show`; graceful degradation to text with a
warning when LaTeX or IPython is missing; GRAFED is launched without a shell.

Issues

- **V1, two meanings of `display`.** `Amplitude.display()` returns a `str`; `visualization.display(obj)`
  prints or shows and returns `None`. Rename the former (`Amplitude.to_text()` or `str(amplitude)`).
- **V2, dispatch by `isinstance`.** `latex(obj)` and `render_png(obj)` switch on `Model`, `FeynmanRules`,
  `Amplitude`, `Diagram`; `Expr` and `DiracExpr` have `to_latex()` instead. Give the four classes a
  `to_latex()` (the type switch then disappears from Python), and `_repr_latex_`/`_repr_png_` so that a
  bare `amplitude` at the end of a notebook cell renders. The `display` function then becomes optional.
- **V3, duplicated notebook detection.** `display._in_notebook` tests `"IPKernelApp" in shell.config`;
  `_progress.is_notebook` tests the class name `ZMQInteractiveShell`. Two heuristics for the same fact; keep one.
- **V4, `grafed.show` docstring is circular** ("see `visualization.show`", which is the same function), and
  `show(wait=False)` leaves the temporary directory behind forever (`rmtree` only in the `wait` branch).
  Return a small handle with `.wait()`, `.pid`, and cleanup, rather than an `int`.
- **V5, layout oddity.** `visualization/visualization.py` aliases `pymarty._pymarty.calculation.visualization`:
  the native namespace for visualization lives inside `calculation`. Move it under its own native
  submodule when convenient.
- **V6, small.** `save(amplitude, path: str)` takes `str` where `read_lha` takes `str | os.PathLike`; `display`
  shadows `IPython.display.display` in the same notebook (`from pymarty.visualization import display`
  breaks the IPython one).

### 2.8 Package root, `errors`, `config`, `testing`

- **P1, `pymarty.config` is not importable (high) [verified].** `import pymarty.config` and
  `from pymarty.config import resolve` raise `ModuleNotFoundError`, although the README, the module
  docstring and [AGENTS.md](../../../AGENTS.md) all name `pymarty.config`. The attribute works only because
  `pymarty/__init__.py` does `from pymarty import _globals as config`, and `pymarty.config.__name__` is
  `pymarty._globals`. Make `config.py` a real module (rename `_globals.py`).
- **P2, `Config` and `Library` print as `<... object at 0x...>`**; `Config` has useful fields
  (`cxx`, `make`, `include_path`, `quad_available`, `grafed`) and should show them, and a
  `python -m pymarty doctor` (planned in phase 8) is the natural user of it.
- **P3, lazy submodules.** `modeling`, `calculation`, `simulation`, `visualization` load on first
  attribute access via `__getattr__`, and are listed in `__all__`. That works at run time but type checkers
  and IDE completion do not see them (`mypy`: `Module "pymarty._pymarty" has no attribute "calculation"`);
  add `if TYPE_CHECKING:` imports. Check that the import saving is real: `diracology` and `group_theory`
  are imported eagerly, and `modeling` is pulled in anyway by `simulation.library`.
- **P4, `errors`** is the model for the rest of the package: one base, built-in co-inheritance,
  messages from C++. The remaining gap is that errors raised by *pybind itself* (argument mismatch,
  `cast_error` becoming `RuntimeError`) bypass the hierarchy (5.3).
- **P5, `pymarty.testing`** ships a result-file comparator in the public package, ported from a C++ test
  header; it is a test tool and belongs under `tests/python/tools` unless there is a user need.
- **P6, `README.md` of this folder still says "Status: plan only. No implementation has started."** It is
  stale; update it with this review's link and the status of the phases.

## 3. Cross-cutting consistency

### 3.1 Identity, equality, hashing

| Type | `==` | `hash` | Note |
|------|------|--------|------|
| `Expr` symbols | identity of the symbol | by parent | Two `variable("x")` differ |
| `Expr` compound | structural | not hashable | `structural_key()` |
| `Irrep`, `Group`, `Decomposition` | structural | consistent | Good |
| `DiracExpr` | canonical | not hashable | Documented |
| `Index`, `Space`, `Tensor` | wrapper-dependent | by object | `Space.index("mu") != Space.index("mu")` (new each call) |
| `Particle`, `Model`, `GaugeGroup`, `FlavorGroup` | default identity of a fresh wrapper | default | `particle("A") != particle("A")` |
| `Field`, `Insertion`, `ParticleFilter`, `FeynOptions` | dataclass (by value) | by value | Fine |

Rule to adopt: every public value type defines `__eq__` and `__hash__` together, by the meaning of the core
object, or is explicitly documented as unhashable.

### 3.2 `repr` and display

Good: `Expr`, `DiracExpr`, `Irrep`, `Group`, `Decomposition`, `Particle`, `Model`, dataclasses.
Default `<... object at 0x>`: `Index`, `Space`, `Tensor`, `TensorField`, `TensorDerivative`, `GaugeGroup`,
`FlavorGroup`, `Amplitude`, `Diagram`, `FeynmanRules`, `Library`, `Config`, `WilsonSet`, `Generator`.
Only `Expr`, `DiracExpr` have `_repr_latex_`. Notebook users get nothing for the objects they most want to see.

### 3.3 Naming

- Verbs: `compute_*` (calculation), `generate*` (simulation, index creation), `add_*` (model), `set_*`,
  `read_*`, `break_*`, `promote_*`. Reasonable, but `set_options` (a context manager) and `set_symbolic_dimension`
  (a setter) share a prefix with different semantics, and `symbolic_dimension()`/`epsilon_index_ordering()` are
  context managers without a verb.
- Dimension: `dim` (Expr, Group, Irrep, FlavorGroup) versus `dimension` (Space).
- Casing: `Euclid_R2` (underscore) next to `Minkowski`; `P_L`, `P_R`, `dirac_P_L` (physics case) next to
  snake_case functions. Acceptable if documented as "physics symbols keep their case".
- Enum members: `ComplexProperty.Real`, `ExprType.Variable`, `EvalMode.Abbreviation` (CapWords)
  versus `Order.TREE`, `FierzBasis.CHIRAL`, `GaugeChoice.LORENZ`, `IndexType.Free` **[verified]**. Choose
  UPPER_CASE (PEP 8) for all.

### 3.4 Context managers and global state

Three patterns for one idea:

1. a function returning a manager class with a keyword (`symbolic_dimension(keep=...)`,
   `epsilon_index_ordering(order=...)`);
2. a `@contextmanager` with `**flags` (`calculation.set_options(...)`);
3. a plain setter with no restore (`set_symbolic_dimension`).

Prefer one: a single `pymarty.options(**flags)` context manager (the convention document already names
`with options(simplify_amplitudes=False):`), implemented once in the package root, with the flags of each
module grouped and documented. Drop the unrestored setter (section 2.3, D1).

### 3.5 Errors and output

- Convention 6 ("the message is complete and never printed to stderr by the API") is violated on at least
  two paths: `U(1).fundamental()` and `T(a, a)` both print the core message **[verified]**. A grep for
  `std::cerr`/`std::cout` in the core reachable from the API would list the rest; capture or silence them
  at the API boundary.
- pybind-level failures bypass the hierarchy. Registering a translator for `pybind11::cast_error` and
  `pybind11::type_error` into `MartyTypeError` (with a message naming the argument) fixes C1, M8 and D5 at the root.
- `MartyZeroDivisionError` and `MartyNotImplementedError` are used sparingly and correctly.

### 3.6 Typing

`mypy --strict` is stated as a gate. Today it reports 93 errors in 22 files (see section 7); the parts that
matter to users are: `Amplitude.__len__`/`__getitem__` missing in `amplitude.pyi`, `Order` and the
other enums stubbed as `enum.Enum` although the runtime classes are pybind11 enums, `Any`-typed `model` and
`particle` parameters in `calculation`, `object`-typed `renaming`, `gauge_rep: dict[str, object]`.

## 4. Thinness and maintainability

### 4.1 What the Python layer really contains

Counting `src/pymarty/**/*.py` (2264 lines):

| Kind | Where | Lines | Verdict |
|------|-------|-------|---------|
| Pure aliases (`X = _core.X`), five lines each | about 40 files in `symbolic`, `diracology`, `group_theory`, `modeling`, `calculation`, `visualization` | about 200 | Plumbing, see 4.2 |
| Real algorithms | `symbolic/algorithms.py` | 401 | `expand_if` and `distribute_if` should move to C++ (S8) |
| Presentation and dispatch | `visualization/*.py` | about 220 | Move to methods (V2) |
| Argument translation for the native calls | `calculation/amplitudes.py`, `width.py`, `wilson.py`, `particles.py`, `_checks.py` | about 330 | Fold into one native entry that takes `FeynOptions` (C6) |
| File and process handling | `simulation/library.py`, `_progress.py` | about 160 | Appropriate for Python |
| Dataclasses | `Field`, `Insertion`, `ParticleFilter`, `FeynOptions`, `FierzResult` | about 90 | Appropriate, but see C1, C2 |

The conclusion is positive: **there is almost no physics or algebra in Python** (except `algorithms.py`),
and the C++ API layer (`src/csl/api`, `src/marty/api`, about 6600 lines) is a real facade with typed
handles and typed errors. The weak point is the number of hops, not the amount of logic.

### 4.2 Plumbing cost: four layers for one name

A new method on `Model` today touches: the C++ API header and source, `modeling.cpp`, the hand-written
`model.pyi`, and often the usage example and a test. `modeling/model.py` is a re-export of `_core.Model`
and adds nothing. Consequences already visible:

- Stubs drift from the runtime. A script comparing the stubs and the runtime (throw-away, not committed)
  found `Amplitude.__len__`/`__getitem__` missing from the stub, the
  `Order`/`FierzBasis`/`GaugeChoice` stubs claiming `enum.Enum`, and `library.pyi` importing a name that
  does not exist.
- A one-file-per-class layout was chosen on purpose (F3a), but it doubles the file count through `.py` plus
  `.pyi` pairs for modules whose `.py` is an alias.

Recommendations:

1. Keep the **package layout** (it gives good import paths) but generate the pure-alias modules'
   stubs (`pybind11-stubgen` or `mypy stubgen` in the build) and keep hand-written `.pyi` only for
   Python-defined classes and for the wrappers that add typing (overloads, `Protocol`s).
2. Add a CI check that runs the equivalent of the drift script (public members of runtime classes versus
   stub members). It is 40 lines and catches exactly the failures found here.
3. Collapse the alias modules where a class has no Python-side code: a module named `particle.py` that holds
   `Particle = _core.Particle` can be a line in `modeling/__init__.py`. This conflicts with the F3a
   decision (one file per class); revisit it with the user.

### 4.3 Direct wrapping versus modified behaviour: where to draw the line

Current rule: "syntax only in Python, logic in C++". It is the right rule, and the review suggests three
refinements that keep the layer thin and improve the user's day:

| Concern | Put it | Why |
|---------|--------|-----|
| Coercion of numbers and expressions (`mass=2`) | binding (`coerce`) | One implementation, same behaviour in every module (M8) |
| Accepting a name or an object for a particle or group | binding | Same, plus keeps Python free of `isinstance` chains (M3) |
| Value semantics: `__eq__`, `__hash__`, `__repr__`, `__iter__`, `__len__` | binding | Needed by every user, no logic involved (3.1, 3.2) |
| "Did you mean" lookups, finalized checks | C++ API | Error type and the known-name list are there (C6) |
| Enumerations | native enums exposed as `enum.Enum` (pybind11 3 `native_enum`) or Python `IntEnum`s defined once | Typing, `isinstance`, iteration (5.1) |
| Presentation (`to_latex`, `_repr_*`, notebook detection) | Python | Depends on IPython and subprocesses; one place (V2, V3) |
| Option stacks, file paths, subprocesses | Python | Python is the right language (simulation, visualization) |

### 4.4 Future-proofing

- **Versioning policy.** The surface is large and mostly C++-named. Mark in the stubs which names are
  public (`__all__`) versus advanced (`Model.refresh`, `collect_terms`, `Generator`); `Generator` is
  public through `simulation.generator` but not exported, which is a good example of the right instinct.
- **Global state.** The conventions forbid hidden global state; four switches are still global
  (`set_options`, `symbolic_dimension`, `epsilon_index_ordering`, the progress hook installed at import in
  notebooks). Document "single-threaded, one session at a time" in the package docstring (the convention
  states it, the user does not see it).
- **Callbacks.** `calculation.select_diagrams` and the algorithms module pass Python callables to Python
  code, which is future-proof. Keep it so.
- **Stable names.** Names that will be hard to change once released: `compute_*`, `incoming/outgoing`,
  `Order.TREE`, `ComplexProperty.Real`, `symbolic.constant/variable`, `Model.add_*`, `"name;latex"`. Decide
  them now (section 8).
- **`Any`.** `model: Any` in the calculation functions is a future breaking change when a second model
  class (for example a loaded UFO model) appears. Use a `Protocol` or `Model`.

## 5. Detailed cross-module issues

### 5.1 Enums

`Order`, `FierzBasis`, `GaugeChoice`, `ComplexProperty`, `EvalMode`, `ExprType`, `IndexType`, `PrimaryType`
are pybind11 enums: `isinstance(Order.TREE, enum.Enum)` is `False`, `list(Order)` raises
`TypeError: 'pybind11_type' object is not iterable`, and the stubs claim `enum.Enum` **[verified]**. Two member
styles coexist (3.3). Fix both at once with `py::native_enum` (pybind11 3) or by defining the enums in Python
and passing integers to C++.

### 5.2 Strings as an API

See M6, M7, C2. A single guideline: a string is a name (particle, group, symbol), never a code and never a
mini-language. Codes become enums or `Literal`; `"name;latex"` becomes two keyword arguments.

### 5.3 Duck typing and errors, beyond `symbolic`

The convention says duck typing "everywhere in the Python layer". It holds in `symbolic` and `diracology`
(indices accept `__index__`, coefficients accept `Fraction`), and in the `group_theory` charge parsing, but
not in `modeling` and `calculation`:

| Call | Result today |
|------|--------------|
| `add_scalar_boson("S", mass=2)` | `RuntimeError: Unable to cast Python instance...` |
| `add_term("x")` | pybind signature dump |
| `compute_amplitude(q, "tree", ins)` | pybind signature dump |
| `c.incoming(c.anti(c.left("e")))` | `RuntimeError: Unable to cast Field to std::string` |
| `model.particle(particle_obj)` | pybind signature dump |
| `particle in model` | `TypeError` |

All six should raise `MartyTypeError` with a sentence ("mass must be an expression or a number, not str"),
or work.

### 5.4 Documentation versus code

- `README.md` status line is stale (P6); `api-conventions.md` item "C++ `computeAmplitude` becomes
  `Model.amplitude(...)`" contradicts the implementation (C5).
- `python-porting-rules.md` and `README.md` use `python/src` and `python/pymarty` paths from before the F3a
  move.
- The module docstring of `pymarty/__init__.py` does not list `testing`; `modeling`'s docstring mentions
  `usage_examples/python/modeling.py` correctly.

## 6. What to keep

- The exception design, the `Session`/restore discipline of the context managers.
- `evaluate(..., **by_name)`, `Expr` as an immutable value, `Fraction` results, `Decomposition` as a
  `Mapping`, `NamedTuple` results.
- The `calculation.incoming/outgoing/anti` vocabulary (once composition is fixed).
- The generated library as a plain ctypes module with named keyword arguments (no import of pymarty needed
  at run time).
- Doctests executed by the test suite and the parity machinery.

## 7. Quality-gate status (observed 2026-11-30, nothing fixed)

| Gate | Result |
|------|--------|
| `ruff check src/pymarty tests/python builtin_models/python` | 6 errors (4 auto-fixable): import order in `simulation/library.py(i)`, `visualization/display.py`, `UP035` in `_pymarty.pyi`, two `E501` in `library.py` |
| `ruff format --check ...` | 2 files would be reformatted (`library.py`, `library.pyi`) |
| `mypy --strict --explicit-package-bases src/pymarty tests/python` | 93 errors in 22 files; in `src/`: `library.pyi:7` (`Model` not in `pymarty.simulation`), `_progress.py` (IPython untyped); the rest are in tests, mostly caused by the missing `Amplitude.__len__/__getitem__` stub entries and the missing `pymarty._pymarty.calculation` attribute |

These are small; they matter because they show the stubs are not checked against the runtime.

## 8. Recommended order of work

**P0, before any release (bugs or violations of stated conventions)**

1. Make `pymarty.config` a real module (P1).
2. Fix `anti`/`left`/`right` composition (C1).
3. Reject duplicate particle names (M1); give `Particle`, `Model`, `GaugeGroup`, `FlavorGroup`, `Index`,
   `Space` value equality and hashing; make `in` accept a `Particle` (M2).
4. Translate pybind `cast_error`/`type_error` into `MartyTypeError`; route `mass`, `width`, `add_term`,
   `replace` through the symbolic coercion (M8, 5.3).
5. Stop the core printing on API error paths (G3, S5); make amplitude computation quiet by default (C9).
6. Fix the stubs and the gates (section 7); add a stub-versus-runtime check (4.2).

**P1, API shape (breaking, do them together before users depend on them)**

7. Decide symbol identity (S1) and document the decision in `api-conventions.md`.
8. Enums: native enums, UPPER_CASE members everywhere (5.1).
9. Replace string codes with enums/`Literal` (C2); replace `renaming="default"` and `"name;latex"` (M6, M7).
10. One context-manager pattern and one keyword vocabulary (3.4, D1).
11. `Amplitude`/`FeynmanRules`/`Diagram` as proper collections (C3, C4); `to_latex()` and `_repr_*` on
    displayable objects (V1, V2); `repr` for the types in 3.2.
12. Casimir and Dynkin index in the standard normalisation, or a different name (G1).
13. `Model` property style (`is_finalized`, `is_self_conjugate`) and uniform builder defaults (M4, M10).

**P2, polish and thinning**

14. Move `expand_if`/`distribute_if` to C++, or build them on one traversal primitive (S8).
15. Generated-library ergonomics: `Params` guard, typed `.pyi` for the binding, `Library.open` (L1, L3, L4).
16. Real doctests for the calculation functions (C8); document the stateful and single-threaded nature
    (4.4); update the README status line (P6) and the paths in the porting rules (5.4).
17. Generate stubs for pure alias modules (4.2).
18. Small renames: `dim`/`dimension`, `Expr.index` versus `Space.index`, `__abs__`, `U1()` (S2, S3, G3).

## 9. Open questions for the maintainer

1. Symbol identity: new symbol per call (CSL semantics, current), or interned by name? This is the most
   user-visible decision and the least reversible.
2. Is one-file-per-class still wanted for classes that are aliases of native types (4.2)?
3. Should Casimir and Dynkin values follow the textbook normalisation in Python even though the core
   uses another one (G1)?
4. `compute_amplitude(model, ...)` or `model.amplitude(...)` (C5)? The conventions and the code disagree.
5. Is it acceptable to break names before the first release (enum members, `renaming`, `chirality`,
   the `"name;latex"` syntax)? Every item in P1 depends on that answer.

from collections.abc import Iterable, Sequence
from typing import overload

from pymarty.modeling.flavor_group import FlavorGroup
from pymarty.modeling.gauge_group import GaugeGroup
from pymarty.modeling.particle import Particle
from pymarty.symbolic.expr import Expr
from pymarty.symbolic.index import Index
from pymarty.symbolic.space import Space
from pymarty.symbolic.tensor import Tensor

class Model:
    # Construction
    def __init__(
        self,
        gauge: list[GaugeGroup],
        flavor: list[FlavorGroup] = ...,
    ) -> None: ...

    # Particles: builders
    def add_dirac_fermion(
        self,
        name: str,
        *,
        gauge_rep: dict[str, object] = ...,
        flavor_rep: str | None = None,
        mass: Expr | str | None = None,
        self_conjugate: bool = False,
        width: Expr | str | None = None,
    ) -> Particle: ...
    def add_ghost_boson(
        self,
        name: str,
        vector_boson: Particle,
        *,
        conjugated: bool = False,
    ) -> Particle: ...
    def add_majorana_fermion(
        self,
        name: str,
        *,
        gauge_rep: dict[str, object] = ...,
        flavor_rep: str | None = None,
        mass: Expr | str | None = None,
        width: Expr | str | None = None,
    ) -> Particle: ...
    def add_particle(
        self, particle: Particle, *, initialize_terms: bool = True
    ) -> None: ...
    def add_scalar_boson(
        self,
        name: str,
        *,
        gauge_rep: dict[str, object] = ...,
        flavor_rep: str | None = None,
        mass: Expr | str | None = None,
        self_conjugate: bool = True,
        initialize_terms: bool = True,
        width: Expr | str | None = None,
    ) -> Particle: ...
    def add_vector_boson(
        self,
        name: str,
        *,
        gauge_rep: dict[str, object] = ...,
        flavor_rep: str | None = None,
        mass: Expr | str | None = None,
        width: Expr | str | None = None,
        self_conjugate: bool = True,
        initialize_terms: bool = True,
    ) -> Particle: ...
    def add_similar_particle(
        self,
        name: str,
        reference: str,
        *,
        self_conjugate: bool | None = None,
        mass: Expr | str | None = None,
        initialize_terms: bool = True,
        width: Expr | str | None = None,
    ) -> Particle: ...
    def add_weyl_fermion(
        self,
        name: str,
        chirality: str = "L",
        *,
        gauge_rep: dict[str, object] = ...,
        flavor_rep: str | None = None,
        self_conjugate: bool = False,
    ) -> Particle: ...

    # Particles: lookup and renaming
    def __contains__(self, name: str) -> bool: ...
    def particle(self, name: str) -> Particle: ...
    @property
    def particles(self) -> list[Particle]: ...
    def rename_particle(self, name: str, new_name: str) -> None: ...

    # Couplings and Lagrangian terms
    # add_coupling creates a new coupling, coupling looks up an existing one
    def add_coupling(self, name: str) -> Expr: ...
    def add_tensor_coupling(self, tensor: Tensor) -> None: ...
    def add_term(self, term: Expr, add_hermitic: bool = False) -> None: ...
    def coupling(self, name: str) -> Expr: ...
    def replace(
        self,
        old: Expr | Tensor | Particle,
        new: Expr | Particle,
    ) -> None: ...

    # Indices and vector spaces
    @overload
    def generate_index(self, group: str) -> Index: ...
    @overload
    def generate_index(self, group: str, field: str) -> Index: ...
    def generate_dirac_index(self, name: str = "") -> Index: ...
    @staticmethod
    def generate_minkowski_index(name: str = "mu") -> Index: ...
    def vector_space(self, flavor: str) -> Space: ...
    def get_generator(self, group: str, field: str) -> Tensor: ...

    # Masses
    def add_bosonic_mass(self, field: Particle, mass: Expr) -> None: ...
    @overload
    def add_fermionic_mass(
        self, left: Particle, right: Particle, mass: Expr
    ) -> None: ...
    @overload
    def add_fermionic_mass(self, dirac_fermion: Particle, mass: Expr) -> None: ...
    def diagonalize_mass_matrices(self) -> None: ...
    def diagonalize_yukawa(
        self,
        yukawa: str,
        diagonal: Sequence[Expr],
        mixing: Tensor | None = None,
        mixed: Sequence[Particle] = (),
    ) -> None: ...
    def gather_mass(self, particle: str) -> None: ...

    # Symmetry breaking and field rotations
    def birotate_fields(
        self,
        fields1: list[Particle],
        fields2: list[Particle],
        n_mass_less_fields: int = 0,
    ) -> None: ...
    def break_flavor_symmetry(
        self, flavor: str, renaming: object = "default"
    ) -> None: ...
    def break_gauge_symmetry(
        self, group: str, renaming: object = "default"
    ) -> None: ...
    def promote_to_majorana(
        self, weyl_fermion: Particle, new_name: str = ""
    ) -> Particle: ...
    def promote_to_goldstone(self, goldstone: str, gauge_boson: str) -> None: ...
    def refresh(self) -> None: ...
    def collect_terms(self) -> None: ...
    def lagrangian_terms(self, kind: str) -> list[Expr]: ...
    def covariant_derivative(
        self,
        group: str,
        field: Particle,
        mu: Index,
        indices: Iterable[Index] = (),
    ) -> Expr: ...
    @overload
    def rotate_fields(
        self,
        fields: list[Particle],
        *,
        diagonalize_masses: bool = False,
        n_mass_less_fields: int = 0,
    ) -> None: ...
    @overload
    def rotate_fields(
        self,
        fields: list[Particle],
        new_fields: list[Particle],
        rotation: list[list[Expr]],
        diagonalize_masses: bool = False,
        n_mass_less_fields: int = 0,
    ) -> None: ...
    @overload
    def rotate_fields(
        self,
        fields: list[str],
        new_fields: list[str],
        rotation: list[list[Expr]],
        diagonalize_masses: bool = False,
        n_mass_less_fields: int = 0,
    ) -> None: ...

    # Lifecycle: finalize() also refreshes the derived quantities
    def finalize(self) -> None: ...
    def is_finalized(self) -> bool: ...

    # Display
    def __str__(self) -> str: ...
    def __repr__(self) -> str: ...

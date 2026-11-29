"""External legs and particle filters of an amplitude."""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from typing import Any

from pymarty._pymarty import modeling as _modeling
from pymarty.errors import MartyTypeError

ParticleRef = Any


@dataclasses.dataclass(frozen=True)
class Field:
    """A particle, optionally antiparticle or Weyl component, to be inserted.

    Build it with ``anti``, ``left`` or ``right`` rather than directly.
    """

    particle: ParticleRef
    antiparticle: bool = False
    chirality: str = "dirac"


@dataclasses.dataclass(frozen=True)
class Insertion:
    """External leg of an amplitude: a field, incoming or outgoing.

    Build it with ``incoming`` or ``outgoing``.
    """

    field: Field
    incoming: bool


def _as_field(value: object) -> Field:
    if isinstance(value, Field):
        return value
    if isinstance(value, (str, _modeling.Particle)):
        return Field(value)
    raise MartyTypeError(
        "an insertion takes a particle name, a modeling.Particle or a Field, "
        f"not {type(value).__name__}"
    )


def incoming(particle: ParticleRef) -> Insertion:
    """Incoming external leg of a particle.

    >>> from pymarty.calculation import incoming
    >>> incoming("e").incoming
    True
    """
    return Insertion(_as_field(particle), incoming=True)


def outgoing(particle: ParticleRef) -> Insertion:
    """Outgoing external leg of a particle.

    >>> from pymarty.calculation import outgoing
    >>> outgoing("e").incoming
    False
    """
    return Insertion(_as_field(particle), incoming=False)


def anti(particle: ParticleRef) -> Field:
    """Antiparticle of a particle, e.g. the positron for ``anti("e")``.

    >>> from pymarty.calculation import anti
    >>> anti("e").antiparticle
    True
    """
    return Field(particle, antiparticle=True)


def left(particle: ParticleRef) -> Field:
    """Left-handed Weyl component of a fermion.

    >>> from pymarty.calculation import left
    >>> left("e").chirality
    'left'
    """
    return Field(particle, chirality="left")


def right(particle: ParticleRef) -> Field:
    """Right-handed Weyl component of a fermion.

    >>> from pymarty.calculation import right
    >>> right("e").chirality
    'right'
    """
    return Field(particle, chirality="right")


@dataclasses.dataclass(frozen=True)
class ParticleFilter:
    """Filter on the particles of the diagrams or of the interactions.

    ``kind`` is ``"force"`` (diagrams must contain the particles), ``"forbid"``
    (diagrams must not contain them) or ``"disable"`` (interactions with them
    are removed before the diagrams are built).
    """

    kind: str
    particles: tuple[ParticleRef, ...]


def force_particle(*particles: ParticleRef) -> ParticleFilter:
    """Keeps only the diagrams containing all these particles.

    >>> from pymarty.calculation import force_particle
    >>> force_particle("e").kind
    'force'
    """
    return ParticleFilter("force", tuple(particles))


def forbid_particles(*particles: ParticleRef) -> ParticleFilter:
    """Removes the diagrams containing any of these particles.

    >>> from pymarty.calculation import forbid_particles
    >>> forbid_particles("A").kind
    'forbid'
    """
    return ParticleFilter("forbid", tuple(particles))


def disable_particles(*particles: ParticleRef) -> ParticleFilter:
    """Removes the interactions of these particles before the diagrams are built.

    >>> from pymarty.calculation import disable_particles
    >>> disable_particles("A").kind
    'disable'
    """
    return ParticleFilter("disable", tuple(particles))


def _particles_of(filters: Sequence[ParticleFilter], kind: str) -> list[Any]:
    return [
        particle for item in filters if item.kind == kind for particle in item.particles
    ]

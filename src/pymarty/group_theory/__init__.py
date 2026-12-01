"""Group theory: simple gauge groups, irreps and tensor products.

Groups are built with ``SU(n)``, ``SO(n)``, ``Sp(n)``, ``E6()``, ``E7()``,
``E8()``, ``F4()``, ``G2()`` and ``U(1)`` (``U(n)`` only accepts ``n == 1``). Irreps are
labelled by Dynkin labels, or by an exact charge for U(1), and are immutable
and hashable. ``r1 * r2`` is the tensor product, returned as a
``Decomposition``: a read-only mapping from irreps to multiplicities.

Casimirs and Dynkin indices are ``fractions.Fraction`` objects in MARTY's core
normalisation. The Casimir is the core ``getQuadraticCasimir`` value with a
per-algebra root scale: the adjoint Casimir is 1 for SU(N) and 2 for E6, E7 and
E8, so values are not comparable across algebras and differ from the standard
``(lambda, lambda + 2 rho)`` convention. The Dynkin index is
``T(r) = C2(r) dim(r) / dim(G)``. For E8 it matches the core index (``T(248) = 2``).
For SU(N) it does not match the core ``getIndex``: ``T(fundamental of SU(3)) = 1/6``
here, against ``1/2`` in the core. Irreps compare equal when they have the same
algebra (type and rank) and the same highest weight, as in the core, so
``SU(2).fundamental()`` equals the doublet of any SU(2) gauge group.

>>> from pymarty.group_theory import SU
>>> su3 = SU(3)
>>> su3.fundamental() * ~su3.fundamental() == {su3.trivial(): 1, su3.adjoint(): 1}
True
>>> su3.fundamental().dynkin_index
Fraction(1, 6)
"""

from pymarty.group_theory.decomposition import Decomposition
from pymarty.group_theory.group import Group
from pymarty.group_theory.groups import E6, E7, E8, F4, G2, SO, SU, Sp, U
from pymarty.group_theory.irrep import Irrep

__all__ = [
    "Decomposition",
    "E6",
    "E7",
    "E8",
    "F4",
    "G2",
    "Group",
    "Irrep",
    "SO",
    "SU",
    "Sp",
    "U",
]

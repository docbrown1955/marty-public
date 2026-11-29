"""Constructors of the simple gauge groups."""

from pymarty.group_theory.objects import Group


def SU(n: int) -> Group:
    """Special unitary group SU(n), with n >= 2."""
    return Group.su(n)


def SO(n: int) -> Group:
    """Special orthogonal group SO(n), with n >= 4."""
    return Group.so(n)


def Sp(n: int) -> Group:
    """Symplectic group Sp(n), with n the fundamental dimension (even, >= 4)."""
    return Group.sp(n)


def E6() -> Group:
    """Exceptional group E6."""
    return Group.e6()


def E7() -> Group:
    """Exceptional group E7."""
    return Group.e7()


def E8() -> Group:
    """Exceptional group E8."""
    return Group.e8()


def F4() -> Group:
    """Exceptional group F4."""
    return Group.f4()


def G2() -> Group:
    """Exceptional group G2."""
    return Group.g2()


def U(n: int) -> Group:
    """Abelian group U(n). Only U(1) is supported, so n must be 1."""
    return Group.u(n)

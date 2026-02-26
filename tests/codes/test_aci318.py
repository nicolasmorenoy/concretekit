"""Tests for concretekit.codes.aci318."""
from __future__ import annotations

import math

import pytest

from concretekit._units import ureg
from concretekit.codes.aci318 import ACI318
from concretekit.codes.base import CodeBase
from concretekit.core.geometry.section import CrossSection
from concretekit.core.geometry.shapes import Rectangle
from concretekit.core.materials import Concrete, Steel


def _section(fc_mpa=28, fy_mpa=420, b=300, h=500) -> CrossSection:
    return CrossSection(
        geometry=Rectangle(b=b * ureg.mm, h=h * ureg.mm),
        concrete=Concrete(fc=fc_mpa * ureg.MPa),
        steel=Steel(fy=fy_mpa * ureg.MPa),
    )


# ---------------------------------------------------------------------------
# Basic properties
# ---------------------------------------------------------------------------

def test_aci318_is_codebase():
    assert isinstance(ACI318(), CodeBase)


def test_aci318_name():
    assert ACI318().name == "ACI 318-19"


def test_aci318_phi_factors():
    code = ACI318()
    assert code.phi_flexure == pytest.approx(0.90)
    assert code.phi_shear == pytest.approx(0.75)
    assert code.phi_axial_compression == pytest.approx(0.65)
    assert code.phi_axial_tension == pytest.approx(0.90)


# ---------------------------------------------------------------------------
# Reinforcement ratio limits
# ---------------------------------------------------------------------------

def test_aci318_min_rho_beam():
    """fc=28 MPa, fy=420 MPa → max(0.25√28/420, 1.4/420) ≈ 0.00333."""
    code = ACI318()
    sec = _section(fc_mpa=28, fy_mpa=420)
    rho = code.min_reinforcement_ratio(sec)
    expected = max(0.25 * math.sqrt(28) / 420, 1.4 / 420)
    assert rho == pytest.approx(expected, rel=1e-6)


def test_aci318_max_rho_beam():
    """Max rho for beam must be less than the balanced ratio."""
    from concretekit.design.flexure import beta1

    code = ACI318()
    sec = _section(fc_mpa=28, fy_mpa=420)
    rho_max = code.max_reinforcement_ratio(sec)
    b1 = beta1(sec.concrete.fc)
    rho_balanced = 0.85 * b1 * (28 / 420) * (0.003 / (0.003 + 0.002))
    assert rho_max < rho_balanced


def test_aci318_min_rho_column():
    code = ACI318()
    sec = _section()
    sec._member_type = "column"  # type: ignore[attr-defined]
    assert code.min_reinforcement_ratio(sec) == pytest.approx(0.01)


def test_aci318_max_rho_column():
    code = ACI318()
    sec = _section()
    sec._member_type = "column"  # type: ignore[attr-defined]
    assert code.max_reinforcement_ratio(sec) == pytest.approx(0.08)

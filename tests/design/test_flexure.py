"""Tests for concretekit.design.flexure."""
from __future__ import annotations

import math

import pytest

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection
from concretekit.core.geometry.shapes import Rectangle
from concretekit.core.materials import Concrete, Steel
from concretekit.core.rebar import RebarPoint
from concretekit.design.flexure import beta1, check_beam_flexure, design_beam_flexure


def _section(fc_mpa=28, fy_mpa=420, b=300, h=500) -> CrossSection:
    return CrossSection(
        geometry=Rectangle(b=b * ureg.mm, h=h * ureg.mm),
        concrete=Concrete(fc=fc_mpa * ureg.MPa),
        steel=Steel(fy=fy_mpa * ureg.MPa),
    )


PHI = 0.90


# ---------------------------------------------------------------------------
# beta1
# ---------------------------------------------------------------------------

def test_beta1_at_28():
    """fc = 28 MPa → β₁ = 0.85 exactly."""
    assert beta1(28 * ureg.MPa) == pytest.approx(0.85)


def test_beta1_below_28():
    """fc = 21 MPa → still capped at 0.85."""
    assert beta1(21 * ureg.MPa) == pytest.approx(0.85)


def test_beta1_above_28():
    """fc = 35 MPa → 0.85 − 0.05·(35−28)/7 = 0.80."""
    assert beta1(35 * ureg.MPa) == pytest.approx(0.80, rel=1e-6)


def test_beta1_floor():
    """fc = 100 MPa → clamped to floor 0.65."""
    assert beta1(100 * ureg.MPa) == pytest.approx(0.65)


# ---------------------------------------------------------------------------
# design_beam_flexure
# ---------------------------------------------------------------------------

def test_design_beam_flexure_basic():
    """300×500 beam, Mu=200 kN·m → As_required between 1100 and 1600 mm²."""
    sec = _section()
    result = design_beam_flexure(sec, 200 * ureg("kN*m"), PHI)
    As = result.As_required.to("mm**2").magnitude
    assert 1100 < As < 1600


def test_design_beam_flexure_passes():
    """φMn must be ≥ Mu."""
    sec = _section()
    result = design_beam_flexure(sec, 200 * ureg("kN*m"), PHI)
    assert result.passes
    assert result.phi_Mn.to("kN*m").magnitude >= result.Mu.to("kN*m").magnitude


def test_design_beam_flexure_tension_controlled():
    """Lightly loaded beam → εt well above 0.005."""
    sec = _section()
    result = design_beam_flexure(sec, 50 * ureg("kN*m"), PHI)
    assert result.tension_controlled
    assert result.epsilon_t > 0.005


def test_design_beam_flexure_stress_block_geometry():
    """Stress block depth a must be positive and less than d."""
    sec = _section()
    result = design_beam_flexure(sec, 150 * ureg("kN*m"), PHI)
    a_mm = result.a.to("mm").magnitude
    d_mm = (500 - 60)  # default effective depth
    assert 0 < a_mm < d_mm


# ---------------------------------------------------------------------------
# check_beam_flexure
# ---------------------------------------------------------------------------

def _section_with_bars(n=4, diam=20, cover_to_centroid=60) -> CrossSection:
    sec = _section()
    d_mm = 500 - cover_to_centroid
    for i in range(n):
        bar = RebarPoint(
            x=(50 + i * 60) * ureg.mm,
            y=d_mm * ureg.mm,
            diameter=diam * ureg.mm,
        )
        sec.rebar_group.add_bar(bar)
    return sec


def test_check_beam_flexure_returns_result():
    sec = _section_with_bars(n=4, diam=20)
    result = check_beam_flexure(sec, 100 * ureg("kN*m"), PHI)
    As = result.As_required.to("mm**2").magnitude
    expected = 4 * math.pi * 20**2 / 4
    assert As == pytest.approx(expected, rel=1e-5)


def test_check_beam_flexure_adequate_passes():
    """6×20mm bars → φMn should exceed 100 kN·m."""
    sec = _section_with_bars(n=6, diam=20)
    result = check_beam_flexure(sec, 100 * ureg("kN*m"), PHI)
    assert result.passes


def test_check_beam_flexure_insufficient_fails():
    """2×10mm bars → far less than needed for 250 kN·m."""
    sec = _section_with_bars(n=2, diam=10)
    result = check_beam_flexure(sec, 250 * ureg("kN*m"), PHI)
    assert not result.passes


def test_check_beam_flexure_empty_raises():
    sec = _section()
    with pytest.raises(ValueError):
        check_beam_flexure(sec, 100 * ureg("kN*m"), PHI)

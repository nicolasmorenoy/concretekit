"""Tests for concretekit.design.shear."""
from __future__ import annotations

import math

import pytest

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection
from concretekit.core.geometry.shapes import Rectangle
from concretekit.core.materials import Concrete, Steel
from concretekit.design.shear import design_beam_shear


def _section(fc_mpa=28, b=300, h=500) -> CrossSection:
    return CrossSection(
        geometry=Rectangle(b=b * ureg.mm, h=h * ureg.mm),
        concrete=Concrete(fc=fc_mpa * ureg.MPa),
        steel=Steel(fy=420 * ureg.MPa),
    )


PHI = 0.75


def test_design_beam_shear_vc():
    """300×500 beam, fc=28 MPa, d=440 mm (h−60) → Vc = 0.17√28·300·440 N."""
    sec = _section()
    result = design_beam_shear(sec, 50 * ureg.kN, PHI)
    expected_Vc_N = 0.17 * math.sqrt(28) * 300 * 440
    expected_Vc_kN = expected_Vc_N / 1000.0
    assert result.Vc.to("kN").magnitude == pytest.approx(expected_Vc_kN, rel=1e-4)


def test_design_beam_shear_passes_small_vu():
    """Small Vu → φVc ≥ Vu → passes."""
    sec = _section()
    result = design_beam_shear(sec, 10 * ureg.kN, PHI)
    assert result.passes
    assert result.Vs_required.to("kN").magnitude <= 0


def test_design_beam_shear_fails_large_vu():
    """Vu = 1000 kN far exceeds φVc → should not pass."""
    sec = _section()
    result = design_beam_shear(sec, 1000 * ureg.kN, PHI)
    assert not result.passes
    assert result.Vs_required.to("kN").magnitude > 0


def test_design_beam_shear_phi_vn():
    """phi_Vn = phi * Vc (Phase 2: no stirrups sized)."""
    sec = _section()
    result = design_beam_shear(sec, 50 * ureg.kN, PHI)
    assert result.phi_Vn.to("kN").magnitude == pytest.approx(
        PHI * result.Vc.to("kN").magnitude, rel=1e-6
    )

"""Tests for concretekit.design.interaction."""
from __future__ import annotations

import math

import pytest

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection
from concretekit.core.geometry.shapes import Rectangle
from concretekit.core.materials import Concrete, Steel
from concretekit.core.rebar import RebarGroup, RebarPoint
from concretekit.design.axial import max_axial_strength, nominal_axial_capacity
from concretekit.design.interaction import (
    build_interaction_curve,
    check_column,
    design_column,
    phi_factor,
)

PHI_C = 0.65
PHI_T = 0.90


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _section(fc_mpa=28, fy_mpa=420, b=400, h=400) -> CrossSection:
    return CrossSection(
        geometry=Rectangle(b=b * ureg.mm, h=h * ureg.mm),
        concrete=Concrete(fc=fc_mpa * ureg.MPa),
        steel=Steel(fy=fy_mpa * ureg.MPa),
    )


def _add_symmetric_bars(sec: CrossSection, n: int, diam_mm: float, cover_mm: float) -> CrossSection:
    """Add n bars at top and n bars at bottom symmetrically."""
    bounds = sec.geometry.polygon.bounds
    b = bounds[2] - bounds[0]
    h = bounds[3] - bounds[1]
    y_bot = cover_mm
    y_top = h - cover_mm
    x_mid = b / 2.0

    for _ in range(n):
        sec.rebar_group.add_bar(RebarPoint(
            x=x_mid * ureg.mm,
            y=y_bot * ureg.mm,
            diameter=diam_mm * ureg.mm,
        ))
        sec.rebar_group.add_bar(RebarPoint(
            x=x_mid * ureg.mm,
            y=y_top * ureg.mm,
            diameter=diam_mm * ureg.mm,
        ))
    return sec


# ---------------------------------------------------------------------------
# phi_factor tests
# ---------------------------------------------------------------------------

class TestPhiFactor:
    def test_compression_controlled(self):
        """εt ≤ 0.002 → phi = phi_c."""
        assert phi_factor(0.001, PHI_C, PHI_T) == pytest.approx(PHI_C)
        assert phi_factor(0.002, PHI_C, PHI_T) == pytest.approx(PHI_C)
        assert phi_factor(-0.001, PHI_C, PHI_T) == pytest.approx(PHI_C)

    def test_tension_controlled(self):
        """εt ≥ 0.005 → phi = phi_t."""
        assert phi_factor(0.005, PHI_C, PHI_T) == pytest.approx(PHI_T)
        assert phi_factor(0.006, PHI_C, PHI_T) == pytest.approx(PHI_T)
        assert phi_factor(0.010, PHI_C, PHI_T) == pytest.approx(PHI_T)

    def test_transition(self):
        """εt = 0.0035 → phi = 0.65 + (0.0035−0.002)/0.003 × 0.25."""
        eps_t = 0.0035
        expected = PHI_C + (PHI_T - PHI_C) * (eps_t - 0.002) / 0.003
        assert phi_factor(eps_t, PHI_C, PHI_T) == pytest.approx(expected, rel=1e-6)

    def test_monotone(self):
        """phi must be non-decreasing with εt."""
        eps_values = [-0.001, 0.0, 0.001, 0.002, 0.0035, 0.005, 0.008]
        phis = [phi_factor(e, PHI_C, PHI_T) for e in eps_values]
        for i in range(len(phis) - 1):
            assert phis[i] <= phis[i + 1] + 1e-12


# ---------------------------------------------------------------------------
# build_interaction_curve tests
# ---------------------------------------------------------------------------

class TestBuildInteractionCurve:
    def _reinforced_section(self) -> CrossSection:
        sec = _section()
        return _add_symmetric_bars(sec, n=2, diam_mm=20, cover_mm=60)

    def test_n_points(self):
        """Returned list has n_points + 1 entries (plus pure-tension point)."""
        sec = self._reinforced_section()
        curve = build_interaction_curve(sec, PHI_C, PHI_T, n_points=40)
        assert len(curve) == 41  # 40 sweep + 1 pure-tension

    def test_default_n_points(self):
        sec = self._reinforced_section()
        curve = build_interaction_curve(sec, PHI_C, PHI_T)
        assert len(curve) == 51  # 50 sweep + 1 pure-tension

    def test_pure_compression_point(self):
        """First point should have Pn ≈ Pn_max and the smallest Mn among capped points."""
        sec = self._reinforced_section()
        curve = build_interaction_curve(sec, PHI_C, PHI_T)
        first = curve[0]
        Pn_max_kN = max_axial_strength(sec).to("kN").magnitude
        # First point is the pure-compression cap: Pn ≈ Pn_max
        assert first.Pn.to("kN").magnitude == pytest.approx(Pn_max_kN, rel=0.02)
        # Among all capped-Pn points, secondary sort puts the smallest Mn first.
        # At the pure-compression limit (very large c), symmetric bars cancel → Mn ≈ 0.
        Mn_vals_capped = [
            pt.Mn.to("kN*m").magnitude
            for pt in curve
            if abs(pt.Pn.to("kN").magnitude - Pn_max_kN) < 1.0
        ]
        assert first.Mn.to("kN*m").magnitude == pytest.approx(min(Mn_vals_capped), rel=0.01)
        assert first.Mn.to("kN*m").magnitude < 1.0   # near-zero moment at pure compression

    def test_pure_tension_point(self):
        """Last point: Pn = −As·fy, Mn = 0."""
        sec = self._reinforced_section()
        curve = build_interaction_curve(sec, PHI_C, PHI_T)
        last = curve[-1]
        As_total = sec.rebar_group.total_area.to("mm**2").magnitude
        fy = 420.0
        expected_Pn_kN = -(As_total * fy) / 1_000.0
        assert last.Pn.to("kN").magnitude == pytest.approx(expected_Pn_kN, rel=1e-6)
        assert last.Mn.to("kN*m").magnitude == pytest.approx(0.0, abs=1e-6)

    def test_sorted_compression_to_tension(self):
        """Curve must be sorted from maximum Pn to minimum Pn."""
        sec = self._reinforced_section()
        curve = build_interaction_curve(sec, PHI_C, PHI_T)
        Pn_vals = [pt.Pn.to("kN").magnitude for pt in curve]
        assert Pn_vals == sorted(Pn_vals, reverse=True)

    def test_balanced_point_exists(self):
        """At the balanced point Pn > 0 and Mn is near its maximum."""
        sec = self._reinforced_section()
        curve = build_interaction_curve(sec, PHI_C, PHI_T, n_points=100)
        # Balanced point: Pn > 0, Mn > 0
        interior = [pt for pt in curve if pt.Pn.to("kN").magnitude > 0]
        Mn_vals = [pt.Mn.to("kN*m").magnitude for pt in interior]
        assert max(Mn_vals) > 50.0   # should have notable moment capacity

    def test_phi_Pn_Mn_consistent(self):
        """φ·Pn = phi × Pn and φ·Mn = phi × Mn for all points."""
        sec = self._reinforced_section()
        curve = build_interaction_curve(sec, PHI_C, PHI_T)
        for pt in curve:
            Pn_kN = pt.Pn.to("kN").magnitude
            Mn_kNm = pt.Mn.to("kN*m").magnitude
            assert pt.phi_Pn.to("kN").magnitude == pytest.approx(pt.phi * Pn_kN, rel=1e-6)
            assert pt.phi_Mn.to("kN*m").magnitude == pytest.approx(pt.phi * Mn_kNm, rel=1e-6)


# ---------------------------------------------------------------------------
# check_column tests
# ---------------------------------------------------------------------------

class TestCheckColumn:
    def _reinforced_section(self, b=400, h=400, n=3, diam_mm=25, cover_mm=60) -> CrossSection:
        sec = _section(b=b, h=h)
        return _add_symmetric_bars(sec, n=n, diam_mm=diam_mm, cover_mm=cover_mm)

    def test_passes_small_demand(self):
        """Small (Pu, Mu) well inside the curve → passes."""
        sec = self._reinforced_section()
        result = check_column(
            sec,
            Pu=200.0 * ureg.kN,
            Mu=50.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
        )
        assert result.passes is True
        assert result.DCR < 1.0

    def test_fails_excessive_axial(self):
        """Pu > φ·Pn_max → outside curve, should fail."""
        sec = self._reinforced_section()
        Pn_max_kN = max_axial_strength(sec).to("kN").magnitude
        Pu_excessive = (Pn_max_kN * 1.2) * ureg.kN   # 20% above capacity
        result = check_column(
            sec,
            Pu=Pu_excessive,
            Mu=0.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
        )
        assert result.passes is False

    def test_dcr_positive(self):
        sec = self._reinforced_section()
        result = check_column(
            sec,
            Pu=500.0 * ureg.kN,
            Mu=100.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
        )
        assert result.DCR >= 0.0

    def test_result_has_curve(self):
        sec = self._reinforced_section()
        result = check_column(
            sec,
            Pu=300.0 * ureg.kN,
            Mu=80.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
        )
        assert len(result.curve) > 0

    def test_mu_pu_stored(self):
        sec = self._reinforced_section()
        result = check_column(
            sec,
            Pu=600.0 * ureg.kN,
            Mu=120.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
        )
        assert result.Pu.to("kN").magnitude == pytest.approx(600.0, rel=1e-6)
        assert result.Mu.to("kN*m").magnitude == pytest.approx(120.0, rel=1e-6)

    def test_pure_tension_fails(self):
        """Demand in tension (Pu < 0 beyond capacity) → fails."""
        sec = self._reinforced_section()
        As_total = sec.rebar_group.total_area.to("mm**2").magnitude
        fy = 420.0
        Pu_max_tension = -(As_total * fy * 1.5) / 1_000.0   # 50% beyond pure tension
        result = check_column(
            sec,
            Pu=Pu_max_tension * ureg.kN,
            Mu=0.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
        )
        assert result.passes is False


# ---------------------------------------------------------------------------
# design_column tests
# ---------------------------------------------------------------------------

class TestDesignColumn:
    def _bare_section(self, b=400, h=400) -> CrossSection:
        return _section(b=b, h=h)

    def test_rho_in_range(self):
        """Designed ρ must be within [ρ_min, ρ_max]."""
        sec = self._bare_section()
        result = design_column(
            sec,
            Pu=1000.0 * ureg.kN,
            Mu=150.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
            cover=60.0 * ureg.mm,
        )
        assert 0.01 <= result.rho <= 0.08

    def test_check_passes(self):
        """Final check on the designed section must pass."""
        sec = self._bare_section()
        result = design_column(
            sec,
            Pu=800.0 * ureg.kN,
            Mu=100.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
            cover=60.0 * ureg.mm,
        )
        assert result.check.passes is True

    def test_as_required_positive(self):
        sec = self._bare_section()
        result = design_column(
            sec,
            Pu=500.0 * ureg.kN,
            Mu=80.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
            cover=60.0 * ureg.mm,
        )
        assert result.As_required.to("mm**2").magnitude > 0

    def test_larger_demand_larger_rho(self):
        """A bigger moment demand should yield a higher (or equal) ρ."""
        sec = self._bare_section()
        res_small = design_column(
            sec,
            Pu=400.0 * ureg.kN,
            Mu=60.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
            cover=60.0 * ureg.mm,
        )
        res_large = design_column(
            sec,
            Pu=400.0 * ureg.kN,
            Mu=200.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
            cover=60.0 * ureg.mm,
        )
        assert res_large.rho >= res_small.rho

    def test_n_bars_each_face(self):
        """n_bars_each_face should be 2 (synthetic layout)."""
        sec = self._bare_section()
        result = design_column(
            sec,
            Pu=600.0 * ureg.kN,
            Mu=90.0 * ureg("kN*m"),
            phi_compression=PHI_C,
            phi_tension=PHI_T,
            cover=60.0 * ureg.mm,
        )
        assert result.n_bars_each_face == 2

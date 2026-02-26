"""Integration tests for ACI 318-19 column design/check via Element API."""
from __future__ import annotations

import pytest

from concretekit._units import ureg
from concretekit.codes.aci318 import ACI318
from concretekit.core.demands import DemandEnvelope, SectionDemand
from concretekit.core.element import Element
from concretekit.core.geometry.section import CrossSection
from concretekit.core.geometry.shapes import Rectangle
from concretekit.core.materials import Concrete, Steel
from concretekit.core.rebar import RebarGroup, RebarPoint
from concretekit.design.results import ColumnCheckResult, ColumnDesignResult


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

def _section(fc_mpa=28, fy_mpa=420, b=400, h=400) -> CrossSection:
    return CrossSection(
        geometry=Rectangle(b=b * ureg.mm, h=h * ureg.mm),
        concrete=Concrete(fc=fc_mpa * ureg.MPa),
        steel=Steel(fy=fy_mpa * ureg.MPa),
    )


def _rebar_group(b=400, h=400, diam_mm=20, cover_mm=60, n_per_face=3) -> RebarGroup:
    rg = RebarGroup()
    y_bot = cover_mm
    y_top = h - cover_mm
    x_mid = b / 2.0
    for _ in range(n_per_face):
        rg.add_bar(RebarPoint(x=x_mid * ureg.mm, y=y_bot * ureg.mm, diameter=diam_mm * ureg.mm))
        rg.add_bar(RebarPoint(x=x_mid * ureg.mm, y=y_top * ureg.mm, diameter=diam_mm * ureg.mm))
    return rg


def _envelope_with_column_demands() -> DemandEnvelope:
    """Two load combos: one high-moment, one high-axial."""
    env = DemandEnvelope(station=0.0 * ureg.m)
    env.add(SectionDemand(
        station=0.0 * ureg.m,
        combo="UDConS1",
        P=-1800.0 * ureg.kN,        # compression (ETABS sign: negative)
        M3=120.0 * ureg("kN*m"),
        V2=80.0 * ureg.kN,
    ))
    env.add(SectionDemand(
        station=0.0 * ureg.m,
        combo="UDConS2",
        P=-500.0 * ureg.kN,
        M3=200.0 * ureg("kN*m"),    # governs |M3|
        V2=50.0 * ureg.kN,
    ))
    return env


# ---------------------------------------------------------------------------
# Direct code-level tests
# ---------------------------------------------------------------------------

class TestACI318CheckColumn:
    def test_returns_column_check_result(self):
        sec = _section()
        rg = _rebar_group()
        env = _envelope_with_column_demands()
        result = ACI318().check_column(sec, rg, env)
        assert isinstance(result, ColumnCheckResult)

    def test_dcr_is_finite(self):
        sec = _section()
        rg = _rebar_group()
        env = _envelope_with_column_demands()
        result = ACI318().check_column(sec, rg, env)
        assert result.DCR < float("inf")

    def test_curve_populated(self):
        sec = _section()
        rg = _rebar_group()
        env = _envelope_with_column_demands()
        result = ACI318().check_column(sec, rg, env)
        assert len(result.curve) > 0

    def test_passes_is_bool(self):
        sec = _section()
        rg = _rebar_group()
        env = _envelope_with_column_demands()
        result = ACI318().check_column(sec, rg, env)
        assert isinstance(result.passes, bool)

    def test_governing_demand_is_max_abs_M3(self):
        """The check should use the combo with max |M3| (UDConS2, Mu=200 kN·m)."""
        sec = _section()
        rg = _rebar_group()
        env = _envelope_with_column_demands()
        result = ACI318().check_column(sec, rg, env)
        assert result.Mu.to("kN*m").magnitude == pytest.approx(200.0, rel=1e-6)


class TestACI318DesignColumn:
    def test_returns_column_design_result(self):
        sec = _section()
        env = _envelope_with_column_demands()
        result = ACI318().design_column(sec, env)
        assert isinstance(result, ColumnDesignResult)

    def test_rho_in_valid_range(self):
        sec = _section()
        env = _envelope_with_column_demands()
        result = ACI318().design_column(sec, env)
        assert 0.01 <= result.rho <= 0.08

    def test_check_passes_after_design(self):
        sec = _section()
        env = _envelope_with_column_demands()
        result = ACI318().design_column(sec, env)
        assert result.check.passes is True

    def test_custom_cover(self):
        sec = _section()
        env = _envelope_with_column_demands()
        result = ACI318().design_column(sec, env, cover=50.0 * ureg.mm)
        assert isinstance(result, ColumnDesignResult)
        assert result.check.passes is True


# ---------------------------------------------------------------------------
# Full Element.check() integration
# ---------------------------------------------------------------------------

class TestElementCheckColumn:
    def _column_element(self) -> Element:
        sec = _section()
        sec.add_rebar_group(diameter=20 * ureg.mm, nx=3, ny=3, cover=60 * ureg.mm)
        col = Element("C2", "Story4", sec, "column", 3.0 * ureg.m)
        col.load_demands(_envelope_with_column_demands())
        col.set_code(ACI318())
        return col

    def test_check_returns_column_check_result(self):
        col = self._column_element()
        result = col.check(col.section.rebar_group)
        assert isinstance(result, ColumnCheckResult)

    def test_check_has_curve(self):
        col = self._column_element()
        result = col.check(col.section.rebar_group)
        assert len(result.curve) > 0

    def test_check_passes_is_bool(self):
        col = self._column_element()
        result = col.check(col.section.rebar_group)
        assert isinstance(result.passes, bool)

    def test_check_no_code_raises(self):
        sec = _section()
        col = Element("C2", "Story4", sec, "column", 3.0 * ureg.m)
        col.load_demands(_envelope_with_column_demands())
        with pytest.raises(ValueError, match="No design code"):
            col.check(sec.rebar_group)

    def test_check_no_demands_raises(self):
        sec = _section()
        sec.add_rebar_group(diameter=20 * ureg.mm, nx=3, ny=3, cover=60 * ureg.mm)
        col = Element("C2", "Story4", sec, "column", 3.0 * ureg.m)
        col.set_code(ACI318())
        with pytest.raises(ValueError):
            col.check(sec.rebar_group)


# ---------------------------------------------------------------------------
# Full Element.design() integration
# ---------------------------------------------------------------------------

class TestElementDesignColumn:
    def _bare_column_element(self) -> Element:
        sec = _section()
        col = Element("C2", "Story4", sec, "column", 3.0 * ureg.m)
        col.load_demands(_envelope_with_column_demands())
        col.set_code(ACI318())
        return col

    def test_design_returns_column_design_result(self):
        col = self._bare_column_element()
        result = col.design()
        assert isinstance(result, ColumnDesignResult)

    def test_design_rho_valid(self):
        col = self._bare_column_element()
        result = col.design()
        assert 0.01 <= result.rho <= 0.08

    def test_design_check_passes(self):
        col = self._bare_column_element()
        result = col.design()
        assert result.check.passes is True

    def test_design_no_code_raises(self):
        sec = _section()
        col = Element("C2", "Story4", sec, "column", 3.0 * ureg.m)
        col.load_demands(_envelope_with_column_demands())
        with pytest.raises(ValueError, match="No design code"):
            col.design()

    def test_design_no_demands_raises(self):
        sec = _section()
        col = Element("C2", "Story4", sec, "column", 3.0 * ureg.m)
        col.set_code(ACI318())
        with pytest.raises(ValueError):
            col.design()

    def test_design_and_check_consistent(self):
        """Design then check with the designed rebar → should still pass."""
        col = self._bare_column_element()
        design = col.design()
        # The built-in check inside the design result should pass
        assert design.check.passes is True
        assert design.check.DCR <= 1.0

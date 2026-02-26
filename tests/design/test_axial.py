"""Tests for concretekit.design.axial."""
from __future__ import annotations

import math

import pytest

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection
from concretekit.core.geometry.shapes import Rectangle
from concretekit.core.materials import Concrete, Steel
from concretekit.core.rebar import RebarGroup, RebarPoint
from concretekit.design.axial import max_axial_strength, nominal_axial_capacity, phi_Pn_max


def _section_no_rebar(fc_mpa=28, fy_mpa=420, b=300, h=500) -> CrossSection:
    return CrossSection(
        geometry=Rectangle(b=b * ureg.mm, h=h * ureg.mm),
        concrete=Concrete(fc=fc_mpa * ureg.MPa),
        steel=Steel(fy=fy_mpa * ureg.MPa),
    )


def _section_with_rebar(fc_mpa=28, fy_mpa=420, b=300, h=500, n_bars=4, diam_mm=20) -> CrossSection:
    sec = _section_no_rebar(fc_mpa, fy_mpa, b, h)
    # Add 4 bars at corners
    for x, y in [(60, 60), (240, 60), (60, 440), (240, 440)]:
        sec.rebar_group.add_bar(
            RebarPoint(x=x * ureg.mm, y=y * ureg.mm, diameter=diam_mm * ureg.mm)
        )
    return sec


class TestNominalAxialCapacity:
    def test_no_rebar(self):
        """Po = 0.85·28·(300·500) = 0.85·28·150000 = 3 570 000 N = 3570 kN."""
        sec = _section_no_rebar(fc_mpa=28, fy_mpa=420, b=300, h=500)
        expected_kN = 0.85 * 28 * 300 * 500 / 1_000.0
        Po = nominal_axial_capacity(sec)
        assert Po.to("kN").magnitude == pytest.approx(expected_kN, rel=1e-6)

    def test_with_rebar(self):
        """4×Φ20 bars → As = 4·π·20²/4 = 1256.6 mm².
        Po = 0.85·28·(150000−1256.6) + 1256.6·420.
        """
        sec = _section_with_rebar(fc_mpa=28, fy_mpa=420, b=300, h=500, n_bars=4, diam_mm=20)
        Ag = 300 * 500
        As = 4 * math.pi * 20**2 / 4
        expected_N = 0.85 * 28 * (Ag - As) + As * 420
        expected_kN = expected_N / 1_000.0
        Po = nominal_axial_capacity(sec)
        assert Po.to("kN").magnitude == pytest.approx(expected_kN, rel=1e-4)

    def test_units_kN(self):
        sec = _section_no_rebar()
        Po = nominal_axial_capacity(sec)
        assert str(Po.units) in ("kilonewton", "kN")


class TestMaxAxialStrength:
    def test_tied_column(self):
        """Pn_max = 0.80·Po for tied column."""
        sec = _section_no_rebar()
        Po = nominal_axial_capacity(sec)
        Pn_max = max_axial_strength(sec, spiral=False)
        assert Pn_max.to("kN").magnitude == pytest.approx(0.80 * Po.to("kN").magnitude, rel=1e-6)

    def test_spiral_column(self):
        """Pn_max = 0.85·Po for spiral column."""
        sec = _section_no_rebar()
        Po = nominal_axial_capacity(sec)
        Pn_max = max_axial_strength(sec, spiral=True)
        assert Pn_max.to("kN").magnitude == pytest.approx(0.85 * Po.to("kN").magnitude, rel=1e-6)

    def test_spiral_greater_than_tied(self):
        sec = _section_no_rebar()
        assert max_axial_strength(sec, spiral=True) > max_axial_strength(sec, spiral=False)


class TestPhiPnMax:
    def test_phi_065(self):
        """φ·Pn_max (tied) = 0.65·0.80·Po."""
        sec = _section_no_rebar()
        Po = nominal_axial_capacity(sec)
        result = phi_Pn_max(sec, phi=0.65, spiral=False)
        expected_kN = 0.65 * 0.80 * Po.to("kN").magnitude
        assert result.to("kN").magnitude == pytest.approx(expected_kN, rel=1e-6)

    def test_phi_pn_less_than_pn_max(self):
        sec = _section_no_rebar()
        Pn_max = max_axial_strength(sec)
        phi_Pn = phi_Pn_max(sec, phi=0.65)
        assert phi_Pn < Pn_max

"""Tests for concretekit.core.geometry.section."""
from __future__ import annotations

import math

import pytest

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection
from concretekit.core.geometry.shapes import Rectangle
from concretekit.core.materials import Concrete, Steel


def _make_section(b=300, h=500) -> CrossSection:
    return CrossSection(
        geometry=Rectangle(b=b * ureg.mm, h=h * ureg.mm),
        concrete=Concrete(fc=28 * ureg.MPa),
        steel=Steel(fy=420 * ureg.MPa),
    )


# ---------------------------------------------------------------------------
# Area properties
# ---------------------------------------------------------------------------

def test_cross_section_gross_area():
    sec = _make_section(300, 500)
    assert sec.gross_area.to("mm**2").magnitude == pytest.approx(300 * 500)


def test_cross_section_net_area_no_rebar():
    sec = _make_section(300, 500)
    assert sec.net_area.to("mm**2").magnitude == pytest.approx(300 * 500)


def test_cross_section_net_area_with_rebar():
    sec = _make_section(300, 500)
    # Add a single 20mm bar
    from concretekit.core.rebar import RebarPoint
    bar = RebarPoint(x=150 * ureg.mm, y=50 * ureg.mm, diameter=20 * ureg.mm)
    sec.rebar_group.add_bar(bar)
    bar_area = math.pi * 20**2 / 4
    assert sec.net_area.to("mm**2").magnitude == pytest.approx(300 * 500 - bar_area, rel=1e-5)


# ---------------------------------------------------------------------------
# add_rebar_layer
# ---------------------------------------------------------------------------

def test_add_rebar_layer_count():
    sec = _make_section()
    sec.add_rebar_layer(
        diameter=16 * ureg.mm,
        n=3,
        y=50 * ureg.mm,
        x_start=50 * ureg.mm,
        x_end=250 * ureg.mm,
    )
    assert sec.rebar_group.n_bars == 3


# ---------------------------------------------------------------------------
# add_rebar_group
# ---------------------------------------------------------------------------

def test_add_rebar_group_count_nx3_ny4():
    """Perimeter cage with nx=3, ny=4 → 2*(3+4-2) = 10 bars."""
    sec = _make_section(300, 500)
    sec.add_rebar_group(diameter=20 * ureg.mm, nx=3, ny=4, cover=40 * ureg.mm)
    assert sec.rebar_group.n_bars == 2 * (3 + 4 - 2)

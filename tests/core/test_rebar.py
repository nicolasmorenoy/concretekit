"""Tests for concretekit.core.rebar."""
from __future__ import annotations

import math

import pytest

from concretekit._units import ureg
from concretekit.core.rebar import BarTable, RebarGroup, RebarLayer, RebarPoint


# ---------------------------------------------------------------------------
# RebarPoint
# ---------------------------------------------------------------------------

def test_rebar_point_area():
    bar = RebarPoint(x=0 * ureg.mm, y=0 * ureg.mm, diameter=20 * ureg.mm)
    expected = math.pi * 20**2 / 4
    assert abs(bar.area.to("mm**2").magnitude - expected) < 0.01


# ---------------------------------------------------------------------------
# RebarLayer
# ---------------------------------------------------------------------------

def test_rebar_layer_to_points_count():
    layer = RebarLayer(
        diameter=16 * ureg.mm,
        n=5,
        y=50 * ureg.mm,
        x_start=50 * ureg.mm,
        x_end=250 * ureg.mm,
    )
    pts = layer.to_points()
    assert len(pts) == 5


def test_rebar_layer_n1_midpoint():
    layer = RebarLayer(
        diameter=16 * ureg.mm,
        n=1,
        y=50 * ureg.mm,
        x_start=100 * ureg.mm,
        x_end=300 * ureg.mm,
    )
    pts = layer.to_points()
    assert len(pts) == 1
    assert abs(pts[0].x.to("mm").magnitude - 200.0) < 1e-9


def test_rebar_layer_n2_at_endpoints():
    layer = RebarLayer(
        diameter=16 * ureg.mm,
        n=2,
        y=50 * ureg.mm,
        x_start=50 * ureg.mm,
        x_end=350 * ureg.mm,
    )
    pts = layer.to_points()
    assert len(pts) == 2
    assert abs(pts[0].x.to("mm").magnitude - 50.0) < 1e-9
    assert abs(pts[1].x.to("mm").magnitude - 350.0) < 1e-9


# ---------------------------------------------------------------------------
# RebarGroup
# ---------------------------------------------------------------------------

def test_rebar_group_empty_area():
    group = RebarGroup()
    assert group.total_area.to("mm**2").magnitude == 0.0


def test_rebar_group_total_area():
    group = RebarGroup()
    group.add_bar(RebarPoint(x=0 * ureg.mm, y=0 * ureg.mm, diameter=20 * ureg.mm))
    group.add_bar(RebarPoint(x=100 * ureg.mm, y=0 * ureg.mm, diameter=20 * ureg.mm))
    expected = 2 * math.pi * 20**2 / 4
    assert abs(group.total_area.to("mm**2").magnitude - expected) < 0.01


def test_rebar_group_centroid_symmetric():
    """Symmetric cage → centroid at section centre."""
    group = RebarGroup()
    # 4 bars at corners of a 300×500 section with 40mm cover
    positions = [(40, 40), (260, 40), (40, 460), (260, 460)]
    for x, y in positions:
        group.add_bar(
            RebarPoint(x=x * ureg.mm, y=y * ureg.mm, diameter=20 * ureg.mm)
        )
    cx, cy = group.centroid
    assert abs(cx.to("mm").magnitude - 150.0) < 1e-9
    assert abs(cy.to("mm").magnitude - 250.0) < 1e-9


# ---------------------------------------------------------------------------
# BarTable
# ---------------------------------------------------------------------------

def test_bar_table_area():
    area = BarTable.area(25 * ureg.mm)
    expected = math.pi * 25**2 / 4
    assert abs(area.to("mm**2").magnitude - expected) < 0.01


def test_bar_table_select_bars():
    required = 2000 * ureg.mm**2
    n, provided = BarTable.select_bars(required, 25 * ureg.mm)
    bar_area = math.pi * 25**2 / 4
    assert n == math.ceil(2000 / bar_area)
    assert provided.to("mm**2").magnitude == pytest.approx(n * bar_area, rel=1e-6)


def test_bar_table_imperial():
    d = BarTable.imperial_diameter("#5")
    assert abs(d.to("mm").magnitude - 15.875) < 1e-9


def test_bar_table_imperial_unknown_raises():
    with pytest.raises(KeyError):
        BarTable.imperial_diameter("#99")

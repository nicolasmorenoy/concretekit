"""Tests for concretekit.core.geometry.shapes."""
import math

import pytest

from concretekit._units import ureg
from concretekit.core.geometry.shapes import Circle, Polygon, Rectangle, TSection


mm = ureg.mm
mm2 = ureg.mm**2
mm4 = ureg.mm**4


# ---------------------------------------------------------------------------
# Rectangle
# ---------------------------------------------------------------------------

class TestRectangle:
    def setup_method(self):
        self.rect = Rectangle(b=300 * mm, h=500 * mm)

    def test_area(self):
        """300 × 500 = 150 000 mm²."""
        assert self.rect.area.to("mm**2").magnitude == pytest.approx(150_000.0, rel=1e-9)

    def test_centroid(self):
        """Centroid at (150, 250) mm."""
        cx, cy = self.rect.centroid
        assert cx.to("mm").magnitude == pytest.approx(150.0, rel=1e-9)
        assert cy.to("mm").magnitude == pytest.approx(250.0, rel=1e-9)

    def test_Ixx(self):
        """Ixx = b*h³/12 = 300*500³/12 = 3 125 000 000 mm⁴."""
        expected = 300 * 500**3 / 12
        assert self.rect.Ixx.to("mm**4").magnitude == pytest.approx(expected, rel=1e-6)

    def test_Iyy(self):
        """Iyy = h*b³/12 = 500*300³/12 = 1 125 000 000 mm⁴."""
        expected = 500 * 300**3 / 12
        assert self.rect.Iyy.to("mm**4").magnitude == pytest.approx(expected, rel=1e-6)

    def test_Ixy_is_zero(self):
        """Rectangle is doubly symmetric → Ixy = 0."""
        assert self.rect.Ixy.to("mm**4").magnitude == pytest.approx(0.0, abs=1e-3)

    def test_area_units(self):
        assert self.rect.area.dimensionality == mm2.dimensionality

    def test_Ixx_units(self):
        assert self.rect.Ixx.dimensionality == mm4.dimensionality


# ---------------------------------------------------------------------------
# TSection
# ---------------------------------------------------------------------------

class TestTSection:
    def setup_method(self):
        # Web: 200×400, Flange: 600×100
        self.ts = TSection(bw=200 * mm, hw=400 * mm, bf=600 * mm, tf=100 * mm)

    def test_area(self):
        """Area = web + flange = 200*400 + 600*100 = 140 000 mm²."""
        expected = 200 * 400 + 600 * 100
        assert self.ts.area.to("mm**2").magnitude == pytest.approx(expected, rel=1e-6)

    def test_centroid_above_midpoint(self):
        """For a wide flange, centroid ȳ should be above hw/2 (flange pulls it up)."""
        _, cy = self.ts.centroid
        hw_half = 200.0  # hw/2 = 200mm
        assert cy.to("mm").magnitude > hw_half

    def test_centroid_x_symmetric(self):
        """T-section is symmetric about x = bf/2 = 300 mm."""
        cx, _ = self.ts.centroid
        assert cx.to("mm").magnitude == pytest.approx(300.0, rel=1e-6)

    def test_bf_less_than_bw_raises(self):
        with pytest.raises(ValueError):
            TSection(bw=300 * mm, hw=400 * mm, bf=200 * mm, tf=100 * mm)

    def test_Ixx_units(self):
        assert self.ts.Ixx.dimensionality == mm4.dimensionality


# ---------------------------------------------------------------------------
# Circle
# ---------------------------------------------------------------------------

class TestCircle:
    def setup_method(self):
        self.c = Circle(diameter=400 * mm)

    def test_area_approx(self):
        """Area ≈ π*d²/4 within 0.1%."""
        expected = math.pi * 400**2 / 4
        assert self.c.area.to("mm**2").magnitude == pytest.approx(expected, rel=1e-3)

    def test_centroid_at_origin(self):
        """Circle centred at origin → centroid ≈ (0, 0)."""
        cx, cy = self.c.centroid
        assert cx.to("mm").magnitude == pytest.approx(0.0, abs=1e-3)
        assert cy.to("mm").magnitude == pytest.approx(0.0, abs=1e-3)

    def test_Ixx_approx(self):
        """Ixx = π*d⁴/64 within 0.1%."""
        expected = math.pi * 400**4 / 64
        assert self.c.Ixx.to("mm**4").magnitude == pytest.approx(expected, rel=1e-3)


# ---------------------------------------------------------------------------
# Polygon
# ---------------------------------------------------------------------------

class TestPolygon:
    def test_triangle_area(self):
        """Right triangle with legs 300 and 400 → area = 60 000 mm²."""
        verts = [
            (0 * mm, 0 * mm),
            (300 * mm, 0 * mm),
            (0 * mm, 400 * mm),
        ]
        p = Polygon(vertices=verts)
        assert p.area.to("mm**2").magnitude == pytest.approx(0.5 * 300 * 400, rel=1e-6)

    def test_rectangle_via_polygon_Ixx(self):
        """Polygon matching 300×500 rectangle should give same Ixx as Rectangle."""
        verts = [
            (0 * mm, 0 * mm),
            (300 * mm, 0 * mm),
            (300 * mm, 500 * mm),
            (0 * mm, 500 * mm),
        ]
        poly = Polygon(vertices=verts)
        rect = Rectangle(b=300 * mm, h=500 * mm)
        assert poly.Ixx.to("mm**4").magnitude == pytest.approx(
            rect.Ixx.to("mm**4").magnitude, rel=1e-6
        )

    def test_rectangle_via_polygon_area(self):
        """Polygon matching 300×500 rectangle should give same area as Rectangle."""
        verts = [
            (0 * mm, 0 * mm),
            (300 * mm, 0 * mm),
            (300 * mm, 500 * mm),
            (0 * mm, 500 * mm),
        ]
        poly = Polygon(vertices=verts)
        rect = Rectangle(b=300 * mm, h=500 * mm)
        assert poly.area.to("mm**2").magnitude == pytest.approx(
            rect.area.to("mm**2").magnitude, rel=1e-6
        )

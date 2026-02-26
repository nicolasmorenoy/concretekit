"""Concrete cross-section shape primitives.

All shapes expose:
- ``polygon``  : shapely Polygon (coordinates in mm, no units)
- ``area``     : pint Quantity [mm²]
- ``centroid`` : tuple[pint.Quantity, pint.Quantity]  (x̄, ȳ) [mm]
- ``Ixx``      : pint Quantity [mm⁴] — second moment about centroidal x-axis
- ``Iyy``      : pint Quantity [mm⁴] — second moment about centroidal y-axis
- ``Ixy``      : pint Quantity [mm⁴] — product of inertia about centroidal axes

Second moments are computed via Green's theorem (shoelace variant), then
transferred to centroidal axes via the parallel-axis theorem.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Sequence

import numpy as np
import pint
import shapely.geometry as sg

from concretekit._units import ureg


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _ixx_global(coords: np.ndarray) -> float:
    """Second moment of area about global x-axis using Green's theorem.

    Parameters
    ----------
    coords : np.ndarray, shape (n, 2)
        Polygon vertices in order (closed or unclosed).

    Returns
    -------
    float
        Ixx_global [length⁴] — same units as coords.
    """
    xs = coords[:, 0]
    ys = coords[:, 1]
    # Shoelace-based formula: Ixx = (1/12) * sum( (yi + yi+1)*(yi² + yi+1²) * (xi*yi+1 - xi+1*yi) )
    n = len(xs)
    total = 0.0
    for i in range(n):
        j = (i + 1) % n
        cross = xs[i] * ys[j] - xs[j] * ys[i]
        total += (ys[i] ** 2 + ys[i] * ys[j] + ys[j] ** 2) * cross
    return abs(total) / 12.0


def _iyy_global(coords: np.ndarray) -> float:
    """Second moment of area about global y-axis using Green's theorem."""
    xs = coords[:, 0]
    ys = coords[:, 1]
    n = len(xs)
    total = 0.0
    for i in range(n):
        j = (i + 1) % n
        cross = xs[i] * ys[j] - xs[j] * ys[i]
        total += (xs[i] ** 2 + xs[i] * xs[j] + xs[j] ** 2) * cross
    return abs(total) / 12.0


def _ixy_global(coords: np.ndarray) -> float:
    """Product of inertia about global axes using Green's theorem."""
    xs = coords[:, 0]
    ys = coords[:, 1]
    n = len(xs)
    total = 0.0
    for i in range(n):
        j = (i + 1) % n
        cross = xs[i] * ys[j] - xs[j] * ys[i]
        total += (xs[i] * ys[j] + 2 * xs[i] * ys[i] + 2 * xs[j] * ys[j] + xs[j] * ys[i]) * cross
    return total / 24.0


def _coords_mm(polygon: sg.Polygon) -> np.ndarray:
    """Return exterior coordinates as (n, 2) array, last point not repeated."""
    xy = np.array(polygon.exterior.coords)
    if np.allclose(xy[0], xy[-1]):
        xy = xy[:-1]
    return xy


# ---------------------------------------------------------------------------
# Shape classes
# ---------------------------------------------------------------------------

@dataclass
class Rectangle:
    """Axis-aligned rectangle with lower-left corner at origin.

    Parameters
    ----------
    b : pint.Quantity
        Width in the x-direction.
    h : pint.Quantity
        Height in the y-direction.
    """

    b: pint.Quantity
    h: pint.Quantity

    @property
    def polygon(self) -> sg.Polygon:
        b = self.b.to("mm").magnitude
        h = self.h.to("mm").magnitude
        return sg.box(0.0, 0.0, b, h)

    @property
    def area(self) -> pint.Quantity:
        return self.polygon.area * ureg.mm**2

    @property
    def centroid(self) -> tuple[pint.Quantity, pint.Quantity]:
        cx, cy = self.polygon.centroid.coords[0]
        return cx * ureg.mm, cy * ureg.mm

    @property
    def Ixx(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        _, cy = self.polygon.centroid.coords[0]
        Ixx_g = _ixx_global(coords)
        return (Ixx_g - A * cy**2) * ureg.mm**4

    @property
    def Iyy(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        cx, _ = self.polygon.centroid.coords[0]
        Iyy_g = _iyy_global(coords)
        return (Iyy_g - A * cx**2) * ureg.mm**4

    @property
    def Ixy(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        cx, cy = self.polygon.centroid.coords[0]
        Ixy_g = _ixy_global(coords)
        return (Ixy_g - A * cx * cy) * ureg.mm**4


@dataclass
class TSection:
    """T-shaped cross-section.

    The web is centred horizontally within the flange.
    The bottom of the web is at y = 0.

    Parameters
    ----------
    bw : pint.Quantity  Web width.
    hw : pint.Quantity  Web height (not including flange).
    bf : pint.Quantity  Flange width (must be ≥ bw).
    tf : pint.Quantity  Flange thickness.
    """

    bw: pint.Quantity
    hw: pint.Quantity
    bf: pint.Quantity
    tf: pint.Quantity

    def __post_init__(self) -> None:
        if self.bf.to("mm").magnitude < self.bw.to("mm").magnitude:
            raise ValueError("bf must be >= bw for a TSection")

    @property
    def polygon(self) -> sg.Polygon:
        bw = self.bw.to("mm").magnitude
        hw = self.hw.to("mm").magnitude
        bf = self.bf.to("mm").magnitude
        tf = self.tf.to("mm").magnitude

        x_web_left = (bf - bw) / 2.0
        x_web_right = x_web_left + bw

        # T-shape vertices (counter-clockwise)
        verts = [
            (x_web_left, 0.0),
            (x_web_right, 0.0),
            (x_web_right, hw),
            (bf, hw),
            (bf, hw + tf),
            (0.0, hw + tf),
            (0.0, hw),
            (x_web_left, hw),
        ]
        return sg.Polygon(verts)

    @property
    def area(self) -> pint.Quantity:
        return self.polygon.area * ureg.mm**2

    @property
    def centroid(self) -> tuple[pint.Quantity, pint.Quantity]:
        cx, cy = self.polygon.centroid.coords[0]
        return cx * ureg.mm, cy * ureg.mm

    @property
    def Ixx(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        _, cy = self.polygon.centroid.coords[0]
        Ixx_g = _ixx_global(coords)
        return (Ixx_g - A * cy**2) * ureg.mm**4

    @property
    def Iyy(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        cx, _ = self.polygon.centroid.coords[0]
        Iyy_g = _iyy_global(coords)
        return (Iyy_g - A * cx**2) * ureg.mm**4

    @property
    def Ixy(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        cx, cy = self.polygon.centroid.coords[0]
        Ixy_g = _ixy_global(coords)
        return (Ixy_g - A * cx * cy) * ureg.mm**4


@dataclass
class Circle:
    """Circular cross-section approximated as a regular polygon.

    Parameters
    ----------
    diameter : pint.Quantity
        Circle diameter.
    _segments : int
        Number of polygon segments (default 128).
    """

    diameter: pint.Quantity
    _segments: int = field(default=128, repr=False)

    @property
    def polygon(self) -> sg.Polygon:
        d = self.diameter.to("mm").magnitude
        r = d / 2.0
        angles = np.linspace(0, 2 * math.pi, self._segments, endpoint=False)
        verts = [(r * math.cos(a), r * math.sin(a)) for a in angles]
        return sg.Polygon(verts)

    @property
    def area(self) -> pint.Quantity:
        return self.polygon.area * ureg.mm**2

    @property
    def centroid(self) -> tuple[pint.Quantity, pint.Quantity]:
        cx, cy = self.polygon.centroid.coords[0]
        return cx * ureg.mm, cy * ureg.mm

    @property
    def Ixx(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        _, cy = self.polygon.centroid.coords[0]
        Ixx_g = _ixx_global(coords)
        return (Ixx_g - A * cy**2) * ureg.mm**4

    @property
    def Iyy(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        cx, _ = self.polygon.centroid.coords[0]
        Iyy_g = _iyy_global(coords)
        return (Iyy_g - A * cx**2) * ureg.mm**4

    @property
    def Ixy(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        cx, cy = self.polygon.centroid.coords[0]
        Ixy_g = _ixy_global(coords)
        return (Ixy_g - A * cx * cy) * ureg.mm**4


@dataclass
class Polygon:
    """Arbitrary polygon cross-section.

    Parameters
    ----------
    vertices : Sequence of (Quantity, Quantity)
        Ordered (x, y) vertex pairs with pint units.
    """

    vertices: Sequence[tuple[pint.Quantity, pint.Quantity]]

    @property
    def polygon(self) -> sg.Polygon:
        verts = [(x.to("mm").magnitude, y.to("mm").magnitude) for x, y in self.vertices]
        return sg.Polygon(verts)

    @property
    def area(self) -> pint.Quantity:
        return self.polygon.area * ureg.mm**2

    @property
    def centroid(self) -> tuple[pint.Quantity, pint.Quantity]:
        cx, cy = self.polygon.centroid.coords[0]
        return cx * ureg.mm, cy * ureg.mm

    @property
    def Ixx(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        _, cy = self.polygon.centroid.coords[0]
        Ixx_g = _ixx_global(coords)
        return (Ixx_g - A * cy**2) * ureg.mm**4

    @property
    def Iyy(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        cx, _ = self.polygon.centroid.coords[0]
        Iyy_g = _iyy_global(coords)
        return (Iyy_g - A * cx**2) * ureg.mm**4

    @property
    def Ixy(self) -> pint.Quantity:
        coords = _coords_mm(self.polygon)
        A = self.polygon.area
        cx, cy = self.polygon.centroid.coords[0]
        Ixy_g = _ixy_global(coords)
        return (Ixy_g - A * cx * cy) * ureg.mm**4

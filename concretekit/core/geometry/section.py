"""CrossSection: geometry + materials + rebar combined."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import pint

from concretekit._units import ureg
from concretekit.core.materials import Concrete, Steel
from concretekit.core.rebar import RebarGroup, RebarLayer, RebarPoint


@dataclass
class CrossSection:
    """A reinforced concrete cross-section.

    Parameters
    ----------
    geometry : shape
        Any shape object that exposes ``polygon`` (shapely) and ``area``
        (pint Quantity [mm²]). Typically :class:`~concretekit.core.geometry.shapes.Rectangle`,
        :class:`~concretekit.core.geometry.shapes.TSection`, etc.
    concrete : Concrete
        Concrete material.
    steel : Steel
        Reinforcing steel material.
    rebar_group : RebarGroup
        Rebar layout (defaults to an empty group; populate via
        :meth:`add_rebar_layer` or :meth:`add_rebar_group`).
    """

    geometry: object
    concrete: Concrete
    steel: Steel
    rebar_group: RebarGroup = field(default_factory=RebarGroup)

    @property
    def gross_area(self) -> pint.Quantity:
        """Gross cross-sectional area (concrete + steel holes) [mm²]."""
        return self.geometry.area

    @property
    def net_area(self) -> pint.Quantity:
        """Net concrete area (gross minus rebar area) [mm²]."""
        return self.gross_area - self.rebar_group.total_area

    def add_rebar_layer(
        self,
        diameter: pint.Quantity,
        n: int,
        y: pint.Quantity,
        x_start: pint.Quantity,
        x_end: pint.Quantity,
    ) -> None:
        """Add a horizontal row of *n* bars to the rebar group.

        Parameters
        ----------
        diameter : pint.Quantity
            Nominal bar diameter [mm].
        n : int
            Number of bars.
        y : pint.Quantity
            Vertical position of the bar centroids [mm].
        x_start : pint.Quantity
            x-coordinate of the leftmost bar [mm].
        x_end : pint.Quantity
            x-coordinate of the rightmost bar [mm].
        """
        layer = RebarLayer(diameter=diameter, n=n, y=y, x_start=x_start, x_end=x_end)
        self.rebar_group.add_layer(layer)

    def add_rebar_group(
        self,
        diameter: pint.Quantity,
        nx: int,
        ny: int,
        cover: pint.Quantity,
    ) -> None:
        """Add a rectangular perimeter cage of bars.

        The cage follows the bounding box of the geometry's polygon.

        Layout
        ------
        * **Bottom row** (y = y_bottom): *nx* bars from x_left to x_right.
        * **Top row** (y = y_top): *nx* bars from x_left to x_right.
        * **Intermediate rows** (ny − 2 rows between bottom and top):
          2 bars each, at x_left and x_right.

        Total bars = ``2 * (nx + ny − 2)``.

        Parameters
        ----------
        diameter : pint.Quantity
            Nominal bar diameter [mm].
        nx : int
            Number of bars along the width (x-direction, used for top/bottom rows).
        ny : int
            Total number of rows (including top and bottom).
        cover : pint.Quantity
            Distance from concrete face to bar centroid [mm].
        """
        bounds = self.geometry.polygon.bounds  # (minx, miny, maxx, maxy) in mm
        c = cover.to("mm").magnitude

        x_left = (bounds[0] + c) * ureg.mm
        x_right = (bounds[2] - c) * ureg.mm
        y_bottom = (bounds[1] + c) * ureg.mm
        y_top = (bounds[3] - c) * ureg.mm

        # Evenly-spaced y positions for ny rows
        y_bot_mm = y_bottom.to("mm").magnitude
        y_top_mm = y_top.to("mm").magnitude
        if ny > 1:
            dy = (y_top_mm - y_bot_mm) / (ny - 1)
        else:
            dy = 0.0

        y_positions = [(y_bot_mm + i * dy) * ureg.mm for i in range(ny)]

        # Bottom row
        self.add_rebar_layer(
            diameter=diameter,
            n=nx,
            y=y_positions[0],
            x_start=x_left,
            x_end=x_right,
        )

        # Intermediate rows (2 bars each: left + right edge)
        for i in range(1, ny - 1):
            self.rebar_group.add_bar(
                RebarPoint(x=x_left, y=y_positions[i], diameter=diameter)
            )
            self.rebar_group.add_bar(
                RebarPoint(x=x_right, y=y_positions[i], diameter=diameter)
            )

        # Top row
        if ny > 1:
            self.add_rebar_layer(
                diameter=diameter,
                n=nx,
                y=y_positions[-1],
                x_start=x_left,
                x_end=x_right,
            )

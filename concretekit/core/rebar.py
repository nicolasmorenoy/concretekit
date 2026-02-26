"""Rebar primitives: points, layers, groups, and standard bar tables.

References
----------
ACI 318-19 Table 20.2.1.3 — Standard reinforcing bar sizes.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import pint

from concretekit._units import ureg


@dataclass
class RebarPoint:
    """A single reinforcing bar at a given location.

    Parameters
    ----------
    x : pint.Quantity
        Bar centroid x-coordinate [mm].
    y : pint.Quantity
        Bar centroid y-coordinate [mm].
    diameter : pint.Quantity
        Nominal bar diameter [mm].
    """

    x: pint.Quantity
    y: pint.Quantity
    diameter: pint.Quantity

    @property
    def area(self) -> pint.Quantity:
        """Cross-sectional area — π·d²/4 [mm²]."""
        d = self.diameter.to("mm").magnitude
        return (math.pi * d**2 / 4.0) * ureg.mm**2


@dataclass
class RebarLayer:
    """A horizontal row of *n* evenly-spaced bars.

    Parameters
    ----------
    diameter : pint.Quantity
        Nominal bar diameter [mm].
    n : int
        Number of bars in the layer (≥ 1).
    y : pint.Quantity
        Vertical position of all bars in this layer [mm].
    x_start : pint.Quantity
        x-coordinate of the first bar (or the only bar when n=1) [mm].
    x_end : pint.Quantity
        x-coordinate of the last bar (or the only bar when n=1) [mm].
    """

    diameter: pint.Quantity
    n: int
    y: pint.Quantity
    x_start: pint.Quantity
    x_end: pint.Quantity

    def to_points(self) -> list[RebarPoint]:
        """Return a list of :class:`RebarPoint` objects.

        For n=1 the bar is placed at the midpoint of x_start..x_end.
        For n=2 the bars are placed at x_start and x_end.
        For n>2 the bars are evenly distributed from x_start to x_end.
        """
        x_s = self.x_start.to("mm").magnitude
        x_e = self.x_end.to("mm").magnitude

        if self.n == 1:
            xs = [(x_s + x_e) / 2.0]
        else:
            xs = [x_s + i * (x_e - x_s) / (self.n - 1) for i in range(self.n)]

        return [
            RebarPoint(x=xi * ureg.mm, y=self.y, diameter=self.diameter)
            for xi in xs
        ]


@dataclass
class RebarGroup:
    """Collection of individual :class:`RebarPoint` objects.

    Parameters
    ----------
    bars : list[RebarPoint]
        Initial list of bars (usually left empty and populated via
        :meth:`add_bar` / :meth:`add_layer`).
    """

    bars: list[RebarPoint] = field(default_factory=list)

    def add_bar(self, bar: RebarPoint) -> None:
        """Append a single bar to the group."""
        self.bars.append(bar)

    def add_layer(self, layer: RebarLayer) -> None:
        """Expand a :class:`RebarLayer` and append all resulting bars."""
        for bar in layer.to_points():
            self.bars.append(bar)

    @property
    def n_bars(self) -> int:
        """Total number of bars."""
        return len(self.bars)

    @property
    def total_area(self) -> pint.Quantity:
        """Sum of all bar areas [mm²]."""
        if not self.bars:
            return 0.0 * ureg.mm**2
        return sum(b.area for b in self.bars)

    @property
    def centroid(self) -> tuple[pint.Quantity, pint.Quantity]:
        """Area-weighted centroid (x̄, ȳ) [mm].

        Raises
        ------
        ValueError
            If the group is empty.
        """
        if not self.bars:
            raise ValueError("Cannot compute centroid of an empty RebarGroup.")
        total = self.total_area
        x_bar = sum(b.x * b.area for b in self.bars) / total
        y_bar = sum(b.y * b.area for b in self.bars) / total
        return x_bar.to("mm"), y_bar.to("mm")


class BarTable:
    """Standard reinforcing bar diameter / area lookups.

    Supports metric, imperial (ASTM), and Australian bar designations.
    """

    # Nominal diameters [mm]
    METRIC_DIAMETERS_MM: list[float] = [10, 12, 16, 20, 25, 32, 40]

    # ASTM designation → nominal diameter [mm]
    _IMPERIAL: dict[str, float] = {
        "#3": 9.525,
        "#4": 12.700,
        "#5": 15.875,
        "#6": 19.050,
        "#7": 22.225,
        "#8": 25.400,
        "#9": 28.650,
        "#10": 32.260,
        "#11": 35.810,
    }

    # Australian N-series nominal diameters [mm]
    AUSTRALIAN_DIAMETERS_MM: list[float] = [10, 12, 16, 20, 24, 28, 32, 36]

    @staticmethod
    def area(diameter: pint.Quantity) -> pint.Quantity:
        """Cross-sectional area for a given nominal diameter — π·d²/4 [mm²]."""
        d = diameter.to("mm").magnitude
        return (math.pi * d**2 / 4.0) * ureg.mm**2

    @staticmethod
    def metric_diameters() -> list[pint.Quantity]:
        """Return all metric nominal diameters as Quantity list [mm]."""
        return [d * ureg.mm for d in BarTable.METRIC_DIAMETERS_MM]

    @staticmethod
    def imperial_diameter(designation: str) -> pint.Quantity:
        """Return the nominal diameter for an ASTM bar designation [mm].

        Parameters
        ----------
        designation : str
            e.g. ``"#5"``, ``"#8"``.

        Raises
        ------
        KeyError
            If the designation is not recognised.
        """
        try:
            d_mm = BarTable._IMPERIAL[designation]
        except KeyError:
            valid = list(BarTable._IMPERIAL.keys())
            raise KeyError(
                f"Unknown imperial designation {designation!r}. Valid: {valid}"
            ) from None
        return d_mm * ureg.mm

    @staticmethod
    def australian_diameters() -> list[pint.Quantity]:
        """Return all Australian N-series nominal diameters [mm]."""
        return [d * ureg.mm for d in BarTable.AUSTRALIAN_DIAMETERS_MM]

    @staticmethod
    def select_bars(
        required_area: pint.Quantity,
        diameter: pint.Quantity,
    ) -> tuple[int, pint.Quantity]:
        """Select the minimum number of bars to meet *required_area*.

        Parameters
        ----------
        required_area : pint.Quantity
            Minimum required steel area [mm²].
        diameter : pint.Quantity
            Chosen nominal bar diameter [mm].

        Returns
        -------
        n : int
            Number of bars required (ceiling).
        provided_area : pint.Quantity
            Total area of *n* bars [mm²].
        """
        bar_area = BarTable.area(diameter)
        req = required_area.to("mm**2").magnitude
        bar_a = bar_area.to("mm**2").magnitude
        n = math.ceil(req / bar_a)
        return n, (n * bar_a) * ureg.mm**2

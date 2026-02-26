"""Concrete and Steel material models with pint units.

References
----------
ACI 318-19 §19.2.2.1 — Modulus of elasticity for concrete
ACI 318-19 §20.2.2.2 — Modulus of elasticity for steel
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pint

from concretekit._units import ureg


@dataclass
class Concrete:
    """Normal-weight concrete material.

    Parameters
    ----------
    fc : pint.Quantity
        Specified compressive strength (e.g. ``28 * ureg.MPa``).

    Raises
    ------
    ValueError
        If *fc* is not positive.
    """

    fc: pint.Quantity

    def __post_init__(self) -> None:
        fc_val = self.fc.to("MPa").magnitude
        if fc_val <= 0:
            raise ValueError(f"fc must be positive, got {self.fc}")

    @property
    def Ec(self) -> pint.Quantity:
        """Modulus of elasticity — ACI 318-19 §19.2.2.1.

        ``Ec = 4700 * sqrt(fc [MPa])``  [MPa]
        """
        fc_mpa = self.fc.to("MPa").magnitude
        return (4700.0 * math.sqrt(fc_mpa)) * ureg.MPa


@dataclass
class Steel:
    """Reinforcing steel material.

    Parameters
    ----------
    fy : pint.Quantity
        Specified yield strength (e.g. ``420 * ureg.MPa``).

    Raises
    ------
    ValueError
        If *fy* is not positive.
    """

    fy: pint.Quantity

    def __post_init__(self) -> None:
        fy_val = self.fy.to("MPa").magnitude
        if fy_val <= 0:
            raise ValueError(f"fy must be positive, got {self.fy}")

    @property
    def Es(self) -> pint.Quantity:
        """Modulus of elasticity — ACI 318-19 §20.2.2.2.

        ``Es = 200 000 MPa``
        """
        return 200_000.0 * ureg.MPa

    @property
    def epsilon_y(self) -> float:
        """Yield strain (dimensionless).

        ``epsilon_y = fy / Es``
        """
        return float((self.fy / self.Es).to("dimensionless").magnitude)

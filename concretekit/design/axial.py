"""Pure axial capacity for columns — ACI 318-19 §22.4.2.

References
----------
ACI 318-19 §22.4.2    — Nominal axial strength of columns
ACI 318-19 §22.4.2.1  — Maximum nominal axial compressive strength
"""
from __future__ import annotations

import pint

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection


def nominal_axial_capacity(section: CrossSection) -> pint.Quantity:
    """Squash load Po — ACI 318-19 §22.4.2.

    ``Po = 0.85·f'c·(Ag − As) + As·fy``

    Parameters
    ----------
    section : CrossSection
        Cross-section with concrete, steel, and rebar assigned.

    Returns
    -------
    pint.Quantity
        Po [kN].
    """
    fc_mpa = section.concrete.fc.to("MPa").magnitude
    fy_mpa = section.steel.fy.to("MPa").magnitude
    Ag_mm2 = section.gross_area.to("mm**2").magnitude
    As_mm2 = section.rebar_group.total_area.to("mm**2").magnitude

    Po_N = 0.85 * fc_mpa * (Ag_mm2 - As_mm2) + As_mm2 * fy_mpa
    return (Po_N / 1_000.0) * ureg.kN


def max_axial_strength(section: CrossSection, spiral: bool = False) -> pint.Quantity:
    """Maximum nominal axial compressive strength — ACI 318-19 §22.4.2.1.

    ``Pn_max = 0.80·Po``  (tied columns)
    ``Pn_max = 0.85·Po``  (spiral columns)

    Parameters
    ----------
    section : CrossSection
        Cross-section definition.
    spiral : bool
        ``True`` for spiral-reinforced columns; ``False`` (default) for tied.

    Returns
    -------
    pint.Quantity
        Pn_max [kN].
    """
    Po = nominal_axial_capacity(section)
    factor = 0.85 if spiral else 0.80
    return factor * Po


def phi_Pn_max(
    section: CrossSection,
    phi: float,
    spiral: bool = False,
) -> pint.Quantity:
    """Design maximum axial strength φ·Pn_max.

    Parameters
    ----------
    section : CrossSection
        Cross-section definition.
    phi : float
        Axial strength-reduction factor (e.g. 0.65 for tied ACI columns).
    spiral : bool
        ``True`` for spiral columns.

    Returns
    -------
    pint.Quantity
        φ·Pn_max [kN].
    """
    return phi * max_axial_strength(section, spiral)

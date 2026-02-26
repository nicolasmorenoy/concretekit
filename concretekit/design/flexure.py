"""Flexural design and check for singly-reinforced rectangular beams.

References
----------
ACI 318-19 §22.2.2.3  — Whitney stress-block factor β₁
ACI 318-19 §22.2.2.4  — Equivalent rectangular stress block (a = β₁·c)
ACI 318-19 §21.2.2    — Tension-controlled limit (εt ≥ 0.005)
ACI 318-19 §9.3.3.1   — Maximum reinforcement (net tensile strain ≥ 0.004)
"""
from __future__ import annotations

import math

import pint

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection
from concretekit.design.results import FlexureResult

# ACI 318-19 §22.2.2.1 — Maximum usable compressive strain
_EPSILON_CU = 0.003


def beta1(fc: pint.Quantity) -> float:
    """Stress-block factor β₁ — ACI 318-19 §22.2.2.3.

    Parameters
    ----------
    fc : pint.Quantity
        Specified compressive strength of concrete.

    Returns
    -------
    float
        β₁ (dimensionless), clamped to [0.65, 0.85].
    """
    fc_mpa = fc.to("MPa").magnitude
    b1 = 0.85 - 0.05 * (fc_mpa - 28.0) / 7.0
    return max(0.65, min(0.85, b1))


def _effective_depth(section: CrossSection) -> pint.Quantity:
    """Effective depth *d* from the compression face to the tensile steel centroid.

    Uses the rebar group centroid y-coordinate if bars are present;
    otherwise defaults to ``h − 60 mm``.
    """
    bounds = section.geometry.polygon.bounds  # (minx, miny, maxx, maxy) in mm
    h_mm = bounds[3] - bounds[1]

    if section.rebar_group.n_bars > 0:
        _, d_mm_qty = section.rebar_group.centroid
        return d_mm_qty
    else:
        return (h_mm - 60.0) * ureg.mm


def _width(section: CrossSection) -> pint.Quantity:
    """Web width *bw* from the section geometry bounding box [mm]."""
    bounds = section.geometry.polygon.bounds
    return (bounds[2] - bounds[0]) * ureg.mm


def design_beam_flexure(
    section: CrossSection,
    Mu: pint.Quantity,
    phi: float,
) -> FlexureResult:
    """Design required steel area for a singly-reinforced rectangular beam.

    Uses the closed-form quadratic derived from Whitney stress-block equilibrium:

    .. math::

        \\frac{f_y^2}{1.70 f'_c b} A_s^2 - f_y d \\, A_s + \\frac{M_u}{\\phi} = 0

    Parameters
    ----------
    section : CrossSection
        Cross-section with concrete and steel materials.  Rebar group may be
        empty (design mode).
    Mu : pint.Quantity
        Factored moment demand [kN·m].
    phi : float
        Flexural strength-reduction factor (e.g. 0.90 for ACI 318-19).

    Returns
    -------
    FlexureResult
        Contains As_required, φMn, Mn, a, c, εt, tension_controlled, passes.

    Raises
    ------
    ValueError
        If Mu exceeds the theoretical maximum capacity of the section.
    """
    fc = section.concrete.fc.to("MPa").magnitude       # MPa
    fy = section.steel.fy.to("MPa").magnitude          # MPa
    b = _width(section).to("mm").magnitude             # mm
    d = _effective_depth(section).to("mm").magnitude   # mm
    Mu_Nmm = Mu.to("N*mm").magnitude                   # N·mm
    b1 = beta1(section.concrete.fc)

    # Quadratic coefficients (in N, mm units)
    #   A·As² + B·As + C = 0
    #   A = fy² / (1.70·fc·b)
    #   B = -fy·d
    #   C = Mu / phi
    A = fy**2 / (1.70 * fc * b)
    B = -fy * d
    C = Mu_Nmm / phi

    discriminant = B**2 - 4.0 * A * C
    if discriminant < 0:
        raise ValueError(
            f"Mu = {Mu} exceeds the maximum capacity of the section "
            f"(discriminant = {discriminant:.3e} < 0)."
        )

    # Two roots — take the smaller (tension-controlled, singly-reinforced) root
    As_mm2 = (-B - math.sqrt(discriminant)) / (2.0 * A)

    # Stress block geometry
    a_mm = As_mm2 * fy / (0.85 * fc * b)
    c_mm = a_mm / b1

    # Net tensile strain
    epsilon_t = _EPSILON_CU * (d - c_mm) / c_mm

    # Nominal and design capacity
    Mn_Nmm = As_mm2 * fy * (d - a_mm / 2.0)
    Mn_kNm = Mn_Nmm / 1e6
    phi_Mn_kNm = phi * Mn_kNm
    Mu_kNm = Mu.to("kN*m").magnitude

    return FlexureResult(
        Mu=Mu_kNm * ureg("kN*m"),
        phi_Mn=phi_Mn_kNm * ureg("kN*m"),
        Mn=Mn_kNm * ureg("kN*m"),
        As_required=As_mm2 * ureg.mm**2,
        a=a_mm * ureg.mm,
        c=c_mm * ureg.mm,
        epsilon_t=epsilon_t,
        tension_controlled=(epsilon_t >= 0.005),
        passes=(phi_Mn_kNm >= Mu_kNm),
    )


def check_beam_flexure(
    section: CrossSection,
    Mu: pint.Quantity,
    phi: float,
) -> FlexureResult:
    """Check flexural capacity for a section with existing rebar.

    Uses ``section.rebar_group.total_area`` as the provided steel area.

    Parameters
    ----------
    section : CrossSection
        Cross-section with rebar already assigned.
    Mu : pint.Quantity
        Factored moment demand [kN·m].
    phi : float
        Flexural strength-reduction factor.

    Returns
    -------
    FlexureResult
        ``As_required`` reflects the provided area (not a newly-solved value).

    Raises
    ------
    ValueError
        If the rebar group is empty.
    """
    if section.rebar_group.n_bars == 0:
        raise ValueError(
            "check_beam_flexure requires bars in section.rebar_group. "
            "Use design_beam_flexure for the design case."
        )

    fc = section.concrete.fc.to("MPa").magnitude
    fy = section.steel.fy.to("MPa").magnitude
    b = _width(section).to("mm").magnitude
    d = _effective_depth(section).to("mm").magnitude
    As_mm2 = section.rebar_group.total_area.to("mm**2").magnitude
    b1 = beta1(section.concrete.fc)

    a_mm = As_mm2 * fy / (0.85 * fc * b)
    c_mm = a_mm / b1
    epsilon_t = _EPSILON_CU * (d - c_mm) / c_mm

    Mn_Nmm = As_mm2 * fy * (d - a_mm / 2.0)
    Mn_kNm = Mn_Nmm / 1e6
    phi_Mn_kNm = phi * Mn_kNm
    Mu_kNm = Mu.to("kN*m").magnitude

    return FlexureResult(
        Mu=Mu_kNm * ureg("kN*m"),
        phi_Mn=phi_Mn_kNm * ureg("kN*m"),
        Mn=Mn_kNm * ureg("kN*m"),
        As_required=As_mm2 * ureg.mm**2,
        a=a_mm * ureg.mm,
        c=c_mm * ureg.mm,
        epsilon_t=epsilon_t,
        tension_controlled=(epsilon_t >= 0.005),
        passes=(phi_Mn_kNm >= Mu_kNm),
    )

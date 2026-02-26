"""Beam shear design — ACI 318-19 simplified method.

References
----------
ACI 318-19 Table 22.5.5.1  — Simplified Vc for non-prestressed members
ACI 318-19 §22.5.1.1       — Vn = Vc + Vs
"""
from __future__ import annotations

import math

import pint

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection
from concretekit.design.results import ShearResult


def _effective_depth_mm(section: CrossSection) -> float:
    """Effective depth *d* [mm] — mirrors flexure.py helper (avoids circular import)."""
    bounds = section.geometry.polygon.bounds
    h_mm = bounds[3] - bounds[1]
    if section.rebar_group.n_bars > 0:
        _, d_qty = section.rebar_group.centroid
        return d_qty.to("mm").magnitude
    return h_mm - 60.0


def _width_mm(section: CrossSection) -> float:
    """Web width *bw* [mm] from bounding box."""
    bounds = section.geometry.polygon.bounds
    return bounds[2] - bounds[0]


def design_beam_shear(
    section: CrossSection,
    Vu: pint.Quantity,
    phi: float,
) -> ShearResult:
    """Shear design for a rectangular beam (ACI 318-19 simplified Vc).

    .. math::

        V_c = 0.17 \\sqrt{f'_c} \\, b_w \\, d  \\quad [\\text{N, MPa, mm}]

        V_{s,\\text{req}} = V_u/\\phi - V_c

    Parameters
    ----------
    section : CrossSection
        Cross-section with concrete material.
    Vu : pint.Quantity
        Factored shear demand [kN].
    phi : float
        Shear strength-reduction factor (e.g. 0.75 for ACI 318-19).

    Returns
    -------
    ShearResult
        ``passes`` is ``True`` when Vs_required ≤ 0 (concrete alone sufficient),
        or conceptually when adequate stirrups can be provided.
        For Phase 2 the section passes if φVc ≥ Vu (stirrup design is
        flagged but not sized here).
    """
    fc_mpa = section.concrete.fc.to("MPa").magnitude
    bw_mm = _width_mm(section)
    d_mm = _effective_depth_mm(section)

    Vc_N = 0.17 * math.sqrt(fc_mpa) * bw_mm * d_mm  # N
    Vc_kN = Vc_N / 1000.0

    Vu_kN = Vu.to("kN").magnitude
    phi_Vc_kN = phi * Vc_kN
    phi_Vn_kN = phi_Vc_kN  # Vs not sized here; Vn = Vc for Phase 2

    Vs_req_kN = Vu_kN / phi - Vc_kN  # positive → stirrups needed

    return ShearResult(
        Vu=Vu_kN * ureg.kN,
        phi_Vn=phi_Vn_kN * ureg.kN,
        Vc=Vc_kN * ureg.kN,
        Vs_required=Vs_req_kN * ureg.kN,
        passes=(phi_Vc_kN >= Vu_kN),
    )

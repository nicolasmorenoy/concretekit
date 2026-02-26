"""Uniaxial P-M interaction diagram for rectangular tied columns.

References
----------
ACI 318-19 §22.2.2.3  — Whitney stress-block factor β₁
ACI 318-19 §22.2.2.4  — Equivalent rectangular stress block
ACI 318-19 §22.4.2    — Nominal axial strength
ACI 318-19 §22.4.2.1  — Maximum nominal axial compressive strength
ACI 318-19 §21.2      — Strength-reduction factors
"""
from __future__ import annotations

import dataclasses
import math

import numpy as np
import pint

from concretekit._units import ureg
from concretekit.core.geometry.section import CrossSection
from concretekit.core.rebar import RebarGroup, RebarPoint
from concretekit.design.axial import max_axial_strength, nominal_axial_capacity
from concretekit.design.flexure import beta1
from concretekit.design.results import (
    ColumnCheckResult,
    ColumnDesignResult,
    InteractionPoint,
)

_EPSILON_CU = 0.003   # ACI 318-19 §22.2.2.1
_ES = 200_000.0        # MPa — modulus of elasticity of steel (ACI §20.2.2.2)


def phi_factor(epsilon_t: float, phi_c: float, phi_t: float) -> float:
    """Strength-reduction factor — ACI 318-19 §21.2 transition rule.

    Parameters
    ----------
    epsilon_t : float
        Net tensile strain in the extreme tension steel.
    phi_c : float
        φ for compression-controlled sections (εt ≤ 0.002).
    phi_t : float
        φ for tension-controlled sections (εt ≥ 0.005).

    Returns
    -------
    float
        φ (dimensionless), interpolated linearly in the transition zone.
    """
    if epsilon_t <= 0.002:
        return phi_c
    if epsilon_t >= 0.005:
        return phi_t
    # Linear interpolation in transition zone [0.002, 0.005]
    return phi_c + (phi_t - phi_c) * (epsilon_t - 0.002) / 0.003


def build_interaction_curve(
    section: CrossSection,
    phi_compression: float,
    phi_tension: float,
    n_points: int = 50,
) -> list[InteractionPoint]:
    """Build the uniaxial P-M interaction diagram by sweeping the neutral axis.

    Coordinate convention
    ---------------------
    - Compression face at **TOP** (y = h from bottom in section coordinates).
    - ``c`` is measured from the compression face (top) downward.
    - ``y_bar`` is measured from the **bottom** (0 = bottom, h = top).
    - ``y_top_i = h − y_bar``  — distance of bar *i* from the compression face.
    - Positive strain = compression; negative strain = tension.
    - Pn positive = compression (ACI column sign convention).

    Parameters
    ----------
    section : CrossSection
        Cross-section with all bars assigned.
    phi_compression : float
        φ for compression-controlled behaviour (εt ≤ 0.002).
    phi_tension : float
        φ for tension-controlled behaviour (εt ≥ 0.005).
    n_points : int
        Number of neutral-axis sweep points (default 50).
        The returned list has ``n_points + 1`` entries (plus the pure-tension
        anchor point).

    Returns
    -------
    list[InteractionPoint]
        Sorted from maximum compression (Pn_max) to pure tension.
    """
    fc = section.concrete.fc.to("MPa").magnitude
    fy = section.steel.fy.to("MPa").magnitude
    bounds = section.geometry.polygon.bounds  # (minx, miny, maxx, maxy) in mm
    b = bounds[2] - bounds[0]   # width [mm]
    h = bounds[3] - bounds[1]   # height [mm]

    b1 = beta1(section.concrete.fc)

    # Collect bar locations and areas
    bars = section.rebar_group.bars
    bar_y = np.array([bar.y.to("mm").magnitude for bar in bars])   # from bottom
    bar_A = np.array([bar.area.to("mm**2").magnitude for bar in bars])

    # Pn_max cap — ACI 318-19 §22.4.2.1 (tied)
    Pn_max_kN = max_axial_strength(section, spiral=False).to("kN").magnitude

    # d_t = distance from compression face (top) to the extreme tension bar
    # Extreme tension bar = bar farthest from top = minimum y from bottom.
    if len(bar_y) > 0:
        d_t = h - bar_y.min()   # [mm]
    else:
        d_t = h - 60.0           # fallback cover guess

    # Log-spaced c values to densify near the balanced point
    c_min = 1.0          # mm
    c_max = 5.0 * h      # mm — well into pure-compression territory
    c_values = np.exp(np.linspace(np.log(c_min), np.log(c_max), n_points))

    points: list[InteractionPoint] = []

    for c in c_values:
        # Stress-block depth (capped at h)
        a = min(b1 * c, h)

        # Concrete compression resultant
        Cc_N = 0.85 * fc * b * a   # N (positive = compression)

        # Steel contributions
        Pn_steel_N = 0.0
        Mn_steel_Nmm = 0.0
        for y_bar, A_bar in zip(bar_y, bar_A):
            y_top_i = h - y_bar           # distance from compression face [mm]
            eps_si = _EPSILON_CU * (c - y_top_i) / c   # + = compression
            f_si = float(np.clip(eps_si * _ES, -fy, fy))

            # Net stress: subtract displaced concrete where bar is inside block
            f_net = f_si - 0.85 * fc if y_top_i < a else f_si
            Fsi_N = A_bar * f_net

            Pn_steel_N += Fsi_N
            # Moment arm from section centroid (h/2) — positive when bar above centroid
            Mn_steel_Nmm += Fsi_N * (y_bar - h / 2.0)

        # Resultant axial and moment about centroid
        Pn_N = Cc_N + Pn_steel_N
        arm_Cc = h / 2.0 - a / 2.0    # arm of Cc from centroid [mm]
        Mn_Nmm = Cc_N * arm_Cc + Mn_steel_Nmm
        Mn_Nmm = abs(Mn_Nmm)

        # Convert to kN, kN·m
        Pn_kN = Pn_N / 1_000.0
        Mn_kNm = Mn_Nmm / 1_000_000.0

        # Apply Pn_max cap at the compression end
        Pn_kN = min(Pn_kN, Pn_max_kN)

        # Net tensile strain in extreme tension steel
        if c > 0:
            eps_t = _EPSILON_CU * (d_t - c) / c
        else:
            eps_t = float("inf")

        phi = phi_factor(eps_t, phi_compression, phi_tension)

        points.append(
            InteractionPoint(
                c=c * ureg.mm,
                Pn=Pn_kN * ureg.kN,
                Mn=Mn_kNm * ureg("kN*m"),
                phi=phi,
                phi_Pn=phi * Pn_kN * ureg.kN,
                phi_Mn=phi * Mn_kNm * ureg("kN*m"),
                epsilon_t=eps_t,
            )
        )

    # Pure-tension anchor point: Pn = -As*fy, Mn = 0
    As_total = bar_A.sum() if len(bar_A) > 0 else 0.0
    Pn_tension_kN = -(As_total * fy) / 1_000.0
    phi_t = phi_tension
    points.append(
        InteractionPoint(
            c=0.0 * ureg.mm,
            Pn=Pn_tension_kN * ureg.kN,
            Mn=0.0 * ureg("kN*m"),
            phi=phi_t,
            phi_Pn=phi_t * Pn_tension_kN * ureg.kN,
            phi_Mn=0.0 * ureg("kN*m"),
            epsilon_t=float("inf"),
        )
    )

    # Sort from maximum compression down to pure tension.
    # Secondary key: ascending Mn so the pure-compression (Mn≈0) point is first
    # among all points capped at Pn_max.
    points.sort(key=lambda p: (-p.Pn.to("kN").magnitude, p.Mn.to("kN*m").magnitude))
    return points


def check_column(
    section: CrossSection,
    Pu: pint.Quantity,
    Mu: pint.Quantity,
    phi_compression: float,
    phi_tension: float,
) -> ColumnCheckResult:
    """Check whether the section can carry (Pu, Mu).

    The interaction curve is built, then φMn at the given φPn level is
    interpolated.  DCR = Mu / φMn_interp.

    Parameters
    ----------
    section : CrossSection
        Section with rebar already assigned.
    Pu : pint.Quantity
        Applied factored axial force [kN] — compression positive.
    Mu : pint.Quantity
        Applied factored moment [kN·m] (absolute value used).
    phi_compression : float
        φ for compression-controlled sections.
    phi_tension : float
        φ for tension-controlled sections.

    Returns
    -------
    ColumnCheckResult
        Full check result including the interaction curve.
    """
    curve = build_interaction_curve(section, phi_compression, phi_tension)
    Pu_kN = Pu.to("kN").magnitude
    Mu_kNm = abs(Mu.to("kN*m").magnitude)

    phi_Pn_vals = [pt.phi_Pn.to("kN").magnitude for pt in curve]
    phi_Mn_vals = [pt.phi_Mn.to("kN*m").magnitude for pt in curve]

    # Check bounds
    phi_Pn_max = max(phi_Pn_vals)
    phi_Pn_min = min(phi_Pn_vals)

    if Pu_kN > phi_Pn_max or Pu_kN < phi_Pn_min:
        # Demand outside curve
        return ColumnCheckResult(
            Pu=Pu,
            Mu=Mu_kNm * ureg("kN*m"),
            phi_Pn_capacity=phi_Pn_max * ureg.kN,
            phi_Mn_capacity=0.0 * ureg("kN*m"),
            DCR=float("inf"),
            passes=False,
            curve=curve,
        )

    # Find surrounding points (curve sorted compression→tension)
    phi_Mn_interp = 0.0
    phi_Pn_at_demand = Pu_kN * ureg.kN

    for i in range(len(curve) - 1):
        p_hi = phi_Pn_vals[i]
        p_lo = phi_Pn_vals[i + 1]
        if p_hi >= Pu_kN >= p_lo:
            # Linear interpolation
            if abs(p_hi - p_lo) < 1e-9:
                t = 0.5
            else:
                t = (Pu_kN - p_lo) / (p_hi - p_lo)
            phi_Mn_interp = phi_Mn_vals[i + 1] + t * (phi_Mn_vals[i] - phi_Mn_vals[i + 1])
            phi_Pn_at_demand = Pu_kN * ureg.kN
            break

    if phi_Mn_interp <= 0:
        DCR = float("inf")
        passes = False
    else:
        DCR = float(Mu_kNm / phi_Mn_interp)
        passes = bool(DCR <= 1.0)

    return ColumnCheckResult(
        Pu=Pu_kN * ureg.kN,
        Mu=Mu_kNm * ureg("kN*m"),
        phi_Pn_capacity=phi_Pn_at_demand,
        phi_Mn_capacity=phi_Mn_interp * ureg("kN*m"),
        DCR=DCR,
        passes=passes,
        curve=curve,
    )


def design_column(
    section: CrossSection,
    Pu: pint.Quantity,
    Mu: pint.Quantity,
    phi_compression: float,
    phi_tension: float,
    cover: pint.Quantity,
    rho_min: float = 0.01,
    rho_max: float = 0.08,
) -> ColumnDesignResult:
    """Find the minimum reinforcement ratio that satisfies (Pu, Mu).

    Uses a binary search on ρ_total (20 iterations → precision < 10⁻⁶).
    For each candidate ρ, As_total/2 is placed symmetrically at the top and
    bottom faces using two synthetic "bars" per face, then the interaction
    diagram is rebuilt and checked against the demand.

    Parameters
    ----------
    section : CrossSection
        Unreinforced (or otherwise reinforced) cross-section.  Its rebar
        group is replaced for each trial — the original is not modified.
    Pu : pint.Quantity
        Applied factored axial force [kN] — compression positive.
    Mu : pint.Quantity
        Applied factored moment [kN·m].
    phi_compression : float
        φ for compression-controlled sections.
    phi_tension : float
        φ for tension-controlled sections.
    cover : pint.Quantity
        Distance from concrete face to bar centroid [mm].
    rho_min : float
        Minimum reinforcement ratio (default 0.01 per ACI §10.6.1.1).
    rho_max : float
        Maximum reinforcement ratio (default 0.08 per ACI §10.6.1.1).

    Returns
    -------
    ColumnDesignResult
        Minimum ρ, total As, bar layout, and the final check result.
    """
    bounds = section.geometry.polygon.bounds
    b = bounds[2] - bounds[0]    # mm
    h = bounds[3] - bounds[1]    # mm
    Ag = b * h                   # mm²

    cover_mm = cover.to("mm").magnitude
    y_bot = cover_mm              # bottom bar y from bottom [mm]
    y_top = h - cover_mm         # top bar y from bottom [mm]

    def _build_section_for_rho(rho: float) -> CrossSection:
        """Return a copy of section with symmetric top/bottom steel for given ρ."""
        As_total = rho * Ag               # mm²
        As_each_face = As_total / 2.0     # mm²
        # 2 bars per face → each bar has area = As_each_face / 2
        As_per_bar = As_each_face / 2.0
        d_synth = math.sqrt(4.0 * As_per_bar / math.pi)   # synthetic diameter [mm]

        rg = RebarGroup()
        x_mid = b / 2.0   # place bars at horizontal midpoint (x doesn't affect uniaxial Pn/Mn)
        for _ in range(2):
            rg.add_bar(RebarPoint(
                x=x_mid * ureg.mm,
                y=y_bot * ureg.mm,
                diameter=d_synth * ureg.mm,
            ))
            rg.add_bar(RebarPoint(
                x=x_mid * ureg.mm,
                y=y_top * ureg.mm,
                diameter=d_synth * ureg.mm,
            ))
        return dataclasses.replace(section, rebar_group=rg)

    def _passes(rho: float) -> bool:
        sec_trial = _build_section_for_rho(rho)
        result = check_column(sec_trial, Pu, Mu, phi_compression, phi_tension)
        return result.passes

    # Check if rho_min already satisfies — if not, check rho_max sufficiency
    lo, hi = rho_min, rho_max
    if _passes(lo):
        hi = lo
    else:
        # Binary search: 20 iterations → precision < 10⁻⁶
        for _ in range(20):
            mid = (lo + hi) / 2.0
            if _passes(mid):
                hi = mid
            else:
                lo = mid

    rho_design = hi   # conservative: first ρ that passes

    final_section = _build_section_for_rho(rho_design)
    final_check = check_column(final_section, Pu, Mu, phi_compression, phi_tension)
    As_total = rho_design * Ag

    return ColumnDesignResult(
        rho=rho_design,
        As_required=As_total * ureg.mm**2,
        n_bars_each_face=2,
        check=final_check,
    )

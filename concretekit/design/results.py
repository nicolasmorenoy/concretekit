"""Result dataclasses for design and check operations.

No imports from ``codes/`` — results are pure data containers.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pint


@dataclass
class FlexureResult:
    """Outcome of a flexural design or check for a rectangular beam section.

    Parameters
    ----------
    Mu : pint.Quantity
        Applied factored moment demand [kN·m].
    phi_Mn : pint.Quantity
        Design flexural capacity φMn [kN·m].
    Mn : pint.Quantity
        Nominal flexural capacity Mn [kN·m].
    As_required : pint.Quantity
        Required tensile steel area [mm²].
    a : pint.Quantity
        Depth of equivalent rectangular stress block [mm].
    c : pint.Quantity
        Neutral-axis depth from compression face [mm].
    epsilon_t : float
        Net tensile strain in extreme tension steel (dimensionless).
    tension_controlled : bool
        ``True`` if εt ≥ 0.005 (ACI 318-19 §21.2.2).
    passes : bool
        ``True`` if φMn ≥ Mu.
    """

    Mu: pint.Quantity
    phi_Mn: pint.Quantity
    Mn: pint.Quantity
    As_required: pint.Quantity
    a: pint.Quantity
    c: pint.Quantity
    epsilon_t: float
    tension_controlled: bool
    passes: bool


@dataclass
class ShearResult:
    """Outcome of a shear design or check for a beam section.

    Parameters
    ----------
    Vu : pint.Quantity
        Applied factored shear demand [kN].
    phi_Vn : pint.Quantity
        Design shear capacity φVn [kN].
    Vc : pint.Quantity
        Concrete shear contribution [kN].
    Vs_required : pint.Quantity
        Required steel (stirrup) shear contribution [kN].
        Negative or zero → no stirrups required beyond minimum.
    passes : bool
        ``True`` if φVn ≥ Vu (i.e., Vs_required ≤ 0 or adequately provided).
    """

    Vu: pint.Quantity
    phi_Vn: pint.Quantity
    Vc: pint.Quantity
    Vs_required: pint.Quantity
    passes: bool


@dataclass
class BeamDesignResult:
    """Combined flexure + shear result for a beam member.

    Parameters
    ----------
    flexure : FlexureResult
        Flexural design/check result.
    shear : ShearResult
        Shear design/check result.
    combo : str
        Label of the governing load combination.
    """

    flexure: FlexureResult
    shear: ShearResult
    combo: str


@dataclass
class InteractionPoint:
    """One point on a uniaxial P-M interaction diagram.

    Parameters
    ----------
    c : pint.Quantity
        Neutral-axis depth from the compression face [mm].
    Pn : pint.Quantity
        Nominal axial strength (compression positive) [kN].
    Mn : pint.Quantity
        Nominal moment capacity [kN·m].
    phi : float
        Strength-reduction factor at this point (ACI 318-19 §21.2).
    phi_Pn : pint.Quantity
        Design axial strength φ·Pn [kN].
    phi_Mn : pint.Quantity
        Design moment capacity φ·Mn [kN·m].
    epsilon_t : float
        Net tensile strain in the extreme tension steel (dimensionless).
    """

    c: pint.Quantity
    Pn: pint.Quantity
    Mn: pint.Quantity
    phi: float
    phi_Pn: pint.Quantity
    phi_Mn: pint.Quantity
    epsilon_t: float


@dataclass
class ColumnCheckResult:
    """Result of a uniaxial P-M column check.

    Parameters
    ----------
    Pu : pint.Quantity
        Applied factored axial force [kN].
    Mu : pint.Quantity
        Applied factored moment [kN·m].
    phi_Pn_capacity : pint.Quantity
        Axial capacity at the demand level [kN].
    phi_Mn_capacity : pint.Quantity
        Moment capacity at the demand axial load [kN·m].
    DCR : float
        Demand-to-capacity ratio Mu / φMn.
    passes : bool
        ``True`` if DCR ≤ 1.0 and the demand is inside the diagram.
    curve : list[InteractionPoint]
        Full interaction diagram for plotting.
    """

    Pu: pint.Quantity
    Mu: pint.Quantity
    phi_Pn_capacity: pint.Quantity
    phi_Mn_capacity: pint.Quantity
    DCR: float
    passes: bool
    curve: list[InteractionPoint] = field(default_factory=list)


@dataclass
class ColumnDesignResult:
    """Result of a uniaxial P-M column design (minimum ρ).

    Parameters
    ----------
    rho : float
        Required total reinforcement ratio.
    As_required : pint.Quantity
        Total required steel area [mm²].
    n_bars_each_face : int
        Number of synthetic bars placed on each face (for force calculation).
    check : ColumnCheckResult
        Verification of the designed section at the governing demand.
    """

    rho: float
    As_required: pint.Quantity
    n_bars_each_face: int
    check: ColumnCheckResult

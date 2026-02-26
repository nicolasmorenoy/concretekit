"""ACI 318-19 design code implementation.

References
----------
ACI 318-19 §9.6.1.2   — Minimum As for beams
ACI 318-19 §9.3.3.1   — Maximum As for beams (εt ≥ 0.004)
ACI 318-19 §10.6.1.1  — Column longitudinal reinforcement limits
ACI 318-19 §24.4.3.2  — Slab temperature/shrinkage reinforcement
ACI 318-19 §21.2      — Strength reduction factors
"""
from __future__ import annotations

import math
from typing import Any

import pint

from concretekit._units import ureg
from concretekit.codes.base import CodeBase
from concretekit.core.demands import DemandEnvelope
from concretekit.core.rebar import RebarGroup
from concretekit.design.flexure import beta1, check_beam_flexure, design_beam_flexure
from concretekit.design.interaction import check_column, design_column
from concretekit.design.results import BeamDesignResult, ColumnCheckResult, ColumnDesignResult
from concretekit.design.shear import design_beam_shear


class ACI318(CodeBase):
    """ACI 318-19 (USA / Colombia) design code.

    Phi factors follow ACI 318-19 §21.2:
    - Flexure (tension-controlled):          φ = 0.90
    - Shear:                                 φ = 0.75
    - Axial compression (tied column):       φ = 0.65
    - Axial tension:                         φ = 0.90
    """

    # ------------------------------------------------------------------
    # CodeBase abstract properties
    # ------------------------------------------------------------------

    @property
    def name(self) -> str:
        return "ACI 318-19"

    @property
    def phi_flexure(self) -> float:
        """§21.2.2 — tension-controlled sections."""
        return 0.90

    @property
    def phi_shear(self) -> float:
        """§21.2.1(b)."""
        return 0.75

    @property
    def phi_axial_compression(self) -> float:
        """§21.2.1(d) — tied columns."""
        return 0.65

    @property
    def phi_axial_tension(self) -> float:
        """§21.2.2 — tension-controlled."""
        return 0.90

    # ------------------------------------------------------------------
    # Reinforcement ratio limits
    # ------------------------------------------------------------------

    def min_reinforcement_ratio(self, section: Any) -> float:
        """Minimum longitudinal reinforcement ratio.

        * **Beam** (§9.6.1.2):
          ρ_min = max(0.25√f'c / fy, 1.4 / fy)  [f'c in MPa, fy in MPa]
        * **Column** (§10.6.1.1): ρ_min = 0.01
        * **Slab** (§24.4.3.2, Grade 420): ρ_min = 0.0018
        """
        member_type = getattr(section, "_member_type", None)
        # section is CrossSection — infer from context if needed.
        # Fallback: use beam formula (most conservative for flexural members).
        fc_mpa = section.concrete.fc.to("MPa").magnitude
        fy_mpa = section.steel.fy.to("MPa").magnitude

        if member_type == "column":
            return 0.01
        if member_type == "slab":
            return 0.0018
        # beam (default)
        return max(0.25 * math.sqrt(fc_mpa) / fy_mpa, 1.4 / fy_mpa)

    def max_reinforcement_ratio(self, section: Any) -> float:
        """Maximum longitudinal reinforcement ratio.

        * **Beam** (§9.3.3.1): net tensile strain εt ≥ 0.004 governs.
          ρ_max = 0.85·β₁·(f'c/fy)·[0.003/(0.003+0.004)]
        * **Column** (§10.6.1.1): ρ_max = 0.08
        * **Slab**: practical cap 0.0075
        """
        member_type = getattr(section, "_member_type", None)
        fc_mpa = section.concrete.fc.to("MPa").magnitude
        fy_mpa = section.steel.fy.to("MPa").magnitude

        if member_type == "column":
            return 0.08
        if member_type == "slab":
            return 0.0075
        # beam (default)
        b1 = beta1(section.concrete.fc)
        return 0.85 * b1 * (fc_mpa / fy_mpa) * (0.003 / (0.003 + 0.004))

    # ------------------------------------------------------------------
    # Effective depth helper
    # ------------------------------------------------------------------

    def effective_depth(self, section: Any) -> pint.Quantity:
        """Effective depth *d* [mm].

        Returns the rebar centroid y-coordinate if bars are assigned;
        otherwise falls back to ``h − 60 mm``.
        """
        bounds = section.geometry.polygon.bounds
        h_mm = bounds[3] - bounds[1]
        if section.rebar_group.n_bars > 0:
            _, d_qty = section.rebar_group.centroid
            return d_qty
        return (h_mm - 60.0) * ureg.mm

    # ------------------------------------------------------------------
    # Beam design / check
    # ------------------------------------------------------------------

    def design_beam(
        self,
        section: Any,
        envelope: DemandEnvelope,
    ) -> BeamDesignResult:
        """Design a beam for the governing demands in *envelope*.

        Parameters
        ----------
        section : CrossSection
            Cross-section definition (rebar_group may be empty).
        envelope : DemandEnvelope
            Station demand envelope (all load combinations).

        Returns
        -------
        BeamDesignResult
            Flexure + shear results with governing combo label.
        """
        combo = envelope.governing_combo
        Mu = envelope.max_M3
        # Use absolute value — design for magnitude of moment
        Mu_abs = abs(Mu.to("kN*m").magnitude) * ureg("kN*m")
        Vu = envelope.max_abs_V2

        flexure = design_beam_flexure(section, Mu_abs, self.phi_flexure)
        shear = design_beam_shear(section, Vu, self.phi_shear)

        return BeamDesignResult(flexure=flexure, shear=shear, combo=combo)

    # ------------------------------------------------------------------
    # Column design / check
    # ------------------------------------------------------------------

    def check_column(
        self,
        section: Any,
        rebar_group: RebarGroup,
        envelope: DemandEnvelope,
        cover: pint.Quantity | None = None,
    ) -> ColumnCheckResult:
        """Check an existing rebar layout against column demands in *envelope*.

        Picks the governing (Pu, Mu) pair as the combination with the largest
        |M3|.  The full P-M interaction diagram is built and the demand point
        is checked against it.

        Parameters
        ----------
        section : CrossSection
            Cross-section definition.
        rebar_group : RebarGroup
            Existing reinforcement to verify.
        envelope : DemandEnvelope
            Station demand envelope.
        cover : pint.Quantity, optional
            Not used for check mode (bars are already positioned in
            *rebar_group*).

        Returns
        -------
        ColumnCheckResult
        """
        import dataclasses

        section_with_rebar = dataclasses.replace(section, rebar_group=rebar_group)

        # Governing demand: |M3| controls; pair with corresponding P
        governing = max(
            envelope.demands,
            key=lambda d: abs(d.M3.to("kN*m").magnitude),
        )
        Pu = -governing.P   # convert ETABS sign (tension +) → ACI compression +
        Mu = abs(governing.M3)

        return check_column(
            section_with_rebar,
            Pu,
            Mu,
            phi_compression=self.phi_axial_compression,
            phi_tension=self.phi_axial_tension,
        )

    def design_column(
        self,
        section: Any,
        envelope: DemandEnvelope,
        cover: pint.Quantity | None = None,
    ) -> ColumnDesignResult:
        """Find the minimum reinforcement ratio for *section* under *envelope*.

        Parameters
        ----------
        section : CrossSection
            Cross-section (its rebar group is ignored; a fresh symmetric cage
            is generated during the binary search).
        envelope : DemandEnvelope
            Station demand envelope.
        cover : pint.Quantity, optional
            Distance from face to bar centroid.  Defaults to 60 mm.

        Returns
        -------
        ColumnDesignResult
        """
        if cover is None:
            cover = 60.0 * ureg.mm

        governing = max(
            envelope.demands,
            key=lambda d: abs(d.M3.to("kN*m").magnitude),
        )
        Pu = -governing.P   # ETABS tension+ → ACI compression+
        Mu = abs(governing.M3)

        return design_column(
            section,
            Pu,
            Mu,
            phi_compression=self.phi_axial_compression,
            phi_tension=self.phi_axial_tension,
            cover=cover,
        )

    def check_beam(
        self,
        section: Any,
        rebar_group: RebarGroup,
        envelope: DemandEnvelope,
    ) -> BeamDesignResult:
        """Check an existing rebar layout against demands in *envelope*.

        Parameters
        ----------
        section : CrossSection
            Cross-section definition.  Its ``rebar_group`` is temporarily
            replaced with *rebar_group* for the capacity calculation.
        rebar_group : RebarGroup
            Existing reinforcement to verify.
        envelope : DemandEnvelope
            Station demand envelope.

        Returns
        -------
        BeamDesignResult
            Flexure + shear check results.
        """
        import dataclasses

        # Substitute the provided rebar group into a temporary section copy
        section_with_rebar = dataclasses.replace(section, rebar_group=rebar_group)

        combo = envelope.governing_combo
        Mu = envelope.max_M3
        Mu_abs = abs(Mu.to("kN*m").magnitude) * ureg("kN*m")
        Vu = envelope.max_abs_V2

        flexure = check_beam_flexure(section_with_rebar, Mu_abs, self.phi_flexure)
        shear = design_beam_shear(section_with_rebar, Vu, self.phi_shear)

        return BeamDesignResult(flexure=flexure, shear=shear, combo=combo)

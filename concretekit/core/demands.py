"""Section demand containers: individual load cases and governing envelopes."""
from __future__ import annotations

from dataclasses import dataclass, field

import pint

from concretekit._units import ureg


def _zero_kN() -> pint.Quantity:
    return 0.0 * ureg.kN


def _zero_kNm() -> pint.Quantity:
    return 0.0 * ureg("kN*m")


@dataclass
class SectionDemand:
    """Forces/moments at a single station for one load combination.

    Parameters
    ----------
    station : pint.Quantity
        Distance along member [m or mm].
    combo : str
        Load combination label (e.g. ``"UDConS1"``).
    step_type : str
        Envelope step: ``"Max"`` or ``"Min"`` (default ``"Max"``).
    P : pint.Quantity
        Axial force [kN] — positive = tension (default 0).
    V2 : pint.Quantity
        Shear in local 2-axis [kN] (default 0).
    V3 : pint.Quantity
        Shear in local 3-axis [kN] (default 0).
    T : pint.Quantity
        Torsion [kN·m] (default 0).
    M2 : pint.Quantity
        Bending moment about local 2-axis [kN·m] (default 0).
    M3 : pint.Quantity
        Bending moment about local 3-axis [kN·m] (default 0).
    """

    station: pint.Quantity
    combo: str
    step_type: str = "Max"
    P: pint.Quantity = field(default_factory=_zero_kN)
    V2: pint.Quantity = field(default_factory=_zero_kN)
    V3: pint.Quantity = field(default_factory=_zero_kN)
    T: pint.Quantity = field(default_factory=_zero_kNm)
    M2: pint.Quantity = field(default_factory=_zero_kNm)
    M3: pint.Quantity = field(default_factory=_zero_kNm)


@dataclass
class DemandEnvelope:
    """Collection of :class:`SectionDemand` records for one station.

    Provides convenient properties for extracting governing values across
    all load combinations.

    Parameters
    ----------
    station : pint.Quantity
        Station location along the member.
    demands : list[SectionDemand]
        Individual demands (usually populated via :meth:`add`).
    """

    station: pint.Quantity
    demands: list[SectionDemand] = field(default_factory=list)

    def add(self, demand: SectionDemand) -> None:
        """Append a :class:`SectionDemand` to this envelope."""
        self.demands.append(demand)

    def _require_nonempty(self) -> None:
        if not self.demands:
            raise ValueError("DemandEnvelope has no demands.")

    @property
    def governing_combo(self) -> str:
        """Combo label with the largest absolute M3."""
        self._require_nonempty()
        return max(
            self.demands,
            key=lambda d: abs(d.M3.to("kN*m").magnitude),
        ).combo

    @property
    def max_P(self) -> pint.Quantity:
        """Maximum (least compressive / most tensile) axial force [kN]."""
        self._require_nonempty()
        return max(self.demands, key=lambda d: d.P.to("kN").magnitude).P

    @property
    def min_P(self) -> pint.Quantity:
        """Minimum (most compressive) axial force [kN]."""
        self._require_nonempty()
        return min(self.demands, key=lambda d: d.P.to("kN").magnitude).P

    @property
    def max_M3(self) -> pint.Quantity:
        """Maximum M3 [kN·m]."""
        self._require_nonempty()
        return max(self.demands, key=lambda d: d.M3.to("kN*m").magnitude).M3

    @property
    def min_M3(self) -> pint.Quantity:
        """Minimum M3 [kN·m]."""
        self._require_nonempty()
        return min(self.demands, key=lambda d: d.M3.to("kN*m").magnitude).M3

    @property
    def max_abs_V2(self) -> pint.Quantity:
        """Largest absolute shear V2 [kN]."""
        self._require_nonempty()
        return max(self.demands, key=lambda d: abs(d.V2.to("kN").magnitude)).V2

    @property
    def max_abs_V3(self) -> pint.Quantity:
        """Largest absolute shear V3 [kN]."""
        self._require_nonempty()
        return max(self.demands, key=lambda d: abs(d.V3.to("kN").magnitude)).V3

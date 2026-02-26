"""Tests for concretekit.core.demands."""
from __future__ import annotations

import pytest

from concretekit._units import ureg
from concretekit.core.demands import DemandEnvelope, SectionDemand


def _make_demand(combo: str, P=0, V2=0, V3=0, T=0, M2=0, M3=0) -> SectionDemand:
    kN = ureg.kN
    kNm = ureg("kN*m")
    return SectionDemand(
        station=0.0 * ureg.m,
        combo=combo,
        P=P * kN,
        V2=V2 * kN,
        V3=V3 * kN,
        T=T * kNm,
        M2=M2 * kNm,
        M3=M3 * kNm,
    )


# ---------------------------------------------------------------------------
# SectionDemand
# ---------------------------------------------------------------------------

def test_section_demand_defaults():
    d = SectionDemand(station=1.0 * ureg.m, combo="D+L")
    assert d.P.to("kN").magnitude == pytest.approx(0.0)
    assert d.V2.to("kN").magnitude == pytest.approx(0.0)
    assert d.V3.to("kN").magnitude == pytest.approx(0.0)
    assert d.T.to("kN*m").magnitude == pytest.approx(0.0)
    assert d.M2.to("kN*m").magnitude == pytest.approx(0.0)
    assert d.M3.to("kN*m").magnitude == pytest.approx(0.0)
    assert d.step_type == "Max"


# ---------------------------------------------------------------------------
# DemandEnvelope
# ---------------------------------------------------------------------------

def _envelope_with_combos() -> DemandEnvelope:
    env = DemandEnvelope(station=0.0 * ureg.m)
    env.add(_make_demand("C1", P=-500, M3=100))
    env.add(_make_demand("C2", P=-800, M3=-250))
    env.add(_make_demand("C3", P=50,  M3=30, V2=120))
    return env


def test_demand_envelope_max_P():
    env = _envelope_with_combos()
    assert env.max_P.to("kN").magnitude == pytest.approx(50.0)


def test_demand_envelope_min_P():
    env = _envelope_with_combos()
    assert env.min_P.to("kN").magnitude == pytest.approx(-800.0)


def test_demand_envelope_max_M3():
    env = _envelope_with_combos()
    assert env.max_M3.to("kN*m").magnitude == pytest.approx(100.0)


def test_demand_envelope_max_abs_V2():
    env = _envelope_with_combos()
    assert abs(env.max_abs_V2.to("kN").magnitude) == pytest.approx(120.0)


def test_demand_envelope_governing_combo():
    env = _envelope_with_combos()
    # |M3|: C1→100, C2→250, C3→30  →  governing = C2
    assert env.governing_combo == "C2"


def test_demand_envelope_empty_raises():
    env = DemandEnvelope(station=0.0 * ureg.m)
    with pytest.raises(ValueError):
        _ = env.max_P

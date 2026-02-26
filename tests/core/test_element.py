"""Tests for concretekit.core.element."""
from __future__ import annotations

import pytest

from concretekit._units import ureg
from concretekit.core.demands import DemandEnvelope, SectionDemand
from concretekit.core.element import Element
from concretekit.core.geometry.section import CrossSection
from concretekit.core.geometry.shapes import Rectangle
from concretekit.core.materials import Concrete, Steel
from concretekit.core.rebar import RebarGroup


def _make_section() -> CrossSection:
    return CrossSection(
        geometry=Rectangle(b=300 * ureg.mm, h=500 * ureg.mm),
        concrete=Concrete(fc=28 * ureg.MPa),
        steel=Steel(fy=420 * ureg.MPa),
    )


def _make_element(member_type: str = "column") -> Element:
    return Element(
        id="C1",
        story="Story1",
        section=_make_section(),
        member_type=member_type,
        length=3.0 * ureg.m,
    )


def _make_envelope() -> DemandEnvelope:
    env = DemandEnvelope(station=0.0 * ureg.m)
    env.add(SectionDemand(station=0.0 * ureg.m, combo="D+L"))
    return env


# ---------------------------------------------------------------------------
# Creation
# ---------------------------------------------------------------------------

def test_element_creation():
    el = _make_element("column")
    assert el.id == "C1"
    assert el.story == "Story1"
    assert el.member_type == "column"


def test_invalid_member_type_raises():
    with pytest.raises(ValueError):
        _make_element("wall")


# ---------------------------------------------------------------------------
# load_demands
# ---------------------------------------------------------------------------

def test_load_demands_single_envelope():
    el = _make_element()
    env = _make_envelope()
    el.load_demands(env)
    assert len(el.demands) == 1


def test_load_demands_list():
    el = _make_element()
    envs = [_make_envelope(), _make_envelope()]
    el.load_demands(envs)
    assert len(el.demands) == 2


# ---------------------------------------------------------------------------
# set_code / design / check
# ---------------------------------------------------------------------------

class _DummyCode:
    name = "DummyCode"


def test_set_code():
    el = _make_element()
    code = _DummyCode()
    el.set_code(code)
    assert el._code is code


def test_design_raises_without_code():
    el = _make_element()
    with pytest.raises(ValueError):
        el.design()


def test_check_raises_without_code():
    el = _make_element()
    group = RebarGroup()
    with pytest.raises(ValueError):
        el.check(group)

"""Tests for concretekit.core.materials."""
import math

import pytest

from concretekit._units import ureg
from concretekit.core.materials import Concrete, Steel


# ---------------------------------------------------------------------------
# Concrete
# ---------------------------------------------------------------------------

class TestConcrete:
    def test_Ec_formula_28mpa(self):
        """Ec = 4700 * sqrt(28) ≈ 24870 MPa — ACI 318-19 §19.2.2.1."""
        c = Concrete(fc=28 * ureg.MPa)
        expected = 4700.0 * math.sqrt(28)
        assert c.Ec.to("MPa").magnitude == pytest.approx(expected, rel=1e-6)

    @pytest.mark.parametrize("fc_mpa", [20.0, 25.0, 28.0, 35.0, 42.0])
    def test_Ec_formula_parametrize(self, fc_mpa):
        c = Concrete(fc=fc_mpa * ureg.MPa)
        expected = 4700.0 * math.sqrt(fc_mpa)
        assert c.Ec.to("MPa").magnitude == pytest.approx(expected, rel=1e-6)

    def test_Ec_units(self):
        c = Concrete(fc=28 * ureg.MPa)
        assert c.Ec.dimensionality == ureg.MPa.dimensionality

    def test_negative_fc_raises(self):
        with pytest.raises(ValueError):
            Concrete(fc=-28 * ureg.MPa)

    def test_zero_fc_raises(self):
        with pytest.raises(ValueError):
            Concrete(fc=0 * ureg.MPa)


# ---------------------------------------------------------------------------
# Steel
# ---------------------------------------------------------------------------

class TestSteel:
    def test_Es_constant(self):
        """Es = 200 000 MPa — ACI 318-19 §20.2.2.2."""
        s = Steel(fy=420 * ureg.MPa)
        assert s.Es.to("MPa").magnitude == pytest.approx(200_000.0, rel=1e-9)

    @pytest.mark.parametrize("fy_mpa", [280.0, 350.0, 420.0, 500.0])
    def test_Es_constant_parametrize(self, fy_mpa):
        s = Steel(fy=fy_mpa * ureg.MPa)
        assert s.Es.to("MPa").magnitude == pytest.approx(200_000.0, rel=1e-9)

    def test_epsilon_y_420mpa(self):
        """fy=420MPa → εy = 420/200000 = 0.0021."""
        s = Steel(fy=420 * ureg.MPa)
        assert s.epsilon_y == pytest.approx(0.0021, rel=1e-6)

    @pytest.mark.parametrize("fy_mpa,expected_ey", [
        (280.0, 280.0 / 200_000.0),
        (420.0, 420.0 / 200_000.0),
        (500.0, 500.0 / 200_000.0),
    ])
    def test_epsilon_y_parametrize(self, fy_mpa, expected_ey):
        s = Steel(fy=fy_mpa * ureg.MPa)
        assert s.epsilon_y == pytest.approx(expected_ey, rel=1e-6)

    def test_epsilon_y_dimensionless(self):
        s = Steel(fy=420 * ureg.MPa)
        assert isinstance(s.epsilon_y, float)

    def test_negative_fy_raises(self):
        with pytest.raises(ValueError):
            Steel(fy=-420 * ureg.MPa)

    def test_zero_fy_raises(self):
        with pytest.raises(ValueError):
            Steel(fy=0 * ureg.MPa)

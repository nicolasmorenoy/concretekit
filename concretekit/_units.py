"""Shared pint UnitRegistry for the entire concretekit package.

All modules must import `ureg` from here to ensure unit compatibility.
"""
import pint

ureg: pint.UnitRegistry = pint.UnitRegistry()

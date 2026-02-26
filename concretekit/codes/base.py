"""Abstract base class for all design code implementations."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CodeBase(ABC):
    """Interface that every design code module must implement.

    Design codes are injected at runtime via :meth:`Element.set_code`.
    They must not be imported by ``core/`` or ``design/``.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable code name (e.g. ``"ACI 318-19"``)."""

    @property
    @abstractmethod
    def phi_flexure(self) -> float:
        """Strength-reduction factor for flexure."""

    @property
    @abstractmethod
    def phi_shear(self) -> float:
        """Strength-reduction factor for shear."""

    @property
    @abstractmethod
    def phi_axial_compression(self) -> float:
        """Strength-reduction factor for axial compression."""

    @property
    @abstractmethod
    def phi_axial_tension(self) -> float:
        """Strength-reduction factor for axial tension."""

    @abstractmethod
    def min_reinforcement_ratio(self, section: Any) -> float:
        """Minimum longitudinal reinforcement ratio for *section*.

        Parameters
        ----------
        section : CrossSection
            The cross-section being designed.

        Returns
        -------
        float
            Dimensionless ratio As_min / Ag.
        """

    @abstractmethod
    def max_reinforcement_ratio(self, section: Any) -> float:
        """Maximum longitudinal reinforcement ratio for *section*.

        Parameters
        ----------
        section : CrossSection
            The cross-section being designed.

        Returns
        -------
        float
            Dimensionless ratio As_max / Ag.
        """

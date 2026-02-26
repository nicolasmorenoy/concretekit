"""Element: a structural member composed of cross-sections along its length."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pint

from concretekit.core.demands import DemandEnvelope
from concretekit.core.geometry.section import CrossSection
from concretekit.core.rebar import RebarGroup

_VALID_MEMBER_TYPES = {"column", "beam", "slab"}


@dataclass
class Element:
    """A structural member with a uniform cross-section.

    Parameters
    ----------
    id : str
        Member identifier (e.g. ``"C2"``).
    story : str
        Story label (e.g. ``"Story4"``).
    section : CrossSection
        Cross-section definition.
    member_type : str
        One of ``'column'``, ``'beam'``, or ``'slab'``.
    length : pint.Quantity
        Member length [m or mm].
    demands : list[DemandEnvelope]
        Station-wise demand envelopes (populated via :meth:`load_demands`).

    Raises
    ------
    ValueError
        If *member_type* is not one of the valid options.
    """

    id: str
    story: str
    section: CrossSection
    member_type: str
    length: pint.Quantity
    demands: list[DemandEnvelope] = field(default_factory=list)
    _code: Any = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.member_type not in _VALID_MEMBER_TYPES:
            raise ValueError(
                f"Invalid member_type {self.member_type!r}. "
                f"Must be one of {sorted(_VALID_MEMBER_TYPES)}."
            )

    def load_demands(
        self,
        envelopes: DemandEnvelope | list[DemandEnvelope],
    ) -> None:
        """Attach demand envelopes to this element.

        Parameters
        ----------
        envelopes : DemandEnvelope or list[DemandEnvelope]
            One or more station demand envelopes.
        """
        if isinstance(envelopes, DemandEnvelope):
            envelopes = [envelopes]
        self.demands.extend(envelopes)

    def set_code(self, code: Any) -> None:
        """Inject a design code at runtime.

        Parameters
        ----------
        code : CodeBase
            Any object implementing the :class:`~concretekit.codes.base.CodeBase`
            interface.
        """
        self._code = code

    def _governing_envelope(self) -> DemandEnvelope:
        """Return the station envelope with the highest absolute M3.

        Raises
        ------
        ValueError
            If no demands have been loaded.
        """
        if not self.demands:
            raise ValueError("No demands loaded. Call load_demands() first.")
        return max(
            self.demands,
            key=lambda e: abs(e.max_M3.to("kN*m").magnitude),
        )

    def design(self) -> Any:
        """Calculate required reinforcement.

        For **beams**: calls the code's ``design_beam`` method using the
        governing demand envelope (max |M3| across stations).

        For **columns**: calls the code's ``design_column`` method using
        the governing demand envelope.

        Raises
        ------
        ValueError
            If no design code has been set via :meth:`set_code`.
        NotImplementedError
            For member types not yet supported (slabs).
        """
        if self._code is None:
            raise ValueError("No design code set. Call set_code() first.")
        if self.member_type == "beam":
            envelope = self._governing_envelope()
            return self._code.design_beam(self.section, envelope)
        if self.member_type == "column":
            envelope = self._governing_envelope()
            return self._code.design_column(self.section, envelope)
        raise NotImplementedError(
            f"design() is not yet implemented for member_type={self.member_type!r}."
        )

    def check(self, rebar_group: RebarGroup) -> Any:
        """Verify existing reinforcement against applied demands.

        For **beams**: calls the code's ``check_beam`` method using the
        governing demand envelope.

        For **columns**: calls the code's ``check_column`` method using
        the governing demand envelope.

        Parameters
        ----------
        rebar_group : RebarGroup
            Existing reinforcement to verify.

        Raises
        ------
        ValueError
            If no design code has been set via :meth:`set_code`.
        NotImplementedError
            For member types not yet supported.
        """
        if self._code is None:
            raise ValueError("No design code set. Call set_code() first.")
        if self.member_type == "beam":
            envelope = self._governing_envelope()
            return self._code.check_beam(self.section, rebar_group, envelope)
        if self.member_type == "column":
            envelope = self._governing_envelope()
            return self._code.check_column(self.section, rebar_group, envelope)
        raise NotImplementedError(
            f"check() is not yet implemented for member_type={self.member_type!r}."
        )

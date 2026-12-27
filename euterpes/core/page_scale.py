"""Physical staff size and margins for printed scores, shared by desktop and mobile."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite

from euterpes.core.engraving import Layout, groundwork_kept
from euterpes.core.model import Score

DEFAULT_SPACE_MM = 1.75
ORCHESTRA_SPACE_MM = 7.0 / 6.0
POINT_MM = 25.4 / 72.27
"""A printer's point, LilyPond's unit of staff size, in millimetres."""
SHEET_SIDES_MM = (20.0, 2000.0)
"""The least and most a side of a sheet of one's own measure may be, in millimetres."""


def sheet_mm(score: Score | None) -> tuple[float, float] | None:
    r"""The sheet the file's ``\paper`` asks for, width and height, if it is one to print on."""
    sheet = None if score is None else score.paper_mm
    least, most = SHEET_SIDES_MM
    return sheet if sheet and all(least <= side <= most for side in sheet) else None


class PageLayoutError(ValueError):
    """The requested physical page cannot contain the score."""


@dataclass(frozen=True, slots=True)
class Margins:
    """The blank rims of a page, in the unit they were given in.

    ``left`` and ``right`` are those of a right-hand (odd) page; where the sheets are two-sided,
    a left-hand (even) page has them the other way round.
    """

    top: float
    bottom: float
    left: float
    right: float
    two_sided: bool = False

    @classmethod
    def even(cls, rim: float) -> Margins:
        """The same rim on every side."""
        return cls(rim, rim, rim, rim)

    @classmethod
    def of(cls, score: Score | None, usual: float) -> Margins:
        r"""The margins the file's ``\paper`` sets, in mm; else ``usual`` on every side."""
        if score is not None and score.margins_mm is not None:
            return cls(*score.margins_mm)
        return cls.even(usual)

    def each(self, change: Callable[[float], float]) -> Margins:
        """These margins with ``change`` made to each, as from mm to staff spaces."""
        top, bottom = change(self.top), change(self.bottom)
        return Margins(top, bottom, change(self.left), change(self.right), self.two_sided)

    def sides(self, number: int) -> tuple[float, float]:
        """The left and right rims of the page printed with ``number``."""
        flipped = self.two_sided and number % 2 == 0
        return (self.right, self.left) if flipped else (self.left, self.right)

    @property
    def upright(self) -> float:
        """The top and bottom rims as one: what :func:`fit_page_layout` takes."""
        return (self.top + self.bottom) / 2


def staff_space_mm(score: Score | None, percent: float = 100.0) -> float:
    """Scale the staff size by the user's physical-page percentage.

    The size is the one the file sets (``set-global-staff-size``: a staff of four spaces that
    many printer's points tall), or else one that shrinks as the staves grow many.
    """
    if not isfinite(percent):
        raise PageLayoutError("Printed score size must be finite.")
    percent = min(max(percent, 50.0), 200.0)
    if score is not None and score.staff_size is not None:
        return score.staff_size * POINT_MM / 4 * percent / 100
    count = len(score.staves) if score is not None else 0
    fraction = min(max((count - 6) / 6, 0.0), 1.0)
    return (DEFAULT_SPACE_MM + (ORCHESTRA_SPACE_MM - DEFAULT_SPACE_MM) * fraction) * percent / 100


def _required_height(layout: Layout) -> float:
    if layout.systems:
        if any(
            not isfinite(system.top) or not isfinite(system.bottom) or system.bottom < system.top
            for system in layout.systems
        ):
            raise PageLayoutError("The score has invalid vertical dimensions.")
        required = max(
            layout.systems[0].bottom,
            *(system.bottom - system.top + 1.0 for system in layout.systems),
        )
    else:
        required = layout.height
    required += 0.5
    if not isfinite(required) or required <= 0:
        raise PageLayoutError("The score has invalid vertical dimensions.")
    return required


@groundwork_kept()
def fit_page_layout(
    space_mm: float,
    height_mm: float,
    margin_mm: float,
    layout_at: Callable[[float], Layout],
) -> tuple[float, Layout]:
    """Reduce physical staff size, reflowing as necessary, until each system fits the sheet.

    The first system also has to fit below the header; later pages start one space above
    their first system. The same calculation is used by all physical-page renderers.

    Raises:
        PageLayoutError: If the page is invalid or fitting does not converge.
    """
    if not all(isfinite(value) for value in (space_mm, height_mm, margin_mm)):
        raise PageLayoutError("Paper dimensions and staff size must be finite.")
    if space_mm <= 0 or height_mm <= 0 or margin_mm < 0:
        raise PageLayoutError(
            "Paper height and staff size must be positive, and margins nonnegative."
        )
    available_mm = height_mm - 2 * margin_mm
    if available_mm <= 0:
        raise PageLayoutError("Page margins leave no vertical room for the score.")
    layout = layout_at(space_mm)
    for attempt in range(33):
        required = _required_height(layout)
        if required * space_mm <= available_mm:
            return space_mm, layout
        if attempt == 32:
            raise PageLayoutError("The score could not be fitted to the page.")
        space_mm = available_mm / required * 0.99
        if not isfinite(space_mm) or space_mm <= 0:
            raise PageLayoutError("The score could not be fitted to the page.")
        layout = layout_at(space_mm)
    raise AssertionError("unreachable")

"""The papers a score may be laid out on: usual sizes by name, or one of the user's own.

One catalogue serves both the score's page mode and the PDF export, so what the screen
shows is a preview of what the printer would print. Sizes are kept in points, the unit of
:class:`~PySide6.QtGui.QPageSize`; on screen they become staff spaces at the standard physical
staff size, adjusted for larger scores by the view.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSizeF
from PySide6.QtGui import QPageSize

from euterpes.core.model import Score
from euterpes.core.page_scale import DEFAULT_SPACE_MM, SHEET_SIDES_MM, sheet_mm
from euterpes.i18n import N_

MM_PER_POINT = 25.4 / 72.0
"""A point is a twenty-fifth of an inch: 0.3528 mm."""

STAFF_SPACE_MM = DEFAULT_SPACE_MM
"""The distance between two staff lines on paper, as :mod:`euterpes.ui.exporting` prints it."""


@dataclass(frozen=True, slots=True)
class Paper:
    """A sheet of paper: a stable key, a name to show, and a size in points."""

    key: str
    name: str
    width: float
    height: float

    def size_mm(self) -> tuple[float, float]:
        """The sheet's width and height in millimetres."""
        return self.width * MM_PER_POINT, self.height * MM_PER_POINT

    def staff_spaces(self) -> tuple[float, float]:
        """The sheet's width and height in staff spaces of the printed 1.75 mm staff.

        A staff space is the unit the engraver lays music out in, so the sheet holds as many
        of them at every zoom; the zoom only decides how many pixels each one is drawn with.
        """
        width_mm, height_mm = self.size_mm()
        return width_mm / STAFF_SPACE_MM, height_mm / STAFF_SPACE_MM

    def page_size(self) -> QPageSize:
        """The sheet as a :class:`~PySide6.QtGui.QPageSize`, for the PDF writer.

        Built from the points rather than a standard identifier, so a landscape sheet keeps
        its sideways measure.
        """
        return QPageSize(QSizeF(self.width, self.height), QPageSize.Unit.Point, self.name)


def _standard(key: str) -> Paper:
    size = QPageSize(QPageSize.PageSizeId[key]).sizePoints()
    return Paper(key, key, float(size.width()), float(size.height()))


PAPERS: tuple[Paper, ...] = (
    _standard("A3"),
    _standard("A4"),
    _standard("A5"),
    _standard("Letter"),
    _standard("Legal"),
    _standard("Tabloid"),
)
"""The usual sheets, from the largest to the smallest named one."""

FIT = Paper("fit", N_("Fit the window"), 0.0, 0.0)
"""No paper of one's own: the score's pages follow the window, as before."""


def by_key(key: str) -> Paper | None:
    """The paper a settings key names, or None when the key is not one of the catalogue."""
    for paper in (*PAPERS, FIT):
        if paper.key == key:
            return paper
    return None


def custom_paper(width_mm: float, height_mm: float) -> Paper | None:
    """A sheet of the user's own measure in millimetres, or None outside 20–2000 mm."""
    least, most = SHEET_SIDES_MM
    if not least <= width_mm <= most or not least <= height_mm <= most:
        return None
    return Paper(
        "custom",
        "Custom",
        width_mm / MM_PER_POINT,
        height_mm / MM_PER_POINT,
    )


def file_paper(score: Score | None) -> Paper | None:
    r"""The sheet the file's ``\paper`` asks for, which wins over the one of Options."""
    sheet = sheet_mm(score)
    return None if sheet is None else custom_paper(*sheet)


def chosen_paper(
    key: str,
    landscape: bool,
    custom_width: float,
    custom_height: float,
    fallback: str | None = None,
) -> Paper | None:
    """The paper the four page settings together describe, or the ``fallback`` sheet.

    ``fit`` and an out-of-range custom measure name no paper of their own: with a
    ``fallback`` key given, that sheet is returned instead — so a print always has a
    paper — and without one, None, so the view goes back to following the window. A
    landscape sheet is the same paper turned sideways.
    """
    if key == FIT.key:
        paper = None
    elif key == "custom":
        paper = custom_paper(custom_width, custom_height)
    else:
        paper = by_key(key)
    if paper is None:
        return by_key(fallback) if fallback is not None else None
    if landscape:
        return Paper(paper.key, paper.name, paper.height, paper.width)
    return paper


__all__ = [
    "FIT",
    "MM_PER_POINT",
    "PAPERS",
    "Paper",
    "by_key",
    "chosen_paper",
    "custom_paper",
    "file_paper",
]

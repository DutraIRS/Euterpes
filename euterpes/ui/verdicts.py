"""The colours of the practice verdicts: how right a note was is told in colour.

The theme's own colours set green (in time) against red (wrong), which eyes that do not tell
red from green cannot read. The other set follows the colour-blind-safe palette of Okabe and
Ito: blue for in time, ochre or yellow early or late, orange wrong — a set for light themes
and one for dark ones, resolved over whichever theme is asked, the program's or the score's.
A missed note keeps the theme's own colour in both sets: purple is on neither side of the
red–green axis.
"""

from __future__ import annotations

from PySide6.QtGui import QColor

from euterpes import settings
from euterpes.core.practice import Verdict
from euterpes.ui.theme import Theme

THEME_ROLES: dict[Verdict, str] = {
    Verdict.CORRECT: "success",
    Verdict.EARLY: "warning",
    Verdict.LATE: "warning",
    Verdict.SHORT: "warning",
    Verdict.LONG: "warning",
    Verdict.WRONG: "danger",
    Verdict.MISSED: "missed",
}
"""The attribute of the theme each verdict is drawn in, by default."""

_DISTINCT_LIGHT: dict[Verdict, str] = {
    Verdict.CORRECT: "#0072b2",
    Verdict.EARLY: "#8a6a00",
    Verdict.LATE: "#8a6a00",
    Verdict.SHORT: "#8a6a00",
    Verdict.LONG: "#8a6a00",
    Verdict.WRONG: "#e69f00",
}
"""The never-red-against-green set for light themes: blue, ochre and orange."""

_DISTINCT_DARK: dict[Verdict, str] = {
    Verdict.CORRECT: "#56b4e9",
    Verdict.EARLY: "#f0e442",
    Verdict.LATE: "#f0e442",
    Verdict.SHORT: "#f0e442",
    Verdict.LONG: "#f0e442",
    Verdict.WRONG: "#ff9f40",
}
"""The same set for dark themes, lightened: sky blue, yellow and orange."""


def distinct() -> bool:
    """Whether the set that never sets red against green is chosen."""
    return str(settings.get(settings.VERDICT_COLOURS)) == "distinct"


def verdict_colour(where: Theme, verdict: Verdict) -> QColor:
    """The colour ``verdict`` is drawn in, over the theme ``where``.

    With the theme's own set chosen (or a missed note), the colour is the theme's attribute
    for it; the other set is taken light or dark as the theme is.
    """
    if distinct() and verdict in _DISTINCT_LIGHT:
        table = _DISTINCT_DARK if where.dark else _DISTINCT_LIGHT
        return QColor(table[verdict])
    return where.q(THEME_ROLES[verdict])

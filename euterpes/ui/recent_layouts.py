"""The last few layouts of the score on show, so that none is engraved twice in a row.

Zooming a page of fixed paper, going between Write and Practice, or opening and closing the text
panel asks for a layout that was made a moment ago.
"""

from __future__ import annotations

from collections.abc import Callable
from fractions import Fraction

from euterpes.core.engraving import (
    Layout,
    LayoutOptions,
    Picture,
    Spacing,
    layout_score,
)
from euterpes.core.model import Score

KEPT = 4
"""How many layouts of one score are kept: fitting a page may try more than one size."""

Seconds = Callable[[Fraction], float]


class RecentLayouts:
    """Layouts of one score by the options they were made with."""

    def __init__(self) -> None:
        self._score: Score | None = None
        self._kept: dict[LayoutOptions, tuple[Layout, Seconds | None]] = {}

    def lay_out(self, score: Score, options: LayoutOptions, seconds_at: Seconds) -> Layout:
        """The layout of ``score``, as :func:`layout_score` gives it."""
        if score is not self._score:  # another score, or an edit of this one: forget them all
            self._score, self._kept = score, {}
        timing = seconds_at if options.spacing is Spacing.CONSTANT_SPEED else None
        found = self._kept.pop(options, None)
        if found is None or found[1] != timing:
            layout = layout_score(score, options, seconds_at)
            if _has_picture(layout):  # the file behind a picture may change at any time
                return layout
            found = (layout, timing)
            while len(self._kept) >= KEPT:
                del self._kept[next(iter(self._kept))]
        self._kept[options] = found  # the latest used goes last, the first is dropped first
        return found[0]


def _has_picture(layout: Layout) -> bool:
    lines = (layout.header, *(system.items for system in layout.systems))
    return any(isinstance(item, Picture) for items in lines for item in items)

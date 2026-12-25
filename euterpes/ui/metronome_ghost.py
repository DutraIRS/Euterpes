"""The metronome seen through the page: pale, behind the notes, ticking while the music plays.

It is drawn on the paper before the music is, so the notes stay as black as ever. A score takes
longer to draw than the time between two pictures of a swinging stick, so the music over the ghost
is kept as a picture of its own with clear paper, and only what changed of it is drawn again.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction

from PySide6.QtCore import QPoint, QRect, QRectF, Qt
from PySide6.QtGui import QPainter, QPixmap, QRegion

from euterpes.core.metronome import Swing
from euterpes.ui import theme
from euterpes.ui.beat_views import BallView, BarView, BeatView, CircleView, PolygonView
from euterpes.ui.pendulum import PendulumView

SMALLEST, LARGEST = 20, 100
"""How big the ghost may be, in hundredths of what fits in the view."""

FAINT = 0.24
"""How strongly the ghost is drawn, from 0 to 1: seen in the corner of the eye, read past."""

ASPECTS = {"pendulum": 0.8, "bar": 2.4, "ball": 4.0, "circle": 1.0, "polygon": 1.0}
"""How wide each way to show the beat is for its height."""

_ROOM = 100
"""Pixels to spare left of and over a picture while it is drawn, more than any one sign is wide. Qt
sets a sign on a whole dot, and rounds a place before the picture's edge the other way: a note over
the edge would be a dot beside its other half."""

Music = Callable[[QPainter, QRectF], None]
"""Draws the music in a part of the view, without its paper."""


def _look() -> theme.Theme:
    """The score's colours, the outlines as dark as the words: they are drawn faint."""
    score = theme.score_theme()
    return replace(score, border_strong=score.text_secondary)


class MetronomeGhost:
    """Where the ghost is, what it shows, and the music kept to draw over it."""

    def __init__(self) -> None:
        self._views: dict[str, PendulumView | BeatView] = {
            "pendulum": PendulumView(look=_look),
            "bar": BarView(look=_look),
            "ball": BallView(look=_look),
            "circle": CircleView(look=_look),
            "polygon": PolygonView(look=_look),
        }
        self._kind = "pendulum"
        self._percent = 60
        self._now: tuple[Swing | None, float, int, float] = (None, 90.0, 4, 1.0)
        self.shown = False
        self._kept: QPixmap | None = None
        self._kept_at = QRect()
        self._stale = QRegion()

    def show(self, shown: bool, kind: str, percent: int) -> None:
        """Show the beat as ``kind``, a key of ``beat_views.VIEWS``, this big; or hide it."""
        self.shown = shown
        self._kind = kind if kind in self._views else "pendulum"
        self._percent = min(max(percent, SMALLEST), LARGEST)
        self._kept = None

    def move(self, swing: Swing | None, per_minute: float, per_bar: int, side: float) -> bool:
        """Put the ghost where the metronome is now. Returns whether it looks another way."""
        before, self._now = self._now, (swing, per_minute, per_bar, side)
        return self._now != before

    def box(self, sight: QRect, dots: float) -> QRect:
        """Where the ghost is drawn in the part of the view in sight; empty when it is hidden.

        Args:
            sight: The part of the view in sight.
            dots: How many of the screen's dots a pixel is wide.
        """
        if not self.shown or sight.isEmpty():
            return QRect()
        aspect, share = ASPECTS[self._kind], self._percent / 100
        height = min(sight.height(), sight.width() / aspect) * share
        size = QRectF(0, 0, height * aspect, height)
        size.moveCenter(QRectF(sight).center())
        return _on_dots(size.toAlignedRect(), dots)

    def spoil(self, region: QRegion) -> None:
        """The music in a part of the view changed: what is kept of it is drawn again."""
        self._stale = self._stale.united(region)

    def paint(self, painter: QPainter, box: QRect, exposed: QRegion, music: Music) -> None:
        """Draw the ghost in ``box`` and, over it and around it, the music that is exposed."""
        dots = painter.device().devicePixelRatioF()
        if exposed.intersects(box):
            painter.setOpacity(FAINT)  # of the whole: its parts do not show through each other
            painter.drawPixmap(box.topLeft(), self._ghost(box, dots))
            painter.setOpacity(1.0)
            painter.drawPixmap(box.topLeft(), self._music(box, dots, music))
        around = exposed.subtracted(QRegion(box))
        painter.save()
        painter.setClipRegion(around)
        for rect in _pieces(around):
            part = _on_dots(rect, dots)
            painter.drawPixmap(part.topLeft(), _picture(part, dots, music))
        painter.restore()

    def _ghost(self, box: QRect, dots: float) -> QPixmap:
        """The ghost itself, not yet faint."""

        def draw(painter: QPainter, area: QRectF) -> None:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            inset = area.height() * 0.02
            swing, per_minute, per_bar, side = self._now
            view = self._views[self._kind]
            if isinstance(view, PendulumView):
                view.set_swing(swing, per_minute, side)
            else:
                view.set_swing(swing, per_bar)
            view.draw(painter, area.adjusted(inset, inset, -inset, -inset))

        return _picture(box, dots, draw)

    def _music(self, box: QRect, dots: float, music: Music) -> QPixmap:
        """The music over ``box``, on clear paper: kept, and what is stale of it drawn again."""
        kept = self._kept
        if kept is None or self._kept_at != box or kept.devicePixelRatio() != dots:
            kept = self._kept = _picture(box, dots, music)
            self._kept_at = box
        else:
            for rect in _pieces(self._stale.intersected(QRegion(box))):
                part = _on_dots(rect, dots).intersected(box)
                painter = QPainter(kept)
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                painter.drawPixmap(part.topLeft() - box.topLeft(), _picture(part, dots, music))
                painter.end()
        self._stale = QRegion()
        return kept


def _pieces(region: QRegion) -> list[QRect]:
    """The rectangles to draw a region in: one around it all, unless it is mostly holes.

    The strips of a moving cursor touch and overlap: each drawn apart, the music is gone through
    as many times.
    """
    whole, parts = region.boundingRect(), list(region)
    held = sum(part.width() * part.height() for part in parts)
    return [whole] if 0 < whole.width() * whole.height() <= 2 * held else parts


def _on_dots(rect: QRect, dots: float) -> QRect:
    """``rect`` grown until its edges lie between dots of the screen.

    On a screen at 125 % one pixel is a dot and a quarter: a picture that began within a dot
    would be drawn beside its place.
    """
    step = Fraction(dots).limit_denominator(100).denominator
    left, top = rect.left() // step * step, rect.top() // step * step
    right = math.ceil((rect.left() + rect.width()) / step) * step
    bottom = math.ceil((rect.top() + rect.height()) / step) * step
    return QRect(left, top, right - left, bottom - top)


def _blank(rect: QRect, dots: float) -> QPixmap:
    picture = QPixmap(round(rect.width() * dots), round(rect.height() * dots))
    picture.setDevicePixelRatio(dots)
    picture.fill(Qt.GlobalColor.transparent)
    return picture


def _picture(rect: QRect, dots: float, draw: Music) -> QPixmap:
    """What ``draw`` draws in a part of the view, on clear paper."""
    roomy = _on_dots(rect.adjusted(-_ROOM, -_ROOM, 0, 0), dots)
    drawn = _blank(roomy, dots)
    painter = QPainter(drawn)
    painter.translate(-QPoint(roomy.topLeft()))
    draw(painter, QRectF(rect))
    painter.end()
    left, top = rect.left() - roomy.left(), rect.top() - roomy.top()
    picture = drawn.copy(
        round(left * dots),
        round(top * dots),
        round(rect.width() * dots),
        round(rect.height() * dots),
    )
    picture.setDevicePixelRatio(dots)
    return picture

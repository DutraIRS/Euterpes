"""The score view: the engraver's layout in the theme's colours, with the playback cursor.

It shows a selection, the marks of a practice run (right, early or late, wrong, missed) and the
chord the music waits for, and turns clicks into the events under the mouse.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from fractions import Fraction

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFontDatabase,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QResizeEvent,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from euterpes.core.engraving import Layout, LayoutOptions, Spacing, layout_score
from euterpes.core.model import Score
from euterpes.core.practice import Verdict
from euterpes.paths import resource_path
from euterpes.ui import theme
from euterpes.ui.score_painter import Colours, ScorePainter

_VERDICT_COLOURS = {
    Verdict.CORRECT: "success",
    Verdict.EARLY: "warning",
    Verdict.LATE: "warning",
    Verdict.WRONG: "danger",
    Verdict.MISSED: "missed",
}


def load_music_font() -> str:
    """Register the bundled Bravura font with Qt and return its family name."""
    font_id = QFontDatabase.addApplicationFont(str(resource_path("fonts", "Bravura.otf")))
    families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    return families[0] if families else "Bravura"


class ScoreView(QWidget):
    """Shows a score as the engraver lays it out, at a zoom, with the cursor and marks."""

    note_clicked = Signal(int)
    """The id of the event under a click."""

    def __init__(self, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._painter = ScorePainter(music_font)
        self._score: Score | None = None
        self._seconds_at: Callable[[Fraction], float] | None = None
        self._layout: Layout | None = None
        self._zoom = 9.0
        self._spacing = Spacing.ENGRAVED
        self._cursor: Fraction | None = None
        self._selected: frozenset[int] = frozenset()
        self._awaited: frozenset[int] = frozenset()
        self._marks: Mapping[int, Verdict] = {}
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setMinimumWidth(320)

    # What to show ----------------------------------------------------------------------------

    def set_score(self, score: Score, seconds_at: Callable[[Fraction], float]) -> None:
        """Show a score. ``seconds_at`` gives seconds of written positions, for constant speed."""
        self._score = score
        self._seconds_at = seconds_at
        self._relayout()

    def set_constant_speed(self, enabled: bool) -> None:
        """Space notes by time, so the cursor moves at one speed, or engraved as usual."""
        self._spacing = Spacing.CONSTANT_SPEED if enabled else Spacing.ENGRAVED
        self._relayout()

    @property
    def constant_speed(self) -> bool:
        """Whether notes are spaced by time."""
        return self._spacing is Spacing.CONSTANT_SPEED

    @property
    def zoom(self) -> float:
        """Pixels per staff space."""
        return self._zoom

    def set_zoom(self, zoom: float) -> None:
        """Change the size of the score: pixels per staff space."""
        self._zoom = min(max(zoom, 4.0), 24.0)
        self._relayout()

    def set_cursor(self, position: Fraction | None) -> None:
        """Move the playback cursor to a written position, or hide it."""
        if position != self._cursor:
            self._cursor = position
            self.update()

    def select(self, event_ids: Iterable[int]) -> None:
        """Highlight these events."""
        chosen = frozenset(event_ids)
        if chosen != self._selected:
            self._selected = chosen
            self.update()

    def set_awaited(self, event_ids: Iterable[int]) -> None:
        """Show which notes the music waits for."""
        awaited = frozenset(event_ids)
        if awaited != self._awaited:
            self._awaited = awaited
            self.update()

    def set_marks(self, marks: Mapping[int, Verdict]) -> None:
        """Colour events by how they were played. An empty mapping clears the marks."""
        self._marks = dict(marks)
        self.update()

    def cursor_rect(self) -> QRectF | None:
        """Where the cursor is drawn, in pixels, for scrolling it into view."""
        place = (
            self._layout.cursor(self._cursor) if self._layout and self._cursor is not None else None
        )
        if place is None:
            return None
        z = self._zoom
        return QRectF(place.x * z - 40, place.top * z, 80, (place.bottom - place.top) * z)

    @property
    def layout(self) -> Layout | None:
        """The current layout, or None before a score is shown."""
        return self._layout

    # Layout and painting --------------------------------------------------------------------

    def _relayout(self) -> None:
        if self._score is None:
            self._layout = None
        else:
            width = max(self.width() / self._zoom - 4.0, 30.0)
            options = LayoutOptions(width=width, spacing=self._spacing)
            self._layout = layout_score(self._score, options, self._seconds_at)
            self.setMinimumHeight(int(self._layout.height * self._zoom) + 24)
        self.update()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Lay the score out again for the new width."""
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self._relayout()

    def colours(self) -> Colours:
        """The colours of the current theme, with marks, the awaited chord and the selection."""
        current = theme.current()
        events = {
            event: current.q(_VERDICT_COLOURS[verdict]) for event, verdict in self._marks.items()
        }
        events.update(dict.fromkeys(self._awaited, current.q("accent")))
        events.update(dict.fromkeys(self._selected, current.q("accent")))
        return Colours(current.q("paper"), current.q("ink"), events)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the paper, the music that shows, and the cursor."""
        painter = QPainter(self)
        colours = self.colours()
        painter.fillRect(self.rect(), colours.paper)
        if self._layout is not None:
            top, bottom = event.rect().top() - 40, event.rect().bottom() + 40
            z = self._zoom
            systems = [
                system
                for system in self._layout.systems
                if system.bottom * z >= top and system.top * z <= bottom
            ]
            self._painter.paint(painter, self._layout, z, colours, systems)
            self._paint_cursor(painter)
        painter.end()

    def _paint_cursor(self, painter: QPainter) -> None:
        rect = self.cursor_rect()
        if rect is None:
            return
        colour = QColor(theme.current().cursor)
        colour.setAlpha(210)
        painter.setPen(QPen(colour, 2.5))
        x = rect.center().x()
        painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))

    # The mouse ----------------------------------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Tell which note or rest was clicked."""
        super().mousePressEvent(event)
        if self._layout is None:
            return
        position = event.position()
        hit = self._layout.event_at(position.x() / self._zoom, position.y() / self._zoom)
        if hit is not None:
            self.note_clicked.emit(hit.event_id)

"""The score view: the engraver's layout in the theme's colours, with the playback cursor.

It shows a selection, the marks of a practice run (right, early or late, wrong, missed) and the
chord the music waits for, and turns clicks into the events under the mouse.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QFontDatabase,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPolygonF,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from euterpes.core.engraving import Layout, LayoutOptions, Spacing, System, layout_score
from euterpes.core.model import Score
from euterpes.core.practice import Verdict
from euterpes.paths import resource_path
from euterpes.ui import theme
from euterpes.ui.practice_display import PracticeDisplay
from euterpes.ui.score_painter import Colours, ScorePainter, page_breaks

BAND_MINIMUM = 6
"""How far the mouse must move, in pixels, for a drag on the bare staff to be a rectangle."""

SYMBOL_MIME = "application/x-euterpes-symbol"
"""The kind of data a palette symbol is dragged as."""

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
    note_pressed = Signal(int, int)
    """The event under a press, and which of its notes (-1 for a rest)."""
    drag_moved = Signal(int, int, int)
    """A held note dragged by some steps, not yet let go: event, note, steps."""
    note_dragged = Signal(int, int, int)
    """A note let go after a drag: event, note, steps up (negative for down)."""
    staff_dragged = Signal(int, int)
    """A note dragged past the midpoint into another staff: event, that staff's number."""
    note_toggled = Signal(int)
    """Shift or Ctrl and a click on an event: add it to the selection or take it out."""
    rectangle_selected = Signal(list, bool)
    """A rectangle (or Select all) chose these event ids; True adds them to the selection."""
    place_clicked = Signal(object)
    """A click on the staff away from any note, as a :class:`Place`."""
    symbol_dropped = Signal(str, int, int, object)
    """A palette symbol dropped: the symbol, the event and note under it (or -1), the place."""
    command = Signal(str)
    """An editing key: "up", "octave down", "rest", "value 2", "add c" and so on."""
    zoom_requested = Signal(float)
    """Ctrl and the wheel: a factor to zoom by."""
    bars_chosen = Signal(int, int)
    """Alt and a click or drag over bars: the indices of the first and the last bar."""

    def __init__(self, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._painter = ScorePainter(music_font)
        self._score: Score | None = None
        self._seconds_at: Callable[[Fraction], float] | None = None
        self._layout: Layout | None = None
        self._zoom = 9.0
        self._spacing = Spacing.ENGRAVED
        self._cursor: Fraction | None = None
        self._cursor_style: str = "bar"
        self._viewport_watch = False
        self._cursor_emoji: str = "🎵"
        self._selected: frozenset[int] = frozenset()
        self._awaited: frozenset[int] = frozenset()
        self._marks: Mapping[int, Verdict] = {}
        self._drag: _Drag | None = None
        self._band: tuple[QPointF, QPointF, bool] | None = None
        self._hover: frozenset[int] = frozenset()
        self._loop: tuple[Fraction, Fraction] | None = None
        self._bars: tuple[int, int] | None = None
        self._page_mode = False
        self._page = 0
        self._pages: list[list[System]] = []
        self._page_width = 0.0
        self._page_height = 0.0
        self._paper_rects: tuple[tuple[float, float], ...] = ()
        self._follow = False
        self._x_shift = 0.0
        self.practice = PracticeDisplay()
        """The shadow, pulse and duration bars shown while practising."""
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setAcceptDrops(True)
        self.setMinimumWidth(320)

    # What to show ----------------------------------------------------------------------------

    def set_score(self, score: Score, seconds_at: Callable[[Fraction], float]) -> None:
        """Show a score. ``seconds_at`` gives seconds of written positions, for constant speed."""
        self._score = score
        self._seconds_at = seconds_at
        self.practice.set_score(score, seconds_at)
        self._relayout()

    def tick_animation(self) -> None:
        """Redraw while something pulses on its own, such as the chord the music waits for."""
        if self.practice.pulse and self._awaited:
            self.update()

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
            if self._follow:
                self._recentre_follow()
            self.update()

    # Pages and following ----------------------------------------------------------------

    PAGE_MARGIN_SPACES = 8.0
    """The blank rim around the music on each page, in staff spaces, like a printed sheet."""

    def set_page_mode(self, enabled: bool) -> None:
        """Show the score one page at a time, or as one long scroll."""
        if self._page_mode == enabled:
            return
        self._page_mode = enabled
        self._page = min(self._page, max(self.page_count - 1, 0))
        self._watch_viewport(enabled or self._follow)
        if enabled:
            self._free_viewport()
        self._relayout()

    def set_page_size(self, width: float, height: float) -> None:
        """Choose the paper of page mode, in staff spaces; 0 fits the window's viewport."""
        if (width, height) == (self._page_width, self._page_height):
            return
        self._page_width, self._page_height = width, height
        if self._page_mode:
            self._relayout()

    @property
    def page_size(self) -> tuple[float, float]:
        """The paper of page mode: width and height in staff spaces, 0 for fit the window."""
        return self._page_width, self._page_height

    @property
    def page_mode(self) -> bool:
        """Whether the score is shown one page at a time."""
        return self._page_mode

    @property
    def page_count(self) -> int:
        """How many pages the score has; 1 when not in page mode."""
        return max(len(self._pages), 1)

    @property
    def page(self) -> int:
        """Which page is shown, from the first."""
        return self._page

    def turn_page(self, step: int) -> None:
        """Go ``step`` pages on, staying within the score."""
        if not self._page_mode:
            return
        page = min(max(self._page + step, 0), self.page_count - 1)
        if page != self._page:
            self._page = page
            self.update()

    def _repaginate(self) -> None:
        """Split the systems into pages of fixed paper, the size a PDF preview would print.

        With no size chosen the paper is the viewport: tall enough that a page is seen whole.
        A system never splits; the header is laid above the first page's systems.
        """
        self._pages = []
        if self._layout is None or not self._page_mode:
            return
        height, _width = self._paper()
        self._pages = page_breaks(self._layout, height)
        if not self._pages or not self._pages[-1]:
            return
        bottom = _page_bottom(self._pages[-1][-1])
        needed = int(bottom * self._zoom) + 24
        self.setMinimumHeight(max(needed, 200))
        self.setMaximumHeight(16777215)
        self._paper_rects = self._compute_paper_rects()

    def _free_viewport(self) -> None:
        """Let go of the height we asked for, so the viewport can shrink and be measured.

        Reading the paper's height from the viewport while our own minimum sets that
        viewport's height is a loop: the stale minimum would keep the stale paper. Relax
        the minimum, run the parent's layout, and only then measure.
        """
        self.setMinimumHeight(0)
        self.setMaximumHeight(16777215)
        parent = self.parentWidget()
        if parent is not None:
            parent.layout().activate() if parent.layout() else None

    def _paper(self) -> tuple[float, float]:
        """The page's room for music: width and height in staff spaces, margins taken off."""
        viewport = self.parentWidget()
        if self._page_height > 0.0:
            height = self._page_height - 2 * self.PAGE_MARGIN_SPACES
        else:
            height = max((viewport.height() if viewport else 0) / self._zoom - 6.0, 10.0)
        if self._page_width > 0.0:
            width = self._page_width - 2 * self.PAGE_MARGIN_SPACES
        else:
            width = max(self.width() / self._zoom - 4.0, 30.0)
        return max(height, 10.0), max(width, 30.0)

    def _compute_paper_rects(self) -> tuple[tuple[float, float], ...]:
        """The top of each page's paper, in staff spaces, for painting the sheet behind it."""
        paper_height = self._page_height or max(
            (self.parentWidget().height() if self.parentWidget() else 0) / self._zoom, 10.0
        )
        tops: list[tuple[float, float]] = []
        for page in self._pages:
            top = page[0].top - 2.0 - self.PAGE_MARGIN_SPACES
            tops.append((max(top, 0.0), paper_height))
        return tuple(tops)

    def set_follow_mode(self, enabled: bool) -> None:
        """Keep one system on show and move the bars instead of the cursor, or scroll as usual."""
        if self._follow == enabled:
            return
        self._follow = enabled
        self._x_shift = 0.0
        self._watch_viewport(enabled or self._page_mode)
        self._relayout()

    def _watch_viewport(self, watch: bool) -> None:
        """Follow the viewport's size while a mode pins the view's height, or let go."""
        if watch == self._viewport_watch:
            return
        viewport = self.parentWidget()
        if viewport is None:
            return
        if watch:
            viewport.installEventFilter(self)
        else:
            viewport.removeEventFilter(self)
        self._viewport_watch = watch

    @property
    def follow_mode(self) -> bool:
        """Whether the bars move past a fixed cursor, instead of the cursor moving."""
        return self._follow

    @property
    def x_shift(self) -> float:
        """How far follow mode has moved the music along, in staff spaces."""
        return self._x_shift

    FOLLOW_X_SPACES = 8.0
    """Where follow mode holds the cursor from the left of the view, in staff spaces."""

    def _recentre_follow(self) -> None:
        """Move the music so the cursor sits at the view's fixed line."""
        place = (
            self._layout.cursor(self._cursor)
            if self._layout is not None and self._cursor is not None
            else None
        )
        if place is None:
            return
        self._x_shift = max(place.x - self.FOLLOW_X_SPACES, 0.0)

    def set_cursor_style(self, style: str, emoji: str = "") -> None:
        """Change how the cursor looks: 'bar', 'dot', 'bounce', or 'emoji'."""
        self._cursor_style = style
        if emoji:
            self._cursor_emoji = emoji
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
        top = place.top * z
        if self._page_mode:
            top -= self._paint_shift(z)
        height = (place.bottom - place.top) * z
        return QRectF(place.x * z - 40, top, 80, height)

    @property
    def layout(self) -> Layout | None:
        """The current layout, or None before a score is shown."""
        return self._layout

    # Layout and painting --------------------------------------------------------------------

    def _relayout(self) -> None:
        if self._score is None:
            self._layout = None
        else:
            # In page mode with fixed paper the systems are laid out at the paper's width,
            # so a page is a sheet of that paper; otherwise they follow the view's width.
            if self._page_mode and self._page_width > 0.0:
                width, _height = self._paper()
            else:
                width = max(self.width() / self._zoom - 4.0, 30.0)
            options = LayoutOptions(width=width, spacing=self._spacing)
            self._layout = layout_score(self._score, options, self._seconds_at)
            needed = int(self._layout.height * self._zoom) + 24
            limit = max(self.parentWidget().height() if self.parentWidget() else 0, 200)
            if self._follow:
                # One line fits the viewport: the view's height is the viewport's.
                height = min(limit, max(self.height(), 200))
                self.setMinimumHeight(height)
                self.setMaximumHeight(height)
            elif not self._page_mode:
                self.setMinimumHeight(min(needed, 9 * limit))
                self.setMaximumHeight(16777215)
            # In page mode _repaginate below sizes the view to the whole stack of pages.
        self._repaginate()
        if self._follow:
            self._recentre_follow()
        self.update()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Lay the score out again for the new width."""
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self._relayout()
        elif self._page_mode:
            self._repaginate()
            self.update()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt's name
        """Refit the view when the viewport around it changes size."""
        if (
            watched is self.parentWidget()
            and event.type() == QEvent.Type.Resize
            and (self._page_mode or self._follow)
        ):
            self._fit_modes()
        return super().eventFilter(watched, event)

    def _fit_modes(self) -> None:
        """Refit when the viewport changes size: follow mode pins the height, pages reflow."""
        viewport = self.parentWidget()
        if viewport is None:
            return
        if self._follow:
            height = min(max(viewport.height(), 200), max(self.height(), 200))
            self.setMinimumHeight(height)
            self.setMaximumHeight(height)
        elif self._page_mode:
            self._free_viewport()
        self._repaginate()
        if self._follow:
            self._recentre_follow()
        self.update()

    def colours(self) -> Colours:
        """The colours of the current theme, with marks, the awaited chord and the selection."""
        current = theme.score_theme()
        events = {
            event: current.q(_VERDICT_COLOURS[verdict]) for event, verdict in self._marks.items()
        }
        events.update(dict.fromkeys(self._awaited, current.q("accent")))
        events.update(dict.fromkeys(self._selected | self._hover, current.q("accent")))
        scales = self.practice.scales(self._cursor, self._awaited)
        return Colours(current.q("paper"), current.q("ink"), events, scales)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the paper, the music that shows, and the cursor."""
        painter = QPainter(self)
        colours = self.colours()
        painter.fillRect(self.rect(), colours.paper)
        if self._layout is not None:
            z = self._zoom
            painter.save()
            self._shift_painter(painter, z)
            shift = self._paint_shift(z)
            # The culling bounds around what shows, in staff spaces on the layout's own
            # axes: unshift first, then divide by the zoom, never the two mixed.
            if self._follow:
                top = (event.rect().top() - 40) / z
                bottom = (event.rect().bottom() + 40) / z
            elif self._page_mode:
                top = (event.rect().top() - 40 + shift) / z
                bottom = (event.rect().bottom() + 40 + shift) / z
            else:
                top = (event.rect().top() - 40) / z
                bottom = (event.rect().bottom() + 40) / z
            self._paint_paper(painter, z)
            self._paint_loop(painter)
            systems = self._systems_in(top * z, bottom * z, z)
            self._painter.paint(painter, self._layout, z, colours, systems, header=self._page == 0)
            self.practice.paint(painter, self._layout, z, self._marks, top * z, bottom * z)
            self._paint_effects(painter, z, top * z, bottom * z)
            self._paint_cursor(painter)
            self._paint_ghost(painter)
            painter.restore()
        self._paint_band(painter)
        painter.end()

    def _paint_paper(self, painter: QPainter, z: float) -> None:
        """In page mode, draw each page's sheet, with a shadowed edge, behind its music."""
        if not self._page_mode or not self._paper_rects:
            return
        current = theme.score_theme()
        paper = QColor(current.q("paper"))
        edge = QColor(current.q("text_muted"))
        edge.setAlpha(60)
        width = self._paper_width_pixels(z)
        for index, (top, height) in enumerate(self._paper_rects):
            shown = self._pages[index] if index < len(self._pages) else []
            if not shown:
                continue
            rect = QRectF(0.0, top * z, width, height * z)
            painter.fillRect(rect.adjusted(3.0, 3.0, 3.0, 3.0), edge)
            painter.fillRect(rect, paper)

    def _paper_width_pixels(self, z: float) -> float:
        """How wide a page's sheet is drawn, in pixels."""
        if self._page_width > 0.0:
            return self._page_width * z
        return min(self.width(), max(self.width(), self._page_layout_width() * z) + 16.0)

    def _page_layout_width(self) -> float:
        """The width the page-mode layout was made at, in staff spaces."""
        return self._layout.options_width if self._layout is not None else 0.0

    def _paint_shift(self, z: float) -> float:
        """How far the music is moved up, in pixels, to show the current page.

        The shift is the page's sheet top: on the first page that is the layout's top, so
        the title and the composer stay under it; on later pages it keeps the sheet's
        upper margin on screen. Painting, hit-testing and bands all read this one number.
        """
        if not self._page_mode or not self._pages:
            return 0.0
        index = min(self._page, len(self._pages) - 1)
        if index < len(self._paper_rects):
            return self._paper_rects[index][0] * z
        shown = self._pages[index]
        return shown[0].top * z if shown else 0.0

    def _systems_in(self, top: float, bottom: float, z: float) -> list[System]:
        """The systems drawn between two pixel heights, after the page and follow shifts."""
        if self._layout is None:
            return []
        if self._page_mode and self._pages:
            return self._pages[min(self._page, len(self._pages) - 1)]
        if self._follow:
            place = self._layout.cursor(self._cursor) if self._cursor is not None else None
            if place is None:
                return self._layout.systems[:1]
            return [self._layout.systems[place.system]]
        return [
            system
            for system in self._layout.systems
            if system.bottom * z >= top and system.top * z <= bottom
        ]

    def _shift_painter(self, painter: QPainter, z: float) -> None:
        """Move the painter so page mode shows the page's top, and follow mode the cursor."""
        if self._page_mode:
            painter.translate(0.0, -self._paint_shift(z))
        elif self._follow:
            painter.translate(-self._x_shift * z, 0.0)

    def set_loop(self, start: Fraction | None, end: Fraction | None) -> None:
        """Shade the bars from written position ``start`` to ``end``; None for both clears it."""
        loop = None if start is None or end is None else (start, end)
        if loop != self._loop:
            self._loop = loop
            self.update()

    @property
    def loop(self) -> tuple[Fraction, Fraction] | None:
        """The shaded region, or None."""
        return self._loop

    def _shown_loop(self) -> tuple[Fraction, Fraction] | None:
        """The region shaded now: the bars being chosen with Alt, else the loop."""
        if self._bars is not None and self._score is not None:
            bars = self._score.bars
            low, high = sorted(self._bars)
            return bars[low].start, bars[high].end
        return self._loop

    def _paint_loop(self, painter: QPainter) -> None:
        """A translucent band behind the bars that are repeated."""
        shown = self._shown_loop()
        if shown is None or self._layout is None:
            return
        fill = QColor(theme.score_theme().accent)
        fill.setAlpha(40)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        z = self._zoom
        for left, top, right, bottom in self._layout.bands(*shown):
            painter.drawRect(QRectF(left * z, top * z, (right - left) * z, (bottom - top) * z))

    def _bar_under(self, x: float, y: float) -> int | None:
        """The index of the bar under a point, or None off the music."""
        if self._layout is None or self._score is None:
            return None
        position = self._layout.position_at(x, y)
        if position is None:
            return None
        return next(
            (bar.index for bar in self._score.bars if bar.start <= position < bar.end), None
        )

    def _choose_bars(self, event: QMouseEvent, starting: bool) -> None:
        """Alt and the mouse: begin choosing bars where it is pressed, and follow it."""
        bar = self._bar_under(*self._point(event))
        if bar is None:
            return
        self._bars = (bar, bar) if starting or self._bars is None else (self._bars[0], bar)
        self.update()

    def _finish_bars(self) -> None:
        """Let go of the mouse after choosing bars."""
        chosen, self._bars = self._bars, None
        self.update()
        if chosen is not None:
            self.bars_chosen.emit(*sorted(chosen))

    def _paint_band(self, painter: QPainter) -> None:
        """The rectangle being dragged to select notes."""
        if self._band is None:
            return
        rect = QRectF(self._band[0], self._band[1]).normalized()
        fill = QColor(theme.score_theme().accent)
        fill.setAlpha(45)
        painter.setPen(QPen(theme.score_theme().q("accent"), 1.2))
        painter.setBrush(fill)
        painter.drawRect(rect)

    def _paint_ghost(self, painter: QPainter) -> None:
        """The head of a dragged note where it would land, and the lines it would need."""
        drag = self._drag
        if drag is None or self._layout is None:
            return
        if drag.cross is not None:
            self._paint_crossing_ghost(painter, drag)
            return
        if not drag.steps:
            return
        box = next(
            (
                b
                for b, event_id, note in self._layout.targets
                if (event_id, note) == (drag.event_id, drag.note)
            ),
            None,
        )
        if box is None:
            return
        z = self._zoom
        shift = -drag.steps * 0.5
        colour = QColor(theme.score_theme().accent)
        colour.setAlpha(150)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawEllipse(
            QRectF(
                box.left * z,
                (box.top + shift) * z,
                (box.right - box.left) * z,
                (box.bottom - box.top) * z,
            )
        )

    def _paint_crossing_ghost(self, painter: QPainter, drag: _Drag) -> None:
        """The head of a note hanging over another staff, drawn there under the mouse."""
        assert self._layout is not None
        box = next(
            (
                b
                for b, event_id, note in self._layout.targets
                if (event_id, note) == (drag.event_id, drag.note)
            ),
            None,
        )
        if box is None:
            return
        system = self._layout.systems[drag.system]
        row = next(
            (i for i, n in enumerate(system.staff_numbers) if n == drag.cross),
            None,
        )
        if row is None:
            return
        z = self._zoom
        colour = QColor(theme.score_theme().accent)
        colour.setAlpha(150)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        size = (box.right - box.left) * z
        painter.drawEllipse(QRectF(box.left * z, (system.staff_tops[row] + 1.5) * z, size, size))

    def _paint_cursor(self, painter: QPainter) -> None:
        rect = self.cursor_rect()
        if rect is None:
            return
        colour = QColor(theme.score_theme().cursor)
        style = self._cursor_style
        if style == "dot":
            c = QColor(colour)
            c.setAlpha(220)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawEllipse(rect.center(), 4.0, 4.0)
        elif style == "bounce":
            import time

            bounce = abs(math.sin(time.monotonic() * 4.0)) * 6.0
            c = QColor(colour)
            c.setAlpha(220)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawEllipse(QPointF(rect.center().x(), rect.top() - bounce), 5.0, 5.0)
        elif style == "emoji":
            font = QFont()
            font.setPixelSize(20)
            painter.setFont(font)
            painter.setPen(QColor(colour))
            painter.drawText(
                QRectF(rect.center().x() - 10, rect.top() - 24, 20, 24),
                Qt.AlignmentFlag.AlignCenter,
                self._cursor_emoji,
            )
        else:  # "bar"
            c = QColor(colour)
            c.setAlpha(210)
            painter.setPen(QPen(c, 2.5))
            x = rect.center().x()
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))

    def _paint_effects(self, painter: QPainter, z: float, top: float, bottom: float) -> None:
        """Draw compoundable visual effects on the notes at the cursor."""
        if self._layout is None:
            return
        events = self.practice.pulse_events(self._cursor)
        if not events:
            return
        accent = QColor(theme.score_theme().accent)
        for event_id, progress in events:
            box = self._layout.boxes.get(event_id)
            if box is None:
                continue
            cx = (box.left + box.right) / 2 * z
            cy = (box.top + box.bottom) / 2 * z
            if cy < top - 20 or cy > bottom + 20:
                continue
            radius = (box.right - box.left) / 2 * z
            self._paint_halo(painter, cx, cy, radius, progress, accent)
            self._paint_glow(painter, cx, cy, radius, progress, accent)
            self._paint_sparks(painter, cx, cy, radius, progress, accent)
            self._paint_stars(painter, cx, cy, radius, progress, accent)
            self._paint_hearts(painter, cx, cy, radius, progress, accent)

    def _paint_halo(
        self, painter: QPainter, cx: float, cy: float, r: float, p: float, colour: QColor
    ) -> None:
        """An expanding ring that fades as the pulse progresses."""
        if "halo" not in self.practice.effects:
            return
        fade = 1.0 - p
        ring = r * (1.0 + p * 2.0)
        c = QColor(colour)
        c.setAlpha(int(180 * fade))
        painter.setPen(QPen(c, 2.0))
        painter.setBrush(Qt.GlobalColor.transparent)
        painter.drawEllipse(QPointF(cx, cy), ring, ring)

    def _paint_glow(
        self, painter: QPainter, cx: float, cy: float, r: float, p: float, colour: QColor
    ) -> None:
        """A soft filled circle that pulses with the note."""
        if "glow" not in self.practice.effects:
            return
        glow_r = r * (1.5 + 0.5 * math.sin(math.pi * p))
        c = QColor(colour)
        c.setAlpha(int(60 * (1.0 - p)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(c)
        painter.drawEllipse(QPointF(cx, cy), glow_r, glow_r)

    def _paint_sparks(
        self, painter: QPainter, cx: float, cy: float, r: float, p: float, colour: QColor
    ) -> None:
        """Short lines radiating outward, fading as they fly."""
        if "sparks" not in self.practice.effects:
            return
        c = QColor(colour)
        c.setAlpha(int(220 * (1.0 - p)))
        painter.setPen(QPen(c, 1.5))
        for i in range(8):
            angle = i * math.tau / 8
            dist = r * (1.0 + p * 2.5)
            x0 = cx + math.cos(angle) * r * 0.8
            y0 = cy + math.sin(angle) * r * 0.8
            x1 = cx + math.cos(angle) * dist
            y1 = cy + math.sin(angle) * dist
            painter.drawLine(QPointF(x0, y0), QPointF(x1, y1))

    def _paint_stars(
        self, painter: QPainter, cx: float, cy: float, r: float, p: float, colour: QColor
    ) -> None:
        """Small five-point stars that appear and fade around the note."""
        if "stars" not in self.practice.effects:
            return
        c = QColor(colour)
        c.setAlpha(int(200 * (1.0 - p)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(c)
        for i in range(5):
            angle = i * math.tau / 5 + p * math.pi
            dist = r * (1.8 + p * 1.5)
            sx = cx + math.cos(angle) * dist
            sy = cy + math.sin(angle) * dist
            self._draw_star(painter, QPointF(sx, sy), r * 0.4 * (1.0 - p * 0.5))

    def _paint_hearts(
        self, painter: QPainter, cx: float, cy: float, r: float, p: float, colour: QColor
    ) -> None:
        """Tiny hearts that float upward from the note and fade."""
        if "hearts" not in self.practice.effects:
            return
        c = QColor(colour)
        c.setAlpha(int(200 * (1.0 - p)))
        painter.setPen(QPen(c, 1.5))
        painter.setBrush(c)
        for i in range(3):
            offset = (i - 1) * r * 1.2
            rise = p * r * 3.0
            self._draw_heart(painter, QPointF(cx + offset, cy - rise), r * 0.5 * (1.0 - p * 0.3))

    @staticmethod
    def _draw_star(painter: QPainter, centre: QPointF, radius: float) -> None:
        """Draw a five-point star at centre with the given outer radius."""
        points = []
        for i in range(10):
            angle = i * math.pi / 5 - math.pi / 2
            r = radius if i % 2 == 0 else radius * 0.4
            points.append(
                QPointF(centre.x() + math.cos(angle) * r, centre.y() + math.sin(angle) * r)
            )
        painter.drawPolygon(QPolygonF(points))

    @staticmethod
    def _draw_heart(painter: QPainter, centre: QPointF, size: float) -> None:
        """Draw a small heart at centre using two circles and a triangle."""
        s = size
        painter.drawEllipse(QPointF(centre.x() - s * 0.3, centre.y() - s * 0.2), s * 0.35, s * 0.35)
        painter.drawEllipse(QPointF(centre.x() + s * 0.3, centre.y() - s * 0.2), s * 0.35, s * 0.35)
        painter.drawPolygon(
            QPolygonF(
                [
                    QPointF(centre.x() - s * 0.65, centre.y() - s * 0.1),
                    QPointF(centre.x() + s * 0.65, centre.y() - s * 0.1),
                    QPointF(centre.x(), centre.y() + s * 0.6),
                ]
            )
        )

    # The mouse, drops and keys -----------------------------------------------------------

    def _point(self, event: QMouseEvent | QDropEvent | QDragMoveEvent) -> tuple[float, float]:
        """The written position the mouse is at, undoing the page and follow shifts."""
        position = event.position()
        x = position.x()
        y = position.y()
        if self._page_mode:
            y += self._paint_shift(self._zoom)
        elif self._follow:
            x += self._x_shift * self._zoom
        return x / self._zoom, y / self._zoom

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Select the note or rest under the mouse, ready to drag it; or report the place."""
        super().mousePressEvent(event)
        if self._layout is None or event.button() is not Qt.MouseButton.LeftButton:
            return
        if event.modifiers() & Qt.KeyboardModifier.AltModifier:
            self._choose_bars(event, starting=True)
            return
        x, y = self._point(event)
        hit = self._layout.event_at(x, y)
        self._drag = None
        self._band = None
        extend = bool(
            event.modifiers()
            & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier)
        )
        if hit is not None and extend:
            self.note_toggled.emit(hit.event_id)
        elif hit is not None:
            self.note_clicked.emit(hit.event_id)
            self.note_pressed.emit(hit.event_id, -1 if hit.note is None else hit.note)
            place = self._layout.place_at(x, y)
            self._drag = _Drag(
                hit.event_id,
                hit.note,
                event.position().y(),
                system=place.system if place else -1,
                staff=place.staff if place else -1,
            )
        else:
            self._band = (event.position(), event.position(), extend)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """While a note is held, move its ghost up or down the staff, a step at a time."""
        if self._bars is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._choose_bars(event, starting=False)
            return
        if self._band is not None and event.buttons() & Qt.MouseButton.LeftButton:
            start, _now, extend = self._band
            self._band = (start, event.position(), extend)
            self.update()
            return
        drag = self._drag
        if drag is None or not event.buttons() & Qt.MouseButton.LeftButton:
            return
        steps = round((drag.start_y - event.position().y()) / (self._zoom / 2))
        drag.ghost_y = event.position().y()
        drag.cross = self._crossed_staff(drag)
        if steps != drag.steps:
            drag.steps = steps
            self.setCursor(Qt.CursorShape.SizeVerCursor)
            self.drag_moved.emit(drag.event_id, drag.note, steps)
            self.update()

    def _crossed_staff(self, drag: _Drag) -> int | None:
        """The score staff the note hangs over, or None while it is over its own.

        The nearest staff of the system, measured from the middle of its music: over
        another staff the note changes hands, over its own it does not.
        """
        if self._layout is None or not 0 <= drag.system < len(self._layout.systems):
            return None
        system = self._layout.systems[drag.system]
        tops = system.staff_tops
        if len(tops) < 2 or not system.staff_numbers:
            return None
        here = self._staff_row_of(drag)
        if here is None:
            return None
        near = min(range(len(tops)), key=lambda i: abs(tops[i] + 2.0 - drag.ghost_y / self._zoom))
        return system.staff_numbers[near] if near != here else None

    def _staff_row_of(self, drag: _Drag) -> int | None:
        """Which row of the system's staves the dragged note lives on, or None."""
        if not 0 <= drag.system < len(self._layout.systems):
            return None
        system = self._layout.systems[drag.system]
        if drag.staff in (system.staff_numbers or ()):
            return system.staff_numbers.index(drag.staff)
        return None

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Let go: finish a dragged note, a rectangle, or a click on the bare staff."""
        if self._bars is not None:
            self._finish_bars()
            return
        band, self._band = self._band, None
        if band is not None and self._layout is not None:
            self._finish_band(*band)
        drag, self._drag = self._drag, None
        self.unsetCursor()
        if drag is not None and drag.cross is not None:
            self.update()
            self.staff_dragged.emit(drag.event_id, drag.cross)
            return
        if drag is not None and drag.steps:
            self.update()
            self.note_dragged.emit(drag.event_id, drag.note, drag.steps)

    def _finish_band(self, start: QPointF, end: QPointF, extend: bool) -> None:
        """A rectangle selects the events it touches; a mere click reports its place."""
        assert self._layout is not None
        self.update()
        if (end - start).manhattanLength() < BAND_MINIMUM:
            place = self._layout.place_at(start.x() / self._zoom, start.y() / self._zoom)
            if place is not None:
                self.place_clicked.emit(place)
            return
        left, right = sorted((start.x(), end.x()))
        top, bottom = sorted((start.y(), end.y()))
        z = self._zoom
        found = [
            event_id
            for event_id, box in self._layout.boxes.items()
            if box.right * z >= left
            and box.left * z <= right
            and box.bottom * z >= top
            and box.top * z <= bottom
        ]
        self.rectangle_selected.emit(found, extend)

    def select_all(self) -> None:
        """Ask to select every note and rest drawn."""
        if self._layout is not None:
            self.rectangle_selected.emit(list(self._layout.boxes), False)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802 - Qt's name
        """Ctrl and the wheel zoom the score; the wheel alone scrolls."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.zoom_requested.emit(1.15 if event.angleDelta().y() > 0 else 1 / 1.15)
            event.accept()
            return
        super().wheelEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Keys that edit the selected note, as commands for the staff editor."""
        command = key_command(event.key(), event.modifiers(), event.text())
        if command is None:
            super().keyPressEvent(event)
            return
        self.command.emit(command)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 - Qt's name
        """Accept symbols dragged from the palette."""
        if event.mimeData().hasFormat(SYMBOL_MIME):
            event.acceptProposedAction()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:  # noqa: N802 - Qt's name
        """Light up the note a symbol would land on."""
        if self._layout is None:
            return
        hit = self._layout.event_at(*self._point(event))
        hover = frozenset({hit.event_id}) if hit is not None else frozenset()
        if hover != self._hover:
            self._hover = hover
            self.update()
        event.acceptProposedAction()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:  # noqa: N802 - Qt's name
        """Stop lighting up a note."""
        self._hover = frozenset()
        self.update()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 - Qt's name
        """Hand over a dropped symbol with the note or the place it landed on."""
        self._hover = frozenset()
        self.update()
        if self._layout is None:
            return
        x, y = self._point(event)
        symbol = bytes(event.mimeData().data(SYMBOL_MIME).data()).decode("utf-8")
        hit = self._layout.event_at(x, y)
        place = self._layout.place_at(x, y)
        event_id = hit.event_id if hit is not None else -1
        note = hit.note if hit is not None and hit.note is not None else -1
        self.symbol_dropped.emit(symbol, event_id, note, place)
        event.acceptProposedAction()


@dataclass
class _Drag:
    """A note held by the mouse, and how many steps it has been dragged."""

    event_id: int
    note: int
    start_y: float
    steps: int = 0
    system: int = -1
    """The line of music the note is on, for crossing between the staves of a system."""
    staff: int = -1
    """Which staff of that line the note lives on."""
    cross: int | None = None
    """The staff the note hangs over, once the mouse passes over another one."""
    ghost_y: float = 0.0
    """Where the mouse is, in pixels of the view: the crossing ghost follows it."""


_KEYS = {
    Qt.Key.Key_Up: "up",
    Qt.Key.Key_Down: "down",
    Qt.Key.Key_Left: "previous",
    Qt.Key.Key_Right: "next",
    Qt.Key.Key_Delete: "rest",
    Qt.Key.Key_Backspace: "rest",
    Qt.Key.Key_Period: "dot",
    Qt.Key.Key_Plus: "sharp",
    Qt.Key.Key_Minus: "flat",
    Qt.Key.Key_Equal: "natural",
}


_CONTROL_KEYS = {
    Qt.Key.Key_C: "copy",
    Qt.Key.Key_X: "cut",
    Qt.Key.Key_V: "paste",
    Qt.Key.Key_D: "duplicate",
    Qt.Key.Key_A: "select all",
}


def _page_bottom(system: System) -> float:
    """How far down a page's last system reaches, in staff spaces."""
    return system.bottom


def key_command(key: int, modifiers: Qt.KeyboardModifier, text: str) -> str | None:
    """The editing command of a key, or None for a key that does not edit."""
    control = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
    if key in (Qt.Key.Key_Up, Qt.Key.Key_Down) and control:
        return "octave up" if key == Qt.Key.Key_Up else "octave down"
    if control:
        return _CONTROL_KEYS.get(Qt.Key(key))
    if key in _KEYS:
        return _KEYS[Qt.Key(key)]
    if text and text in "123456":
        return f"value {int(text) - 1}"
    if text and text.lower() in "abcdefg":
        return f"add {text.lower()}"
    return None

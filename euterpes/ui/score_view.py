"""The score view: the engraver's layout in the theme's colours, with the playback cursor.

It shows a selection, the marks of a practice run (right, early or late, wrong, missed) and the
chord the music waits for, and turns clicks into the events under the mouse.

The view has three ways to show a score, and one rule that holds in all of them: the layout is
drawn in *panes*, each moving some of its lines of music into place by a single offset. Painting,
the cursor, clicks, drags and rectangles all go through the same panes, so a note is found where
it is drawn whatever the mode.

- **Scroll**: one pane, every line, top to bottom.
- **Pages**: one pane per sheet of paper, the sheets stacked down the view with a gap between
  them, as a word processor shows a document. The view scrolls; the page shown is the one at the
  top of the window.
- **Follow**: the whole piece on one endless line that slides left under a cursor that stays put,
  with the clefs, key and time signatures held still at the left edge.
"""

from __future__ import annotations

import math
import time
from bisect import bisect_right
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QCursor,
    QDesktopServices,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QFontDatabase,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPixmap,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QSizePolicy, QStyle, QWidget

from euterpes import settings
from euterpes.core import note_colours
from euterpes.core.engraving import (
    Anchor,
    Box,
    CursorPlace,
    Layout,
    LayoutOptions,
    Place,
    Primitive,
    Spacing,
    System,
    Text,
    layout_score,
    pinned_signs,
)
from euterpes.core.engraving.notation import MIDDLE_LINE, TOP_LINE, y_of
from euterpes.core.model import Event, GroupKind, Score
from euterpes.core.practice import Verdict
from euterpes.paths import resource_path
from euterpes.ui import bar_handles, burst_effects, theme
from euterpes.ui.practice_display import PracticeDisplay
from euterpes.ui.score_painter import (
    Colours,
    ScorePainter,
    Shake,
    page_breaks,
    picture_ratio,
    text_width,
)

BAND_MINIMUM = 6
"""How far the mouse must move, in pixels, for a drag on the bare staff to be a rectangle."""

SYMBOL_MIME = "application/x-euterpes-symbol"
"""The kind of data a palette symbol is dragged as."""

SHEET_GAP = 18.0
"""The desk showing around and between the sheets of page mode, in pixels."""

FIT_MARGIN_SPACES = 2.5
"""The least rim of a sheet that fits the window, in staff spaces."""

FIT_MARGIN_SHARE = 0.06
"""The most a sheet that fits the window gives its rim: this share of its width."""

STAFF_SPACE_MM = 1.75
"""A staff space on paper, as the printed page has it: the page margin's unit."""

REVEAL_MARGIN = 24
"""Room kept above something scrolled into view, in pixels."""

LEDGER_REACH = 14
"""How far from the middle line a dragged note may go, in half spaces: five ledger lines."""

BOUNCE_SPACES = 2.2
"""How high the bouncing cursor rises between two notes, in staff spaces."""

FOLLOW_TOP = 12.0
SHIFT_MINIMUM = 1.5
"""How far sideways, in staff spaces, a drag must go to move a note to another beat."""
HAND_SCROLL_HOLD = 4.0
"""Seconds a hand scroll keeps playback from moving the view, unless the cursor comes back."""
"""Follow mode: the least room above the line, in pixels, when the view cannot centre it."""

BURST_HEAD = 0.9
"""The least radius a note's burst starts from, in staff spaces: big enough to see."""

_VERDICT_COLOURS = {
    Verdict.CORRECT: "success",
    Verdict.EARLY: "warning",
    Verdict.LATE: "warning",
    Verdict.WRONG: "danger",
    Verdict.MISSED: "missed",
}

_EVERYWHERE = QRectF(-1e7, -1e7, 2e7, 2e7)


def load_music_font() -> str:
    """Register the bundled Bravura font with Qt and return its family name."""
    font_id = QFontDatabase.addApplicationFont(str(resource_path("fonts", "Bravura.otf")))
    families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    return families[0] if families else "Bravura"


@dataclass(frozen=True, slots=True)
class _Pane:
    """Some lines of the layout, moved into place in the view.

    Attributes:
        systems: The lines of music it shows.
        header: Whether the title and composer are drawn in it.
        dx: What is added to the x of a layout pixel to place it in the view.
        dy: What is added to the y of a layout pixel.
        clip: Where it may paint, in pixels of the view: exactly its own lines.
        sheet: The paper drawn behind it, in pixels of the view, or None.
        top: The highest layout y it shows, in staff spaces.
        bottom: The lowest layout y it shows, in staff spaces.
    """

    systems: tuple[System, ...]
    header: bool
    dx: float
    dy: float
    clip: QRectF
    sheet: QRectF | None
    top: float
    bottom: float

    def to_layout(self, point: QPointF, zoom: float) -> tuple[float, float]:
        """The layout point, in staff spaces, under a point of the view."""
        return (point.x() - self.dx) / zoom, (point.y() - self.dy) / zoom

    def holds(self, system_index: int) -> bool:
        """Whether the line of this index is drawn in this pane."""
        return any(system.index == system_index for system in self.systems)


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
    staff_dragged = Signal(int, int, int)
    note_shifted = Signal(int, object)
    """A note dragged sideways and let go: its event id, and the written position it landed on."""
    """A note dragged onto the other staff of its instrument: event, that staff, steps moved."""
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
    bar_insert_requested = Signal(int, object)
    """A ⊕ was clicked: the bar index the new bar goes before, and its staff or None."""
    bar_dragged = Signal(int, int, int)
    """A bar was dragged with a Bar tool: its index, where it was let go, and the staff."""
    page_changed = Signal()
    titles_requested = Signal()
    """The titles at the head of the score were double-clicked: change them."""
    """Page mode turned to another page, or the pages were laid out again."""

    FOLLOW_LEAD_SPACES = 5.0
    """The least room between the held signs and the cursor in follow mode, in staff spaces."""

    FOLLOW_LEAD_SHARE = 0.2
    """Where follow mode holds the cursor: this share of the view's width past the signs."""

    def __init__(self, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._painter = ScorePainter(music_font)
        self._score: Score | None = None
        self._seconds_at: Callable[[Fraction], float] | None = None
        self._layout: Layout | None = None
        self._panes: tuple[_Pane, ...] = ()
        self._zoom = 9.0
        self._spacing = Spacing.ENGRAVED
        self._cursor: Fraction | None = None
        self._cursor_style: str = "bar"
        self._cursor_size = 100
        self._cursor_emoji: str = "🎵"
        self._selected: frozenset[int] = frozenset()
        self._awaited: frozenset[int] = frozenset()
        self._marks: Mapping[int, Verdict] = {}
        self._reading_aids = (False, False)
        """Whether sharps and flats, and whether note names, are coloured."""
        self._note_colours: dict[tuple[int, int], QColor] = {}
        self._note_event_colours: dict[int, QColor] = {}
        self._drag: _Drag | None = None
        self._band: tuple[QPointF, QPointF, bool, bool] | None = None
        self._pan: tuple[QPointF, int, int] | None = None
        """Where the middle button was pressed, on the screen, and the scroll bars then."""
        self._on_link = False
        """Whether the mouse rests on a link, showing the pointing hand."""
        self.setMouseTracking(True)  # to show the hand over a link without a button held
        self._hover: frozenset[int] = frozenset()
        self._loop: tuple[Fraction, Fraction] | None = None
        self._bars: tuple[int, int] | None = None
        self._bar_drag: bar_handles.BarDrag | None = None
        self._page_mode = False
        self._pages: list[list[System]] = []
        self._page_width = 0.0
        self._page_height = 0.0
        self._follow = False
        self._x_shift = 0.0
        self._margin_mm = 20.0
        self._line_space = 8.0
        self._staff_space = 7.0
        self._title_gaps = (1.2, 0.6)
        self._pinned: tuple[tuple[Primitive, ...], float] = ((), 0.0)
        self._pinned_bar: int | None = None
        self._watched: QWidget | None = None
        self._hand_scrolled: float | None = None
        """When the view was last scrolled by hand (wheel, scroll bar, middle button)."""
        self.clock: Callable[[], float] = time.monotonic
        self.practice = PracticeDisplay()
        """The shadow, pulse and duration bars shown while practicing."""
        self.key_sink: QWidget | None = None
        """A widget that takes the keys instead of the score, such as the piano while practicing."""
        self.writes_on_rests: Callable[[], bool] = lambda: False
        """Whether a click on a rest writes a note into it (Edit state, the value tool armed)."""
        self.move_armed: Callable[[], bool] = lambda: False
        """Whether the Move tool is armed: only then does a press on a note start a drag."""
        self.bar_armed: Callable[[], bool] = lambda: False
        """Whether a Bar tool is armed: the bar lines show their ⊕ and bars can be dragged."""
        self.bar_per_staff: Callable[[], bool] = lambda: False
        """Whether the armed Bar tool works on one staff: each staff then has its own ⊕."""
        self.text_armed: Callable[[], bool] = lambda: False
        """Whether a lyrics, chord, text or emoji tool is armed: shows an I-beam text cursor."""
        self.span_waiting: Callable[[], bool] = lambda: False
        """Whether a span tool holds an anchor: the cross pointer shows it waits (ADR 9 §4)."""
        self.pointer_miniature: Callable[[float], QPixmap | None] | None = None
        """The armed tool's icon carried at the pointer, by the screen's scale; None disarmed."""
        self._pointer_at: QPointF | None = None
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
        self._pinned_bar = None
        self._colour_notes()
        self._relayout()

    def set_reading_aids(self, accidentals: bool, names: bool) -> None:
        """Colour sharps and flats, and/or every note by its name, in the colours of Options."""
        self._reading_aids = (accidentals, names)
        self._colour_notes()
        self.update()

    def _colour_notes(self) -> None:
        """Work out each note's colour once, not at every paint."""
        accidentals, names = self._reading_aids
        if self._score is None or not (accidentals or names):
            self._note_colours = {}
            self._note_event_colours = {}
            return
        palette = {key: QColor(settings.note_colour(key)) for key in note_colours.KEYS}
        keys = note_colours.note_keys(self._score, accidentals, names)
        self._note_colours = {note: palette[key] for note, key in keys.items()}
        events = note_colours.event_keys(self._score, accidentals, names)
        self._note_event_colours = {event: palette[key] for event, key in events.items()}

    def tick_animation(self) -> None:
        """Redraw while something moves on its own: the awaited chord, a burst, a held key."""
        practice = self.practice
        if (practice.pulse and self._awaited) or practice.bursting or practice.holding:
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

    @property
    def layout(self) -> Layout | None:
        """The current layout, or None before a score is shown."""
        return self._layout

    # The three ways to show the score -------------------------------------------------------

    def set_page_mode(self, enabled: bool) -> None:
        """Show the score on sheets of paper, or as one long scroll."""
        if self._page_mode == enabled:
            return
        self._page_mode = enabled
        if enabled:
            self._follow = False
        self._relayout()

    def set_follow_mode(self, enabled: bool) -> None:
        """Slide the music past a cursor that stays put, or scroll as usual."""
        if self._follow == enabled:
            return
        self._follow = enabled
        if enabled:
            self._page_mode = False
        self._x_shift = 0.0
        self._pinned_bar = None
        self._relayout()

    @property
    def page_mode(self) -> bool:
        """Whether the score is shown on sheets of paper."""
        return self._page_mode

    @property
    def follow_mode(self) -> bool:
        """Whether the bars move past a fixed cursor, instead of the cursor moving."""
        return self._follow

    def set_page_size(self, width: float, height: float) -> None:
        """Choose the paper of page mode, in staff spaces; 0 fits the window."""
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
    def page_count(self) -> int:
        """How many sheets the score fills; 1 when not in page mode."""
        return max(len(self._pages), 1) if self._page_mode else 1

    @property
    def page(self) -> int:
        """The sheet at the top of the window, from the first."""
        if not self._page_mode or not self._panes:
            return 0
        area = self._scroll_area()
        top = area.verticalScrollBar().value() if area is not None else 0
        height = area.viewport().height() if area is not None else self.height()
        probe = top + height / 3
        for index, pane in enumerate(self._panes):
            if pane.sheet is not None and pane.sheet.bottom() + SHEET_GAP / 2 >= probe:
                return index
        return len(self._panes) - 1

    def turn_page(self, step: int) -> None:
        """Go ``step`` sheets on, staying within the score."""
        if not self._page_mode or not self._panes:
            return
        self.note_hand_scroll()
        page = min(max(self.page + step, 0), len(self._panes) - 1)
        sheet = self._panes[page].sheet
        if sheet is not None:
            self._scroll_to(int(sheet.top() - SHEET_GAP / 2))
        self.page_changed.emit()

    @property
    def x_shift(self) -> float:
        """How far follow mode has moved the music along, in staff spaces."""
        return self._x_shift

    def follow_anchor(self) -> float:
        """Where follow mode holds the cursor, in pixels from the view's left edge."""
        signs = self._pinned[1] * self._zoom
        return signs + max(
            self.FOLLOW_LEAD_SPACES * self._zoom, self.FOLLOW_LEAD_SHARE * self.width()
        )

    # Look of the cursor, selection and marks ------------------------------------------------

    def set_cursor_style(self, style: str, emoji: str = "", size: int = 100) -> None:
        """Change how the cursor looks.

        Args:
            style: 'bar', 'dot', 'bounce', 'emoji' or 'bounce_emoji'.
            emoji: The emoji for the two emoji styles; the last one is kept when empty.
            size: How big the dot or emoji is, in percent of the usual.
        """
        self._cursor_style = style
        self._cursor_size = min(max(size, 40), 300)
        if emoji:
            self._cursor_emoji = emoji
        self.update()

    def select(self, event_ids: Iterable[int]) -> None:
        """Highlight these events; a single one is scrolled into view."""
        chosen = frozenset(event_ids)
        if chosen != self._selected:
            self._selected = chosen
            self.update()
            if len(chosen) == 1:
                rect = self.event_rect(next(iter(chosen)))
                if rect is not None:
                    self.reveal(rect)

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

    # Where things are -------------------------------------------------------------------------

    def cursor_rect(self) -> QRectF | None:
        """Where the cursor is drawn, in pixels of the view, for scrolling it into view."""
        place = self._cursor_place()
        pane = self._pane_of(place.system) if place is not None else None
        if place is None or pane is None:
            return None
        z = self._zoom
        top = place.top * z + pane.dy
        return QRectF(place.x * z + pane.dx - 40, top, 80, (place.bottom - place.top) * z)

    def view_point(self, x: float, y: float) -> QPointF:
        """The point of the view that shows a layout point given in staff spaces."""
        pane = min(
            self._panes,
            key=lambda p: max(p.top - y, y - p.bottom, 0.0),
            default=None,
        )
        dx, dy = (pane.dx, pane.dy) if pane is not None else (0.0, 0.0)
        return QPointF(x * self._zoom + dx, y * self._zoom + dy)

    def event_rect(self, event_id: int) -> QRectF | None:
        """Where an event's heads or rest are drawn, in pixels of the view; None if not drawn."""
        if self._layout is None:
            return None
        box = self._layout.box_of(event_id)
        if box is None:
            return None
        centre = (box.top + box.bottom) / 2
        pane = next(
            (
                pane
                for pane in self._panes
                if any(s.top <= centre <= s.bottom for s in pane.systems)
            ),
            None,
        )
        if pane is None:
            return None
        z = self._zoom
        return QRectF(
            box.left * z + pane.dx,
            box.top * z + pane.dy,
            (box.right - box.left) * z,
            (box.bottom - box.top) * z,
        )

    def reveal(self, rect: QRectF) -> None:
        """Scroll so a part of the view shows: by whole sheets in page mode when they fit."""
        area = self._scroll_area()
        if area is None:
            return
        bar = area.verticalScrollBar()
        height = area.viewport().height()
        if rect.top() < bar.value() or rect.bottom() > bar.value() + height:
            margin = min(REVEAL_MARGIN, max((height - rect.height()) / 2, 0.0))
            target = rect.top() - margin
            sheet = self._sheet_holding(rect)
            if sheet is not None and sheet.height() + SHEET_GAP <= height:
                target = sheet.top() - SHEET_GAP / 2
            bar.setValue(int(target))
            self.page_changed.emit()
        across = area.horizontalScrollBar()
        width = area.viewport().width()
        if rect.left() < across.value() or rect.right() > across.value() + width:
            across.setValue(int(rect.center().x() - width / 2))

    def note_hand_scroll(self, *_action: object) -> None:
        """The person moved the view: playback leaves it there for a while (G21)."""
        self._hand_scrolled = self.clock()

    def follow_held(self, cursor: QRectF | None) -> bool:
        """Whether playback should leave the view where the person scrolled it.

        A hand scroll holds it for :data:`HAND_SCROLL_HOLD` seconds after the last move, or
        until the cursor is in sight again; from then on the view follows as usual.
        """
        if self._hand_scrolled is None:
            return False
        quiet = self.clock() - self._hand_scrolled >= HAND_SCROLL_HOLD
        if quiet or (cursor is not None and self._in_sight(cursor)):
            self._hand_scrolled = None
            return False
        return True

    def _in_sight(self, rect: QRectF) -> bool:
        area = self._scroll_area()
        if area is None:
            return True
        across, down = area.horizontalScrollBar().value(), area.verticalScrollBar().value()
        viewport = area.viewport()
        return QRectF(across, down, viewport.width(), viewport.height()).contains(rect)

    def _sheet_holding(self, rect: QRectF) -> QRectF | None:
        for pane in self._panes:
            if pane.sheet is not None and pane.sheet.contains(rect.center()):
                return pane.sheet
        return None

    def _scroll_area(self) -> QAbstractScrollArea | None:
        """The scroll area the view sits in, if any."""
        widget = self.parentWidget()
        while widget is not None and not isinstance(widget, QAbstractScrollArea):
            widget = widget.parentWidget()
        return widget

    def _scroll_to(self, y: int) -> None:
        area = self._scroll_area()
        if area is not None:
            area.verticalScrollBar().setValue(y)

    def _cursor_place(self) -> CursorPlace | None:
        if self._layout is None or self._cursor is None:
            return None
        return self._layout.cursor(self._cursor)

    def _pane_of(self, system_index: int) -> _Pane | None:
        return next((pane for pane in self._panes if pane.holds(system_index)), None)

    def _pane_at(self, point: QPointF) -> _Pane | None:
        """The pane under a point, or the nearest one."""
        best: tuple[float, _Pane] | None = None
        for pane in self._panes:
            if pane.clip.contains(point):
                return pane
            distance = max(pane.clip.top() - point.y(), point.y() - pane.clip.bottom(), 0.0)
            if best is None or distance < best[0]:
                best = (distance, pane)
        return best[1] if best else None

    def _to_layout(self, point: QPointF) -> tuple[float, float] | None:
        """The layout point under a point of the view, in staff spaces; None off the music."""
        if self._follow and self._x_shift > 0 and point.x() < self._pinned[1] * self._zoom:
            return None  # the held signs cover the music sliding under them
        pane = self._pane_at(point)
        return pane.to_layout(point, self._zoom) if pane is not None else None

    # Layout -------------------------------------------------------------------------------

    def _relayout(self) -> None:
        """Lay the score out again for the mode, the width and the zoom, then place it."""
        if self._score is None:
            self._layout = None
            self._panes = ()
            self._pages = []
            self.update()
            return
        options = LayoutOptions(
            width=self._line_width(),
            spacing=self._spacing,
            title=not self._follow,
            single_line=self._follow,
            system_distance=self._line_space,
            staff_distance=self._staff_space,
            title_gap=self._title_gaps[0],
            subtitle_gap=self._title_gaps[1],
            picture_ratio=picture_ratio,
            text_width=text_width,
        )
        self._layout = layout_score(self._score, options, self._seconds_at)
        self._arrange()

    def _room(self) -> QSize:
        """The room the window gives the score, the same whether scroll bars show or not."""
        area = self._scroll_area()
        if area is None:
            return self.size()
        room = area.maximumViewportSize()
        extent = self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        return QSize(max(room.width() - extent, 100), max(room.height(), 100))

    def _fixed_paper(self) -> bool:
        return self._page_width > 0.0 and self._page_height > 0.0

    def _sheet(self) -> tuple[float, float]:
        """The sheet of page mode, width and height in staff spaces."""
        if self._fixed_paper():
            return self._page_width, self._page_height
        room = self._room()
        z = self._zoom
        return (
            max((room.width() - 2 * SHEET_GAP) / z, 30.0),
            max((room.height() - 2 * SHEET_GAP) / z, 24.0),
        )

    def sheet_margin(self) -> float:
        """The blank rim of a sheet, in staff spaces: the page margin on real paper.

        A sheet that fits the window keeps a narrower rim, so a small window still has room
        for the music.
        """
        margin = self._margin_mm / STAFF_SPACE_MM
        if self._fixed_paper():
            return margin
        room = self._room().width() / self._zoom
        return max(FIT_MARGIN_SPACES, min(margin, room * FIT_MARGIN_SHARE))

    def set_layout_spacing(
        self,
        margin_mm: float,
        line_space: float,
        staff_space: float,
        title_gaps: tuple[float, float] = (1.2, 0.6),
    ) -> None:
        """Choose the page margin and the room between lines, staves and title lines.

        The margin is in millimetres, the rest in staff spaces; ``title_gaps`` is the room under
        the title and the room above the composer.
        """
        spacing = (margin_mm, line_space, staff_space, title_gaps)
        if spacing != (self._margin_mm, self._line_space, self._staff_space, self._title_gaps):
            self._margin_mm, self._line_space, self._staff_space, self._title_gaps = spacing
            self._relayout()

    def _line_width(self) -> float:
        """The room for one line of music, in staff spaces."""
        if self._page_mode:
            return max(self._sheet()[0] - 2 * self.sheet_margin(), 20.0)
        return max(self._room().width() / self._zoom - 4.0, 30.0)

    def _arrange(self) -> None:
        """Place the laid-out lines in the view: panes, the view's size, the follow shift."""
        if self._layout is None:
            return
        if self._page_mode:
            self._arrange_pages()
        elif self._follow:
            self._pages = []
            self.setMinimumSize(320, int(self._layout.height * self._zoom) + 16)
            self._recentre_follow()
        else:
            self._pages = []
            self._panes = (
                _Pane(self._layout.systems, True, 0.0, 0.0, _EVERYWHERE, None, -1e6, 1e6),
            )
            self.setMinimumSize(320, int(self._layout.height * self._zoom) + 24)
        self.page_changed.emit()
        self.update()

    def _arrange_pages(self) -> None:
        """Stack the sheets down the view, each with the lines that fit on it."""
        assert self._layout is not None
        z = self._zoom
        width, height = self._sheet()
        margin = self.sheet_margin()
        self._pages = page_breaks(self._layout, height - 2 * margin)
        sheet_width = width * z
        wide = int(sheet_width + 2 * SHEET_GAP) if self._fixed_paper() else 320
        left = max((max(self.width(), wide) - sheet_width) / 2, SHEET_GAP)
        layout_left = min((s.left for s in self._layout.systems), default=0.0)
        panes = []
        y = SHEET_GAP
        for index, systems in enumerate(self._pages):
            top = 0.0 if index == 0 or not systems else systems[0].top - 1.0
            bottom = systems[-1].bottom + 0.5 if systems else top + height - 2 * margin
            # A line taller than the sheet's room (a big score on a small window) stretches
            # its sheet: a line is never cut, and the view scrolls over it.
            content = (systems[-1].bottom if systems else top) - top
            sheet = QRectF(left, y, sheet_width, max(height, content + 2 * margin) * z)
            dx = left + (margin - layout_left) * z
            dy = sheet.top() + margin * z - top * z
            clip = QRectF(sheet.left(), top * z + dy, sheet_width, (bottom - top) * z)
            panes.append(_Pane(tuple(systems), index == 0, dx, dy, clip, sheet, top, bottom))
            y = sheet.bottom() + SHEET_GAP
        self._panes = tuple(panes)
        self.setMinimumSize(wide, int(y))

    def _recentre_follow(self) -> None:
        """Slide the endless line so the cursor stands at the anchor, and hold the signs."""
        if self._layout is None or self._score is None:
            return
        place = self._cursor_place()
        system = self._layout.systems[0] if self._layout.systems else None
        if system is not None:
            position = self._cursor if self._cursor is not None else system.start
            bar = self._score.bar_at(position)
            index = bar.index if bar is not None else 0
            if index != self._pinned_bar:
                self._pinned = pinned_signs(self._score, system, position)
                self._pinned_bar = index
        shift = max(place.x - self.follow_anchor() / self._zoom, 0.0) if place else 0.0
        self._x_shift = shift
        top, bottom = (system.top, system.bottom) if system is not None else (0.0, 0.0)
        z = self._zoom
        # The one line rides the middle of the view, as the track of a rhythm game does.
        dy = max(self.height() / 2 - (top + bottom) / 2 * z, FOLLOW_TOP - top * z)
        self._panes = (
            _Pane(self._layout.systems, False, -shift * z, dy, _EVERYWHERE, None, top, bottom),
        )

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Lay the score out again when the room for a line changes, else place it again."""
        super().resizeEvent(event)
        self._refit()

    def showEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt's name
        """Watch the window around the view: its size sets the lines and the sheets."""
        super().showEvent(event)
        viewport = self.parentWidget()
        if viewport is not None and viewport is not self._watched:
            if self._watched is not None:
                self._watched.removeEventFilter(self)
            viewport.installEventFilter(self)
            self._watched = viewport
            area = self._scroll_area()
            if area is not None:
                area.setFocusProxy(self)  # keys meant for the sheets reach the sheets
                for bar in (area.verticalScrollBar(), area.horizontalScrollBar()):
                    bar.actionTriggered.connect(self.note_hand_scroll)
        self._refit()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt's name
        """Refit when the window around the view changes size."""
        if watched is self._watched and event.type() == QEvent.Type.Resize:
            self._refit()
        return super().eventFilter(watched, event)

    def _refit(self) -> None:
        if self._layout is None:
            return
        if not self._follow and abs(self._line_width() - self._layout.options_width) > 0.01:
            self._relayout()
        else:
            self._arrange()

    # Painting -------------------------------------------------------------------------------

    def colours(self) -> Colours:
        """The colours of the current theme, with marks, the awaited chord and the selection."""
        current = theme.score_theme()
        events = {
            event: current.q(_VERDICT_COLOURS[verdict]) for event, verdict in self._marks.items()
        }
        events.update(dict.fromkeys(self._awaited, current.q("accent")))
        events.update(dict.fromkeys(self._selected | self._hover, current.q("highlight")))
        scales = self.practice.scales(self._cursor, self._awaited)
        return Colours(
            current.q("paper"),
            current.q("ink"),
            events,
            scales,
            self._note_colours,
            self._note_event_colours,
            self._shakes(),
        )

    def _shakes(self) -> dict[int, Shake]:
        """The notes hit just now, to draw grown and shaken about their heads."""
        if self._layout is None:
            return {}
        found = {}
        for event_id, scale, dx in self.practice.shaking():
            box = self._layout.boxes.get(event_id)
            if box is not None:
                centre = ((box.left + box.right) / 2, (box.top + box.bottom) / 2)
                found[event_id] = Shake(centre[0], centre[1], scale, dx)
        return found

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the sheets, the music that shows, the cursor and the held signs."""
        painter = QPainter(self)
        colours = self.colours()
        desk = QColor(colours.paper).darker(112) if self._page_mode else colours.paper
        painter.fillRect(self.rect(), desk)
        if self._layout is not None:
            exposed = QRectF(event.rect())
            for pane in self._panes:
                if pane.clip.intersects(exposed) or (
                    pane.sheet is not None and pane.sheet.intersects(exposed)
                ):
                    self._paint_pane(painter, pane, exposed, colours)
            self._paint_pinned(painter, colours)
        self._paint_band(painter)
        self._paint_miniature(painter)
        painter.end()

    def _paint_miniature(self, painter: QPainter) -> None:
        """The armed tool's icon, centred on the pointer as a drag ghost is (ADR 9 §3)."""
        if (
            self.pointer_miniature is None
            or self._pointer_at is None
            or self._drag is not None
            or self._hover
        ):
            return
        pixmap = self.pointer_miniature(self.devicePixelRatioF())
        if pixmap is None:
            return
        size = QPointF(pixmap.width(), pixmap.height()) / pixmap.devicePixelRatio()
        painter.drawPixmap(self._pointer_at - size / 2, pixmap)

    def _paint_pane(
        self, painter: QPainter, pane: _Pane, exposed: QRectF, colours: Colours
    ) -> None:
        assert self._layout is not None
        z = self._zoom
        if pane.sheet is not None:
            shadow = QColor(theme.score_theme().q("text_muted"))
            shadow.setAlpha(70)
            painter.fillRect(pane.sheet.adjusted(3.0, 3.0, 3.0, 3.0), shadow)
            painter.fillRect(pane.sheet, colours.paper)
        shown = pane.clip.intersected(exposed)
        top = max((shown.top() - pane.dy) / z, pane.top) * z
        bottom = min((shown.bottom() - pane.dy) / z, pane.bottom) * z
        painter.save()
        painter.setClipRect(pane.clip)
        painter.translate(pane.dx, pane.dy)
        self._paint_loop(painter, pane)
        systems = [s for s in pane.systems if s.bottom * z >= top and s.top * z <= bottom]
        self._painter.paint(painter, self._layout, z, colours, systems, header=pane.header)
        self.practice.paint(painter, self._layout, z, self._marks, top, bottom, self._cursor)
        place = self._cursor_place()
        if place is not None and pane.holds(place.system):
            self._paint_cursor(painter, place)
        if self._drag is not None and self._drag.pane is pane:
            self._paint_ghost(painter)
        if self.bar_armed():
            shown = [h for h in self._bar_handles() if pane.holds(h.system)]
            accent = QColor(theme.score_theme().accent)
            bar_handles.paint(painter, shown, z, accent, colours.paper)
        painter.restore()
        self._paint_effects(painter, pane)

    def _paint_pinned(self, painter: QPainter, colours: Colours) -> None:
        """Follow mode: hold the clefs, keys and time still at the left over the moving bars."""
        items, right = self._pinned
        if not self._follow or self._x_shift <= 0 or not items:
            return
        z = self._zoom
        edge = right * z
        painter.fillRect(QRectF(0.0, 0.0, edge, self.height()), colours.paper)
        fade = QLinearGradient(edge, 0.0, edge + 1.5 * z, 0.0)
        fade.setColorAt(0.0, colours.paper)
        clear = QColor(colours.paper)
        clear.setAlpha(0)
        fade.setColorAt(1.0, clear)
        painter.fillRect(QRectF(edge, 0.0, 1.5 * z, self.height()), fade)
        painter.save()
        painter.translate(0.0, self._panes[0].dy if self._panes else 0.0)
        for item in items:
            self._painter.primitive(painter, item, z, colours)
        painter.restore()

    def _paint_loop(self, painter: QPainter, pane: _Pane) -> None:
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
            if bottom >= pane.top and top <= pane.bottom:
                painter.drawRect(QRectF(left * z, top * z, (right - left) * z, (bottom - top) * z))

    def _shown_loop(self) -> tuple[Fraction, Fraction] | None:
        """The region shaded now.

        Where a dragged bar would go, else the bars being chosen with Alt, else the loop.
        """
        drag = self._bar_drag
        if drag is not None and drag.moved and drag.target is not None and self._score:
            bar = self._score.bars[drag.target]
            return bar.start, bar.end
        if self._bars is not None and self._score is not None:
            bars = self._score.bars
            low, high = sorted(self._bars)
            return bars[low].start, bars[high].end
        return self._loop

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
        """Every note being dragged, where it would land, with the ledger lines it would need."""
        drag = self._drag
        if drag is None or self._layout is None:
            return
        if drag.cross is not None:
            self._paint_crossing_ghost(painter, drag)
            return
        if not drag.steps:
            return
        moving = (
            self._selected
            if drag.event_id in self._selected and len(self._selected) > 1
            else frozenset({drag.event_id})
        )
        for box, event_id, note in self._layout.targets:
            if event_id not in moving or note is None:
                continue
            if len(moving) == 1 and note != drag.note:
                continue
            top = self._staff_top_of(box)
            if top is None:
                continue
            middle = (box.top + box.bottom) / 2
            position = round((top + 2.0 - middle) * 2) + drag.steps
            self._ghost_head(painter, box, top, position)

    def _staff_top_of(self, box: Box) -> float | None:
        """The top line of the staff a head's box sits on, in staff spaces."""
        assert self._layout is not None
        middle = (box.top + box.bottom) / 2
        system = next(
            (s for s in self._layout.systems if s.top - 6 <= middle <= s.bottom + 6), None
        )
        if system is None or not system.staff_tops:
            return None
        return min(system.staff_tops, key=lambda top: abs(top + 2.0 - middle))

    def _ghost_head(self, painter: QPainter, box: Box, top: float, position: int) -> None:
        """A see-through head at a staff position, and its ledger lines beyond the staff."""
        z = self._zoom
        colour = QColor(theme.score_theme().accent)
        colour.setAlpha(150)
        y = y_of(position, top)
        height = box.bottom - box.top
        width = box.right - box.left
        painter.setPen(QPen(colour, max(z * 0.12, 1.2)))
        outside = range(-6, position - 1, -2) if position <= -6 else range(6, position + 1, 2)
        for line in outside if abs(position) >= 6 else ():
            ledger = y_of(line, top) * z
            painter.drawLine(
                QPointF((box.left - 0.35) * z, ledger), QPointF((box.right + 0.35) * z, ledger)
            )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawEllipse(QRectF(box.left * z, (y - height / 2) * z, width * z, height * z))

    def _target_box(self, drag: _Drag) -> Box | None:
        """The box of the head being dragged."""
        assert self._layout is not None
        return next(
            (
                b
                for b, event_id, note in self._layout.targets
                if (event_id, note) == (drag.event_id, drag.note)
            ),
            None,
        )

    def _paint_crossing_ghost(self, painter: QPainter, drag: _Drag) -> None:
        """The head of a note going to its other staff, drawn there at the pitch it lands on."""
        assert self._layout is not None
        box = self._target_box(drag)
        if box is None:
            return
        system = self._layout.systems[drag.system]
        row = next(
            (i for i, n in enumerate(system.staff_numbers) if n == drag.cross),
            None,
        )
        if row is None:
            return
        self._ghost_head(painter, box, system.staff_tops[row], drag.landing)

    def _bounce(self, place: CursorPlace) -> float:
        """How high the bouncing cursor is, from 0 on a note's onset to 1 between two notes."""
        if self._layout is None or self._cursor is None:
            return 0.0
        stops = [stop.position for stop in self._layout.systems[place.system].stops]
        at = bisect_right(stops, self._cursor) - 1
        if at < 0 or at + 1 >= len(stops):
            return 0.0
        span = stops[at + 1] - stops[at]
        share = float((self._cursor - stops[at]) / span) if span else 0.0
        return math.sin(math.pi * share)

    def _paint_cursor(self, painter: QPainter, place: CursorPlace) -> None:
        z = self._zoom
        x = place.x * z
        top = place.top * z
        bottom = place.bottom * z
        colour = QColor(theme.score_theme().cursor)
        style = self._cursor_style
        size = self._cursor_size / 100.0
        if style == "dot":
            colour.setAlpha(220)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(colour)
            painter.drawEllipse(QPointF(x, top + 0.6 * z), 0.45 * z * size, 0.45 * z * size)
        elif style == "bounce":
            # The ball lands on each note as it sounds and arcs up between two notes.
            lift = self._bounce(place) * BOUNCE_SPACES * z
            colour.setAlpha(225)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(colour)
            painter.drawEllipse(QPointF(x, top + 0.6 * z - lift), 0.5 * z * size, 0.5 * z * size)
        elif style in ("emoji", "bounce_emoji"):
            lift = self._bounce(place) * BOUNCE_SPACES * z if style == "bounce_emoji" else 0.0
            font = QFont()
            font.setPixelSize(max(int(2.2 * z * size), 12))
            painter.setFont(font)
            painter.setPen(colour)
            painter.drawText(
                QRectF(
                    x - 1.5 * z * size, top - 2.2 * z * size - lift, 3.0 * z * size, 2.6 * z * size
                ),
                Qt.AlignmentFlag.AlignCenter,
                self._cursor_emoji,
            )
        else:  # "bar"
            colour.setAlpha(210)
            painter.setPen(QPen(colour, 2.5))
            painter.drawLine(QPointF(x, top), QPointF(x, bottom))

    def _paint_effects(self, painter: QPainter, pane: _Pane) -> None:
        """Burst the notes just hit, every chosen effect at once, free to fly past the lines.

        They are clipped to the sheet in page mode and to the view otherwise, not to the
        pane's lines, and drawn only by the pane whose lines hold the note.
        """
        bursts = self.practice.bursts()
        if not bursts or self._layout is None:
            return
        z = self._zoom
        palette = theme.score_theme()
        painter.save()
        painter.setClipRect(pane.sheet if pane.sheet is not None else QRectF(self.rect()))
        painter.translate(pane.dx, pane.dy)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for event_id, progress, role in bursts:
            box = self._layout.boxes.get(event_id)
            if box is None or not pane.top <= (box.top + box.bottom) / 2 <= pane.bottom:
                continue
            cx = (box.left + box.right) / 2 * z
            cy = (box.top + box.bottom) / 2 * z
            radius = max((box.right - box.left) / 2, BURST_HEAD) * z
            burst_effects.paint(
                painter,
                self.practice.effects,
                QPointF(cx, cy),
                radius,
                progress,
                QColor(palette.q(role)),
                event_id,
            )
        painter.restore()

    def _bar_under(self, point: QPointF) -> int | None:
        """The index of the bar under a point of the view, or None off the music."""
        if self._layout is None or self._score is None:
            return None
        found = self._to_layout(point)
        position = self._layout.position_at(*found) if found is not None else None
        if position is None:
            return None
        return next(
            (bar.index for bar in self._score.bars if bar.start <= position < bar.end), None
        )

    def _choose_bars(self, event: QMouseEvent, starting: bool) -> None:
        """Alt and the mouse: begin choosing bars where it is pressed, and follow it."""
        bar = self._bar_under(event.position())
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

    # Bar tools --------------------------------------------------------------------------------

    def _bar_handles(self) -> list[bar_handles.Handle]:
        """The ⊕ signs that show while a Bar tool is armed."""
        if self._layout is None or self._score is None:
            return []
        return bar_handles.handles(self._layout, self._score.bars, self.bar_per_staff())

    def _press_with_bar_tool(self, event: QMouseEvent) -> bool:
        """A press with a Bar tool: on a ⊕ it asks for a bar; on a bar it may become a drag."""
        found = self._to_layout(event.position())
        if found is None or self._layout is None:
            return False
        handle = bar_handles.handle_at(self._bar_handles(), *found)
        if handle is not None:
            self.bar_insert_requested.emit(handle.index, handle.staff)
            return True
        bar = self._bar_under(event.position())
        place = self._layout.place_at(*found)
        if bar is None or place is None:
            return False
        self._bar_drag = bar_handles.BarDrag(event.position(), bar, place.staff)
        return True

    def _drag_bar(self, position: QPointF) -> None:
        """Follow a bar being dragged, shading the bar it would change places with."""
        drag = self._bar_drag
        assert drag is not None
        far = (position - drag.start).manhattanLength() >= QApplication.startDragDistance()
        drag.moved = drag.moved or far
        if drag.moved:
            drag.target = self._bar_under(position)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.update()

    def _drop_bar(self) -> None:
        """The button let go: a drag to another bar moves; anything less is a click."""
        drag, self._bar_drag = self._bar_drag, None
        assert drag is not None
        self.unsetCursor()
        self.update()
        if drag.moved and drag.target is not None and drag.target != drag.bar:
            self.bar_dragged.emit(drag.bar, drag.target, drag.staff)
            return
        found = self._to_layout(drag.start)
        if found is None or self._layout is None:
            return
        hit = self._layout.event_at(*found)
        if hit is not None:
            self.note_clicked.emit(hit.event_id)
            self.note_pressed.emit(hit.event_id, -1 if hit.note is None else hit.note)
        elif (place := self._layout.place_at(*found)) is not None:
            self.place_clicked.emit(self._in_bar(place, drag.bar))

    def _in_bar(self, place: Place, bar: int | None) -> Place:
        """A click's place, at the start of the bar it was in when a Bar tool wants the bar.

        A place is otherwise at the nearest moment, which near a bar's end is the next bar's.
        """
        if bar is None or self._score is None or not self.bar_armed():
            return place
        return replace(place, position=self._score.bars[bar].start)

    def _words_at(self, x: float, y: float) -> Text | None:
        """The line of words set under the music at a point of the layout, or None."""
        assert self._layout is not None
        last = self._layout.systems[-1] if self._layout.systems else None
        if last is None or not last.staff_tops or y < max(last.staff_tops) + 8.0:
            return None
        for item in last.items:
            if isinstance(item, Text) and item.event_id is None and item.size >= 1.0:
                width = len(item.text) * 0.52 * item.size
                left = item.x - (
                    width / 2
                    if item.anchor is Anchor.CENTRE
                    else width
                    if item.anchor is Anchor.RIGHT
                    else 0.0
                )
                if left <= x <= left + width and item.y - item.size <= y <= item.y + 0.4:
                    return item
        return None

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Select the note or rest under the mouse, ready to drag it; or report the place."""
        super().mousePressEvent(event)
        if event.button() is Qt.MouseButton.MiddleButton:
            self._start_pan(event)
            return
        if event.button() is Qt.MouseButton.RightButton:
            self.command.emit("disarm")  # a right-click stops the armed tool (ADR 9 §3)
            return
        if self._layout is None or event.button() is not Qt.MouseButton.LeftButton:
            return
        if event.modifiers() & Qt.KeyboardModifier.AltModifier:
            self._choose_bars(event, starting=True)
            return
        self._drag = None
        self._band = None
        self._bar_drag = None
        extend = Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier
        plain = not event.modifiers() & extend
        if self.bar_armed() and plain and self._press_with_bar_tool(event):
            return
        self._press_on_music(event)

    def _press_on_music(self, event: QMouseEvent) -> None:
        """A left press on the music: select, start a drag, or begin a rectangle (ADR 9 §3).

        Only the armed Move tool starts a drag of a note; at rest a press on a note selects
        and a drag from it draws a selection box (L2).
        """
        found = self._to_layout(event.position())
        if found is None:
            return
        x, y = found
        words = self._words_at(x, y)
        if words is not None:  # words under the music: a link opens; nothing is written
            if words.url:
                QDesktopServices.openUrl(QUrl(words.url))
            return
        hit = self._layout.event_at(x, y)
        if hit is not None and hit.note is None and self.writes_on_rests():
            hit = None  # writing: a click on a rest puts the note into it, at the click's pitch
        extend = bool(
            event.modifiers()
            & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier)
        )
        if hit is not None and extend:
            self.note_toggled.emit(hit.event_id)
        elif hit is not None and self.move_armed():
            self.note_clicked.emit(hit.event_id)
            self.note_pressed.emit(hit.event_id, -1 if hit.note is None else hit.note)
            place = self._layout.place_at(x, y)
            self._drag = _Drag(
                hit.event_id,
                hit.note,
                event.position().y(),
                start_x=event.position().x(),
                system=place.system if place else -1,
                staff=place.staff if place else -1,
                pane=self._pane_at(event.position()),
            )
        elif hit is not None:
            self.note_clicked.emit(hit.event_id)
            self.note_pressed.emit(hit.event_id, -1 if hit.note is None else hit.note)
            self._band = (event.position(), event.position(), False, True)
        else:
            self._band = (event.position(), event.position(), extend, False)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """A double-click on the titles at the head of the score asks to change them."""
        super().mouseDoubleClickEvent(event)
        if self._layout is None or not self._layout.header or not self._layout.systems:
            return
        found = self._to_layout(event.position())
        if found is not None and found[1] < self._layout.systems[0].top:
            self.titles_requested.emit()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """While a note is held, move its ghost up or down the staff, a step at a time."""
        if event.buttons() == Qt.MouseButton.NoButton:
            self._point_at_links(event.position())
            self._follow_pointer(event.position())
            return
        if self._pan is not None and event.buttons() & Qt.MouseButton.MiddleButton:
            self._move_pan(event)
            return
        if self._bars is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._choose_bars(event, starting=False)
            return
        if self._bar_drag is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._drag_bar(event.position())
            return
        if self._band is not None and event.buttons() & Qt.MouseButton.LeftButton:
            start, _now, extend, on_note = self._band
            self._band = (start, event.position(), extend, on_note)
            self.update()
            return
        drag = self._drag
        if drag is None or not event.buttons() & Qt.MouseButton.LeftButton:
            return
        steps = round((drag.start_y - event.position().y()) / (self._zoom / 2))
        drag.ghost_y = event.position().y()
        cross, steps = self._drag_target(drag, steps)
        if steps != drag.steps or cross != drag.cross:
            drag.steps = steps
            drag.cross = cross
            self.setCursor(Qt.CursorShape.SizeVerCursor)
            self.drag_moved.emit(drag.event_id, drag.note, steps)
            self.update()

    def _follow_pointer(self, position: QPointF) -> None:
        """Carry the armed tool's icon at the pointer; it moves only as the mouse does."""
        if self.pointer_miniature is None:
            return
        if self._pointer_at != position:
            self._pointer_at = position
            self.update()

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt's name
        """The pointer left the score: put the armed tool's icon down."""
        if self._pointer_at is not None:
            self._pointer_at = None
            self.update()
        super().leaveEvent(event)

    def refresh_pointer(self) -> None:
        """Re-read the pointer's shape where it now hovers: the armed state changed."""
        self._point_at_links(QPointF(self.mapFromGlobal(QCursor.pos())))

    def _point_at_links(self, point: QPointF) -> None:
        """Show by the pointer what a click would do there (A23).

        A pointing hand on a link, a cross where a click writes a note, and the plain arrow
        elsewhere: on a note it selects, on the bare staff it moves the playback cursor. A text
        cursor is kept for the places where text is typed.
        """
        shape = self.hover_shape(point)
        if shape is None:
            if self.cursor().shape() != Qt.CursorShape.ArrowCursor:
                self.unsetCursor()
        elif self.cursor().shape() != shape:
            self.setCursor(shape)
        self._on_link = shape is Qt.CursorShape.PointingHandCursor

    def hover_shape(self, point: QPointF) -> Qt.CursorShape | None:
        """The mouse pointer for a point of the view, or None for the usual arrow."""
        if self.text_armed():
            # Lyrics, chord, text or emoji tool is armed: mouse turns to text I-beam cursor.
            return Qt.CursorShape.IBeamCursor
        if self.span_waiting():
            # A span tool's first click set an anchor: the cross says it waits for the second.
            return Qt.CursorShape.CrossCursor
        if self.move_armed():
            # The Move tool is a grabby hand over the whole score, no icon under the mouse.
            return Qt.CursorShape.OpenHandCursor
        if self.bar_armed():
            # A Bar tool points with a hand at the bar it will act on.
            return Qt.CursorShape.PointingHandCursor
        found = self._to_layout(point) if self._layout is not None else None
        if found is None or self._layout is None:
            return None
        words = self._words_at(*found)
        if words is not None:
            return Qt.CursorShape.PointingHandCursor if words.url else None
        writes = self.writes_on_rests()
        hit = self._layout.event_at(*found)
        if hit is not None and not (hit.note is None and writes):
            # The Move tool is a grabby hand over the notes it can carry (ADR 9 §3).
            return Qt.CursorShape.OpenHandCursor if self.move_armed() else None
        if self._layout.position_at(*found) is None:
            return None  # off the lines of music
        return Qt.CursorShape.CrossCursor if writes else None  # else the arrow: a click moves Play

    def _start_pan(self, event: QMouseEvent) -> None:
        """The middle button is pressed: hold the score, ready to move it in any direction."""
        area = self._scroll_area()
        if area is None:
            return
        across, down = area.horizontalScrollBar().value(), area.verticalScrollBar().value()
        self._pan = (event.globalPosition(), across, down)
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def _move_pan(self, event: QMouseEvent) -> None:
        """Move the score with the mouse while the middle button is held."""
        area = self._scroll_area()
        if area is None or self._pan is None:
            return
        start, across, down = self._pan
        moved = event.globalPosition() - start
        area.horizontalScrollBar().setValue(across - round(moved.x()))
        area.verticalScrollBar().setValue(down - round(moved.y()))
        self.note_hand_scroll()
        self.page_changed.emit()

    def _drag_target(self, drag: _Drag, steps: int) -> tuple[int | None, int]:
        """Where a dragged note lands: the other staff of its instrument or None, and its steps.

        The pitch follows the mouse a step at a time. Once another staff under the same brace
        (a piano's two hands) shows that pitch with fewer ledger lines than the note's own, the
        note goes there, as written music would have it. No staff takes it further than five
        ledger lines. Several notes dragged together stay on their staves.
        """
        event = self._event_of(drag.event_id)
        if event is None or drag.note is None or drag.note >= len(event.notes):
            return None, steps
        if drag.event_id in self._selected and len(self._selected) > 1:
            return None, steps
        assert self._score is not None
        staves = {staff.number: staff for staff in self._score.staves}
        if drag.staff not in staves:
            return None, steps
        target = event.notes[drag.note].pitch.diatonic + steps

        def middle(number: int) -> int:
            return MIDDLE_LINE[staves[number].clef_at(event.onset)]

        def ledgers(number: int) -> int:
            return max(abs(target - middle(number)) - TOP_LINE, 0)

        family = self._braced_with(drag.staff, drag.system)
        best = min(family, key=lambda number: (ledgers(number), number != drag.staff))
        position = target - middle(best)
        reached = min(max(position, -LEDGER_REACH), LEDGER_REACH)
        drag.landing = reached
        return (best if best != drag.staff else None), steps + reached - position

    def _braced_with(self, staff: int, system: int) -> list[int]:
        """The staves of the line under the same brace as ``staff``; itself when unbraced."""
        assert self._score is not None and self._layout is not None
        shown = (
            self._layout.systems[system].staff_numbers
            if 0 <= system < len(self._layout.systems)
            else ()
        )
        for group in self._score.groups:
            if group.kind is GroupKind.BRACE and staff in group.staves:
                return [number for number in group.staves if number in shown] or [staff]
        return [staff]

    def _event_of(self, event_id: int) -> Event | None:
        if self._score is None:
            return None
        return next((e for e in self._score.events() if e.id == event_id), None)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Let go: finish a dragged note, a rectangle, or a click on the bare staff."""
        if event.button() is Qt.MouseButton.MiddleButton:
            self._pan = None
            self.unsetCursor()
            return
        if self._bars is not None:
            self._finish_bars()
            return
        if self._bar_drag is not None:
            self._drop_bar()
            return
        band, self._band = self._band, None
        if band is not None and self._layout is not None:
            self._finish_band(*band)
        drag, self._drag = self._drag, None
        self.unsetCursor()
        if drag is not None:
            self.update()  # the drag ghost goes at once, whatever the drop does
        if drag is not None and self._shifted(drag, event.position()):
            return
        if drag is not None and drag.cross is not None:
            self.update()
            self.staff_dragged.emit(drag.event_id, drag.cross, drag.steps)
            return
        if drag is not None and drag.steps:
            self.update()
            self.note_dragged.emit(drag.event_id, drag.note, drag.steps)

    def _shifted(self, drag: _Drag, end: QPointF) -> bool:
        """A drag mostly sideways, of more than a note's width: move the note in time (A19).

        A drag that already changed the pitch on the ghost is a pitch drag, whatever its drift.
        """
        if drag.steps or drag.cross is not None:
            return False
        across = end.x() - drag.start_x
        down = end.y() - drag.start_y
        if abs(across) < SHIFT_MINIMUM * self._zoom or abs(across) < 2 * abs(down):
            return False
        found = self._to_layout(end)
        place = self._layout.place_at(*found) if found is not None and self._layout else None
        if place is None:
            return False
        self.update()
        self.note_shifted.emit(drag.event_id, place.position)
        return True

    def _finish_band(self, start: QPointF, end: QPointF, extend: bool, on_note: bool) -> None:
        """A rectangle selects the events it touches; a mere click reports its place."""
        assert self._layout is not None
        self.update()
        if (end - start).manhattanLength() < BAND_MINIMUM:
            if on_note:
                return  # a click on a note selected it on the press; the place stays
            first = self._to_layout(start)
            place = self._layout.place_at(*first) if first is not None else None
            if place is not None:
                self.place_clicked.emit(self._in_bar(place, self._bar_under(start)))
            return
        pane = self._pane_at(start)
        if pane is None:
            return
        (left, top), (right, bottom) = (
            pane.to_layout(QPointF(min(start.x(), end.x()), min(start.y(), end.y())), self._zoom),
            pane.to_layout(QPointF(max(start.x(), end.x()), max(start.y(), end.y())), self._zoom),
        )
        found = [
            event_id
            for event_id, box in self._layout.boxes.items()
            if box.right >= left and box.left <= right and box.bottom >= top and box.top <= bottom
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
        """Keys that edit the selected note, as commands; Page Up and Down turn the sheets."""
        if self.key_sink is not None:
            QApplication.sendEvent(self.key_sink, event)
            return
        if self.bar_armed() and event.modifiers() & Qt.KeyboardModifier.AltModifier:
            moves = {Qt.Key.Key_Left: "bar left", Qt.Key.Key_Right: "bar right"}
            if event.key() in moves:  # with a Bar tool, Alt and an arrow move the bar
                self.command.emit(moves[Qt.Key(event.key())])
                return
        step = self._page_key_step(event)
        if step is not None:
            self.turn_page(step)
            return
        command = key_command(event.key(), event.modifiers(), event.text())
        if command is None:
            super().keyPressEvent(event)
            return
        self.command.emit(command)

    def _page_key_step(self, event: QKeyEvent) -> int | None:
        """How many sheets a key turns in page mode, or None if it is not a page key.

        Page Up and Down always turn one; Home and End go to the first and last. With no note
        selected the arrow keys turn too (left and up back, right and down on); with one
        selected they stay what they are, edits to that note.
        """
        if not self._page_mode:
            return None
        key = event.key()
        modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if modifiers == Qt.KeyboardModifier.AltModifier:  # Alt and an arrow always turn
            alt = {Qt.Key.Key_Left: -1, Qt.Key.Key_Up: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Down: 1}
            return alt.get(Qt.Key(key))
        if modifiers:
            return None
        last = max(len(self._panes) - 1, 0)
        if key == Qt.Key.Key_Home:
            return -self.page
        if key == Qt.Key.Key_End:
            return last - self.page
        if key in (Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
            return 1 if key == Qt.Key.Key_PageDown else -1
        if self._selected:
            return None
        arrows = {Qt.Key.Key_Left: -1, Qt.Key.Key_Up: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Down: 1}
        return arrows.get(Qt.Key(key))

    def keyReleaseEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Hand the release of a key to the widget taking the keys, if one is."""
        if self.key_sink is not None:
            QApplication.sendEvent(self.key_sink, event)
            return
        super().keyReleaseEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 - Qt's name
        """Accept symbols dragged from the palette."""
        if event.mimeData().hasFormat(SYMBOL_MIME):
            event.acceptProposedAction()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:  # noqa: N802 - Qt's name
        """Light up the note a symbol would land on."""
        if self._layout is None:
            return
        found = self._to_layout(event.position())
        hit = self._layout.event_at(*found) if found is not None else None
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
        found = self._to_layout(event.position())
        if found is None:
            return
        symbol = bytes(event.mimeData().data(SYMBOL_MIME).data()).decode("utf-8")
        hit = self._layout.event_at(*found)
        place = self._layout.place_at(*found)
        event_id = hit.event_id if hit is not None else -1
        note = hit.note if hit is not None and hit.note is not None else -1
        self.symbol_dropped.emit(symbol, event_id, note, place)
        event.acceptProposedAction()


@dataclass(eq=False)
class _Drag:
    """A note held by the mouse, and how many steps it has been dragged."""

    event_id: int
    note: int | None
    start_y: float
    steps: int = 0
    system: int = -1
    """The line of music the note is on, for crossing between the staves of a system."""
    staff: int = -1
    """Which staff of that line the note lives on."""
    pane: _Pane | None = None
    """The pane the note was pressed in: its offset turns the mouse into layout points."""
    cross: int | None = None
    """The other staff the note would land on, once its pitch sits better there."""
    landing: int = 0
    """Where the note would land on the staff it goes to: half spaces above the middle line."""
    ghost_y: float = 0.0
    """Where the mouse is, in pixels of the view: the crossing ghost follows it."""
    start_x: float = 0.0
    """Where the press was across, in pixels: a drag mostly sideways moves the note in time."""


_KEYS = {
    Qt.Key.Key_Up: "up",
    Qt.Key.Key_Down: "down",
    Qt.Key.Key_Left: "previous",
    Qt.Key.Key_Right: "next",
    Qt.Key.Key_Delete: "rest",
    Qt.Key.Key_Insert: "bar insert",
    Qt.Key.Key_Backspace: "rest",
    Qt.Key.Key_Period: "dot",
    Qt.Key.Key_Plus: "sharp",
    Qt.Key.Key_Minus: "flat",
    Qt.Key.Key_Equal: "natural",
    Qt.Key.Key_Escape: "cancel",
}


_CONTROL_KEYS = {
    Qt.Key.Key_C: "copy",
    Qt.Key.Key_X: "cut",
    Qt.Key.Key_V: "paste",
    Qt.Key.Key_D: "duplicate",
    Qt.Key.Key_A: "select all",
}


def key_command(key: int, modifiers: Qt.KeyboardModifier, text: str) -> str | None:
    """The editing command of a key, or None for a key that does not edit."""
    control = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
    if key in (Qt.Key.Key_Up, Qt.Key.Key_Down) and control:
        return "octave up" if key == Qt.Key.Key_Up else "octave down"
    if control:
        return _CONTROL_KEYS.get(Qt.Key(key))
    if key in _KEYS:
        return _KEYS[Qt.Key(key)]
    # The key's text, or, for a key event that carries none, the key itself.
    typed = (text or _TYPED.get(key, "")).lower()
    if typed and typed in "123456":
        return f"value {int(typed) - 1}"
    if typed == "e":
        return "toggle edit"  # E switches Read and Edit (ADR 9 §1); it no longer writes a note
    if typed and typed in "abcdfg":
        return f"add {typed}"
    return None


_TYPED = {
    **{int(Qt.Key.Key_A) + index: letter for index, letter in enumerate("abcdefg")},
    **{int(Qt.Key.Key_1) + index: digit for index, digit in enumerate("123456")},
}

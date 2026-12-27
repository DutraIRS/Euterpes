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

import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Any

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QContextMenuEvent,
    QCursor,
    QDesktopServices,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFontDatabase,
    QHelpEvent,
    QKeyEvent,
    QMouseEvent,
    QMoveEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPixmap,
    QRegion,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QApplication,
    QSizePolicy,
    QStyle,
    QToolTip,
    QWidget,
)

from euterpes import settings
from euterpes.core import note_colours
from euterpes.core.engraving import (
    CursorPlace,
    Layout,
    LayoutOptions,
    Place,
    Primitive,
    Spacing,
    System,
    Text,
    pinned_signs,
)
from euterpes.core.instruments import unplayable_notes
from euterpes.core.metronome import Swing
from euterpes.core.model import Score
from euterpes.core.page_scale import (
    DEFAULT_SPACE_MM,
    Margins,
    PageLayoutError,
    fit_page_layout,
    staff_space_mm,
)
from euterpes.core.practice import Verdict
from euterpes.paths import resource_path
from euterpes.ui import (
    bar_handles,
    page_dress,
    papers,
    score_geometry,
    score_overlays,
    score_panes,
    theme,
)
from euterpes.ui.metronome_ghost import MetronomeGhost
from euterpes.ui.pointer_tag import PointerTag
from euterpes.ui.practice_display import PracticeDisplay
from euterpes.ui.recent_layouts import RecentLayouts
from euterpes.ui.score_annotations import ScoreAnnotations
from euterpes.ui.score_drag import NoteDrag, drag_target
from euterpes.ui.score_keys import key_command, page_step
from euterpes.ui.score_painter import Colours, ScorePainter, Shake, picture_ratio, text_width
from euterpes.ui.score_panes import SHEET_GAP, Pane, Paper
from euterpes.ui.verdicts import verdict_colour

BAND_MINIMUM = 6
"""How far the mouse must move, in pixels, for a drag on the bare staff to be a rectangle."""

SYMBOL_MIME = "application/x-euterpes-symbol"
"""The kind of data a palette symbol is dragged as."""

FIT_MARGIN_SPACES = 2.5
"""The least rim of a sheet that fits the window, in staff spaces."""

FIT_MARGIN_SHARE = 0.06
"""The most a sheet that fits the window gives its rim: this share of its width."""

STAFF_SPACE_MM = DEFAULT_SPACE_MM
"""A staff space on paper, as the printed page has it: the page margin's unit."""

LINES_FILL = 0.97
"""The share of the width in sight that lines fitted to it take."""

REVEAL_MARGIN = 24
"""Room kept above something scrolled into view, in pixels."""

HAND_SCROLL_HOLD = 4.0
"""Seconds a hand scroll keeps playback from moving the view, unless the cursor comes back."""


def load_music_font() -> str:
    """Register the bundled Bravura font with Qt and return its family name."""
    font_id = QFontDatabase.addApplicationFont(str(resource_path("fonts", "Bravura.otf")))
    families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    return families[0] if families else "Bravura"


class ScoreView(ScoreAnnotations):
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
    """A note dragged onto the other staff of its instrument: event, that staff, steps moved."""
    note_shifted = Signal(int, object, int, int)
    """A note dragged sideways and let go: its event id, and the written position it landed on."""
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
    menu_requested = Signal(QPoint, int, object)
    """A menu was asked for: where on the screen, the event it is about or -1, and the written
    position there."""
    play_pressed = Signal()
    """Space was pressed on the score: play or pause."""
    zoom_requested = Signal(float, QPointF)
    """Ctrl and the wheel: a factor to zoom by, and the point of the view under the pointer."""
    bars_chosen = Signal(int, int)
    """Alt and a click or drag over bars: the indices of the first and the last bar."""
    bar_insert_requested = Signal(int, object)
    """A ⊕ was clicked: the bar index the new bar goes before, and its staff or None."""
    bar_dragged = Signal(int, int, int)
    """A bar was dragged with a Bar tool: its index, where it was let go, and the staff."""
    page_changed = Signal()
    """Page mode turned to another page, or the pages were laid out again."""
    physical_scale_changed = Signal()
    """The score came with another staff size or another paper than the one shown before."""
    titles_requested = Signal()
    """The titles at the head of the score were double-clicked: change them."""
    chord_double_clicked = Signal(int)
    """A chord symbol was double-clicked: the event it stands at."""
    score_shown = Signal()
    """A score was laid out and shown: what sits on a note may have to move with it."""
    FOLLOW_LEAD_SPACES = 5.0
    """The least room between the held signs and the cursor in follow mode, in staff spaces."""

    FOLLOW_LEAD_SHARE = 0.2
    """Where follow mode holds the cursor: this share of the view's width past the signs."""

    def __init__(self, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ghost = MetronomeGhost()
        """The metronome shown behind the notes, when it is."""
        self._tag = PointerTag(self)
        self._painter = ScorePainter(music_font)
        self._score: Score | None = None
        self._seconds_at: Callable[[Fraction], float] | None = None
        self._layout: Layout | None = None
        self._layout_error: str | None = None
        self._zoom = 9.0
        self._spacing = Spacing.ENGRAVED
        self._watched: QWidget | None = None
        self._hand_scrolled: float | None = None
        """When the view was last scrolled by hand (wheel, scroll bar, middle button)."""
        self.clock: Callable[[], float] = time.monotonic
        self.practice = PracticeDisplay()
        """The shadow, pulse and duration bars shown while practicing."""
        self._init_arrangement()
        self._init_highlights()
        self._init_mouse()
        self._init_askers()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setAcceptDrops(True)
        self.setMinimumWidth(320)

    def _init_arrangement(self) -> None:
        """How the lines are placed: the panes, the paper and what follow mode holds."""
        self._panes: tuple[Pane, ...] = ()
        self._recent = RecentLayouts()
        self._page_mode = False
        self._pages: list[list[System]] = []
        self._page_width = 0.0
        self._page_height = 0.0
        self._page_space_mm = STAFF_SPACE_MM
        self._shown_sheet = (0.0, 0.0)
        """The physical sheet last laid out, which the zoom that follows the window fits."""
        self._dress: page_dress.PageDress | None = None
        self._together = 1
        """How many sheets stand side by side in page mode: two make a book's spread."""
        self._follow = False
        self._x_shift = 0.0
        self._margin_mm = 20.0
        self._page_scale = 100
        self._line_space = 6.0
        self._staff_space = 7.0
        self._repeat_names = False
        self._title_gaps = (1.2, 0.6)
        self._pinned: tuple[tuple[Primitive, ...], float] = ((), 0.0)
        self._pinned_bar: int | None = None

    def _init_highlights(self) -> None:
        """What is shown on the music: the cursor, selection, marks, colours and shading."""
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
        self._unplayable: frozenset[tuple[int, int]] = frozenset()
        """The notes their staff's instrument cannot play, drawn in the colour of a mistake."""
        self._hover: frozenset[int] = frozenset()
        self._loop: tuple[Fraction, Fraction] | None = None

    def _init_mouse(self) -> None:
        """What the mouse is in the middle of doing."""
        self._drag: NoteDrag | None = None
        self._band: tuple[QPointF, QPointF, bool, bool] | None = None
        self._pan: tuple[QPointF, int, int] | None = None
        """Where the middle button was pressed, on the screen, and the scroll bars then."""
        self._on_link = False
        """Whether the mouse rests on a link, showing the pointing hand."""
        self._bars: tuple[int, int] | None = None
        self._bar_drag: bar_handles.BarDrag | None = None
        self._pointer_at: QPointF | None = None
        self._put_down = False
        """Whether the last right-click put a tool down, and so opens no menu."""
        self.setMouseTracking(True)  # to show the hand over a link without a button held

    def _init_askers(self) -> None:
        """What the view asks of whoever arms the tools; by default nothing is armed."""
        self.key_sink: QWidget | None = None
        """A widget that takes the keys instead of the score, such as the piano while practicing."""
        self.writes_on_rests: Callable[[], bool] = lambda: False
        """Whether a click on a rest writes a note into it (Edit state, the value tool armed)."""
        self.tool_armed: Callable[[], bool] = lambda: False
        """Whether any tool is armed: a right-click then puts it down and opens no menu."""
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
        self.describe: Callable[[int, int | None], str] = lambda _event, _note: ""
        """What to say of an event, and which note of it, while the mouse rests on it."""
        self.catch_up: Callable[[], None] = lambda: None
        """Called before a press, a key or a drop is taken: a text just typed or undone and not
        yet read is read and shown first, so that what is hit is what the score now says."""

    # What to show ----------------------------------------------------------------------------

    def set_score(self, score: Score, seconds_at: Callable[[Fraction], float]) -> None:
        """Show a score. ``seconds_at`` gives seconds of written positions, for constant speed."""
        self._score = score
        self._dress = None
        self._seconds_at = seconds_at
        self.practice.set_score(score, seconds_at)
        self._pinned_bar = None
        self._unplayable = unplayable_notes(score)
        self._colour_notes()
        self._relayout()
        self.score_shown.emit()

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
        spacing = Spacing.CONSTANT_SPEED if enabled else Spacing.ENGRAVED
        if spacing is not self._spacing:  # Options applies it again each time it closes
            self._spacing = spacing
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
        self._zoom = min(max(zoom, 2.5), 24.0)
        self._relayout()

    def zoom_at(self, zoom: float, point: QPointF | None = None) -> None:
        """Change the size of the score and keep a point of it where it is on the screen.

        Args:
            zoom: Pixels per staff space.
            point: The point of the view, as under the pointer; the middle of what shows if None.
        """
        point = QPointF(self._sight().center()) if point is None else point
        spot = None
        if self._layout is not None and not self._follow:  # there the cursor stands still
            spot = score_geometry.spot_at(self._layout, self._panes, point, self._zoom)
        area = self._scroll_area()
        if area is None:
            self.set_zoom(zoom)
            return
        bars = area.horizontalScrollBar(), area.verticalScrollBar()
        across, down = (bar.value() for bar in bars)  # a smaller score pulls the bars in
        self.set_zoom(zoom)
        # The scroll area takes the view's new size, a smaller one too, only once it is told of it.
        QApplication.sendEvent(area, QEvent(QEvent.Type.LayoutRequest))
        if spot is None or self._layout is None:
            return
        now = score_geometry.point_of(spot, self._layout, self._panes, self._zoom)
        if now is not None:
            bars[0].setValue(across + round(now.x() - point.x()))
            bars[1].setValue(down + round(now.y() - point.y()))

    def fit_lines(self) -> bool:
        """Zoom so the lines of a sheet fill the width in sight, the sheet's margins out of it.

        Returns:
            Whether there is paper to fit; without it the lines fill the width at any zoom.
        """
        width = self.physical_sheet()[0] if self._page_mode else 0.0
        area = self._scroll_area()
        if width <= 0.0 or area is None:
            return False
        margins = self.sheet_margins()
        room = self._room().width()
        spaces = width * self._together - margins.left - margins.right
        gaps = (self._together - 1) * SHEET_GAP
        self.zoom_at((room * LINES_FILL - gaps) / spaces)
        here = score_panes.pane_at(self._panes, QPointF(self._sight().center()))
        if here is not None and here.sheet is not None and self._layout is not None:
            start = score_panes.music_left(self._layout, self._panes, here, self._zoom)
            area.horizontalScrollBar().setValue(round(start - room * (1 - LINES_FILL) / 2))
        return True

    def set_cursor(self, position: Fraction | None) -> None:
        """Move the playback cursor to a written position, or hide it."""
        if position == self._cursor:
            return
        old, self._cursor = self._cursor, position
        if self._follow:  # the whole line slides
            self._recentre_follow()
            self.update()
        elif self.practice.shadow:  # a key still held is drawn up to the cursor, anywhere
            self.update()
        else:
            for place in (old, position):
                for area in self._cursor_areas(place):
                    self.update(area)

    def _cursor_areas(self, position: Fraction | None) -> list[QRect]:
        """The parts of the view that a cursor at ``position`` changes: its mark and its notes.

        Nothing else moves with the cursor, so playback redraws only these.
        """
        if self._layout is None or position is None:
            return []
        z = self._zoom
        areas = []
        place = self._layout.cursor(position)
        if place is not None:
            size = self._cursor_size / 100.0
            reach = max(2.0 * z * size, 16.0)  # half the width of the widest mark
            above = (score_overlays.BOUNCE_SPACES + 2.4 * size) * z + 16.0
            for pane in self._panes:
                if pane.holds(place.system):
                    left = place.x * z + pane.dx - reach
                    top = place.top * z + pane.dy - above
                    height = (place.bottom - place.top) * z + above + reach
                    areas.append(QRectF(left, top, 2 * reach, height).toAlignedRect())
        for event_id in self.practice.scales(position, frozenset()):  # heads that throb
            found = self.event_rect(event_id)
            if found is not None:
                areas.append(found.adjusted(-2 * z, -2 * z, 2 * z, 2 * z).toAlignedRect())
        return areas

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
        r"""Choose the paper of page mode, in staff spaces; 0 fits the window.

        A score whose file sets its own (``\paper``) is shown on that one, as it is printed.
        """
        if (width, height) == (self._page_width, self._page_height):
            return
        self._page_width, self._page_height = width, height
        if self._page_mode:
            self._relayout()

    @property
    def page_size(self) -> tuple[float, float]:
        """The paper of page mode: width and height in staff spaces, 0 for fit the window."""
        paper = papers.file_paper(self._score)
        return (self._page_width, self._page_height) if paper is None else paper.staff_spaces()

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
        return score_geometry.page_at(self._panes, top, height)

    @property
    def pages_together(self) -> int:
        """How many sheets stand side by side: 2 for a book's spread."""
        return self._together

    def set_pages_together(self, together: int) -> None:
        """Show the sheets ``together`` at a time: 1, or 2 for a book's spread."""
        together = 2 if together >= 2 else 1
        if together == self._together:
            return
        self._together = together
        if self._page_mode:
            self._relayout()

    def turn_page(self, step: int) -> None:
        """Go ``step`` sheets on (a spread's pair at once, when two show), staying in the score."""
        if not self._page_mode or not self._panes:
            return
        self.note_hand_scroll()
        page = score_geometry.turned_page(self.page, step, self._together, len(self._panes))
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

        Calm motion stands the bouncing styles still: they draw as a dot and an emoji.
        """
        if settings.get(settings.CALM_MOTION):
            style = {"bounce": "dot", "bounce_emoji": "emoji"}.get(style, style)
        self._cursor_style = style
        self._cursor_size = min(max(size, 40), 300)
        if emoji:
            self._cursor_emoji = emoji
        self.update()

    def select(self, event_ids: Iterable[int], reveal: bool = True) -> None:
        """Highlight these events; a single one is scrolled into view, unless not ``reveal``."""
        chosen = frozenset(event_ids)
        if chosen != self._selected:
            self._selected = chosen
            self.update()
            if reveal and len(chosen) == 1:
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
        return score_geometry.cursor_rect(self._cursor_place(), self._panes, self._zoom)

    def view_point(self, x: float, y: float) -> QPointF:
        """The point of the view that shows a layout point given in staff spaces."""
        return score_geometry.view_point(self._panes, x, y, self._zoom)

    def event_rect(self, event_id: int) -> QRectF | None:
        """Where an event's heads or rest are drawn, in pixels of the view; None if not drawn."""
        return score_geometry.event_rect(self._layout, self._panes, event_id, self._zoom)

    def tell(self, words: str) -> None:
        """Say something at the hand for a moment: beside the click, or else the notes chosen."""
        chosen = self.event_rect(max(self._selected)) if self._selected else None
        self._tag.say(words, self._sight(), chosen)

    def tell_at_loop(self, words: str) -> bool:
        """Say something where the shaded bars end; False when no end of them is in sight."""
        if self._loop is None or self._layout is None:
            return False
        sight = self._sight()
        ends = [
            band.translated(pane.dx, pane.dy)
            for pane in self._panes
            for band in score_overlays.loop_bands(self._layout, self._zoom, pane, self._loop)
        ]
        seen = [band for band in ends if sight.contains(band.bottomRight().toPoint())]
        return bool(seen) and self._tag.say(words, sight, seen[-1])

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
            sheet = score_panes.sheet_holding(self._panes, rect)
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

    def _to_layout(self, point: QPointF) -> tuple[float, float] | None:
        """The layout point under a point of the view, in staff spaces; None off the music."""
        if self._follow and self._x_shift > 0 and point.x() < self._pinned[1] * self._zoom:
            return None  # the held signs cover the music sliding under them
        return score_geometry.layout_point(self._panes, point, self._zoom)

    # Layout -------------------------------------------------------------------------------

    def _relayout(self) -> None:
        """Lay the score out again for the mode, the width and the zoom, then place it."""
        if self._score is None:
            self._layout = None
            self._layout_error = None
            self._panes = ()
            self._pages = []
            self.update()
            return
        score = self._score
        self._pinned_bar = None  # the held signs belong to the lines as they were
        old_space = self._physical_space()

        def layout_at(space_mm: float) -> Layout:
            self._page_space_mm = space_mm
            options = LayoutOptions(
                width=self._line_width(),
                spacing=self._spacing,
                title=not self._follow,
                single_line=self._follow,
                system_distance=self._line_space,
                staff_distance=self._staff_space,
                repeat_instrument_names=self._repeat_names,
                space_mm=space_mm,
                title_gap=self._title_gaps[0],
                subtitle_gap=self._title_gaps[1],
                picture_ratio=picture_ratio,
                text_width=text_width,
            )
            return self._recent.lay_out(score, options, self._seconds_at)

        try:
            if self._page_mode and self._fixed_paper():
                self._page_space_mm, self._layout = fit_page_layout(
                    staff_space_mm(score, self._page_scale),
                    self.page_size[1] * STAFF_SPACE_MM,
                    Margins.of(score, self._margin_mm).upright,
                    layout_at,
                )
            else:
                self._layout = layout_at(staff_space_mm(score, self._page_scale))
        except PageLayoutError as error:
            self._page_space_mm = old_space
            self._layout_error = str(error)
            self._layout = None
            self._panes = ()
            self._pages = []
            self.setMinimumSize(320, 200)
            self.page_changed.emit()
            self.update()
            return
        self._layout_error = None
        self._arrange()
        sheet = self.physical_sheet()  # a score brings its own paper with it
        if self._physical_space() != old_space or sheet != self._shown_sheet:
            self._shown_sheet = sheet
            self.physical_scale_changed.emit()

    def _room(self) -> QSize:
        """The room the window gives the score, the same whether scroll bars show or not."""
        area = self._scroll_area()
        if area is None:
            return self.size()
        room = area.maximumViewportSize()
        extent = self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        return QSize(max(room.width() - extent, 100), max(room.height(), 100))

    def _fixed_paper(self) -> bool:
        width, height = self.page_size
        return width > 0.0 and height > 0.0

    def _sheet(self) -> tuple[float, float]:
        """The sheet of page mode, width and height in staff spaces."""
        if self._fixed_paper():
            scale = STAFF_SPACE_MM / self._physical_space()
            width, height = self.page_size
            return width * scale, height * scale
        room = self._room()
        z = self._zoom
        gaps = (self._together + 1) * SHEET_GAP
        return (
            max((room.width() - gaps) / self._together / z, 30.0),
            max((room.height() - 2 * SHEET_GAP) / z, 24.0),
        )

    def sheet_margins(self) -> Margins:
        r"""The blank rims of a sheet, in staff spaces: as the page is printed.

        The file's own (``\paper``), else the page margin on every side. A sheet that fits the
        window keeps narrower rims, so a small window still has room for the music.
        """
        space = self._physical_space()
        rims = Margins.of(self._score, self._margin_mm).each(lambda mm: mm / space)
        if self._fixed_paper():
            return rims
        most = self._room().width() / self._zoom * FIT_MARGIN_SHARE
        return rims.each(lambda rim: max(FIT_MARGIN_SPACES, min(rim, most)))

    def _page_dress(self) -> page_dress.PageDress:
        """The page numbers, header and footer of the score shown."""
        assert self._score is not None
        if self._dress is None:
            self._dress = page_dress.current(self._score)
        return self._dress

    def _physical_space(self) -> float:
        return self._page_space_mm if self._fixed_paper() else STAFF_SPACE_MM

    def physical_sheet(self) -> tuple[float, float]:
        """The selected physical sheet in the current score's staff spaces."""
        return self._sheet() if self._fixed_paper() else (0.0, 0.0)

    def set_layout_spacing(
        self,
        margin_mm: float,
        line_space: float,
        staff_space: float,
        title_gaps: tuple[float, float] = (1.2, 0.6),
        page_scale: int = 100,
        repeat_names: bool = False,
    ) -> None:
        """Choose the page margin and the room between lines, staves and title lines.

        The margin is in millimetres, the rest in staff spaces; ``title_gaps`` is the room under
        the title and the room above the composer. ``repeat_names`` repeats a staff's full name
        on later lines where the file gives it no short name.
        """
        spacing = (
            margin_mm,
            line_space,
            staff_space,
            title_gaps,
            page_scale,
            repeat_names,
        )
        if spacing != (
            self._margin_mm,
            self._line_space,
            self._staff_space,
            self._title_gaps,
            self._page_scale,
            self._repeat_names,
        ):
            (
                self._margin_mm,
                self._line_space,
                self._staff_space,
                self._title_gaps,
                self._page_scale,
                self._repeat_names,
            ) = spacing
            self._relayout()

    def _line_width(self) -> float:
        """The room for one line of music, in staff spaces."""
        if self._page_mode:
            margins = self.sheet_margins()
            return max(self._sheet()[0] - margins.left - margins.right, 20.0)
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
            self._panes = (score_panes.scroll_pane(self._layout),)
            self.setMinimumSize(320, int(self._layout.height * self._zoom) + 24)
        self.page_changed.emit()
        self.update()

    def _arrange_pages(self) -> None:
        """Stack the sheets down the view, each with the lines that fit on it."""
        assert self._layout is not None
        width, height = self._sheet()
        first = self._page_dress().number_of(0)
        paper = Paper(width, height, self.sheet_margins(), self._fixed_paper(), first)
        self._pages, self._panes, room = score_panes.sheet_panes(
            self._layout, paper, self._zoom, self.width(), self._together
        )
        self.setMinimumSize(room)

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
        self._panes = (score_panes.follow_pane(self._layout, shift, self._zoom, self.height()),)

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

    # The metronome behind the notes -----------------------------------------------------------

    def show_ghost(self, shown: bool, kind: str, percent: int) -> None:
        """Show the metronome behind the notes, as one of its views and this big, or hide it."""
        self.ghost.show(shown, kind, percent)
        self.update()

    def move_ghost(self, swing: Swing | None, per_minute: float, per_bar: int, side: float) -> None:
        """Put the metronome behind the notes where it is now. The music stays as it was drawn."""
        if self.ghost.move(swing, per_minute, per_bar, side) and self.ghost.shown:
            super().update(self._ghost_box())

    def _ghost_box(self) -> QRect:
        """Where the metronome is drawn behind the notes; empty when it is not."""
        return self.ghost.box(self._sight(), self.devicePixelRatioF())

    def _sight(self) -> QRect:
        """The part of the view in sight."""
        area = self._scroll_area()
        if area is None:
            return self.rect()
        port = area.viewport()
        return QRect(self.mapFrom(port, QPoint(0, 0)), port.size()).intersected(self.rect())

    def update(self, *area: Any) -> None:  # type: ignore[override]
        """Draw the view again, or an area of it: the music there may have changed."""
        if self.ghost.shown:
            region = QRegion(*area) if area else QRegion(self.rect())
            self.ghost.spoil(region)
        super().update(*area)

    def moveEvent(self, event: QMoveEvent) -> None:  # noqa: N802 - Qt's name
        """Scrolling moves the view: the metronome stays in the middle of what is in sight."""
        super().moveEvent(event)
        if self.ghost.shown:
            self.update()

    # Painting -------------------------------------------------------------------------------

    def colours(self) -> Colours:
        """The colours of the current theme, with marks, the awaited chord and the selection."""
        current = theme.score_theme()
        events = {event: verdict_colour(current, verdict) for event, verdict in self._marks.items()}
        events.update(dict.fromkeys(self._awaited, current.q("accent")))
        events.update(dict.fromkeys(self._selected | self._hover, current.q("highlight")))
        scales = self.practice.scales(self._cursor, self._awaited)
        return Colours(
            current.q("paper"),
            current.q("ink"),
            events,
            scales,
            {**self._note_colours, **dict.fromkeys(self._unplayable, current.q("danger"))},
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
        self._paint_sheets(painter, colours)

        def music(onto: QPainter, exposed: QRectF) -> None:
            self._paint_music(onto, exposed, colours)

        ghost = self._ghost_box()
        if ghost.isEmpty():
            music(painter, QRectF(event.rect()))
        else:
            self.ghost.paint(painter, ghost, event.region(), music)
        painter.end()

    def _paint_music(self, painter: QPainter, exposed: QRectF, colours: Colours) -> None:
        """All that stands on the paper, in one part of the view."""
        if self._layout is not None:
            for pane in self._panes:
                if pane.clip.intersects(exposed) or (
                    pane.sheet is not None and pane.sheet.intersects(exposed)
                ):
                    self._paint_pane(painter, pane, exposed, colours)
            self._paint_pinned(painter, colours)
        elif self._layout_error:
            painter.setPen(colours.ink)
            painter.drawText(
                self.rect().adjusted(20, 20, -20, -20),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                self._layout_error,
            )
        self._paint_band(painter)
        self._paint_miniature(painter)

    def _paint_sheets(self, painter: QPainter, colours: Colours) -> None:
        """The sheets of paper of page mode, each with its shadow on the desk."""
        shadow = QColor(theme.score_theme().q("text_muted"))
        shadow.setAlpha(70)
        for pane in self._panes if self._layout is not None else ():
            if pane.sheet is not None:
                painter.fillRect(pane.sheet.adjusted(3.0, 3.0, 3.0, 3.0), shadow)
                painter.fillRect(pane.sheet, colours.paper)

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
        if self.writes_on_rests():
            self._paint_ghost_ledgers(painter, self._pointer_at)
        size = QPointF(pixmap.width(), pixmap.height()) / pixmap.devicePixelRatio()
        painter.drawPixmap(self._pointer_at - size / 2, pixmap)

    def _paint_ghost_ledgers(self, painter: QPainter, point: QPointF) -> None:
        """The ledger lines the armed note would need where the pointer is, faint as a ghost."""
        if self._layout is None:
            return
        found = score_geometry.ghost_ledgers(self._panes, point, self._zoom)
        if not found:
            return
        ink = QColor(theme.score_theme().q("text"))
        ink.setAlpha(150)
        pen = QPen(ink, max(1.0, score_geometry.LEDGER_THICKNESS * self._zoom))
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        painter.save()
        painter.setPen(pen)
        for left, right, y in found:
            painter.drawLine(QPointF(left, y), QPointF(right, y))
        painter.restore()

    def refresh_page_dress(self) -> None:
        """The page numbers, header or footer were changed in Options: draw them again."""
        self._dress = None
        if self._page_mode and self._layout is not None:
            self._arrange()  # the first number says which pages of a book are left-hand ones
        self.update()

    def _paint_dress(self, painter: QPainter, pane: Pane, colours: Colours) -> None:
        """The sheet's page number, header and footer, in its margins."""
        if self._score is None or pane.sheet is None:
            return
        dress = self._page_dress()
        index = self._panes.index(pane)
        margins, z = self.sheet_margins(), self._zoom
        left, right = margins.sides(dress.number_of(index))
        area = pane.sheet.adjusted(left * z, margins.top * z, -right * z, -margins.bottom * z)
        points = z / (self._physical_space() / 25.4 * 72)
        page_dress.paint(
            painter,
            pane.sheet,
            max(margins.top, margins.bottom, left, right) * z,
            dress,
            index,
            len(self._panes),
            points,
            colours.ink,
            area,
        )

    def _paint_pane(self, painter: QPainter, pane: Pane, exposed: QRectF, colours: Colours) -> None:
        assert self._layout is not None
        z = self._zoom
        if pane.sheet is not None:
            self._paint_dress(painter, pane, colours)
        shown = pane.clip.intersected(exposed)
        top = max((shown.top() - pane.dy) / z, pane.top) * z
        bottom = min((shown.bottom() - pane.dy) / z, pane.bottom) * z
        painter.save()
        painter.setClipRect(pane.clip)
        painter.translate(pane.dx, pane.dy)
        self._paint_loop(painter, pane)
        systems = [s for s in pane.systems if s.bottom * z >= top and s.top * z <= bottom]
        # Paint the part that shows: follow holds the whole piece on one line, and playback
        # redraws a narrow strip around the cursor.
        across = ((shown.left() - pane.dx) / z, (shown.right() - pane.dx) / z)
        self._painter.paint(
            painter, self._layout, z, colours, systems, header=pane.header, across=across
        )
        if pane.sheet is not None:
            painter.setClipRect(pane.sheet.translated(-pane.dx, -pane.dy))
        self._paint_annotations(painter, self._panes.index(pane))
        painter.setClipRect(pane.clip.translated(-pane.dx, -pane.dy))
        self.practice.paint(
            painter, self._layout, z, self._marks, (top, bottom), self._cursor, across
        )
        place = self._cursor_place()
        if place is not None and pane.holds(place.system):
            self._paint_cursor(painter, place)
        if self._drag is not None and self._drag.pane is pane:
            score_overlays.paint_ghost(painter, self._layout, z, self._drag, self._selected)
        if self.bar_armed():
            shown = [h for h in self._bar_handles() if pane.holds(h.system)]
            accent = QColor(theme.score_theme().accent)
            bar_handles.paint(painter, shown, z, accent, colours.paper)
        painter.restore()
        view = QRectF(self.rect())
        score_overlays.paint_bursts(painter, self._layout, z, pane, self.practice, view)

    def _paint_pinned(self, painter: QPainter, colours: Colours) -> None:
        """Follow mode: hold the clefs, keys and time still at the left over the moving bars."""
        items, right = self._pinned
        if not self._follow or self._x_shift <= 0 or not items:
            return
        dy = self._panes[0].dy if self._panes else 0.0
        held = score_overlays.HeldSigns(items, right, dy)
        score_overlays.paint_held_signs(
            painter, self._painter, held, self._zoom, self.height(), colours
        )

    def _paint_loop(self, painter: QPainter, pane: Pane) -> None:
        """A translucent band behind the bars that are repeated."""
        shown = self._shown_loop()
        if shown is None or self._layout is None:
            return
        score_overlays.paint_loop(painter, self._layout, self._zoom, pane, shown)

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
        if self._band is not None:
            score_overlays.paint_selection_rectangle(painter, self._band[0], self._band[1])

    def _bounce(self, place: CursorPlace) -> float:
        """How high the bouncing cursor is, from 0 on a note's onset to 1 between two notes."""
        if self._layout is None or self._cursor is None:
            return 0.0
        return score_overlays.bounce(self._layout, self._cursor, place)

    def _paint_cursor(self, painter: QPainter, place: CursorPlace) -> None:
        look = score_overlays.CursorLook(self._cursor_style, self._cursor_size, self._cursor_emoji)
        score_overlays.paint_cursor(painter, place, self._zoom, look, self._bounce(place))

    def _music_at(self, point: QPointF) -> tuple[float, float] | None:
        """As :meth:`_to_layout`, to look up what is there: None in the blank of a sheet."""
        if score_geometry.in_blank(self._panes, point, self._zoom):
            return None
        return self._to_layout(point)

    def _place_under(self, point: QPointF) -> Place | None:
        """Where a click at a view point writes: on the music of the sheet it is on, or None."""
        pane = score_panes.pane_at(self._panes, point)
        if self._layout is None or pane is None or self._to_layout(point) is None:
            return None
        x, y = pane.to_layout(point, self._zoom)
        place = self._layout.place_at(x, y, pane.systems)
        if place is None or pane.sheet is None or pane.top <= y <= pane.bottom:
            return place
        # Far down the blank of a sheet is not writing on its staves.
        return place if abs(place.step) <= score_geometry.GHOST_LEDGER_REACH else None

    def _bar_under(self, point: QPointF) -> int | None:
        """The index of the bar under a point of the view, or None off the music."""
        if self._layout is None or self._score is None:
            return None
        found = self._music_at(point)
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
        found = self._music_at(event.position())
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
        found = self._music_at(drag.start)
        if found is None or self._layout is None:
            return
        hit = self._layout.event_at(*found)
        if hit is not None:
            self.note_clicked.emit(hit.event_id)
            self.note_pressed.emit(hit.event_id, -1 if hit.note is None else hit.note)
        elif (place := self._place_under(drag.start)) is not None:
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
        return score_geometry.words_at(self._layout, x, y)

    def _chord_name_at(self, x: float, y: float) -> int | None:
        """The note whose chord name, the words above it, is at a point of the layout."""
        assert self._layout is not None and self._score is not None
        return score_geometry.chord_name_at(self._score, self._layout, x, y)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Select the note or rest under the mouse, ready to drag it; or report the place."""
        super().mousePressEvent(event)
        self._tag.hand_at(event.position())
        self.catch_up()
        if event.button() is Qt.MouseButton.MiddleButton:
            self._start_pan(event)
            return
        if event.button() is Qt.MouseButton.RightButton:
            self._put_down = self.tool_armed() or self.annotation_mode is not None
            self.set_annotation_mode(None)
            self.command.emit("disarm")  # a right-click stops the armed tool (ADR 9 §3)
            return
        if self._layout is None or event.button() is not Qt.MouseButton.LeftButton:
            return
        if self._press_annotation(event.position()):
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

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:  # noqa: N802 - Qt's name
        """Ask for the menu of the place clicked, or of the selection when a key asked for it.

        The right-click that puts a tool down opens none (ADR 9 §3).
        """
        put_down, self._put_down = self._put_down, False
        if event.reason() is QContextMenuEvent.Reason.Mouse:
            point = QPointF(event.pos())
            found = self._music_at(point)
            if put_down or self._layout is None or found is None:
                return
            hit = self._layout.event_at(*found)
            event_id = -1 if hit is None else hit.event_id
        else:
            event_id = max(self._selected, default=-1)
            chosen = self.event_rect(event_id)
            if chosen is None:
                return
            point = chosen.center()
        place = self._place_under(point)
        if place is not None:
            self.menu_requested.emit(self.mapToGlobal(point.toPoint()), event_id, place.position)

    def _press_on_music(self, event: QMouseEvent) -> None:
        """A left press on the music: select, start a drag, or begin a rectangle (ADR 9 §3).

        Only the armed Move tool starts a drag of a note; at rest a press on a note selects
        and a drag from it draws a selection box (L2).
        """
        found = self._to_layout(event.position())
        if found is None:
            return
        extend = bool(
            event.modifiers()
            & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier)
        )
        if self._music_at(event.position()) is None:  # the blank of a sheet: a click, or a box
            self._band = (event.position(), event.position(), extend, False)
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
        if hit is not None and extend:
            self.note_toggled.emit(hit.event_id)
        elif hit is not None and self.move_armed():
            self.note_clicked.emit(hit.event_id)
            self.note_pressed.emit(hit.event_id, -1 if hit.note is None else hit.note)
            place = self._layout.place_at(x, y)
            self._drag = NoteDrag(
                hit.event_id,
                hit.note,
                event.position().y(),
                start_x=event.position().x(),
                system=place.system if place else -1,
                staff=place.staff if place else -1,
                pane=score_panes.pane_at(self._panes, event.position()),
            )
        elif hit is not None:
            self.note_clicked.emit(hit.event_id)
            self.note_pressed.emit(hit.event_id, -1 if hit.note is None else hit.note)
            self._band = (event.position(), event.position(), False, True)
        else:
            self._band = (event.position(), event.position(), extend, False)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """A double-click asks to change the titles at the head of the score, or a chord name."""
        super().mouseDoubleClickEvent(event)
        if self._layout is None or self._score is None or not self._layout.systems:
            return
        if self._annotation_double_clicked(event.position()):
            return
        found = self._to_layout(event.position())
        if found is None:
            return
        looked = self._music_at(event.position())
        if looked is not None and (chord := self._chord_name_at(*looked)) is not None:
            self.chord_double_clicked.emit(chord)
        elif self._layout.header and found[1] < self._layout.systems[0].top:
            self.titles_requested.emit()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Move an annotation or handle an ordinary score drag."""
        if self._move_annotation(event.position(), event.buttons()):
            return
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
        self._move_note_drag(event, drag)

    def _move_note_drag(self, event: QMouseEvent, drag: NoteDrag) -> None:
        steps = round((drag.start_y - event.position().y()) / (self._zoom / 2))
        drag.ghost_y = event.position().y()
        assert self._score is not None and self._layout is not None
        cross, steps = drag_target(self._score, self._layout, drag, steps, self._selected)
        if steps != drag.steps or cross != drag.cross:
            drag.steps = steps
            drag.cross = cross
            self.setCursor(Qt.CursorShape.SizeVerCursor)
            self.drag_moved.emit(drag.event_id, drag.note, steps)
            self.update()
        sideways = drag.goes_sideways(event.position(), self._zoom)
        shift = (event.position().x() - drag.start_x) / self._zoom if sideways else 0.0
        if shift != drag.shift:
            drag.shift = shift
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.update()

    def _follow_pointer(self, position: QPointF) -> None:
        """Carry the armed tool's icon at the pointer; it moves only as the mouse does."""
        if self.pointer_miniature is None:
            return
        if self._pointer_at != position:
            old, self._pointer_at = self._pointer_at, position
            self._update_miniature(old)
            self._update_miniature(position)

    def _update_miniature(self, point: QPointF | None) -> None:
        """Draw again where the icon is or was at ``point``, and only there.

        The music under it does not change as the mouse moves.
        """
        if point is None or self.pointer_miniature is None:
            return
        pixmap = self.pointer_miniature(self.devicePixelRatioF())
        if pixmap is None:
            return
        size = QPointF(pixmap.width(), pixmap.height()) / pixmap.devicePixelRatio()
        area = QRectF(point - size / 2, point + size / 2)
        if self._layout is not None and self.writes_on_rests():
            for left, right, y in score_geometry.ghost_ledgers(self._panes, point, self._zoom):
                area = area.united(QRectF(left, y, right - left, 0.0))
        self.update(area.toAlignedRect().adjusted(-3, -3, 3, 3))

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt's name
        """The pointer left the score: put the armed tool's icon down."""
        if self._pointer_at is not None:
            old, self._pointer_at = self._pointer_at, None
            self._update_miniature(old)
        super().leaveEvent(event)

    def event(self, event: QEvent) -> bool:
        """Say what the note is that the mouse rests on, for as long as it does."""
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            found = self._music_at(QPointF(event.pos()))
            hit = self._layout.event_at(*found) if self._layout and found else None
            words = self.describe(hit.event_id, hit.note) if hit is not None else ""
            if hit is not None and words:
                around = self.event_rect(hit.event_id)
                area = around.toAlignedRect() if around is not None else QRect()
                QToolTip.showText(event.globalPos(), words, self, area)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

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
        found = self._music_at(point) if self._layout is not None else None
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

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Finish a dragged annotation, note, selection, or pan."""
        if self._release_annotation():
            return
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
            self._tag.hand_at(event.position())
            self._drop_note(drag, event)

    def _drop_note(self, drag: NoteDrag, event: QMouseEvent) -> None:
        self.update()  # the drag ghost goes at once, whatever the drop does
        if self._shifted(drag, event.position()):
            return
        if drag.cross is not None:
            self.update()
            self.staff_dragged.emit(drag.event_id, drag.cross, drag.steps)
            return
        if drag.steps:
            self.update()
            self.note_dragged.emit(drag.event_id, drag.note, drag.steps)

    def _shifted(self, drag: NoteDrag, end: QPointF) -> bool:
        """A drag well across, by over a note's width: move the note in time, and pitch (A19)."""
        if not drag.goes_sideways(end, self._zoom):
            return False
        place = self._place_under(end)
        if place is None:
            return False
        self.update()
        note = -1 if drag.note is None else drag.note
        steps = drag.pitch_steps(end, self._zoom)
        self.note_shifted.emit(drag.event_id, place.position, note, steps)
        return True

    def _finish_band(self, start: QPointF, end: QPointF, extend: bool, on_note: bool) -> None:
        """A rectangle selects the events it touches; a mere click reports its place."""
        assert self._layout is not None
        self.update()
        if (end - start).manhattanLength() < BAND_MINIMUM:
            if on_note:
                return  # a click on a note selected it on the press; the place stays
            place = self._place_under(start)
            if place is not None:
                self.place_clicked.emit(self._in_bar(place, self._bar_under(start)))
            return
        pane = score_panes.pane_at(self._panes, start)
        if pane is None:
            return
        (left, top), (right, bottom) = (
            pane.to_layout(QPointF(min(start.x(), end.x()), min(start.y(), end.y())), self._zoom),
            pane.to_layout(QPointF(max(start.x(), end.x()), max(start.y(), end.y())), self._zoom),
        )
        if pane.sheet is not None:  # a box drawn into the blank takes nothing of other sheets
            top, bottom = max(top, pane.top), min(bottom, pane.bottom)
        found = score_geometry.events_in_rect(self._layout, left, top, right, bottom)
        self.rectangle_selected.emit(found, extend)

    def select_all(self) -> None:
        """Ask to select every note and rest drawn."""
        if self._layout is not None:
            self.rectangle_selected.emit(list(self._layout.boxes), False)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802 - Qt's name
        """Ctrl and the wheel zoom the score; the wheel alone scrolls."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            turned = event.angleDelta().y()
            if turned:  # a wheel or a touchpad may move only sideways
                factor = 1.15 if turned > 0 else 1 / 1.15
                self.zoom_requested.emit(factor, event.position())
            event.accept()
            return
        super().wheelEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Keys that edit the selected note, as commands; Page Up and Down turn the sheets."""
        self.catch_up()
        if self._annotation_mode == "select" and event.key() in (
            Qt.Key.Key_Delete,
            Qt.Key.Key_Backspace,
        ):
            self._delete_selected_annotation()
            return
        if event.key() == Qt.Key.Key_Escape and self._annotation_mode is not None:
            self.set_annotation_mode(None)
            return
        if self.key_sink is not None:
            QApplication.sendEvent(self.key_sink, event)
            return
        if event.key() == Qt.Key.Key_Space:
            if not event.isAutoRepeat():
                self.play_pressed.emit()
            return
        command = self._bar_move(event)
        step = None
        if self._page_mode and command is None:
            step = page_step(event, self.page, len(self._panes), bool(self._selected))
        if step is not None:
            self.turn_page(step)
            return
        command = command or key_command(event.key(), event.modifiers(), event.text())
        if command is None:
            super().keyPressEvent(event)
            return
        self.command.emit(command)

    def _bar_move(self, event: QKeyEvent) -> str | None:
        """The command of Alt and an arrow with a Bar tool in hand: move the bar."""
        if not (self.bar_armed() and event.modifiers() & Qt.KeyboardModifier.AltModifier):
            return None
        return {Qt.Key.Key_Left: "bar left", Qt.Key.Key_Right: "bar right"}.get(Qt.Key(event.key()))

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
        found = self._music_at(event.position())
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
        self._tag.hand_at(event.position())
        self.catch_up()
        self._hover = frozenset()
        self.update()
        if self._layout is None:
            return
        if self._to_layout(event.position()) is None:
            return
        symbol = bytes(event.mimeData().data(SYMBOL_MIME).data()).decode("utf-8")
        found = self._music_at(event.position())
        hit = self._layout.event_at(*found) if found is not None else None
        place = self._place_under(event.position())
        event_id = hit.event_id if hit is not None else -1
        note = hit.note if hit is not None and hit.note is not None else -1
        self.symbol_dropped.emit(symbol, event_id, note, place)
        event.acceptProposedAction()

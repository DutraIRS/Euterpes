"""The score view: renders a Score with proper staff layout and cursor.

One system per screen, staves with 5 lines, notes as filled note heads with stems,
bar lines, clefs and time signatures. Placeholder until the core engraver is ready.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from PySide6.QtCore import QPointF, QSize, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from euterpes.core.model import Clef, EventKind, Score
from euterpes.core.timing import TempoMap

# Layout constants
LINE_GAP = 13.0
"""Half the distance between staff lines, in pixels."""
STAFF_SPACING = 70.0
"""Pixels between the last line of one staff and the first line of the next."""
MARGIN_X = 70.0
MARGIN_TOP = 60.0
MARGIN_BOTTOM = 40.0
HEAD_WIDTH = 15.0
HEAD_HEIGHT = 11.0
STEM_LENGTH = 45.0
BAR_LEFT = 32.0
"""Space for clef and time signature."""


@dataclass(frozen=True, slots=True)
class _Layout:
    """Where each staff is drawn and how written time maps to x."""

    top: float
    staff_height: float
    total_height: float
    content_end: Fraction
    content_seconds: float

    def x_of_written(self, position: Fraction, width: float) -> float:
        """The x of a written position, engraved spacing: proportional to onset."""
        if self.content_end <= 0:
            return MARGIN_X + BAR_LEFT
        span = max(width - 2 * MARGIN_X - BAR_LEFT, 1.0)
        return MARGIN_X + BAR_LEFT + float(position) / float(self.content_end) * span


def _step_y(step: float) -> float:
    """Pixels for a diatonic step: one step is half a staff-space (LINE_GAP)."""
    return -step * LINE_GAP / 2.0


def _pitch_step(pitch) -> float:
    """Half-line steps above the middle line of a treble staff (B4, diatonic 29)."""
    return pitch.diatonic - 29


class ScoreView(QWidget):
    """Paints one Score with a playable cursor."""

    note_clicked = Signal(object)
    """Emitted when a note is clicked: (Event,)"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._score: Score | None = None
        self._tempo: TempoMap | None = None
        self._cursor_written = Fraction(0)
        self._cursor_seconds = 0.0
        self._constant_speed = False
        self._playing = False
        self._timer = QTimer(self)
        self._timer.setInterval(16)  # about 60 Hz
        self._timer.timeout.connect(self.update)
        self.setMinimumHeight(300)
        self._gradient_palette()
        self.setMouseTracking(True)

    def _gradient_palette(self) -> None:
        """Pick drawing colours from widget palette."""
        from PySide6.QtCore import Qt

        self._ink = QColor(self.palette().color(self.palette().ColorRole.Text))
        self._staff_pen = QPen(self._ink, 1.0)
        self._cursor_pen = QPen(QColor("#e05555"), 2.5)
        self._cursor_pen.setCapStyle(Qt.PenCapStyle.RoundCap)

    def set_score(self, score: Score | None) -> None:
        """Display a score; None or empty clears the view."""
        self._score = score
        self._tempo = TempoMap(score) if score is not None else None
        self._cursor_written = Fraction(0)
        self._cursor_seconds = 0.0
        self.update()

    def set_playing(self, playing: bool) -> None:
        """Enable 60 Hz repaint while playing."""
        self._playing = playing
        if playing:
            self._timer.start()
        else:
            self._timer.stop()
            self.update()

    def set_constant_speed(self, enabled: bool) -> None:
        """Toggle between engraved and time-linear cursor."""
        self._constant_speed = enabled
        self.update()

    def move_cursor(self, seconds: float, written: Fraction) -> None:
        """Update cursor from transport."""
        self._cursor_seconds = max(0.0, seconds)
        self._cursor_written = max(Fraction(0), written)

    def _layout(self) -> _Layout:
        """Calculate staff positions and content extent."""
        score = self._score
        if score is None:
            return _Layout(MARGIN_TOP, 0.0, MARGIN_TOP * 2, Fraction(0), 0.0)
        count = max(1, len(score.staves))
        staff_height = 4 * LINE_GAP
        total = MARGIN_TOP + count * staff_height + max(0, count - 1) * STAFF_SPACING + MARGIN_BOTTOM
        content_end = score.length
        seconds = 0.0
        if self._tempo is not None and content_end > 0:
            seconds = float(self._tempo.written_to_seconds(content_end))
        return _Layout(MARGIN_TOP, staff_height, total, content_end, seconds)

    def sizeHint(self) -> QSize:  # noqa: N802
        """Default size."""
        layout = self._layout()
        return QSize(800, int(max(layout.total_height, 300)))

    # --- painting ---

    def paintEvent(self, event) -> None:  # noqa: N802
        """Paint the score or a placeholder."""
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            layout = self._layout()
            if self._score is None or not self._score.staves:
                painter.setPen(self._ink)
                font = QFont(self.font())
                font.setPixelSize(14)
                painter.setFont(font)
                painter.drawText(
                    int(MARGIN_X), int(MARGIN_TOP), "No score loaded. Type LilyPond on the left."
                )
                return
            self._paint_staves(painter, layout)
            self._paint_clefs_and_time(painter, layout)
            self._paint_notes(painter, layout)
            self._paint_bars(painter, layout)
            self._paint_cursor(painter, layout)

    def _paint_staves(self, painter: QPainter, layout: _Layout) -> None:
        """Draw 5-line staves."""
        painter.setPen(self._staff_pen)
        width = float(self.width())
        for staff_idx in range(len(self._score.staves)):
            top = layout.top + staff_idx * (layout.staff_height + STAFF_SPACING)
            for line_idx in range(5):
                y = top + line_idx * LINE_GAP
                painter.drawLine(QPointF(MARGIN_X, y), QPointF(width - MARGIN_X, y))

    def _paint_clefs_and_time(self, painter: QPainter, layout: _Layout) -> None:
        """Draw clef and time signature at the start of each staff."""
        font = QFont("Segoe UI Symbol")
        font.setPixelSize(int(LINE_GAP * 5.5))
        painter.setFont(font)
        painter.setPen(self._ink)

        for staff_idx, staff in enumerate(self._score.staves):
            top = layout.top + staff_idx * (layout.staff_height + STAFF_SPACING)
            middle = top + 2 * LINE_GAP

            # Clef glyph at start
            clef = staff.clef_at(Fraction(0))
            if clef == Clef.BASS:
                glyph = "𝄢"
                y_offset = 1.0 * LINE_GAP
            elif clef == Clef.ALTO:
                glyph = "𝄡"
                y_offset = 0.5 * LINE_GAP
            else:  # TREBLE and variants
                glyph = "𝄞"
                y_offset = -1.0 * LINE_GAP

            painter.drawText(QPointF(MARGIN_X + 4, middle + y_offset), glyph)

            # Time signature
            time_sig = self._score.time_at(Fraction(0))
            ts_font = QFont(self.font().family())
            ts_font.setPixelSize(int(LINE_GAP * 2.0))
            ts_font.setBold(True)
            painter.setFont(ts_font)
            ts_x = MARGIN_X + 50
            painter.drawText(QPointF(ts_x, middle - LINE_GAP * 1.2), str(time_sig.numerator))
            painter.drawText(QPointF(ts_x, middle + LINE_GAP * 1.5), str(time_sig.denominator))

    def _paint_notes(self, painter: QPainter, layout: _Layout) -> None:
        """Draw notes as ellipse heads with stems."""
        painter.setPen(self._staff_pen)
        painter.setBrush(self._ink)
        width = float(self.width())

        for staff_idx, staff in enumerate(self._score.staves):
            top = layout.top + staff_idx * (layout.staff_height + STAFF_SPACING)
            middle = top + 2 * LINE_GAP

            for voice in staff.voices:
                for event in voice.events:
                    if event.kind != EventKind.NOTE:
                        continue

                    x = layout.x_of_written(event.onset, width)
                    # Determine stem direction
                    if event.notes:
                        avg_step = sum(_pitch_step(n.pitch) for n in event.notes) / len(
                            event.notes
                        )
                        stem_up = avg_step < 0
                    else:
                        stem_up = True

                    for note in event.notes:
                        y = middle + _step_y(_pitch_step(note.pitch))
                        # Draw note head
                        painter.drawEllipse(QPointF(x, y), HEAD_WIDTH / 2, HEAD_HEIGHT / 2)
                        # Draw stem
                        stem_x = x + (HEAD_WIDTH / 2 if stem_up else -(HEAD_WIDTH / 2))
                        stem_y_end = y - (STEM_LENGTH if stem_up else STEM_LENGTH)
                        painter.drawLine(QPointF(stem_x, y), QPointF(stem_x, stem_y_end))

    def _paint_bars(self, painter: QPainter, layout: _Layout) -> None:
        """Draw bar lines connecting all staves."""
        painter.setPen(self._staff_pen)
        width = float(self.width())
        staves = self._score.staves
        staff_count = len(staves)

        if staff_count == 0:
            return

        top = layout.top - LINE_GAP / 2
        bottom = (
            layout.top
            + (staff_count - 1) * (layout.staff_height + STAFF_SPACING)
            + layout.staff_height
            + LINE_GAP / 2
        )

        for bar in self._score.bars:
            x = layout.x_of_written(bar.end, width)
            painter.drawLine(QPointF(x, top), QPointF(x, bottom))

    def _paint_cursor(self, painter: QPainter, layout: _Layout) -> None:
        """Draw the playback cursor."""
        if self._tempo is None or not self._score or not self._score.staves:
            return

        width = float(self.width())
        staves = self._score.staves
        staff_count = len(staves)

        if self._constant_speed and layout.content_seconds > 0:
            fraction = min(self._cursor_seconds / layout.content_seconds, 1.0)
            x = MARGIN_X + BAR_LEFT + fraction * (width - 2 * MARGIN_X - BAR_LEFT)
        else:
            x = layout.x_of_written(self._cursor_written, width)

        top = layout.top - LINE_GAP
        bottom = (
            layout.top
            + (staff_count - 1) * (layout.staff_height + STAFF_SPACING)
            + layout.staff_height
            + LINE_GAP
        )

        painter.setPen(self._cursor_pen)
        painter.drawLine(QPointF(x, top), QPointF(x, bottom))

    # --- helpers ---

    def written_at(self, seconds: float) -> Fraction:
        """Convert performance time to written position."""
        if self._tempo is None:
            return Fraction(0)
        return self._tempo.seconds_to_written(seconds)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        """Click a note to highlight it in the editor."""
        if self._score is None:
            return
        layout = self._layout()
        width = float(self.width())
        x = float(event.position().x())
        y = float(event.position().y())

        # Find which staff was clicked
        for staff_idx, staff in enumerate(self._score.staves):
            top = layout.top + staff_idx * (layout.staff_height + STAFF_SPACING)
            if y < top or y > top + layout.staff_height:
                continue

            # Find which event was clicked (note-finding is approximate)
            for voice in staff.voices:
                for event in voice.events:
                    if event.kind != EventKind.NOTE or event.span is None:
                        continue
                    event_x = layout.x_of_written(event.onset, width)
                    # Loose hit box: ±30 pixels
                    if abs(x - event_x) < 30:
                        self.note_clicked.emit(event)
                        return

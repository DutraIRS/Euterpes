"""The score view: a placeholder live engraver that paints the score in Qt.

This is deliberately simple: one system, staves stacked with 5 lines each, notes as
filled ellipses with stems, bar lines as vertical lines, clefs and signatures as text.
The real engraver (core/engraving plus a display list) replaces it later; until then
this view must follow playback with a cursor and never crash on an empty score.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from PySide6.QtCore import QPointF, QSize, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from euterpes.core.model import Clef, EventKind, Score
from euterpes.core.timing import TempoMap

LINE_GAP = 9.0
"""Half the distance between staff lines, in pixels."""
STAFF_SPACING = 48.0
"""Pixels between the last line of one staff and the first line of the next."""
MARGIN_X = 16.0
MARGIN_TOP = 28.0
HEAD_WIDTH = 11.0
HEAD_HEIGHT = 8.0
STEM_LENGTH = 30.0
CLEF_OFFSET = {"treble": -1.5, "bass": 1.0}
"""Staff steps (in half-line units, up positive) where the clef glyph sits."""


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
            return MARGIN_X
        span = max(width - 2 * MARGIN_X, 1.0)
        return MARGIN_X + float(position) / float(self.content_end) * span


def _step_y(step: float) -> float:
    """Pixels for a diatonic step: one step is half a staff-space (LINE_GAP)."""
    return -step * LINE_GAP / 2.0


def _pitch_step(pitch) -> float:
    """Half-line steps above the middle line of a treble staff (B4, diatonic 29)."""
    return pitch.diatonic - 29


class ScoreView(QWidget):
    """Paints one Score with a playback cursor; a placeholder for the real engraver."""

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
        self.setMinimumHeight(240)
        self._gradient_palette()

    def _gradient_palette(self) -> None:
        """Pick drawing colours that follow the widget's palette."""
        self._ink = QColor(self.palette().color(self.palette().ColorRole.Text))
        self._staff_pen = QPen(self._ink, 1.0)
        self._cursor_pen = QPen(QColor("#e05555"), 2.0)

    def set_score(self, score: Score | None) -> None:
        """Show ``score``; an empty or None score clears the view."""
        self._score = score
        self._tempo = TempoMap(score) if score is not None else None
        self._cursor_written = Fraction(0)
        self._cursor_seconds = 0.0
        self.update()

    def set_playing(self, playing: bool) -> None:
        """Repaint at 60 Hz while the transport runs, otherwise only on change."""
        self._playing = playing
        if playing:
            self._timer.start()
        else:
            self._timer.stop()
            self.update()

    def set_constant_speed(self, enabled: bool) -> None:
        """Switch the cursor between engraved spacing and time-linear placement."""
        self._constant_speed = enabled
        self.update()

    def move_cursor(self, seconds: float, written: Fraction) -> None:
        """Place the cursor from transport performance time and its written position."""
        self._cursor_seconds = max(0.0, seconds)
        self._cursor_written = max(Fraction(0), written)

    def _layout(self) -> _Layout:
        """Geometry of the painting: staff heights and content extent."""
        score = self._score
        if score is None:
            return _Layout(MARGIN_TOP, 0.0, MARGIN_TOP * 2, Fraction(0), 0.0)
        count = max(1, len(score.staves))
        staff_height = 4 * LINE_GAP
        total = MARGIN_TOP + count * staff_height + max(0, count - 1) * STAFF_SPACING
        content_end = score.length
        if self._tempo is not None and content_end > 0:
            seconds = float(self._tempo.written_to_seconds(content_end))
        else:
            seconds = 0.0
        return _Layout(MARGIN_TOP, staff_height, total + MARGIN_TOP, content_end, seconds)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        """A modest default so layouts do not collapse the view."""
        layout = self._layout()
        return QSize(480, int(max(layout.total_height, 200.0)))

    # --- painting -------------------------------------------------------------

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        """Paint staves, notes, bar lines and the cursor."""
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            layout = self._layout()
            if self._score is None or not self._score.staves:
                painter.setPen(self._ink)
                painter.drawText(
                    int(MARGIN_X), int(MARGIN_TOP), "No score — type something on the left."
                )
                return
            self._paint_staves(painter, layout)
            self._paint_signs(painter, layout)
            self._paint_notes(painter, layout)
            self._paint_bars(painter, layout)
            self._paint_cursor(painter, layout)

    def _paint_staves(self, painter: QPainter, layout: _Layout) -> None:
        """Five lines per staff, evenly stacked."""
        painter.setPen(self._staff_pen)
        width = float(self.width())
        for index in range(len(self._score.staves)):
            top = layout.top + index * (layout.staff_height + STAFF_SPACING)
            for line in range(5):
                y = top + line * LINE_GAP
                painter.drawLine(QPointF(MARGIN_X, y), QPointF(width - MARGIN_X, y))

    def _paint_signs(self, painter: QPainter, layout: _Layout) -> None:
        """Clef, key and time signature as text at the start of each staff."""
        painter.setPen(self._ink)
        font = QFont("Segoe UI Symbol")
        font.setPixelSize(int(LINE_GAP * 3.2))
        painter.setFont(font)
        for index, staff in enumerate(self._score.staves):
            top = layout.top + index * (layout.staff_height + STAFF_SPACING)
            middle = top + 2 * LINE_GAP
            clef = staff.clef_at(Fraction(0))
            glyph = {"bass": "𝄢"}.get(clef.value, "𝄞")
            offset = CLEF_OFFSET.get("bass" if clef is Clef.BASS else "treble", -1.5)
            painter.drawText(QPointF(MARGIN_X + 6, middle + _step_y(offset * 2)), glyph)
            time = self._score.time_at(Fraction(0))
            painter.setFont(QFont(self.font().family(), weight=700))
            x = MARGIN_X + 52
            for digit in (time.numerator, time.denominator):
                painter.drawText(QPointF(x, middle - LINE_GAP * 0.7), str(digit))
                painter.drawText(QPointF(x, middle + LINE_GAP * 1.3), str(digit))
                break  # both digits share x; drawn once, one above one below
            painter.drawText(QPointF(x, middle + LINE_GAP * 1.3), str(time.denominator))
            painter.setFont(font)

    def _paint_notes(self, painter: QPainter, layout: _Layout) -> None:
        """Every note event as an ellipse head with a stem."""
        painter.setPen(self._staff_pen)
        painter.setBrush(self._ink)
        width = float(self.width())
        for staff_index, staff in enumerate(self._score.staves):
            top = layout.top + staff_index * (layout.staff_height + STAFF_SPACING)
            middle = top + 2 * LINE_GAP
            for voice in staff.voices:
                for event in voice.events:
                    if event.kind is not EventKind.NOTE:
                        continue
                    x = layout.x_of_written(event.onset, width)
                    up = any(note.pitch.midi >= 71 for note in event.notes)
                    for note in event.notes:
                        y = middle + _step_y(_pitch_step(note.pitch))
                        painter.drawEllipse(QPointF(x, y), HEAD_WIDTH / 2, HEAD_HEIGHT / 2)
                        stem_x = x + HEAD_WIDTH / 2 if up else x - HEAD_WIDTH / 2
                        direction = -1.0 if up else 1.0
                        painter.drawLine(
                            QPointF(stem_x, y),
                            QPointF(stem_x, y + direction * STEM_LENGTH),
                        )

    def _paint_bars(self, painter: QPainter, layout: _Layout) -> None:
        """A vertical line through every staff where a bar ends."""
        painter.setPen(self._staff_pen)
        width = float(self.width())
        score = self._score
        count = len(score.staves)
        span = (count - 1) * (layout.staff_height + STAFF_SPACING)
        for bar in score.bars:
            x = layout.x_of_written(bar.end, width)
            painter.drawLine(
                QPointF(x, layout.top - LINE_GAP / 2),
                QPointF(x, layout.top + span + layout.staff_height + LINE_GAP / 2),
            )

    def _paint_cursor(self, painter: QPainter, layout: _Layout) -> None:
        """The red play head: engraved spacing, or linear in seconds."""
        if self._tempo is None or not self._score or not self._score.staves:
            return
        width = float(self.width())
        if self._constant_speed and layout.content_seconds > 0:
            fraction = min(self._cursor_seconds / layout.content_seconds, 1.0)
            x = MARGIN_X + fraction * (width - 2 * MARGIN_X)
        else:
            x = layout.x_of_written(self._cursor_written, width)
        span = (len(self._score.staves) - 1) * (layout.staff_height + STAFF_SPACING)
        painter.setPen(self._cursor_pen)
        painter.drawLine(
            QPointF(x, layout.top - LINE_GAP),
            QPointF(x, layout.top + span + layout.staff_height + LINE_GAP),
        )

    # --- Qt plumbing -----------------------------------------------------------

    def written_at(self, seconds: float) -> Fraction:
        """The written position of a performance moment, via the tempo map."""
        if self._tempo is None:
            return Fraction(0)
        return self._tempo.seconds_to_written(seconds)

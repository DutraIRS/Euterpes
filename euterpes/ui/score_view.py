"""The score view: paints the engraver's layout with the Bravura font, and the playback cursor.

The engraver works in staff spaces; this widget only scales them to pixels. It also turns
clicks into the events under the mouse.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from fractions import Fraction

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontDatabase,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPolygonF,
    QResizeEvent,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from euterpes.core.engraving import (
    Anchor,
    Curve,
    Glyph,
    Layout,
    LayoutOptions,
    Line,
    Polygon,
    Primitive,
    Spacing,
    Text,
    TextStyle,
    codepoint,
    layout_score,
)
from euterpes.core.model import Score
from euterpes.paths import resource_path

PAPER = QColor("#fbfaf6")
INK = QColor("#1b1b1f")
SELECTED = QColor("#1f63b5")
CURSOR = QColor(224, 64, 64, 200)
_FONT_PIXELS = 100
"""The size the music font is drawn at before scaling; large, so glyphs keep their shape."""
_EM = 4.0
"""A SMuFL font's em is four staff spaces."""


def load_music_font() -> str:
    """Register the bundled Bravura font with Qt and return its family name."""
    font_id = QFontDatabase.addApplicationFont(str(resource_path("fonts", "Bravura.otf")))
    families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    return families[0] if families else "Bravura"


class ScoreView(QWidget):
    """Shows a score as the engraver lays it out, at a zoom, with the cursor and a selection."""

    note_clicked = Signal(int)
    """The id of the event under a click."""

    def __init__(self, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._font = QFont(music_font)
        self._font.setPixelSize(_FONT_PIXELS)
        self._score: Score | None = None
        self._seconds_at: Callable[[Fraction], float] | None = None
        self._layout: Layout | None = None
        self._zoom = 9.0
        self._spacing = Spacing.ENGRAVED
        self._cursor: Fraction | None = None
        self._selected: frozenset[int] = frozenset()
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

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the paper, the music and the cursor."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.fillRect(self.rect(), PAPER)
        if self._layout is None:
            painter.end()
            return
        visible = QRectF(event.rect())
        for item in self._layout.header:
            self._paint(painter, item)
        for system in self._layout.systems:
            if (
                system.bottom * self._zoom < visible.top() - 40
                or system.top * self._zoom > visible.bottom() + 40
            ):
                continue
            for item in system.items:
                self._paint(painter, item)
        self._paint_cursor(painter)
        painter.end()

    def _ink(self, event_id: int | None) -> QColor:
        return SELECTED if event_id is not None and event_id in self._selected else INK

    def _paint(self, painter: QPainter, item: Primitive) -> None:
        if isinstance(item, Glyph):
            self._paint_glyph(painter, item)
        elif isinstance(item, Line):
            pen = QPen(self._ink(item.event_id), item.width * self._zoom)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            painter.setPen(pen)
            z = self._zoom
            painter.drawLine(QPointF(item.x1 * z, item.y1 * z), QPointF(item.x2 * z, item.y2 * z))
        elif isinstance(item, Polygon):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(self._ink(item.event_id)))
            painter.drawPolygon(
                QPolygonF([QPointF(x * self._zoom, y * self._zoom) for x, y in item.points])
            )
        elif isinstance(item, Curve):
            self._paint_curve(painter, item)
        elif isinstance(item, Text):
            self._paint_text(painter, item)

    def _paint_glyph(self, painter: QPainter, glyph: Glyph) -> None:
        painter.save()
        painter.setPen(self._ink(glyph.event_id))
        painter.setFont(self._font)
        painter.translate(glyph.x * self._zoom, glyph.y * self._zoom)
        scale = self._zoom * _EM * glyph.scale / _FONT_PIXELS
        painter.scale(scale, scale)
        painter.drawText(QPointF(0.0, 0.0), chr(codepoint(glyph.name)))
        painter.restore()

    def _paint_curve(self, painter: QPainter, curve: Curve) -> None:
        z = self._zoom

        def point(xy: tuple[float, float], lift: float = 0.0) -> QPointF:
            return QPointF(xy[0] * z, (xy[1] + lift) * z)

        bend = 1.0 if curve.control1[1] > curve.start[1] else -1.0
        inner = -bend * curve.thickness
        path = QPainterPath(point(curve.start))
        path.cubicTo(point(curve.control1), point(curve.control2), point(curve.end))
        path.cubicTo(point(curve.control2, inner), point(curve.control1, inner), point(curve.start))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(self._ink(curve.event_id)))
        painter.drawPath(path)

    def _paint_text(self, painter: QPainter, text: Text) -> None:
        font = QFont("Georgia")
        font.setPixelSize(max(int(text.size * self._zoom), 6))
        font.setBold(text.style is TextStyle.BOLD)
        font.setItalic(text.style is TextStyle.ITALIC)
        painter.setFont(font)
        painter.setPen(self._ink(text.event_id))
        width = painter.fontMetrics().horizontalAdvance(text.text)
        x = text.x * self._zoom
        if text.anchor is Anchor.CENTRE:
            x -= width / 2
        elif text.anchor is Anchor.RIGHT:
            x -= width
        painter.drawText(QPointF(x, text.y * self._zoom), text.text)

    def _paint_cursor(self, painter: QPainter) -> None:
        rect = self.cursor_rect()
        if rect is None:
            return
        pen = QPen(CURSOR, 2.5)
        painter.setPen(pen)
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

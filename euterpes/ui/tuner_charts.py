"""The tuner's charts: cents off over this session, and how in tune each past session was.

Both are single series, named by their titles: a dot for each reading over a
band in the success colour that marks the in-tune zone (labelled, never colour alone), and the
past sessions as bars of their in-tune share. The session line spans the whole session, from
its first reading on the left to now on the right, so a slow drift over twenty minutes shows
as a slope. Text uses the theme's text colours; the mouse shows the value under it.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from euterpes.core.tuning import IN_TUNE_CENTS, SessionSummary
from euterpes.i18n import _
from euterpes.ui import theme

MIN_SPAN_SECONDS = 60.0
"""The width of the chart stands for at least a minute: the first seconds do not stretch."""

DOT = 2.6
"""The radius of a reading's dot, in pixels."""

_LEFT, _RIGHT, _TOP, _BOTTOM = 40.0, 10.0, 10.0, 8.0
_TIME_ROW = 14.0
"""Room under the session chart for its time labels."""


def _plot_area(widget: QWidget, bottom: float = _BOTTOM) -> QRectF:
    return QRectF(_LEFT, _TOP, widget.width() - _LEFT - _RIGHT, widget.height() - _TOP - bottom)


def clock_text(seconds: float) -> str:
    """Seconds as minutes and seconds, such as ``12:05``."""
    whole = max(int(seconds), 0)
    return f"{whole // 60}:{whole % 60:02d}"


def _empty(painter: QPainter, area: QRectF, text: str) -> None:
    current = theme.current()
    metrics = painter.fontMetrics()
    bounds = metrics.boundingRect(text)
    width = min(bounds.width() + 24.0, max(area.width() - 8.0, 0.0))
    pill = QRectF(0.0, 0.0, width, bounds.height() + 10.0)
    pill.moveCenter(area.center())
    painter.setPen(QPen(current.q("border"), 1.0))
    painter.setBrush(current.q("surface_alt"))
    painter.drawRoundedRect(pill, 6.0, 6.0)
    painter.setPen(current.q("text_secondary"))
    painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, text)
    
class TuningChart(QWidget):
    """Cents off over the whole of the session, from its start to now."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMouseTracking(True)
        self._readings: Sequence[tuple[float, float]] = ()
        self._slice = 0.25

    def set_readings(
        self, readings: Sequence[tuple[float, float]], slice_seconds: float = 0.25
    ) -> None:
        """Show these (seconds, cents) points, oldest first, each ``slice_seconds`` long."""
        self._readings = readings
        self._slice = slice_seconds
        self.update()

    def _y(self, area: QRectF, cents: float) -> float:
        return area.center().y() - max(min(cents, 50.0), -50.0) / 50.0 * area.height() / 2

    def _span(self) -> tuple[float, float]:
        """When the session started, and how many seconds the chart's width stands for."""
        first = self._readings[0][0] - self._slice / 2
        latest = self._readings[-1][0] + self._slice / 2
        return first, max(latest - first, MIN_SPAN_SECONDS)

    def _x(self, area: QRectF, seconds: float) -> float:
        first, span = self._span()
        return area.left() + (seconds - first) / span * area.width()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the in-tune band, the scale, the time and the line."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        current = theme.current()
        area = _plot_area(self, _BOTTOM + _TIME_ROW)
        band = QColor(current.success)
        band.setAlpha(46)
        top, bottom = self._y(area, IN_TUNE_CENTS), self._y(area, -IN_TUNE_CENTS)
        painter.fillRect(QRectF(area.left(), top, area.width(), bottom - top), band)
        self._grid(painter, area)
        painter.setPen(current.q("text_muted"))
        for cents, label in ((50, "+50 ¢"), (0, "0"), (-50, "−50 ¢")):
            spot = QRectF(0, self._y(area, cents) - 8, _LEFT - 6, 16)
            painter.drawText(
                spot, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, label
            )
        painter.drawText(  # the band's label, in the top corner, clear of the readings
            QRectF(area.left() + 4, area.top(), 160, 14),
            Qt.AlignmentFlag.AlignLeft,
            _("in tune, ±{cents} ¢").format(cents=f"{IN_TUNE_CENTS:.0f}"),
        )
        if not self._readings:
            above_band = QRectF(0.0, area.top(), self.width(), top - area.top())
            _empty(painter, above_band, _("Play a note to start the chart"))
        else:
            self._dots(painter, area)
            self._times(painter, area)
        painter.end()

    def _dots(self, painter: QPainter, area: QRectF) -> None:
        """A dot for each reading, in the success colour inside the in-tune zone."""
        current = theme.current()
        painter.setPen(Qt.PenStyle.NoPen)
        for seconds, cents in self._readings:
            painter.setBrush(current.q("success" if abs(cents) <= IN_TUNE_CENTS else "accent"))
            point = QPointF(self._x(area, seconds), self._y(area, cents))
            painter.drawEllipse(point, DOT, DOT)

    def _grid(self, painter: QPainter, area: QRectF) -> None:
        """The edges of the in-tune zone, its dashed middle and upright lines to read time by."""
        current = theme.current()
        painter.setPen(QPen(current.q("border"), 1))
        for share in range(1, 8):
            x = area.left() + share / 8 * area.width()
            painter.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
        painter.setPen(QPen(current.q("success"), 1))
        for cents in (IN_TUNE_CENTS, -IN_TUNE_CENTS):
            y = self._y(area, cents)
            painter.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
        painter.setPen(QPen(current.q("success"), 1, Qt.PenStyle.DashLine))
        middle = area.center().y()
        painter.drawLine(QPointF(area.left(), middle), QPointF(area.right(), middle))

    def _times(self, painter: QPainter, area: QRectF) -> None:
        """The session's start under the left end, how long it has been under the right."""
        first, span = self._span()
        latest = self._readings[-1][0] + self._slice / 2 - first
        painter.setPen(theme.current().q("text_muted"))
        row = QRectF(area.left(), area.bottom() + 2, area.width(), _TIME_ROW)
        painter.drawText(row, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "0:00")
        right = row.adjusted(0, 0, -(1 - min(latest / span, 1.0)) * row.width(), 0)
        painter.drawText(
            right, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, clock_text(latest)
        )

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Show the reading under the mouse, and when in the session it was."""
        if not self._readings:
            return
        area = _plot_area(self, _BOTTOM + _TIME_ROW)
        first, _span = self._span()
        x = event.position().x()
        seconds, cents = min(self._readings, key=lambda item: abs(self._x(area, item[0]) - x))
        QToolTip.showText(
            event.globalPosition().toPoint(),
            _("{cents} ¢ at {time}").format(
                cents=f"{cents:+.0f}", time=clock_text(seconds - first)
            ),
            self,
        )


def session_text(date: str, summary: SessionSummary) -> str:
    """A session in words: when, how long, how in tune, and which way it drifted."""
    if summary.drift_per_minute <= -1:
        drift = _("going flat by {cents} ¢ a minute").format(
            cents=f"{-summary.drift_per_minute:.0f}"
        )
    elif summary.drift_per_minute >= 1:
        drift = _("going sharp by {cents} ¢ a minute").format(
            cents=f"{summary.drift_per_minute:.0f}"
        )
    else:
        drift = _("steady")
    return _("{date}: {minutes} min, {share} in tune, {drift}").format(
        date=date,
        minutes=f"{max(summary.minutes, 0.1):.1f}",
        share=f"{summary.in_tune_share:.0%}",
        drift=drift,
    )

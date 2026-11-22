"""The tuner's charts: cents off over this session, and how in tune each past session was.

Both are single series, named by their titles: the session line in the accent colour over a
band in the success colour that marks the in-tune zone (labelled, never colour alone), and the
past sessions as bars of their in-tune share. The session line spans the whole session, from
its first reading on the left to now on the right, so a slow drift over twenty minutes shows
as a slope. Text uses the theme's text colours; the mouse shows the value under it.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from euterpes.core.tuning import IN_TUNE_CENTS, SessionSummary
from euterpes.i18n import _
from euterpes.ui import theme

MIN_SPAN_SECONDS = 60.0
"""The width of the chart stands for at least a minute: the first seconds do not stretch."""

GAP_POINTS = 2.5
"""A pause longer than this many chart points breaks the line: silence is not a slope."""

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
    painter.setPen(theme.current().q("text_muted"))
    painter.drawText(area, Qt.AlignmentFlag.AlignCenter, text)


class TuningChart(QWidget):
    """Cents off over the whole of the session, from its start to now."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(90)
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
        painter.setPen(QPen(current.q("border"), 1))
        painter.drawLine(
            QPointF(area.left(), area.center().y()), QPointF(area.right(), area.center().y())
        )
        painter.setPen(current.q("text_muted"))
        for cents, label in ((50, "+50 ¢"), (0, "0"), (-50, "−50 ¢")):
            spot = QRectF(0, self._y(area, cents) - 8, _LEFT - 6, 16)
            painter.drawText(
                spot, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, label
            )
        painter.drawText(  # the band's label, at the start: the line runs in from the right
            QRectF(area.left() + 4, top - 16, 120, 14),
            Qt.AlignmentFlag.AlignLeft,
            _("in tune, ±{cents} ¢").format(cents=f"{IN_TUNE_CENTS:.0f}"),
        )
        if not self._readings:
            _empty(painter, area, _("Play a note to start the chart"))
        else:
            self._line(painter, area)
            self._times(painter, area)
        painter.end()

    def _line(self, painter: QPainter, area: QRectF) -> None:
        path = QPainterPath()
        previous: float | None = None
        for seconds, cents in self._readings:
            point = QPointF(self._x(area, seconds), self._y(area, cents))
            if previous is None or seconds - previous > GAP_POINTS * self._slice:
                path.moveTo(point)
                path.lineTo(point + QPointF(0.01, 0.0))  # a lone point still shows as a dot
            else:
                path.lineTo(point)
            previous = seconds
        pen = QPen(theme.current().q("accent"), 2.0)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawPath(path)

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


class SessionChart(QWidget):
    """The in-tune share of each past session, as bars, the newest on the right."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMouseTracking(True)
        self._sessions: Sequence[tuple[str, SessionSummary]] = ()

    def set_sessions(self, sessions: Sequence[tuple[str, SessionSummary]]) -> None:
        """Show these (date, summary) sessions, oldest first."""
        self._sessions = sessions
        self.update()

    def _bars(self) -> list[tuple[QRectF, str, SessionSummary]]:
        area = _plot_area(self)
        shown = self._sessions[-40:]
        if not shown:
            return []
        slot = area.width() / max(len(shown), 12)
        width = max(min(slot - 2.0, 18.0), 2.0)  # a 2 px gap between bars
        bars = []
        for index, (date, summary) in enumerate(shown):
            height = max(summary.in_tune_share * area.height(), 1.0)
            left = area.right() - (len(shown) - index) * slot + (slot - width) / 2
            bars.append((QRectF(left, area.bottom() - height, width, height), date, summary))
        return bars

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the scale and a bar for each session."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        current = theme.current()
        area = _plot_area(self)
        painter.setPen(QPen(current.q("border"), 1))
        painter.drawLine(area.bottomLeft(), area.bottomRight())
        painter.setPen(current.q("text_muted"))
        for share, label in ((1.0, "100 %"), (0.0, "0")):
            y = area.bottom() - share * area.height()
            spot = QRectF(0, y - 8, _LEFT - 6, 16)
            painter.drawText(
                spot, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, label
            )
        bars = self._bars()
        if not bars:
            _empty(painter, area, _("Each session you tune appears here"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(current.q("accent"))
        for rect, _date, _summary in bars:
            radius = min(4.0, rect.width() / 2, rect.height())
            path = QPainterPath()
            path.addRoundedRect(rect.adjusted(0, 0, 0, radius), radius, radius)
            painter.save()
            painter.setClipRect(rect)  # rounded at the top, square on the baseline
            painter.drawPath(path)
            painter.restore()
        painter.end()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Show the session under the mouse."""
        x = event.position().x()
        for rect, date, summary in self._bars():
            if rect.left() - 2 <= x <= rect.right() + 2:
                QToolTip.showText(
                    event.globalPosition().toPoint(), session_text(date, summary), self
                )
                return
        QToolTip.hideText()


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

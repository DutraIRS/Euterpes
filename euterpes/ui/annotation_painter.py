"""Drawing and hit-testing annotations on screen and in rendered exports."""

from __future__ import annotations

import base64
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
)

from euterpes.core.annotations import Annotation


@lru_cache(maxsize=128)
def _image(encoded: str) -> QImage:
    image = QImage.fromData(base64.b64decode(encoded), "PNG")
    if image.isNull():
        raise ValueError("invalid LaTeX annotation image")
    return image


@lru_cache(maxsize=128)
def _tinted(encoded: str, rgba: int) -> QImage:
    image = _image(encoded).copy()
    painter = QPainter(image)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(image.rect(), QColor.fromRgba(rgba))
    painter.end()
    return image


def bounds(item: Annotation, zoom: float) -> QRectF:
    """Return the painted bounds in layout pixels."""
    x, y = item.points[0]
    if item.kind == "latex":
        image = _image(item.image)
        return QRectF(
            x * zoom, y * zoom, image.width() * zoom * 1.5 / 20, image.height() * zoom * 1.5 / 20
        )
    if item.kind == "text":
        font = QFont()
        font.setPixelSize(max(1, round(zoom * 1.5)))
        metrics = QFontMetricsF(font)
        lines = item.text.split("\n")
        return QRectF(
            x * zoom,
            y * zoom,
            max(metrics.horizontalAdvance(line) for line in lines),
            metrics.lineSpacing() * len(lines),
        )
    path = _path(item, zoom)
    padding = max(0.5, zoom * item.width / 2)
    return path.boundingRect().adjusted(-padding, -padding, padding, padding)


def _path(item: Annotation, zoom: float) -> QPainterPath:
    path = QPainterPath(QPointF(item.points[0][0] * zoom, item.points[0][1] * zoom))
    for x, y in item.points[1:]:
        path.lineTo(x * zoom, y * zoom)
    return path


def contains(item: Annotation, point: QPointF, zoom: float) -> bool:
    """Whether a layout-pixel point hits the ink or block."""
    if not item.points:
        return False
    if item.kind != "ink":
        return bounds(item, zoom).adjusted(-4, -4, 4, 4).contains(point)
    if len(item.points) == 1:
        centre = QPointF(item.points[0][0] * zoom, item.points[0][1] * zoom)
        return (point - centre).manhattanLength() <= max(5.0, zoom * item.width / 2)
    stroker = QPainterPathStroker()
    stroker.setWidth(max(10.0, zoom * item.width, zoom * 1.2))
    return stroker.createStroke(_path(item, zoom)).contains(point)


def paint(
    painter: QPainter, item: Annotation, zoom: float, colour: QColor, *, selected: bool = False
) -> None:
    """Paint one annotation at the given scale and colour."""
    if not item.points:
        return
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if item.kind == "ink":
        if item.colour and not selected:
            colour = QColor(item.colour)
        colour = QColor(colour)
        colour.setAlphaF(item.opacity)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(
        QPen(
            colour,
            zoom * item.width,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    if item.kind == "ink":
        if len(item.points) == 1:
            painter.drawPoint(QPointF(item.points[0][0] * zoom, item.points[0][1] * zoom))
        else:
            painter.drawPath(_path(item, zoom))
    elif item.kind == "text":
        font = QFont()
        font.setPixelSize(max(1, round(zoom * 1.5)))
        painter.setFont(font)
        rect = bounds(item, zoom)
        metrics = painter.fontMetrics()
        for index, line in enumerate(item.text.split("\n")):
            painter.drawText(
                QPointF(rect.left(), rect.top() + metrics.ascent() + index * metrics.lineSpacing()),
                line,
            )
    elif item.kind == "latex":
        painter.drawImage(bounds(item, zoom), _tinted(item.image, colour.rgba()))
    painter.restore()

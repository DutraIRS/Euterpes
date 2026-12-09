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
    QTextLayout,
    QTextOption,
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


_TEXT_ZOOM = 20.0
"""Lay text out at one scale so wrapping does not change with the view's zoom."""


def _text_layout(item: Annotation, right: float | None) -> tuple[list[QTextLayout], float, float]:
    """The text's lines, its widest line and its height, at :data:`_TEXT_ZOOM`.

    Laid out once for each text, place and wrap: the view paints and hit-tests it often.
    """
    font = QFont()
    font.setPixelSize(round(_TEXT_ZOOM * 1.5))
    return _laid_out(item.text, item.points[0][0], right, font.toString())


@lru_cache(maxsize=256)
def _laid_out(
    text: str, left: float, right: float | None, described: str
) -> tuple[list[QTextLayout], float, float]:
    font = QFont()
    font.fromString(described)
    spacing = QFontMetricsF(font).lineSpacing()
    width = max((right - left) * _TEXT_ZOOM, 1.0) if right is not None else 1e7
    layouts = []
    height = widest = 0.0
    for paragraph in text.split("\n"):
        if not paragraph:
            height += spacing
            continue
        layout = QTextLayout(paragraph, font)
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        layout.setTextOption(option)
        layout.beginLayout()
        while (line := layout.createLine()).isValid():
            line.setLineWidth(width)
            line.setPosition(QPointF(0, height))
            widest = max(widest, line.naturalTextWidth())
            height += spacing
        layout.endLayout()
        layouts.append(layout)
    return layouts, widest, height


def text_height(item: Annotation, right: float | None) -> float:
    """How tall a text annotation is drawn, wrapped at ``right``, in staff spaces."""
    return _text_layout(item, right)[2] / _TEXT_ZOOM


def bounds(item: Annotation, zoom: float, right: float | None = None) -> QRectF:
    """Return the painted bounds in layout pixels."""
    x, y = item.points[0]
    if item.kind == "latex":
        image = _image(item.image)
        return QRectF(
            x * zoom, y * zoom, image.width() * zoom * 1.5 / 20, image.height() * zoom * 1.5 / 20
        )
    if item.kind == "text":
        _layouts, width, height = _text_layout(item, right)
        scale = zoom / _TEXT_ZOOM
        if right is not None:
            width = min(width, max(0.0, (right - x) * _TEXT_ZOOM))
        return QRectF(x * zoom, y * zoom, width * scale, height * scale)
    path = _path(item, zoom)
    padding = max(0.5, zoom * item.width / 2)
    return path.boundingRect().adjusted(-padding, -padding, padding, padding)


def _path(item: Annotation, zoom: float) -> QPainterPath:
    path = QPainterPath(QPointF(item.points[0][0] * zoom, item.points[0][1] * zoom))
    for x, y in item.points[1:]:
        path.lineTo(x * zoom, y * zoom)
    return path


def contains(item: Annotation, point: QPointF, zoom: float, right: float | None = None) -> bool:
    """Whether a layout-pixel point hits the ink or block."""
    if not item.points:
        return False
    if item.kind == "text" and right is not None and item.points[0][0] >= right:
        return False
    if item.kind != "ink":
        return bounds(item, zoom, right).adjusted(-4, -4, 4, 4).contains(point)
    if len(item.points) == 1:
        centre = QPointF(item.points[0][0] * zoom, item.points[0][1] * zoom)
        return (point - centre).manhattanLength() <= max(5.0, zoom * item.width / 2)
    stroker = QPainterPathStroker()
    stroker.setWidth(max(10.0, zoom * item.width, zoom * 1.2))
    return stroker.createStroke(_path(item, zoom)).contains(point)


def paint(
    painter: QPainter,
    item: Annotation,
    zoom: float,
    colour: QColor,
    *,
    selected: bool = False,
    right: float | None = None,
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
        layouts, _width, _height = _text_layout(item, right)
        painter.scale(zoom / _TEXT_ZOOM, zoom / _TEXT_ZOOM)
        if right is not None:
            painter.setClipRect(
                QRectF(
                    item.points[0][0] * _TEXT_ZOOM,
                    item.points[0][1] * _TEXT_ZOOM,
                    max(0.0, (right - item.points[0][0]) * _TEXT_ZOOM),
                    _height,
                ),
                Qt.ClipOperation.IntersectClip,
            )
        for layout in layouts:
            layout.draw(
                painter, QPointF(item.points[0][0] * _TEXT_ZOOM, item.points[0][1] * _TEXT_ZOOM)
            )
    elif item.kind == "latex":
        painter.drawImage(bounds(item, zoom), _tinted(item.image, colour.rgba()))
    painter.restore()

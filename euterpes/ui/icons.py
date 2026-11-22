"""Icons: the Windows icon fonts for common actions, drawn paths for musical ones.

Segoe Fluent Icons (Windows 11) or Segoe MDL2 Assets (Windows 10) give the common actions the
look of Windows itself at any size, as in ZettelApp. A metronome, a tuning fork and piano keys
have no glyph there, so they are drawn here as paths in the same light stroke. Every icon
follows the colour of the current theme. Without the fonts, buttons fall back to their text.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cache

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPainterPath, QPen, QPixmap

from euterpes.ui import theme

GLYPHS = {
    "new": 0xE710,
    "open": 0xE838,
    "save": 0xE74E,
    "import": 0xE8B5,
    "record": 0xE7C8,
    "export": 0xEDE1,
    "undo": 0xE7A7,
    "redo": 0xE7A6,
    "zoom_in": 0xE8A3,
    "zoom_out": 0xE71F,
    "play": 0xE768,
    "pause": 0xE769,
    "stop": 0xE71A,
    "settings": 0xE713,
    "heart": 0xEB51,
    "write": 0xE70F,
    "help": 0xE897,
    "mic": 0xE720,
    "speaker": 0xE767,
    "speaker_off": 0xE74F,
    "loop": 0xE8EE,
    "refresh": 0xE72C,
    "clear": 0xE894,
    "warning": 0xE7BA,
    "panel": 0xE8A0,
    "library": 0xE8B7,
    "back": 0xE72B,
    "forward": 0xE72A,
    "cut": 0xE8C6,
    "copy": 0xE8C8,
    "paste": 0xE77F,
}


@cache
def _icon_family() -> str | None:
    families = set(QFontDatabase.families())
    for name in ("Segoe Fluent Icons", "Segoe MDL2 Assets"):
        if name in families:
            return name
    return None


def _pen(colour: QColor, size: int) -> QPen:
    pen = QPen(colour, max(1.0, size / 13), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def _metronome(painter: QPainter, size: int) -> None:
    s = size / 20
    body = QPainterPath(QPointF(7.2 * s, 2.5 * s))
    for x, y in ((12.8, 2.5), (16.5, 17.5), (3.5, 17.5)):
        body.lineTo(QPointF(x * s, y * s))
    body.closeSubpath()
    painter.drawPath(body)
    painter.drawLine(QPointF(10 * s, 15 * s), QPointF(14.2 * s, 4.5 * s))
    painter.drawLine(QPointF(4.4 * s, 14.2 * s), QPointF(15.6 * s, 14.2 * s))
    painter.drawEllipse(QPointF(12.4 * s, 9 * s), 1.1 * s, 1.1 * s)


def _fork(painter: QPainter, size: int) -> None:
    s = size / 20
    prongs = QPainterPath(QPointF(6.5 * s, 2.5 * s))
    prongs.lineTo(QPointF(6.5 * s, 9.5 * s))
    prongs.cubicTo(QPointF(6.5 * s, 13 * s), QPointF(13.5 * s, 13 * s), QPointF(13.5 * s, 9.5 * s))
    prongs.lineTo(QPointF(13.5 * s, 2.5 * s))
    painter.drawPath(prongs)
    painter.drawLine(QPointF(10 * s, 12.2 * s), QPointF(10 * s, 18 * s))


def _piano(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawRoundedRect(QRectF(2.5 * s, 4 * s, 15 * s, 12.5 * s), 1.5 * s, 1.5 * s)
    for x in (6.25, 10, 13.75):
        painter.drawLine(QPointF(x * s, 10.5 * s), QPointF(x * s, 16.5 * s))
    painter.save()
    painter.setBrush(painter.pen().color())
    for x in (6.25, 13.75):
        painter.drawRect(QRectF((x - 1.1) * s, 4 * s, 2.2 * s, 6.5 * s))
    painter.restore()


def _composition(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawLine(QPointF(12.5 * s, 3 * s), QPointF(12.5 * s, 14.8 * s))
    painter.drawLine(QPointF(12.5 * s, 3 * s), QPointF(16.5 * s, 4.5 * s))
    painter.drawLine(QPointF(12.5 * s, 7 * s), QPointF(16.5 * s, 8.5 * s))
    painter.save()
    painter.setBrush(painter.pen().color())
    painter.drawEllipse(QPointF(9.5 * s, 15.5 * s), 3.2 * s, 2.4 * s)
    painter.restore()


def _pages(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawRect(QRectF(6.5 * s, 2.5 * s, 10 * s, 13 * s))
    painter.drawPolyline(
        [
            QPointF(13.5 * s, 15.5 * s),
            QPointF(13.5 * s, 17.5 * s),
            QPointF(3.5 * s, 17.5 * s),
            QPointF(3.5 * s, 4.5 * s),
            QPointF(6.5 * s, 4.5 * s),
        ]
    )
    for y in (6.0, 8.5, 11.0):
        painter.drawLine(QPointF(8.5 * s, y * s), QPointF(14.5 * s, y * s))


def _scroll(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawRect(QRectF(4.5 * s, 2.5 * s, 9 * s, 15 * s))
    for y in (5.5, 8.0, 10.5):
        painter.drawLine(QPointF(6.5 * s, y * s), QPointF(11.5 * s, y * s))
    painter.drawLine(QPointF(16.5 * s, 6 * s), QPointF(16.5 * s, 16 * s))
    painter.drawPolyline(
        [QPointF(14.8 * s, 14.2 * s), QPointF(16.5 * s, 16 * s), QPointF(18.2 * s, 14.2 * s)]
    )


def _follow(painter: QPainter, size: int) -> None:
    s = size / 20
    for y in (6.0, 9.0, 12.0):
        painter.drawLine(QPointF(2.5 * s, y * s), QPointF(17.5 * s, y * s))
    painter.drawLine(QPointF(7 * s, 3 * s), QPointF(7 * s, 15 * s))
    painter.drawLine(QPointF(17.5 * s, 17 * s), QPointF(10 * s, 17 * s))
    painter.drawPolyline(
        [QPointF(11.8 * s, 15.3 * s), QPointF(10 * s, 17 * s), QPointF(11.8 * s, 18.7 * s)]
    )


def _select(painter: QPainter, size: int) -> None:
    s = size / 20
    arrow = QPainterPath(QPointF(5 * s, 2.5 * s))
    for x, y in ((5, 16), (8.5, 12.8), (11, 17.5), (13, 16.6), (10.6, 12), (15, 12)):
        arrow.lineTo(QPointF(x * s, y * s))
    arrow.closeSubpath()
    painter.drawPath(arrow)


def _transpose(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawLine(QPointF(7 * s, 3 * s), QPointF(7 * s, 16 * s))
    painter.drawPolyline([QPointF(4 * s, 6 * s), QPointF(7 * s, 3 * s), QPointF(10 * s, 6 * s)])
    painter.drawLine(QPointF(13 * s, 4 * s), QPointF(13 * s, 17 * s))
    painter.drawPolyline(
        [QPointF(10 * s, 14 * s), QPointF(13 * s, 17 * s), QPointF(16 * s, 14 * s)]
    )


def _lyrics(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawLine(QPointF(11 * s, 2.5 * s), QPointF(11 * s, 10 * s))
    painter.save()
    painter.setBrush(painter.pen().color())
    painter.drawEllipse(QPointF(8.8 * s, 10.5 * s), 2.3 * s, 1.7 * s)
    painter.restore()
    for x in (3.5, 9.0, 13.5):
        painter.drawLine(QPointF(x * s, 16.5 * s), QPointF((x + 3) * s, 16.5 * s))


DRAWN: dict[str, Callable[[QPainter, int], None]] = {
    "lyrics": _lyrics,
    "pages": _pages,
    "scroll": _scroll,
    "follow": _follow,
    "select": _select,
    "transpose": _transpose,
    "metronome": _metronome,
    "fork": _fork,
    "piano": _piano,
    "composition": _composition,
}
"""Icons drawn as paths, by name, in a 20 by 20 box scaled to the size asked for."""

SLASHED = {"mic_off": "mic"}
"""Icons made of another icon with a slash across it."""


def clear_cache() -> None:
    """Forget drawn icons, after the theme changes."""
    _pixmap.cache_clear()


@cache
def _pixmap(name: str, colour: str, size: int, ratio: float) -> QPixmap:
    pixmap = QPixmap(QSize(round(size * ratio), round(size * ratio)))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    _draw(painter, SLASHED.get(name, name), QColor(colour), size)
    if name in SLASHED:
        painter.setPen(_pen(QColor(colour), size))
        painter.drawLine(QPointF(size * 0.18, size * 0.16), QPointF(size * 0.82, size * 0.84))
    painter.end()
    return pixmap


def _draw(painter: QPainter, name: str, colour: QColor, size: int) -> None:
    if name in DRAWN:
        painter.setPen(_pen(colour, size))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        DRAWN[name](painter, size)
        return
    family = _icon_family()
    if family is None or name not in GLYPHS:
        return
    font = QFont(family)
    font.setPixelSize(round(size * 0.8))
    painter.setFont(font)
    painter.setPen(colour)
    painter.drawText(QRect(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, chr(GLYPHS[name]))


def available(name: str) -> bool:
    """Whether the icon can be shown here: drawn icons always, font icons when the font exists."""
    base = SLASHED.get(name, name)
    return base in DRAWN or (base in GLYPHS and _icon_family() is not None)


def icon(name: str, colour: str | None = None, size: int = 20) -> QIcon:
    """An icon by name, in a colour or the theme's text colour, sharp at every screen scale."""
    current = theme.current()
    result = QIcon()
    for ratio in (1.0, 1.25, 1.5, 2.0):
        result.addPixmap(_pixmap(name, colour or current.text, size, ratio), QIcon.Mode.Normal)
        result.addPixmap(_pixmap(name, current.text_muted, size, ratio), QIcon.Mode.Disabled)
    return result

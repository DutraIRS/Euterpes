"""Render the lyre in ``tools/lyre.svg`` into the icon files of the program and the website.

Run with:  python tools/make_icon.py

The SVG is the one drawing; every other icon file is made from it:

- ``euterpes/resources/icon.ico``: the window, the executable and the installer, at the sizes
  Windows asks for. The small sizes are plain 32-bit bitmaps and only the 256-pixel one is a
  PNG: the layout every part of Windows (Explorer, the taskbar, installers) reads.
- ``euterpes/resources/icon-256.png``: the window icon on other platforms.
- ``website/assets/``: the SVG itself, a PNG favicon and a large PNG for link previews.
"""

from __future__ import annotations

import shutil
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "lyre.svg"
RESOURCES = ROOT / "euterpes" / "resources"
SITE = ROOT / "website" / "assets"
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def draw(renderer: QSvgRenderer, size: int) -> QImage:
    """The drawing at ``size`` pixels square, on a transparent background."""
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()
    return image.convertToFormat(QImage.Format.Format_ARGB32)


def png_bytes(image: QImage) -> bytes:
    """The image encoded as PNG."""
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data.data())


def dib_bytes(image: QImage) -> bytes:
    """A square image as an icon bitmap: 32-bit BGRA rows from the bottom, then an empty mask.

    The height in the header is doubled, as icons count the mask that follows the colours.
    """
    size = image.width()
    stride = image.bytesPerLine()
    pixels = bytes(image.constBits())[: stride * size]
    rows = [pixels[row * stride : row * stride + 4 * size] for row in range(size)]
    mask_row = b"\0" * (((size + 31) // 32) * 4)
    header = struct.pack("<IiiHHIIiiII", 40, size, 2 * size, 1, 32, 0, 0, 0, 0, 0, 0)
    return header + b"".join(reversed(rows)) + mask_row * size


def ico_bytes(images: list[tuple[int, QImage]]) -> bytes:
    """An ICO file of square images given as ``(size, image)``: bitmaps, and a PNG at 256."""
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, payload = b"", b""
    for size, image in images:
        data = png_bytes(image) if size >= 256 else dib_bytes(image)
        side = 0 if size >= 256 else size  # 0 means 256 in an ICO directory
        entries += struct.pack(
            "<BBBBHHII", side, side, 0, 0, 1, 32, len(data), offset + len(payload)
        )
        payload += data
    return header + entries + payload


def main() -> None:
    """Write every icon file."""
    QGuiApplication(sys.argv[:1])
    renderer = QSvgRenderer(str(SOURCE))
    if not renderer.isValid():
        raise SystemExit(f"cannot read {SOURCE}")
    RESOURCES.mkdir(parents=True, exist_ok=True)
    SITE.mkdir(parents=True, exist_ok=True)
    images = [(size, draw(renderer, size)) for size in ICO_SIZES]
    (RESOURCES / "icon.ico").write_bytes(ico_bytes(images))
    draw(renderer, 256).save(str(RESOURCES / "icon-256.png"))
    shutil.copyfile(SOURCE, SITE / "lyre.svg")
    draw(renderer, 64).save(str(SITE / "favicon.png"))
    draw(renderer, 512).save(str(SITE / "icon-512.png"))
    print("Icons written to", RESOURCES, "and", SITE)


if __name__ == "__main__":
    main()

"""Render the lyre in ``tools/lyre.svg`` into the icon files of the program and the website.

Run with:  python tools/make_icon.py

The SVG is the one drawing; every other icon file is made from it:

- ``euterpes/resources/icon.ico``: the window, the executable and the installer, at the sizes
  Windows asks for. Each size is a PNG inside the ICO, as Windows has read since Vista.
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


def ico_bytes(images: list[tuple[int, bytes]]) -> bytes:
    """An ICO file holding PNG images, given as ``(size, png)`` pairs."""
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, payload = b"", b""
    for size, data in images:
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
    images = [(size, png_bytes(draw(renderer, size))) for size in ICO_SIZES]
    (RESOURCES / "icon.ico").write_bytes(ico_bytes(images))
    draw(renderer, 256).save(str(RESOURCES / "icon-256.png"))
    shutil.copyfile(SOURCE, SITE / "lyre.svg")
    draw(renderer, 64).save(str(SITE / "favicon.png"))
    draw(renderer, 512).save(str(SITE / "icon-512.png"))
    print("Icons written to", RESOURCES, "and", SITE)


if __name__ == "__main__":
    main()

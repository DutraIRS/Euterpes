"""The tile and Start menu logos an MSIX package names, drawn from tools/lyre.svg.

    python packaging/msix_logos.py <folder>

Writes ``StoreLogo.png`` (50), ``Square44x44Logo.png`` (44, with a 24-pixel unplated copy for
the taskbar), ``Square150x150Logo.png``, ``Wide310x150Logo.png`` (the lyre centred on the
wide tile) and ``Square310x310Logo.png`` into the folder.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "lyre.svg"

LOGOS = {
    "StoreLogo.png": (50, 50),
    "Square44x44Logo.png": (44, 44),
    "Square44x44Logo.targetsize-24_altform-unplated.png": (24, 24),
    "Square150x150Logo.png": (150, 150),
    "Wide310x150Logo.png": (310, 150),
    "Square310x310Logo.png": (310, 310),
}
"""File name to width and height, as the manifest names them."""


def logo(renderer: QSvgRenderer, width: int, height: int) -> QImage:
    """The lyre, square and as tall as the tile, centred on a transparent tile."""
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF((width - height) / 2, 0, height, height))
    painter.end()
    return image.convertToFormat(QImage.Format.Format_ARGB32)


def main(folder: Path) -> None:
    """Write every logo into ``folder``."""
    _app = QGuiApplication.instance() or QGuiApplication(["msix_logos", "-platform", "offscreen"])
    renderer = QSvgRenderer(str(SOURCE))
    if not renderer.isValid():
        raise SystemExit(f"cannot read {SOURCE}")
    folder.mkdir(parents=True, exist_ok=True)
    for name, (width, height) in LOGOS.items():
        logo(renderer, width, height).save(str(folder / name))
    print("MSIX logos written to", folder)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

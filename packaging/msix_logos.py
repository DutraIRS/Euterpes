"""The tile and Start menu logos an MSIX package names, drawn from tools/lyre.svg.

    python packaging/msix_logos.py <folder>

Writes every size Windows asks for, the same set ZettelApp ships, so no icon is enlarged into a
blur: ``Square44x44Logo`` at each target size from 16 to 256 pixels (plated, unplated and
light-theme unplated, which the taskbar, Explorer and desktop shortcuts use) and at each scale,
and ``StoreLogo`` (50), ``Square150x150Logo``, ``Wide310x150Logo`` (the lyre centred on the wide
tile) and ``Square310x310Logo`` at each scale. The manifest names the plain file name, and the
resources index makepri builds picks the variant for each size and display scale.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "lyre.svg"

SCALES = (100, 125, 150, 200, 400)
"""Display scales, in percent, each tile is drawn for."""

TILES = {
    "StoreLogo": (50, 50),
    "Square44x44Logo": (44, 44),
    "Square150x150Logo": (150, 150),
    "Wide310x150Logo": (310, 150),
    "Square310x310Logo": (310, 310),
}
"""Logo name to its width and height at 100 percent, as the manifest names them."""

TARGET_SIZES = (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256)
"""Pixel sizes the app icon is drawn at for the taskbar, Explorer and shortcuts."""

ICON_FORMS = ("", "_altform-unplated", "_altform-lightunplated")
"""The plated icon, and the unplated ones for dark and light backgrounds; the lyre is the same
in each, as its tile carries its own colour."""


def logos() -> dict[str, tuple[int, int]]:
    """Every file name to its width and height in pixels."""
    files = {}
    for name, (width, height) in TILES.items():
        for scale in SCALES:
            pixels = (round(width * scale / 100), round(height * scale / 100))
            files[f"{name}.scale-{scale}.png"] = pixels
    for size in TARGET_SIZES:
        for form in ICON_FORMS:
            files[f"Square44x44Logo.targetsize-{size}{form}.png"] = (size, size)
    return files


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
    for name, (width, height) in logos().items():
        logo(renderer, width, height).save(str(folder / name))
    print("MSIX logos written to", folder)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

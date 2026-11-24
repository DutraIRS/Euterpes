"""Render the lyre in ``tools/lyre.svg`` into the icon files of the program and the website.

Run with:  python tools/make_icon.py

The SVG is the one drawing; every other icon file is made from it:

- ``euterpes/resources/icon.ico``: the window, the executable and the installer, at the sizes
  Windows asks for. The small sizes are plain 32-bit bitmaps and only the 256-pixel one is a
  PNG: the layout every part of Windows (Explorer, the taskbar, installers) reads.
- ``euterpes/resources/icon-256.png``: the window icon on other platforms.
- ``website/assets/``: the SVG itself, a PNG favicon and a large PNG for link previews.
- ``android/app/src/main/res/`` (when ``android/`` is there): Android's adaptive icon, as
  vector layers the launcher masks to its own shape (circle, squircle, rounded square,
  teardrop): the lilac tile as the background, the lyre as the foreground and as the
  monochrome layer of themed icons.
"""

from __future__ import annotations

import shutil
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "lyre.svg"
RESOURCES = ROOT / "euterpes" / "resources"
SITE = ROOT / "website" / "assets"
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
ANDROID = ROOT / "android" / "app" / "src" / "main" / "res"
SVG = "{http://www.w3.org/2000/svg}"
LAYER = 108
"""An adaptive icon's layers are 108 dp square; launchers show the middle 72 and mask it."""
LYRE_SCALE = 0.68
"""The lyre's size on its layer: inside the 66 dp circle that every launcher's mask keeps."""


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


def colour(value: str, opacity: str = "1") -> str:
    """An SVG colour (``#b19bd6``, ``#fff``) and opacity as Android's ``#AARRGGBB``."""
    digits = value.lstrip("#")
    if len(digits) == 3:
        digits = "".join(digit * 2 for digit in digits)
    return f"#{round(float(opacity) * 255):02X}{digits.upper()}"


def gradient_fill(gradient: ET.Element, scale: float) -> list[str]:
    """An SVG linear gradient as the fill of an Android vector path, its ends scaled."""
    ends = " ".join(
        f'android:{name}="{float(gradient.get(attribute, "0")) * scale:g}"'
        for name, attribute in (("startX", "x1"), ("startY", "y1"), ("endX", "x2"), ("endY", "y2"))
    )
    items = [
        f'            <item android:offset="{stop.get("offset")}" android:color="'
        f'{colour(stop.get("stop-color", "#000"), stop.get("stop-opacity", "1"))}"/>'
        for stop in gradient.iter(f"{SVG}stop")
    ]
    return [
        '    <aapt:attr name="android:fillColor">',
        f'        <gradient android:type="linear" {ends}>',
        *items,
        "        </gradient>",
        "    </aapt:attr>",
    ]


def vector(body: list[str]) -> str:
    """An Android vector drawable as large as an adaptive icon's layer."""
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<!-- Made from tools/lyre.svg by tools/make_icon.py: change the drawing there. -->",
        '<vector xmlns:android="http://schemas.android.com/apk/res/android"',
        '    xmlns:aapt="http://schemas.android.com/aapt"',
        f'    android:width="{LAYER}dp" android:height="{LAYER}dp"',
        f'    android:viewportWidth="{LAYER}" android:viewportHeight="{LAYER}">',
        *body,
        "</vector>",
    ]
    return "\n".join(lines) + "\n"


def android_background(root: ET.Element, side: float) -> str:
    """The tile's gradients over the whole background layer, which the launcher masks."""
    body: list[str] = []
    for gradient in root.iter(f"{SVG}linearGradient"):
        body.append(f'<path android:pathData="M0,0h{LAYER}v{LAYER}h-{LAYER}z">')
        body += gradient_fill(gradient, LAYER / side)
        body.append("</path>")
    return vector(body)


def android_foreground(root: ET.Element, side: float) -> str:
    """The lyre's strokes, centred on the layer at the size every launcher's mask keeps."""
    group = next(root.iter(f"{SVG}g"))
    stroke = colour(group.get("stroke", "#fff"))
    shift = (LAYER - side * LYRE_SCALE) / 2
    body = [
        f'<group android:translateX="{shift:g}" android:translateY="{shift:g}"',
        f'    android:scaleX="{LYRE_SCALE}" android:scaleY="{LYRE_SCALE}">',
    ]
    for path in group.iter(f"{SVG}path"):
        width = path.get("stroke-width")
        body += [
            f'    <path android:pathData="{path.get("d")}"',
            f'        android:strokeColor="{stroke}" android:strokeWidth="{width}"',
            '        android:strokeLineCap="round" android:strokeLineJoin="round"/>',
        ]
    body.append("</group>")
    return vector(body)


ADAPTIVE = """<?xml version="1.0" encoding="utf-8"?>
<!-- Made by tools/make_icon.py: the launcher masks these layers to its own shape. -->
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background"/>
    <foreground android:drawable="@drawable/ic_launcher_foreground"/>
    <monochrome android:drawable="@drawable/ic_launcher_foreground"/>
</adaptive-icon>
"""


def write_android_icon() -> None:
    """Write Android's adaptive icon from the SVG: its two layers, and the icon for every shape."""
    root = ET.parse(SOURCE).getroot()
    side = float(root.get("viewBox", "0 0 96 96").split()[2])
    drawables, icons = ANDROID / "drawable", ANDROID / "mipmap-anydpi-v26"
    drawables.mkdir(parents=True, exist_ok=True)
    icons.mkdir(parents=True, exist_ok=True)
    (drawables / "ic_launcher_background.xml").write_text(
        android_background(root, side), encoding="utf-8"
    )
    (drawables / "ic_launcher_foreground.xml").write_text(
        android_foreground(root, side), encoding="utf-8"
    )
    for name in ("ic_launcher", "ic_launcher_round"):
        (icons / f"{name}.xml").write_text(ADAPTIVE, encoding="utf-8")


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
    if ANDROID.parents[3].is_dir():  # the app lives on the android-port branch only
        write_android_icon()
        print("and to", ANDROID)


if __name__ == "__main__":
    main()

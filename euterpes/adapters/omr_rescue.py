"""A picture Audiveris could not read, offered to it again at a size it can.

Audiveris reads staves whose lines stand about 24 to 40 pixels apart, and says so
plainly when a picture is smaller ("try 300 DPI"). A picture cut out of a book at a
few hundred pixels, whose lines stand 6 or 7 pixels apart, has another trouble still:
drawn so small, its staff lines are light grey, and the lines vanish when the picture
is binarised, so no staff is ever found whatever the size.

So a picture that failed is drawn again: bigger, with bilinear smoothing, so the lines
stand evenly apart at the size Audiveris likes; and binarised with a threshold low
enough that grey lines count as ink. Nothing of the sort saves every picture, but it
read the pictures of the 1.1.1 report that no other way could.
"""

from __future__ import annotations

import itertools
import zlib
from pathlib import Path

from euterpes.adapters.omr_pages import png

TARGET_INTERLINE = 37
"""The line spacing, in pixels, that the picture is drawn at."""

INK_BELOW = 200
"""Grey levels below this count as ink, which catches the grey lines of small pictures."""

MAX_PIXELS = 50_000_000
"""A drawn picture larger than this is not attempted."""


def rescues(page: Path, out_dir: Path) -> list[Path]:
    """The picture drawn again at the sizes worth trying, as PNG files in ``out_dir``.

    The first drawing aims the staff lines at :data:`TARGET_INTERLINE` pixels apart;
    the second doubles down from the estimate. An empty list means no drawing is
    worth trying.
    """
    grey, width, height = grey_of(page.read_bytes())
    spacing = interline_of(grey, width, height)
    if spacing is None:
        factors = [4, 6]
    else:
        nearest = max(1, round(TARGET_INTERLINE / spacing))
        factors = sorted({nearest, nearest + 1} - {1})
    out_dir.mkdir(parents=True, exist_ok=True)
    drawn = []
    for factor in factors:
        if width * height * factor * factor > MAX_PIXELS:
            continue
        rows = binarised(resampled(grey, width, height, factor))
        path = out_dir / f"rescue{factor}.png"
        path.write_bytes(png(rows, width * factor, height * factor))
        drawn.append(path)
    return drawn


def grey_of(data: bytes) -> tuple[bytearray, int, int]:
    """The picture as grey rows, one byte to a pixel, with its width and height.

    Raises:
        ValueError: If the file is not an 8-bit PNG this can read.
    """
    pos = 8
    width = height = depth = colour = None
    idat = b""
    while pos + 12 <= len(data):
        size = int.from_bytes(data[pos : pos + 4], "big")
        kind = data[pos + 4 : pos + 8]
        body = data[pos + 8 : pos + 8 + size]
        if kind == b"IHDR":
            width, height, depth, colour = (
                int.from_bytes(body[:4], "big"),
                int.from_bytes(body[4:8], "big"),
                body[8],
                body[9],
            )
        elif kind == b"IDAT":
            idat += body
        pos += 12 + size
    if depth != 8 or colour not in (0, 2, 6):
        raise ValueError("a PNG that is not 8-bit grey, RGB or RGBA")
    channels = {0: 1, 2: 3, 6: 4}[colour]
    raw = zlib.decompress(idat)
    stride = width * channels
    lines, previous = [], bytearray(stride)
    pos = 0
    for _ in range(height):
        kind = raw[pos]
        line = bytearray(raw[pos + 1 : pos + 1 + stride])
        pos += 1 + stride
        unfilt(line, previous, kind, channels)
        lines.append(line)
        previous = line
    grey = bytearray(width * height)
    for y, line in enumerate(lines):
        base = y * width
        for x in range(width):
            i = x * channels
            grey[base + x] = (
                line[i]
                if channels == 1
                else (line[i] * 3 + line[i + 1] * 5 + line[i + 2] * 2) // 10
            )
    return grey, width, height


def unfilt(line: bytearray, previous: bytearray, kind: int, channels: int) -> None:
    """One picture row, in place, undone from its PNG filter."""
    stride = len(line)
    if kind == 1:
        for i in range(channels, stride):
            line[i] = (line[i] + line[i - channels]) & 0xFF
    elif kind == 2:
        for i in range(stride):
            line[i] = (line[i] + previous[i]) & 0xFF
    elif kind == 3:
        for i in range(stride):
            left = line[i - channels] if i >= channels else 0
            line[i] = (line[i] + ((left + previous[i]) >> 1)) & 0xFF
    elif kind == 4:
        for i in range(stride):
            a = line[i - channels] if i >= channels else 0
            b = previous[i]
            c = previous[i - channels] if i >= channels else 0
            p = a + b - c
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            near = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
            line[i] = (line[i] + near) & 0xFF


def interline_of(grey: bytearray, width: int, height: int) -> int | None:
    """How far apart the staff lines stand, taken from the rows of solid ink, or None."""
    solid = width * 3 // 5
    lines = [
        y
        for y in range(height)
        if sum(1 for x in range(0, width, 2) if grey[y * width + x] < INK_BELOW) * 2 > solid
    ]
    steps = [b - a for a, b in itertools.pairwise(lines) if 2 < b - a <= 64]
    if not steps:
        return None
    counted = {}
    for step in steps:
        counted[step] = counted.get(step, 0) + 1
    best = max(counted.values())
    return min(step for step, count in counted.items() if count == best)


def resampled(grey: bytearray, width: int, height: int, factor: int) -> bytearray:
    """The grey picture drawn ``factor`` times as big, with bilinear smoothing."""
    new_width, new_height = width * factor, height * factor
    out = bytearray(new_width * new_height)
    xs = []
    for x in range(new_width):
        position, weight = divmod(x / factor, 1)
        x0 = int(position)
        xs.append((x0, min(x0 + 1, width - 1), weight))
    for y in range(new_height):
        position, weight_y = divmod(y / factor, 1)
        y0 = int(position)
        y1 = min(y0 + 1, height - 1)
        row0, row1 = y0 * width, y1 * width
        base = y * new_width
        for x, (x0, x1, weight_x) in enumerate(xs):
            left, right = 1 - weight_x, weight_x
            top = grey[row0 + x0] * left + grey[row0 + x1] * right
            bottom = grey[row1 + x0] * left + grey[row1 + x1] * right
            out[base + x] = int(top * (1 - weight_y) + bottom * weight_y)
    return out


def binarised(grey: bytearray) -> bytearray:
    """The grey picture as pure ink and paper."""
    return bytearray(0 if value < INK_BELOW else 255 for value in grey)

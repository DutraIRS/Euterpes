"""A small picture, offered to Audiveris at a size it reads.

Audiveris finds no staff whose lines stand less than about 10 pixels apart, and says so
plainly ("try 300 DPI"). A screenshot, or a picture cut out of a book at a few hundred
pixels, has its lines 6 to 8 pixels apart; drawn so small, they are light grey too, and
vanish when the picture is binarised.

So such a picture is drawn again: bigger, with Lanczos resampling, which keeps a
notehead, a dot and a thin beam apart where bilinear smoothing runs them together; and
binarised with a threshold low enough that grey lines count as ink. It is drawn at two
sizes, the lines 17 and 21 pixels apart. Measured on fourteen such pictures (the 1.1.1
report's and the first pages of six Mutopia pieces drawn at 96 and 120 DPI), those
sizes read the most notes right, where the larger ones Audiveris asks for (24 to 40)
read fewer: it reads each size differently, so both are read and the reading whose bars
add up more often is kept (see :mod:`euterpes.adapters.omr`).
"""

from __future__ import annotations

import itertools
import zlib
from pathlib import Path

import numpy as np

from euterpes.adapters.omr_pages import png

SMALL_INTERLINE = 10
"""A picture whose staff lines stand fewer pixels apart than this is drawn again at once:
Audiveris would find no staff in it."""

TARGET_INTERLINES = (17, 21)
"""The line spacings, in pixels, that a small picture is drawn at."""

GUESSED_INTERLINE = 7
"""The spacing taken for a picture whose staff lines cannot be measured."""

INK_BELOW = 200
"""Grey levels below this count as ink, which catches the grey lines of small pictures."""

MAX_PIXELS = 50_000_000
"""A drawn picture larger than this is not attempted."""

_LOBES = 3
"""The lobes of the Lanczos kernel each side of a pixel."""


def is_small(page: Path) -> bool:
    """Whether a picture's staff lines stand too close together for Audiveris to find.

    A picture that cannot be measured (not a PNG, or no staff lines found) is not called
    small: it is read as it is first.
    """
    try:
        grey, width, height = picture_of(page)
    except (OSError, ValueError):
        return False
    spacing = interline_of(grey, width, height)
    return spacing is not None and spacing < SMALL_INTERLINE


def rescues(page: Path, out_dir: Path) -> list[Path]:
    """The picture drawn again at the sizes worth trying, as PNG files in ``out_dir``.

    Each drawing aims the staff lines at one of :data:`TARGET_INTERLINES`. An empty list
    means no drawing is worth trying: the picture is already as big as those.

    Raises:
        ValueError: If the file is not a picture this can read.
    """
    grey, width, height = picture_of(page)
    spacing = interline_of(grey, width, height) or GUESSED_INTERLINE
    out_dir.mkdir(parents=True, exist_ok=True)
    drawn = []
    for target in TARGET_INTERLINES:
        factor = target / spacing
        new_width, new_height = round(width * factor), round(height * factor)
        if factor <= 1 or new_width * new_height > MAX_PIXELS:
            continue
        rows = binarised(lanczos(grey, width, height, new_width, new_height))
        path = out_dir / f"rescue{target}.png"
        path.write_bytes(png(rows, new_width, new_height))
        drawn.append(path)
    return drawn


def picture_of(page: Path) -> tuple[bytearray, int, int]:
    """A PNG file as grey pixels on white, one byte each, with its width and height.

    Other kinds of picture (JPEG, TIFF) are not measured: Audiveris reads them as they are.

    Raises:
        ValueError: If it is not a PNG that can be read.
    """
    try:
        return grey_of(page.read_bytes())
    except zlib.error as error:
        raise ValueError(f"a damaged PNG: {error}") from error


def lanczos(grey: bytearray, width: int, height: int, new_width: int, new_height: int) -> bytearray:
    """The grey picture drawn at another size, with Lanczos resampling."""
    picture = np.frombuffer(bytes(grey), dtype=np.uint8).reshape(height, width).astype(np.float32)
    drawn = _weights(new_height, height) @ picture @ _weights(new_width, width).T
    return bytearray(np.clip(np.rint(drawn), 0, 255).astype(np.uint8).tobytes())


def _weights(size: int, source: int) -> np.ndarray:
    """The Lanczos weights of each source pixel for each pixel drawn, rows summing to one.

    Drawn larger, each pixel takes the source pixels within :data:`_LOBES` of its centre.
    """
    scale = source / size
    support = _LOBES * max(scale, 1.0)
    centres = (np.arange(size) + 0.5) * scale - 0.5
    taps = np.arange(source)
    distance = (taps[None, :] - centres[:, None]) / max(scale, 1.0)
    weights = np.where(
        np.abs(distance) < _LOBES, np.sinc(distance) * np.sinc(distance / _LOBES), 0.0
    )
    weights[np.abs(taps[None, :] - centres[:, None]) > support] = 0.0
    totals = weights.sum(axis=1, keepdims=True)
    return (weights / np.where(totals == 0, 1, totals)).astype(np.float32)


def grey_of(data: bytes) -> tuple[bytearray, int, int]:
    """The picture as grey rows, one byte to a pixel, with its width and height.

    A transparent pixel is paper, as it looks on screen: screenshots are often drawn on
    nothing at all.

    Raises:
        ValueError: If the file is not an 8-bit PNG this can read.
    """
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("not a PNG")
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
    if width is None or height is None or depth != 8 or colour not in _CHANNELS:
        raise ValueError("a PNG that is not 8-bit grey or colour")
    channels = _CHANNELS[colour]
    raw = zlib.decompress(idat)
    stride = width * channels
    if len(raw) < (stride + 1) * height:
        raise ValueError("a PNG cut short")
    rows = bytearray(stride * height)
    previous = bytearray(stride)
    pos = 0
    for y in range(height):
        row_filter = raw[pos]
        line = bytearray(raw[pos + 1 : pos + 1 + stride])
        pos += 1 + stride
        unfilt(line, previous, row_filter, channels)
        rows[y * stride : (y + 1) * stride] = line
        previous = line
    pixels = np.frombuffer(bytes(rows), dtype=np.uint8).reshape(height, width, channels)
    pixels = pixels.astype(np.float32)
    shade = (
        pixels[..., 0]
        if channels < 3
        else (pixels[..., 0] * 3 + pixels[..., 1] * 5 + pixels[..., 2] * 2) / 10
    )
    if channels in (2, 4):
        alpha = pixels[..., -1] / 255
        shade = shade * alpha + 255 * (1 - alpha)
    return bytearray(np.rint(shade).astype(np.uint8).tobytes()), width, height


_CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}
"""The channels of each PNG colour type read: grey, RGB, grey with alpha, RGBA."""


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
    picture = np.frombuffer(bytes(grey), dtype=np.uint8).reshape(height, width)
    inked = (picture[:, ::2] < INK_BELOW).sum(axis=1)
    lines = np.flatnonzero(inked * 2 > width * 3 // 5).tolist()
    steps = [b - a for a, b in itertools.pairwise(lines) if 2 < b - a <= 64]
    if not steps:
        return None
    counted: dict[int, int] = {}
    for step in steps:
        counted[step] = counted.get(step, 0) + 1
    best = max(counted.values())
    return min(step for step, count in counted.items() if count == best)


def binarised(grey: bytearray) -> bytearray:
    """The grey picture as pure ink and paper."""
    picture = np.frombuffer(bytes(grey), dtype=np.uint8)
    return bytearray(np.where(picture < INK_BELOW, 0, 255).astype(np.uint8).tobytes())

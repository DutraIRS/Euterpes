"""The pages of a picture file that holds several, as a TIFF file does, each as a PNG picture.

homr reads one picture as one page, and OpenCV opens the first page of a file only. A scan of
several pages is taken apart here: in the worker, by OpenCV, which reads every other picture too.
So the program itself decodes no picture, and no second library is given the user's file.

One page is held at a time, and the file is read from the disk as its pages are asked for: a
long book takes no more memory than its largest page.

Only the desktop's worker runs this (``omr_worker --pages``); the phone has no such file to
open, and its stand-in for OpenCV has neither of the two calls used here.
"""

from __future__ import annotations

import itertools
import math
import struct
import zlib
from pathlib import Path
from typing import Any

import cv2
import numpy

from euterpes.core.picture_dpi import INCH_MM, resolutions

_FIRST_CHUNK_ENDS = 33
"""Where a PNG file's first chunk ends: after its signature of 8 bytes and a chunk of 25."""


def part(book: Path, out_dir: Path) -> list[Path]:
    """Write each page of ``book`` into ``out_dir`` as ``pageN.png``, numbered from 0.

    Each PNG says the resolution its page has in the file. Returns the pictures in the pages'
    order: none when the file is no picture that OpenCV reads.

    Raises:
        OSError: If the file cannot be read, or a page cannot be written.
    """
    try:  # as bytes, and not by its name: OpenCV opens no name with letters past its own
        data = numpy.memmap(book, numpy.uint8, "r")
    except ValueError:  # an empty file: there is nothing to look into
        return []
    with open(book, "rb") as file:
        said = resolutions(file)
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for number in itertools.count():
        found, pages = cv2.imdecodemulti(data, cv2.IMREAD_UNCHANGED, range=(number, number + 1))
        if not found or not pages:
            break
        coded, png = cv2.imencode(".png", _for_png(pages[0]))
        if not coded:
            break
        picture = out_dir / f"page{number}.png"
        dpi = said[number] if number < len(said) else None
        picture.write_bytes(with_resolution(png.tobytes(), dpi))
        written.append(picture)
    return written


def with_resolution(png: bytes, dpi: float | None) -> bytes:
    """A PNG file that says its resolution, in a ``pHYs`` chunk after its first."""
    if dpi is None or not 0 < dpi < math.inf:
        return png
    to_the_metre = round(dpi * 1000 / INCH_MM)
    if not 0 < to_the_metre < 2**32:
        return png
    body = b"pHYs" + struct.pack(">IIB", to_the_metre, to_the_metre, 1)
    chunk = struct.pack(">I", 9) + body + struct.pack(">I", zlib.crc32(body))
    return png[:_FIRST_CHUNK_ENDS] + chunk + png[_FIRST_CHUNK_ENDS:]


def _for_png(page: Any) -> Any:
    """A page as a PNG file holds it: whole numbers of 8 or 16 bits; grey, colour, or see-through.

    A page of other numbers is made 8 bits, its largest number the brightest, whatever range
    they are written in; and a grey page that says how clear each dot is gets its grey as three
    colours.
    """
    if page.dtype not in (numpy.uint8, numpy.uint16):
        wide = numpy.nan_to_num(page.astype(numpy.float64), nan=0.0, posinf=0.0, neginf=0.0)
        top = float(wide.max()) if wide.size else 0.0
        share = numpy.clip(wide / top, 0.0, 1.0) if top > 0 else numpy.zeros(wide.shape)
        page = numpy.rint(share * 255.0).astype(numpy.uint8)
    if page.ndim == 3 and page.shape[2] == 2:
        grey, clear = page[:, :, 0], page[:, :, 1]
        page = numpy.dstack([grey, grey, grey, clear])
    return page

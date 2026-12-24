"""The resolution a picture file says it has, read from the file's own header.

Only the few bytes that say it are read, and nothing is decoded: a file made to break a library
that decodes pictures can do no harm here. A PNG file says its resolution in a ``pHYs`` chunk, a
JPEG file in its JFIF or Exif header, a BMP file in its header, and a TIFF file in the directory
of each of its pages.
"""

from __future__ import annotations

import io
import struct
from typing import BinaryIO

INCH_MM = 25.4
"""Millimetres in an inch."""

PARTS = 4096
"""How many chunks, segments or pages of a file are gone through before giving up."""

_SIZES = {1: 1, 3: 2, 4: 4, 5: 8, 10: 8, 11: 4, 12: 8, 16: 8}
"""The bytes one value of a TIFF field takes, by the field's type."""

_ACROSS, _UNIT = 282, 296
"""The TIFF fields XResolution and ResolutionUnit."""


def resolutions(file: BinaryIO) -> list[float | None]:
    """The resolution across of each picture in an open file, in dots per inch.

    A PNG, JPEG or BMP file has one picture and a TIFF file one for each page; a file of another
    kind, or one too broken to follow, has none here. None stands for a picture that says no
    resolution.
    """
    try:
        file.seek(0)
        start = file.read(4)
        if start == b"\x89PNG":
            return [_png(file)]
        if start[:2] == b"\xff\xd8":
            return [_jpeg(file)]
        if start[:2] == b"BM":
            return [_bmp(file)]
        if start in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"):
            return _tiff(file)
    except (struct.error, ValueError, OverflowError, OSError):
        return []
    return []


def _png(file: BinaryIO) -> float | None:
    """What a PNG file's ``pHYs`` chunk says: it stands before the picture's data."""
    file.seek(8)
    for _ in range(PARTS):
        head = file.read(8)
        if len(head) < 8:
            break
        length, kind = struct.unpack(">I4s", head)
        if kind == b"pHYs":
            across, _down, unit = struct.unpack(">IIB", file.read(9))
            return across * INCH_MM / 1000 if unit == 1 else None  # 1: dots to the metre
        if kind in (b"IDAT", b"IEND"):
            break
        file.seek(length + 4, io.SEEK_CUR)  # its data and its checksum
    return None


def _jpeg(file: BinaryIO) -> float | None:
    """What a JPEG file's JFIF header says, or else its Exif header."""
    file.seek(2)
    by_exif: float | None = None
    for _ in range(PARTS):
        if file.read(1) != b"\xff":
            break
        kind = file.read(1)
        while kind == b"\xff":  # bytes that only fill
            kind = file.read(1)
        if not kind or kind[0] in (0xD9, 0xDA):  # the end of the file, or the picture's data
            break
        if kind[0] == 0x01 or 0xD0 <= kind[0] <= 0xD8:  # marks that carry nothing
            continue
        (length,) = struct.unpack(">H", file.read(2))
        if kind[0] not in (0xE0, 0xE1):
            file.seek(length - 2, io.SEEK_CUR)
            continue
        data = file.read(length - 2)
        if kind[0] == 0xE0 and data[:5] == b"JFIF\x00" and len(data) >= 12:
            unit, across = data[7], struct.unpack(">H", data[8:10])[0]
            if unit in (1, 2):  # dots to the inch, to the centimetre
                return float(across) if unit == 1 else float(across) * INCH_MM / 10
        elif kind[0] == 0xE1 and data[:6] == b"Exif\x00\x00" and by_exif is None:
            by_exif = _exif(data[6:])
    return by_exif


def _exif(data: bytes) -> float | None:
    """What an Exif header says: it is written as a TIFF file's first directory is."""
    try:
        return next(iter(_tiff(io.BytesIO(data))), None)
    except (struct.error, ValueError, OverflowError):
        return None  # a broken one says nothing: the JFIF header may still


def _bmp(file: BinaryIO) -> float | None:
    """What a BMP file's header says, when it is of the kind that says it."""
    file.seek(14)
    (size,) = struct.unpack("<I", file.read(4))
    if size < 40:
        return None
    file.seek(38)
    (across,) = struct.unpack("<i", file.read(4))  # dots to the metre
    return float(across) * INCH_MM / 1000


def _tiff(file: BinaryIO) -> list[float | None]:
    """What the directory of each page of a TIFF file says, in the pages' order."""
    file.seek(0)
    head = file.read(16)
    order = "<" if head[:2] == b"II" else ">"
    big = struct.unpack(order + "H", head[2:4])[0] == 43  # BigTIFF: places of eight bytes
    place, count, entry = ("Q", "Q", 20) if big else ("I", "H", 12)
    wide = struct.calcsize(place)
    (at,) = struct.unpack(order + place, head[8:16] if big else head[4:8])
    found: list[float | None] = []
    seen: set[int] = set()
    while at and at not in seen and len(found) < PARTS:
        seen.add(at)
        file.seek(at)
        (fields,) = struct.unpack(order + count, file.read(struct.calcsize(count)))
        if fields > 0xFFFF:
            break
        table = file.read(fields * entry)
        after = file.read(wide)
        if len(table) < fields * entry:
            break
        said: dict[int, float | None] = {}
        for start in range(0, len(table), entry):
            tag, kind = struct.unpack_from(order + "HH", table, start)
            if tag in (_ACROSS, _UNIT):
                (values,) = struct.unpack_from(order + place, table, start + 4)
                field = table[start + 4 + wide : start + entry]
                said[tag] = _value(file, order, kind, values, field)
        found.append(_dots_an_inch(said.get(_ACROSS), said.get(_UNIT)))
        at = struct.unpack(order + place, after)[0] if len(after) == wide else 0
    return found


def _value(file: BinaryIO, order: str, kind: int, values: int, field: bytes) -> float | None:
    """The first value of a TIFF field: in the field itself when it fits, else where it points."""
    size = _SIZES.get(kind)
    if size is None or values < 1:
        return None
    if size * values <= len(field):
        raw = field[:size]
    else:
        place = "Q" if len(field) == 8 else "I"
        file.seek(struct.unpack(order + place, field)[0])
        raw = file.read(size)
    if kind in (5, 10):  # a fraction: what is over the line, and what is under it
        over, under = struct.unpack(order + ("II" if kind == 5 else "ii"), raw)
        return over / under if under else None
    code = {1: "B", 3: "H", 4: "I", 11: "f", 12: "d", 16: "Q"}[kind]
    return float(struct.unpack(order + code, raw)[0])


def _dots_an_inch(across: float | None, unit: float | None) -> float | None:
    """A TIFF page's resolution: said to the inch (2, or nothing said) or the centimetre (3)."""
    if across is None or unit not in (None, 2, 3):  # 1: the numbers say a shape only, no size
        return None
    return across * INCH_MM / 10 if unit == 3 else across

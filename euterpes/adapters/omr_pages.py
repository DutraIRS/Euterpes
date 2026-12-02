"""Reading a PDF a page at a time: drawing its pages as pictures, and joining what was read.

Audiveris 5.7 crashes in the middle of a page now and then, and one page it cannot use (a
title page, a page of words) can keep it from writing anything for the others. Read a picture
to a page instead, each page that fails is drawn again a little larger or smaller, and the
pages that were read are joined into one MusicXML file.
"""

from __future__ import annotations

import struct
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree

PAGE_DPI = 300.0
"""The resolution a page is drawn at: the one Audiveris itself draws a PDF at."""

PAGE_SCALES = (1.0, 1.1, 0.9)
"""The sizes tried for a page, one after the other, until Audiveris reads it."""


def draw_pages(pdf: Path, out_dir: Path, dpi: float = PAGE_DPI, only: int | None = None) -> dict:
    """The pages of a PDF as grey PNG files in ``out_dir``, numbered from 0.

    Raises:
        ImportError, OSError, RuntimeError, ValueError: If the PDF cannot be drawn.
    """
    import pypdfium2 as pdfium

    out_dir.mkdir(parents=True, exist_ok=True)
    document = pdfium.PdfDocument(str(pdf))
    try:
        pictures: dict[int, Path] = {}
        for number in range(len(document)) if only is None else [only]:
            bitmap = document[number].render(scale=dpi / 72.0, grayscale=True)
            rows = bitmap.to_numpy()
            path = out_dir / f"page{number}.png"
            path.write_bytes(png(rows.tobytes(), rows.shape[1], rows.shape[0]))
            pictures[number] = path
        return pictures
    finally:
        document.close()


def png(grey: bytes, width: int, height: int) -> bytes:
    """A greyscale PNG file of these pixel rows."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    raw = b"".join(b"\x00" + grey[row * width : (row + 1) * width] for row in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )


def score_of(path: Path) -> ElementTree.Element:
    """The ``score-partwise`` element of a MusicXML file, plain or compressed."""
    if path.suffix.lower() == ".mxl":
        with zipfile.ZipFile(path) as archive:
            container = ElementTree.fromstring(archive.read("META-INF/container.xml"))
            root = container.find(".//rootfile")
            if root is None:
                raise ValueError("a compressed MusicXML file that names no score")
            return ElementTree.fromstring(archive.read(root.get("full-path", "")))
    return ElementTree.parse(path).getroot()


def join_pages(files: list[Path], target: Path) -> Path:
    """One MusicXML file holding the measures of each page's file, one page after the other.

    The first page gives the parts. A later page adds its measures to the part in the same
    place in the list; a page with another number of parts (a title page) is left out. The
    measures are numbered on from the first.
    """
    base = score_of(files[0])
    parts = base.findall("part")
    for path in files[1:]:
        later = score_of(path).findall("part")
        if len(later) != len(parts):
            continue
        for part, extra in zip(parts, later, strict=True):
            part.extend(extra.findall("measure"))
    for part in parts:
        for position, measure in enumerate(part.findall("measure"), 1):
            measure.set("number", str(position))
    target.parent.mkdir(parents=True, exist_ok=True)
    ElementTree.ElementTree(base).write(target, encoding="utf-8", xml_declaration=True)
    return target

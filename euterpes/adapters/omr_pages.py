"""The pages of a file as pictures, a file each, for homr, which reads one picture as one page."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path
from typing import TYPE_CHECKING

from euterpes.adapters.pdf_open import each_page

if TYPE_CHECKING:
    import pypdfium2 as pdfium

PAGE_DPI = 300.0
"""The resolution a page is drawn at: as fine as a scan worth reading."""

PNG_PIXELS = {"1", "L", "LA", "I;16", "P", "RGB", "RGBA"}
"""The kinds of pixels a PNG file holds as they are: made 8 bits, a page of 16 bits turns white."""


def draw_pages(pdf: Path, out_dir: Path, dpi: float = PAGE_DPI) -> dict[int, Path]:
    """The pages of a PDF as grey PNG files in ``out_dir``, numbered from 0.

    Raises:
        ImportError, OSError, RuntimeError, ValueError: If the PDF cannot be drawn.
    """
    out_dir.mkdir(parents=True, exist_ok=True)

    def draw(document: pdfium.PdfDocument, number: int) -> Path:
        page = document[number]
        rows = page.render(scale=dpi / 72.0, grayscale=True).to_numpy()
        path = out_dir / f"page{number}.png"
        path.write_bytes(png(rows.tobytes(), rows.shape[1], rows.shape[0], dpi))
        page.close()
        return path

    return dict(enumerate(each_page(pdf, draw)))


def split_pages(book: Path, out_dir: Path) -> dict[int, Path]:
    """The pages of a picture file that may hold several, as a TIFF does, numbered from 0.

    Each is a PNG file in ``out_dir`` that says the resolution the page has.

    Raises:
        OSError, ValueError: If it is no picture, or a page of it is broken.
    """
    from PIL import Image, ImageSequence

    out_dir.mkdir(parents=True, exist_ok=True)
    pages = {}
    with Image.open(book) as opened:
        for number, page in enumerate(ImageSequence.Iterator(opened)):
            pages[number] = out_dir / f"page{number}.png"
            kept = page if page.mode in PNG_PIXELS else page.convert("RGB")
            kept.save(pages[number], dpi=page.info.get("dpi") or ())
    return pages


def png(grey: bytes, width: int, height: int, dpi: float | None = None) -> bytes:
    """A greyscale PNG file of these pixel rows, saying its resolution when one is given."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    raw = b"".join(b"\x00" + grey[row * width : (row + 1) * width] for row in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    size = b""
    if dpi:
        per_metre = round(dpi / 0.0254)
        size = chunk(b"pHYs", struct.pack(">IIB", per_metre, per_metre, 1))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + size
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )

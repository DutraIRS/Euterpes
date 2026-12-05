"""Drawing the pages of a PDF as pictures, for homr, which reads pictures, to read a page each."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

PAGE_DPI = 300.0
"""The resolution a page is drawn at: as fine as a scan worth reading."""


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

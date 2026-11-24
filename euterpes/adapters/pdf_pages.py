"""PDF pages as pictures, through PDFium (the PDF engine of Chrome), for previews."""

from __future__ import annotations

from pathlib import Path

import pypdfium2 as pdfium


class PdfiumPages:
    """Renders PDF pages with PDFium; see :class:`euterpes.core.ports.PdfPages`."""

    def render(self, path: Path, width: int, limit: int) -> list[tuple[int, int, bytes]]:
        """The first ``limit`` pages, each ``width`` pixels wide, as RGB rows."""
        try:
            document = pdfium.PdfDocument(path)
        except pdfium.PdfiumError as error:
            raise OSError(f"{path.name}: {error}") from error
        try:
            pages = []
            for index in range(min(limit, len(document))):
                page = document[index]
                bitmap = page.render(scale=width / page.get_width(), rev_byteorder=True)
                pixels = bitmap.to_numpy()
                pages.append((pixels.shape[1], pixels.shape[0], pixels.tobytes()))
                page.close()
            return pages
        finally:
            document.close()

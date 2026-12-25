"""Opening PDFs with PDFium, which one thread at a time may use: an import and a preview wait."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # imported where used, so that starting the program does not wait for it
    import pypdfium2 as pdfium

_ONE_AT_A_TIME = threading.RLock()


@contextmanager
def opened(path: Path) -> Iterator[pdfium.PdfDocument]:
    """A PDF, open for as long as the block lasts; no other thread uses PDFium meanwhile.

    Raises:
        OSError: If it cannot be read as a PDF.
    """
    with _ONE_AT_A_TIME:
        document = _open(path)
        try:
            yield document
        finally:
            document.close()


def each_page[T](
    path: Path, read: Callable[[pdfium.PdfDocument, int], T], limit: int | None = None
) -> Iterator[T]:
    """What ``read`` finds on each page of a PDF, of the first ``limit`` when one is given.

    Other threads have their turn with PDFium between two pages: a long scan holds up nobody.

    Raises:
        OSError: If it cannot be read as a PDF.
    """
    with _ONE_AT_A_TIME:
        document = _open(path)
        count = len(document)
    try:
        for number in range(count if limit is None else min(limit, count)):
            with _ONE_AT_A_TIME:
                found = read(document, number)
            yield found
    finally:
        with _ONE_AT_A_TIME:
            document.close()


def _open(path: Path) -> pdfium.PdfDocument:
    import pypdfium2 as pdfium

    try:
        return pdfium.PdfDocument(path.read_bytes())
    except pdfium.PdfiumError as error:
        raise OSError(f"{path.name}: {error}") from error

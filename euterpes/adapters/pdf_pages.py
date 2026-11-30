"""PDF through PDFium (the PDF engine of Chrome): pages as pictures, and a score attached."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c

from euterpes.core.importers.scanned import PageLine

WORD_PAGES = 20
"""The most pages whose words are read from a scanned PDF."""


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


ATTACHMENT = "score.ly"
"""The name a score attached to a PDF goes by in a PDF reader's list of attachments."""

_STAMP_KEY = "Desc"
_STAMP = "euterpes-score/1 "


class PdfiumAttachments:
    """Keeps a score inside a PDF with PDFium; see :class:`euterpes.core.ports.PdfAttachments`.

    The fingerprint is taken from the text PDFium finds on the pages, the music's symbols
    included, so a PDF whose pages were changed by another program no longer matches.
    """

    def attach(self, path: Path, source: str) -> None:
        """Attach ``source`` as ``score.ly``, in place of any score attached before."""
        document = _open(path)
        try:
            _drop_attachment(document)
            attachment = document.new_attachment(ATTACHMENT)
            attachment.set_data(source.encode("utf-8"))
            attachment.set_str_value(_STAMP_KEY, _STAMP + _fingerprint(document))
            target = io.BytesIO()
            document.save(target)
        finally:
            document.close()
        path.write_bytes(target.getvalue())

    def attached(self, path: Path) -> str | None:
        """The score attached to the PDF, or None."""
        document = _open(path)
        try:
            for index in range(document.count_attachments()):
                attachment = document.get_attachment(index)
                if attachment.get_name() != ATTACHMENT:
                    continue
                stamp = _value(attachment, _STAMP_KEY)
                if stamp != _STAMP + _fingerprint(document):
                    return None
                return bytes(attachment.get_data()).decode("utf-8", errors="replace")
            return None
        finally:
            document.close()

    def lines(self, path: Path) -> list[PageLine]:
        """The lines of words on the pages; see :class:`euterpes.core.ports.PdfAttachments`."""
        document = _open(path)
        try:
            found: list[PageLine] = []
            for index in range(min(len(document), WORD_PAGES)):
                found += _page_lines(document[index], below=float(index))
            return found
        finally:
            document.close()


def _page_lines(page: pdfium.PdfPage, below: float) -> list[PageLine]:
    """A page's words, line by line; ``below`` is added to their height, a page at a time."""
    width, height = page.get_size()
    text = page.get_textpage()
    rows: dict[int, list[tuple[float, float, str, float]]] = {}
    try:
        for index in range(text.count_chars()):
            char = text.get_text_range(index, 1)
            if not char or not (char.isprintable() or char == " "):
                continue  # music glyphs of a font without letters come as control codes
            left, bottom, right, _top = text.get_charbox(index, loose=True)
            size = pdfium_c.FPDFText_GetFontSize(text.raw, index)
            rows.setdefault(round(bottom / 3), []).append((left, right, char, size))
    finally:
        text.close()
        page.close()
    found = []
    for key, chars in rows.items():
        chars.sort()
        words = " ".join("".join(c for _l, _r, c, _s in chars).split())
        if words:
            found.append(
                PageLine(
                    words,
                    max(size for _l, _r, _c, size in chars),
                    chars[0][0] / width,
                    max(r for _l, r, _c, _s in chars) / width,
                    below + 1.0 - key * 3 / height,
                )
            )
    return found


def _open(path: Path) -> pdfium.PdfDocument:
    try:
        return pdfium.PdfDocument(path.read_bytes())
    except pdfium.PdfiumError as error:
        raise OSError(f"{path.name}: {error}") from error


def _value(attachment: pdfium.PdfAttachment, key: str) -> str:
    try:
        return str(attachment.get_str_value(key))
    except pdfium.PdfiumError:
        return ""


def _drop_attachment(document: pdfium.PdfDocument) -> None:
    for index in reversed(range(document.count_attachments())):
        if document.get_attachment(index).get_name() == ATTACHMENT:
            document.del_attachment(index)


def _fingerprint(document: pdfium.PdfDocument) -> str:
    """A fingerprint of every page's size and text."""
    digest = hashlib.sha256(str(len(document)).encode())
    for index in range(len(document)):
        page = document[index]
        text = page.get_textpage()
        digest.update(f"{page.get_width():.1f}x{page.get_height():.1f}".encode())
        digest.update(text.get_text_range().encode("utf-8", errors="replace"))
        text.close()
        page.close()
    return digest.hexdigest()

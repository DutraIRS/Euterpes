"""PDF through PDFium (the PDF engine of Chrome): pages as pictures, and a score attached."""

from __future__ import annotations

import hashlib
import io
import threading
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from euterpes.core.importers.scanned import PageLine

if TYPE_CHECKING:  # imported where used, so that starting the program does not wait for it
    import pypdfium2 as pdfium

_ONE_AT_A_TIME = threading.RLock()
"""PDFium cannot be used from two threads at once: an export's worker waits for a preview."""

WORD_PAGES = 20
"""The most pages whose words are read from a scanned PDF."""

SAME_LINE = 3.0
"""How far apart, in points, letters of one line may stand: scanned text is never quite level."""

WIDE_GAP = 1.5
"""An empty stretch this many letter sizes long parts two lines of words side by side."""


class _Char(NamedTuple):
    left: float
    right: float
    bottom: float
    char: str
    size: float


class PdfiumPages:
    """Renders PDF pages with PDFium; see :class:`euterpes.core.ports.PdfPages`."""

    def render(self, path: Path, width: int, limit: int) -> list[tuple[int, int, bytes]]:
        """The first ``limit`` pages, each ``width`` pixels wide, as RGB rows."""
        with _ONE_AT_A_TIME:
            return self._render(path, width, limit)

    def _render(self, path: Path, width: int, limit: int) -> list[tuple[int, int, bytes]]:
        import pypdfium2 as pdfium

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
        with _ONE_AT_A_TIME:
            self._attach(path, source)

    def _attach(self, path: Path, source: str) -> None:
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
        with _ONE_AT_A_TIME:
            return self._attached(path)

    def _attached(self, path: Path) -> str | None:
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
        with _ONE_AT_A_TIME:
            return self._lines(path)

    def _lines(self, path: Path) -> list[PageLine]:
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
    chars: list[_Char] = []
    try:
        for index in range(text.count_chars()):
            char = text.get_text_range(index, 1)
            if not char or not (char.isprintable() or char == " "):
                continue  # music glyphs of a font without letters come as control codes
            left, bottom, right, top = text.get_charbox(index, loose=True)
            # Its height on the page: many files give every font a size of 1 and scale it.
            chars.append(_Char(left, right, bottom, char, top - bottom))
    finally:
        text.close()
        page.close()
    found = []
    for row in _rows(chars):
        for piece in _pieces(row):
            words = " ".join("".join(c.char for c in piece).split())
            found.append(
                PageLine(
                    words,
                    max(c.size for c in piece),
                    piece[0].left / width,
                    max(c.right for c in piece) / width,
                    below + 1.0 - row[0].bottom / height,
                )
            )
    return found


def _rows(chars: list[_Char]) -> list[list[_Char]]:
    """The characters standing on one line, the highest line first."""
    rows: list[list[_Char]] = []
    for char in sorted(chars, key=lambda c: -c.bottom):
        if rows and rows[-1][0].bottom - char.bottom <= SAME_LINE:
            rows[-1].append(char)
        else:
            rows.append([char])
    return rows


def _pieces(row: list[_Char]) -> list[list[_Char]]:
    """A line cut where it is empty for so long that the words on each side are apart."""
    pieces: list[list[_Char]] = []
    spaces: list[_Char] = []
    for char in sorted(row, key=lambda c: c.left):
        if char.char == " ":
            spaces.append(char)
            continue
        last = pieces[-1][-1] if pieces else None
        if last is None or char.left - last.right > WIDE_GAP * max(char.size, last.size):
            pieces.append([char])
        else:
            pieces[-1] += [*spaces, char]
        spaces = []
    return pieces


def _open(path: Path) -> pdfium.PdfDocument:
    import pypdfium2 as pdfium

    try:
        return pdfium.PdfDocument(path.read_bytes())
    except pdfium.PdfiumError as error:
        raise OSError(f"{path.name}: {error}") from error


def _value(attachment: pdfium.PdfAttachment, key: str) -> str:
    import pypdfium2 as pdfium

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

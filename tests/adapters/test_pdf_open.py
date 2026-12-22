"""PDFium, which one thread at a time may use."""

import threading
from pathlib import Path

import pytest

from euterpes.adapters.omr_pages import draw_pages
from euterpes.adapters.pdf_glyphs import read_pages
from euterpes.adapters.pdf_open import each_page, opened
from euterpes.adapters.pdf_pages import PdfiumAttachments, PdfiumPages

PIANO = Path(__file__).resolve().parents[1] / "fixtures" / "pdf" / "piano.pdf"


@pytest.mark.parametrize(
    "use",
    [
        lambda folder: read_pages(PIANO),
        lambda folder: draw_pages(PIANO, folder),
        lambda folder: PdfiumPages().render(PIANO, 100, 1),
        lambda folder: PdfiumAttachments().attached(PIANO),
        lambda folder: PdfiumAttachments().lines(PIANO),
    ],
    ids=["signs", "pictures", "preview", "attachment", "lines"],
)
def test_whoever_asks_for_a_pdf_waits_while_another_thread_has_one_open(tmp_path, use):
    other = threading.Thread(target=use, args=(tmp_path,))
    with opened(PIANO):
        other.start()
        other.join(0.3)
        assert other.is_alive()
    other.join(20)
    assert not other.is_alive()


def test_another_thread_has_its_turn_between_two_pages():
    seen = []

    def look():
        with opened(PIANO) as document:
            seen.append(len(document))

    pages = each_page(PIANO, lambda document, number: number)
    assert next(pages) == 0
    other = threading.Thread(target=look)
    other.start()
    other.join(20)
    assert seen == [1]
    assert list(pages) == []


def test_a_file_that_is_no_pdf_cannot_be_opened(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"no pdf")
    with pytest.raises(OSError, match=r"bad\.pdf"):
        list(each_page(bad, lambda document, number: number))
    with pytest.raises(OSError, match=r"bad\.pdf"), opened(bad):
        pass

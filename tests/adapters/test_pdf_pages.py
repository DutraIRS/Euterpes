"""PDF pages as pictures, through PDFium."""

from pathlib import Path

import pytest

from euterpes.adapters.pdf_pages import PdfiumAttachments, PdfiumPages
from euterpes.paths import resource_path

SEIKILOS = Path(resource_path("library_seed", "seikilos-epitaph", "seikilos-epitaph.pdf"))


def test_a_page_is_drawn_at_the_width_asked_as_rgb_rows():
    [(width, height, rgb)] = PdfiumPages().render(SEIKILOS, 300, 5)
    assert width == 300
    assert height == pytest.approx(300 * 297 / 210, abs=2)  # an A4 page
    assert len(rgb) == width * height * 3
    assert rgb[:3] == b"\xff\xff\xff"  # paper, not black: the page is drawn on white
    assert min(rgb) < 64  # and the music on it in ink


def test_no_more_pages_than_the_limit_are_drawn():
    assert PdfiumPages().render(SEIKILOS, 100, 0) == []


def test_words_are_read_a_line_at_a_time_even_where_every_font_has_size_one():
    pdf = Path(resource_path("library_seed", "mozart-menuet-kv-2", "mozart-menuet-kv-2.pdf"))
    words = [line.text for line in PdfiumAttachments().lines(pdf)]
    assert "Menuett N°2 für das Pianoforte, Köch. Verz. N°2" in words


def test_a_file_that_is_not_a_pdf_is_an_os_error(tmp_path):
    broken = tmp_path / "broken.pdf"
    broken.write_text("not a PDF", encoding="utf-8")
    with pytest.raises(OSError, match=r"broken\.pdf"):
        PdfiumPages().render(broken, 100, 1)

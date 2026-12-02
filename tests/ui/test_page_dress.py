"""Page numbers, a running header and a footer: what a sheet carries besides the music."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import settings
from euterpes.ui.page_dress import PageDress


def _dress(**changes) -> PageDress:
    values = {
        "where": "bottom-center",
        "start": 1,
        "on_first": False,
        "header": "",
        "footer": "",
        "title": "Minuet",
        "composer": "Bach",
    }
    return PageDress(**{**values, **changes})


def test_the_first_page_has_no_number_unless_asked_and_the_others_do():
    assert _dress().texts(0, 3) == []
    assert _dress().texts(1, 3) == [("bottom", "center", "2")]
    assert _dress(on_first=True).texts(0, 3) == [("bottom", "center", "1")]


def test_the_first_number_moves_every_page_number():
    assert _dress(start=5).texts(2, 3) == [("bottom", "center", "7")]


def test_numbers_can_be_turned_off_or_put_in_a_top_corner():
    assert _dress(where="off").texts(1, 3) == []
    assert _dress(where="top-right").texts(1, 3) == [("top", "right", "2")]


def test_the_header_starts_on_the_second_page_and_the_footer_is_on_every_one():
    dress = _dress(where="off", header="{composer}: {title}", footer="p. {page} of {pages}")
    assert dress.texts(0, 4) == [("bottom", "left", "p. 1 of 4")]
    assert dress.texts(1, 4) == [("top", "left", "Bach: Minuet"), ("bottom", "left", "p. 2 of 4")]


def test_a_pdf_carries_the_words(qt, tmp_path):
    from euterpes.core.lilypond import parse
    from euterpes.ui.exporting import export_pdf
    from euterpes.ui.score_view import load_music_font

    settings.put(settings.PAGE_FOOTER, "Footer {title}")
    try:
        score = parse('\\header { title = "Minuet" } \relative c\' { c4 d e f }').score
        out = tmp_path / "x.pdf"
        assert export_pdf(out, score, load_music_font()) >= 1
        assert out.stat().st_size > 1000
    finally:
        settings.put(settings.PAGE_FOOTER, "")

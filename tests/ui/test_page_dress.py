"""Page numbers, a running header and a footer: what a sheet carries besides the music."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import settings
from euterpes.core.model import FooterLine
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


def test_an_outer_number_alternates_sides_as_a_book_is_bound():
    dress = _dress(where="top-outer", start=2, on_first=True)
    assert dress.texts(0, 3) == [("top", "left", "2")]
    assert dress.texts(1, 3) == [("top", "right", "3")]


def test_the_file_s_footer_replaces_the_chosen_one_and_keeps_lines_to_the_first_page():
    lines = (FooterLine("(1) A footnote.", first_only=True), FooterLine("15538"))
    dress = _dress(where="off", footer="chosen", lines=lines)
    assert dress.texts(0, 2) == [("footer", "left", "(1) A footnote."), ("footer", "left", "15538")]
    assert dress.texts(1, 2) == [("footer", "left", "15538")]


def test_a_part_s_first_page_shows_its_part_lines():
    lines = (FooterLine("Part note.", part_first=True), FooterLine("15538"))
    dress = _dress(where="off", lines=lines)
    assert dress.texts(0, 4) == [("footer", "left", "Part note."), ("footer", "left", "15538")]
    assert dress.texts(1, 4) == [("footer", "left", "15538")]
    assert dress.texts(2, 4, part_first=True)[0] == ("footer", "left", "Part note.")
    assert dress.texts(0, 4, part_first=False) == [("footer", "left", "15538")]


def test_headers_and_footers_are_read_from_the_paper_block():
    from euterpes.core.lilypond import parse

    score = parse(
        r"""\paper {
  oddHeaderMarkup = \markup \fill-line { "" \fromproperty #'page:page-number-string }
  evenHeaderMarkup = \markup \fill-line { \fromproperty #'page:page-number-string "" }
  oddFooterMarkup = \markup \column {
    \if \on-first-page \column { \line { \hspace #3 \fontsize #-1
      \override #'(line-width . 100.5) \justify-line { "(1)" "A" "note." } } }
    \fill-line { \smaller "15538" "" } }
}
{ c'1 }"""
    ).score
    assert score.page_number_place == "top-outer"
    assert score.footer == (
        FooterLine("(1) A note.", "left", True, size=-1.0, spread=100.5, indent=3.0),
        FooterLine("15538", size=-1.0),
    )
    silent = parse(r'\paper { oddHeaderMarkup = \markup "" } { c1 }').score
    assert silent.page_number_place == "off"
    assert parse("{ c1 }").score.page_number_place is None
    footed = parse(r'\paper { oddFooterMarkup = \markup "mine" } { c1 }').score
    assert footed.page_number_place is None  # the default header's number stays


def test_a_footer_is_sized_by_every_size_command():
    from euterpes.core.lilypond import parse
    from euterpes.core.lilypond.markup_reader import TEXT_POINTS

    score = parse(
        rf"""\paper {{ oddFooterMarkup = \markup \column {{
  \line {{ \magnify #2 "doubled" }}
  \line {{ \abs-fontsize #{TEXT_POINTS / 2:g} "halved" }}
}} }}
{{ c1 }}"""
    ).score
    assert [(line.text, round(line.size, 3)) for line in score.footer] == [
        ("doubled", 6.0),
        ("halved", -6.0),
    ]


def test_the_feet_of_a_page_are_measured_by_its_own_staff_size_not_by_a_score_s():
    from euterpes.core.lilypond import parse
    from euterpes.ui.page_dress import current

    layout = r"\layout { #(layout-set-staff-size 11) }"
    score = parse("#(set-global-staff-size 18)\n\\score { { c'1 } " + layout + " }").score
    assert current(score).staff_points == 18.0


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


def test_the_files_own_header_stands_in_place_of_the_chosen_one():
    lines = (FooterLine("Somebody", "right", first_only=True), FooterLine("Song", later_only=True))
    dress = _dress(where="off", header="chosen", head=lines)
    assert dress.texts(0, 2) == [("head", "right", "Somebody")]
    assert dress.texts(1, 2) == [("head", "left", "Song")]


def _drawn(qt, dress):
    """Where the words of a page's margins are drawn: their left edges and heights, by word."""
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor, QImage, QPainter

    from euterpes.ui.page_dress import paint

    said = {}

    class Painter(QPainter):
        def drawText(self, box, flags, words):
            said[words] = (box.top(), box.bottom(), self.font().italic())

    sheet = QImage(600, 800, QImage.Format.Format_RGB32)  # kept while it is painted on
    painter = Painter(sheet)
    paint(painter, QRectF(0, 0, 600, 800), 40, dress, 0, 1, 1, QColor("black"))
    painter.end()
    return said


def test_the_page_number_stands_level_with_the_words_of_the_footer(qt):
    lines = (FooterLine("site", style="italic"), FooterLine("Studies", "center", beside=True))
    said = _drawn(qt, _dress(where="bottom-right", start=16, on_first=True, lines=lines))
    assert said["16"][:2] == said["site"][:2] == said["Studies"][:2]
    assert (said["site"][2], said["16"][2]) == (True, False)
    taken = (*lines, FooterLine("Part 1", "right", beside=True))
    said = _drawn(qt, _dress(where="bottom-right", start=16, on_first=True, lines=taken))
    assert said["16"][:2] != said["Part 1"][:2]

"""The margins of a page that was read: through MusicXML into the score, and out as LilyPond."""

from fractions import Fraction

import pytest

from euterpes.core.engraving.margin_lines import ROW, set_lines, tail
from euterpes.core.importers import partwise
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond.document import parse
from euterpes.core.model import FooterLine, TextRun
from euterpes.core.pitch import Pitch

LINES = (
    partwise.MarginLine("head", "Somebody", "right", italic=True, size=-1),
    partwise.MarginLine("foot", "site", "left"),
    partwise.MarginLine("foot", 'the "book"', "center", bold=True),
    partwise.MarginLine("foot", "Copyright", "center", "first"),
    partwise.MarginLine("foot", "Later", "center", "later"),
)


def _score(margins, texts=()):
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
    bar = partwise.Bar({"1": [note]}, time=(4, 4, ""))
    part = partwise.Part(name="", staves=1, bars=[bar])
    dress = partwise.Dress(texts, margins)
    return read_musicxml(partwise.to_musicxml([part], {"title": "Song"}, None, dress))


def _printed(score):
    return (
        [(line.text, line.side, line.style, line.size) for line in (*score.head, *score.footer)],
        [(line.first_only, line.later_only, line.beside) for line in score.footer],
        (score.first_page, score.page_number_place, score.first_page_numbered),
    )


def test_heads_feet_and_the_page_number_are_written_as_lilypond_prints_them():
    score = _score(partwise.Margins(LINES, 16, "bottom-right", True))
    text = write_score(score)
    assert _printed(parse(text).score) == _printed(score)
    assert _printed(score)[2] == (16, "bottom-right", True)
    assert "first-page-number = 16" in text and "\\unless \\on-first-page \\fill-line" in text


def test_a_number_on_the_outer_side_is_written_for_odd_and_for_even_pages():
    text = write_score(_score(partwise.Margins((), 1, "top-outer", False)))
    score = parse(text).score
    assert (score.page_number_place, score.first_page_numbered) == ("top-outer", False)
    assert "oddFooterMarkup = \\markup \\null" in text, "else LilyPond prints its tagline"


def test_a_page_with_nothing_in_its_margins_writes_no_such_settings():
    assert "Markup" not in write_score(_score(None))


def test_a_text_over_the_music_keeps_its_lines_and_its_style():
    texts = (partwise.Text(("one two", "three"), italic=True), partwise.Text(("four",), bold=True))
    first, second = parse(write_score(_score(None, texts))).score.paragraphs
    assert (first.text, first.italic, first.before) == ("one two\nthree", True, True)
    assert first.line_styles == ((True, False), (True, False))
    assert (second.text, second.bold) == ("four", True)


SPACE = 1.75


def _on_a_page(*lines):
    """The score of a page with these lines in its margins, printed and read again."""
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
    bar = partwise.Bar({"1": [note]}, time=(4, 4, ""), width=60.0)
    bar.place = partwise.LinePlace(0.0, 60.0, None, ())
    sheet = partwise.Sheet(210.0, 297.0, SPACE, (10.0, 10.0, 20.0, 20.0))
    dress = partwise.Dress((), partwise.Margins(lines))
    part = partwise.Part(name="", staves=1, bars=[bar])
    score = read_musicxml(partwise.to_musicxml([part], {"title": "S"}, sheet, dress))
    text = write_score(score)
    footer = parse(text).score.footer
    assert [line.gap or ROW for line in footer] == [line.gap or ROW for line in score.footer]
    return footer, text


def _foot(text, spaces, side="left", pages="all", **more):
    """A line of the footer so many staff spaces over the bottom margin."""
    return partwise.MarginLine("foot", text, side, pages, base=287.0 - spaces * SPACE, **more)


def _heights(lines):
    found = set_lines(lines)
    return [round(found.foot - text.y, 1) for text in found.texts]


def test_the_lines_of_a_footer_stand_as_far_apart_as_printed():
    printed = (10.4, 5.4, 3.2, 0.4)
    footer, text = _on_a_page(*(_foot(f"line {n}g", at) for n, at in enumerate(printed)))
    assert _heights(footer) == pytest.approx(printed, abs=0.15)
    assert text.count("\\column") == 3, "a column for each distance"


def test_lines_as_far_apart_as_lilypond_sets_them_are_written_plain():
    footer, text = _on_a_page(_foot("one", 3.2), _foot("two", 0.2))
    assert [line.gap for line in footer] == [0.0, 0.0]
    assert "baseline-skip" not in text
    footer, text = _on_a_page(_foot("Abg", 4.54), _foot("Abg", 0.84, size=6.0))
    assert "baseline-skip" not in text, "its large letters keep it clear"


def test_a_distance_as_usual_is_written_inside_a_column_with_another():
    printed = (5.6, 3.4, 0.4)
    footer, _ = _on_a_page(*(_foot(f"line {n}g", at) for n, at in enumerate(printed)))
    assert _heights(footer) == pytest.approx(printed, abs=0.15)


def test_a_footer_over_the_bottom_margin_keeps_the_room_under_it():
    lines = _foot("now", 0.0, pages="first"), _foot("later", 3.0, pages="last")
    footer, text = _on_a_page(*lines)
    assert [(line.text, line.first_only, line.last_only, line.pad) for line in footer] == [
        ("now", True, False, 0.0),
        ("later", False, True, 3.0),
    ]
    assert "\\if \\on-last-page \\pad-markup #3 " in text
    assert footer[1].gap == 0.0, "no page has both"


def test_a_line_that_begins_inside_the_page_is_indented():
    footer, _ = _on_a_page(_foot("within", 3.0, left=37.5), _foot("edge", 0.0, left=20.1))
    assert [line.indent for line in footer] == [10.0, 0.0]


def test_lines_at_two_heights_are_two_whatever_side_they_are_on():
    footer, _ = _on_a_page(_foot("one", 3.0), _foot("two", 0.0, "center"))
    assert [line.beside for line in footer] == [False, False]
    footer, _ = _on_a_page(_foot("one", 0.2), _foot("two", 0.0, "center"))
    assert [line.beside for line in footer] == [False, True]


def test_texts_level_with_one_another_stand_each_at_its_own_place():
    row = [
        _foot("Mutopia", 3.0, left=32.6),
        _foot("|", 3.0, left=48.3),
        _foot("Typeset", 3.0, left=52.1),
    ]
    footer, text = _on_a_page(*row, _foot("right", 3.0, "right"), _foot("under", 0.0, left=33.1))
    assert [(line.text, line.side, line.indent, line.beside) for line in footer] == [
        ("Mutopia", "left", 7.2, False),
        ("|", "left", 16.2, True),
        ("Typeset", "left", 18.3, True),
        ("right", "right", 0.0, True),
        ("under", "left", 7.5, False),
    ]
    assert text.count("\\combine") == 2
    drawn = set_lines(footer, 0.0, 100.0).texts
    assert [item.x for item in drawn] == [7.2, 16.2, 18.3, 100.0, 7.5]
    assert len({item.y for item in drawn[:4]}) == 1


def test_the_pieces_of_a_line_come_through_as_they_are_set():
    runs = (
        TextRun("Sheet music from ", -1),
        TextRun("www.", -3),
        TextRun("Name", -1, "bold", gap=0.3),
        TextRun('to "you" & 4 more', -3, "italic", gap=0.6, word_space=0.6),
        TextRun("now", -3, gap=2.0),
    )
    said = 'Sheet music from www. Name to "you" & 4 more now'
    footer, text = _on_a_page(_foot(said, 3.0, "center", size=-1, runs=runs))
    assert [(line.text, line.size, line.style) for line in footer] == [(said, -1, "")]
    assert footer[0].runs == runs
    assert r"\override #'(word-space . 0.6) \line { to " in text


def test_a_wide_gap_is_not_taken_for_the_room_between_words():
    runs = (TextRun("Typeset"), TextRun("Number one", gap=1.9))
    footer, _ = _on_a_page(_foot("Typeset Number one", 3.0, "center", runs=runs))
    assert footer[0].runs == runs


def test_a_line_all_alike_but_for_the_room_between_its_words():
    runs = (TextRun("so little print", -3, word_space=0.6),)
    footer, text = _on_a_page(_foot("so little print", 3.0, "center", size=-3, runs=runs))
    assert footer[0].runs == runs
    assert "\\concat" not in text


def test_the_largest_piece_tells_how_deep_a_line_hangs():
    small = (TextRun("a", 0), TextRun("g", -6))
    assert tail(FooterLine("ag", runs=small)) == pytest.approx(tail(FooterLine("g")) / 2)

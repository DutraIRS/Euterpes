"""The margins of a page that was read: through MusicXML into the score, and out as LilyPond."""

from fractions import Fraction

from euterpes.core.importers import partwise
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond.document import parse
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

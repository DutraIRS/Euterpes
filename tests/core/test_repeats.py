"""Repeats found again in their signs: bar lines and volta brackets."""

from fractions import Fraction

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Volta
from euterpes.core.repeats import from_signs, play_order, volta_label, volta_numbers

REPEATS = [
    r"{ c'1 | \repeat volta 2 { d'1 | } \alternative { { e'1 | } { f'1 | } } g'1 }",
    r"{ \repeat volta 3 { c'1 } \alternative { { d'1 } { e'1 } } f'1 }",
    r"{ \repeat volta 2 { c'1 d' } e'1 \repeat volta 2 { f'1 } g' }",
    r"{ \repeat volta 2 { c'1 } \repeat volta 2 { d'1 } e'1 }",
    r"{ \repeat volta 3 { c'1 } \alternative { { d'1 } { e'1 } { f'1 } } g'1 }",
]


@pytest.mark.parametrize("text", REPEATS)
def test_the_signs_give_back_the_repeats_the_text_wrote(text):
    score = parse(text).score
    repeats = from_signs(score.bars, score.voltas)
    assert play_order(repeats, score.length) == score.play_order
    assert tuple(v for r in repeats for v in r.voltas()) == score.voltas


@pytest.mark.parametrize("text", REPEATS)
def test_repeats_come_back_through_musicxml_and_through_text(text):
    original = parse(text).score
    through = read_musicxml(write_musicxml(original).encode("utf-8"))
    back = parse(write_score(through)).score
    for result in (through, back):
        assert result.voltas == original.voltas
        assert result.play_order == original.play_order
        assert [bar.barline for bar in result.bars] == [bar.barline for bar in original.bars]


def test_volta_labels_and_the_passes_they_name():
    assert volta_numbers("1.") == [1]
    assert volta_numbers("1.–3.") == [1, 2, 3]
    assert volta_numbers("1, 2") == [1, 2]
    assert volta_label([1, 2]) == "1.–2."
    assert volta_label([1, 3]) == "1., 3."


def test_a_repeat_with_no_end_sign_is_no_repeat():
    score = parse(r"""{ c'1 \bar ".|:" d'1 }""").score
    assert from_signs(score.bars, score.voltas) == []
    assert play_order([], Fraction(2)) == score.play_order


def test_a_sign_where_the_first_ending_begins_ends_no_repeat():
    """One part of a scan had its end sign a bar early; the file it made could not be read."""
    note = "<note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration></note>"
    ending = '<barline location="{}"><ending number="{}" type="{}"/>{}</barline>'
    back = '<repeat direction="backward"/>'
    begun = [ending.format("left", number, "start", "") for number in (1, 2)]
    ended = [ending.format("right", 1, "stop", back), ending.format("right", 2, "stop", "")]
    whole = [note, begun[0] + note + ended[0], begun[1] + note + ended[1]]
    early = [note + f'<barline location="right">{back}</barline>', note, note]
    parts = "".join(
        f'<part id="P{n}"><measure number="1"><attributes><divisions>1</divisions></attributes>'
        + '</measure><measure number="2">'.join(bars[:2])
        + f'</measure><measure number="3">{bars[2]}</measure></part>'
        for n, bars in enumerate((whole, early))
    )
    listed = '<part-list><score-part id="P0"/><score-part id="P1"/></part-list>'
    score = read_musicxml(f"<score-partwise>{listed}{parts}</score-partwise>".encode())
    written = parse(write_score(score))
    assert not written.diagnostics
    assert [volta.label for volta in written.score.voltas] == ["1.", "2."]
    assert [(part.start, part.end) for part in written.score.play_order] == [(0, 2), (0, 1), (2, 3)]


def test_a_bracket_with_nothing_before_it_is_no_ending_of_a_repeat():
    bars = parse(r"""{ c'1 \bar ":|." d'1 }""").score.bars
    (repeat,) = from_signs(bars, [Volta(Fraction(0), Fraction(1), "1.")])
    assert (repeat.start, repeat.body_end, repeat.endings) == (0, 1, ())


def test_a_repeat_begun_inside_the_ending_of_another_begins_after_it():
    text = r"""{ c'1 d'1 \bar ":|." e'1 \bar ".|:" f'1 g'1 \bar ":|." }"""
    endings = [Volta(Fraction(1), Fraction(2), "1."), Volta(Fraction(2), Fraction(4), "2.")]
    first, second = from_signs(parse(text).score.bars, endings)
    assert (first.start, first.end, second.start, second.end) == (0, 4, 4, 5)

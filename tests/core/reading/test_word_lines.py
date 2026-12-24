"""Words that a dashed line carries on: ``rit. - - -``."""

from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse
from euterpes.core.reading.build import read_score
from euterpes.core.reading.page import from_json

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _lines(score):
    return [
        (number, event.onset, mark)
        for number, staff in enumerate(score.staves)
        for voice in staff.voices
        for event in voice.events
        for mark in event.text_span
    ]


def _words(score):
    return [mark.text for event in score.events() for mark in event.texts]


def _page():
    return from_json((FIXTURES / "wordlines.page.json").read_text(encoding="utf-8"))


def test_words_with_a_dashed_line_are_read_with_the_notes_they_reach_over():
    """Two go on in the next line of music, one with its words again; one ends the piece."""
    score = read_musicxml(read_score([_page()])[0])
    true = parse((FIXTURES / "wordlines.ly").read_text(encoding="utf-8")).score
    assert _lines(score) == _lines(true)
    assert _words(score) == _words(true) == ["dolce"]
    written = write_score(score)
    assert _lines(parse(written).score) == _lines(true)
    assert r'.left.text = \markup \italic "rit. " g' in written


def test_a_line_of_words_drawn_past_the_last_note_ends_at_it():
    """As far as the bar line, where other programs draw it."""
    page = _page()
    last_lines = [s for s in page.strokes if s.dashed and s.box.top > 80]
    line = max(last_lines, key=lambda s: s.box.right)
    (x, y), (_end, _) = line.points
    longer = replace(line, points=((x, y), (max(s.box.right for s in page.strokes), y)))
    drawn = [longer if stroke is line else stroke for stroke in page.strokes]
    score = read_musicxml(read_score([replace(page, strokes=tuple(drawn))])[0])
    assert _lines(score) == _lines(read_musicxml(read_score([page])[0]))


def test_a_line_of_words_of_another_program_is_read_from_its_dashes():
    r"""Words below a staff, and a line that ends where none began, are no such line."""

    def score(placement):
        return read_musicxml(
            f"""<score-partwise><part-list><score-part id="P1"/></part-list><part id="P1">
            <measure number="1"><attributes><divisions>1</divisions></attributes>
            <direction placement="{placement}"><direction-type><words>poco rit.</words>
            </direction-type><direction-type><dashes type="start"/></direction-type></direction>
            <note><pitch><step>C</step><octave>5</octave></pitch><duration>2</duration>
            <type>half</type></note>
            <direction><direction-type><dashes type="stop"/></direction-type></direction>
            <note><pitch><step>D</step><octave>5</octave></pitch><duration>2</duration>
            <type>half</type></note></measure></part></score-partwise>""".encode()
        )

    half = Fraction(1, 2)
    above, below = score("above"), score("below")
    assert _lines(above) == [(0, 0, "start:poco rit."), (0, half, "stop")]
    assert _words(above) == []
    assert _lines(below) == [] and _words(below) == ["poco rit."]

"""Tempo marks set where a page has them, and as large."""

from fractions import Fraction

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Pitch

PAGE = """<score-partwise>
<defaults><scaling><millimeters>7</millimeters><tenths>40</tenths></scaling>
<page-layout><page-height>1697</page-height><page-width>1200</page-width><page-margins>
<left-margin>60</left-margin><right-margin>60</right-margin><top-margin>60</top-margin>
<bottom-margin>60</bottom-margin></page-margins></page-layout></defaults>
<part-list><score-part id="P1"><part-name/></score-part></part-list><part id="P1">
<measure number="1" width="400"><print new-page="yes">{lines}</print>
<attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time>
<clef><sign>G</sign><line>2</line></clef></attributes>{note}</measure>
<measure number="2" width="600"><direction placement="above" system="only-top">
<direction-type>{tempo}</direction-type></direction>{note}</measure></part></score-partwise>"""
LINES = """<system-layout><system-margins><left-margin>0</left-margin><right-margin>0</right-margin>
</system-margins><top-system-distance>200</top-system-distance></system-layout>"""
NOTE = """<note default-x="200"><pitch><step>C</step><octave>5</octave></pitch>
<duration>4</duration><type>whole</type></note>"""
WORDS = "<words {look}>Allegro</words>"
METRONOME = """<metronome {look}><beat-unit>half</beat-unit><per-minute>60</per-minute>
</metronome>"""
LOOK = 'default-x="{x}" default-y="{y}" font-size="{size}"'


def _read(look, tempo=WORDS, lines=LINES):
    page = PAGE.format(lines=lines, note=NOTE, tempo=tempo.format(look=look))
    return read_musicxml(page.encode())


def _set(score):
    """Where the tempo mark is engraved along its line and over its staff, once moved."""
    again = parse(write_score(score)).score
    (mark,) = again.tempos
    (line,) = layout_score(again, LayoutOptions(width=108.0, title=False)).systems
    (along, over) = line.tempos[mark.position]
    return along + mark.shift[0], over - mark.shift[1]


@pytest.mark.parametrize("tempo", [WORDS, METRONOME])
@pytest.mark.parametrize(("x", "y"), [(100, 30), (-20, 45), (250, 20)])
def test_a_tempo_mark_stands_where_the_page_has_it(tempo, x, y):
    score = _read(LOOK.format(x=x, y=y, size=11), tempo)
    assert _set(score) == pytest.approx((40 + x / 10, y / 10), abs=0.1)


@pytest.mark.parametrize(("points", "size"), [(10.99, 0), (13.85, 2), (8.72, -2)])
def test_a_tempo_mark_is_as_large_as_the_page_has_it(points, size):
    score = _read(LOOK.format(x=100, y=30, size=points))
    assert score.tempos[0].size == size
    assert parse(write_score(score)).score.tempos[0].size == size
    assert ("font-size" in write_score(score)) == bool(size)


def test_one_that_stands_there_by_itself_says_nothing():
    (mark,) = _read("").tempos
    (line,) = layout_score(
        parse(write_score(_read(""))).score, LayoutOptions(width=108.0, title=False)
    ).systems
    along, over = line.tempos[mark.position]
    near = LOOK.format(x=10 * along - 400 + 2, y=10 * over - 2, size=11)
    assert "MetronomeMark" not in write_score(_read(near))
    assert "extra-offset" in write_score(_read(LOOK.format(x=10 * along - 396, y=30, size=11)))


@pytest.mark.parametrize("look", ['default-x="100"', 'default-x="9" default-y="9" font-size="0"'])
def test_a_place_told_by_halves_is_none(look):
    assert "MetronomeMark" not in write_score(_read(look))


def test_a_page_that_places_no_line_places_no_tempo():
    score = _read(LOOK.format(x=100, y=60, size=16), lines="")
    assert (score.tempos[0].size, score.tempos[0].shift) == (0, (0, 0))


NEW_LINE = """<print new-system="yes"><system-layout><system-distance>100</system-distance>
</system-layout></print>"""


@pytest.mark.parametrize("line", ["", NEW_LINE])
def test_a_tempo_in_a_line_whose_bars_are_not_placed_stays_where_it_falls(line):
    page = PAGE.replace(' width="600">', f">{line}")
    look = LOOK.format(x=100, y=60, size=11)
    text = page.format(lines=LINES, note=NOTE, tempo=WORDS.format(look=look))
    assert read_musicxml(text.encode()).tempos[0].shift == (0, 0)


def test_the_words_of_a_note_do_not_place_the_tempo_there():
    said = "</direction-type></direction><direction><direction-type>"
    said += WORDS.format(look=LOOK.format(x=300, y=90, size=20)).replace("Allegro", "dolce")
    page = PAGE.format(lines=LINES, note=NOTE, tempo=WORDS.format(look="") + said)
    score = read_musicxml(page.encode())
    assert (score.tempos[0].text, score.tempos[0].shift) == ("Allegro", (0, 0))


@pytest.mark.parametrize("words", ["Vivace", ""])
def test_a_page_read_tells_the_place_of_its_tempo(words):
    bar = partwise.Bar({"1": [partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))]})
    bar.tempo = partwise.Tempo(Fraction(1, 4), 96, words, size=9.5, along=-1.5, over=3.25)
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {}).decode()
    assert 'default-x="-15.0" default-y="32.5" font-size="9.5"' in data
    bar.tempo = partwise.Tempo(Fraction(1, 4), 96, words)
    assert "default-x" not in partwise.to_musicxml([partwise.Part(bars=[bar])], {}).decode()

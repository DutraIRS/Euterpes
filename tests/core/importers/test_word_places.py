"""Words at the notes set where a page has them, and as it has them."""

from fractions import Fraction
from xml.etree import ElementTree

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Text, TextStyle
from euterpes.core.importers import read_musicxml
from euterpes.core.importers.word_places import PrintedWords, read_words
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import TextMark

PAGE = """<score-partwise>
<defaults><scaling><millimeters>7</millimeters><tenths>40</tenths></scaling>
<page-layout><page-height>1697</page-height><page-width>1200</page-width><page-margins>
<left-margin>60</left-margin><right-margin>60</right-margin><top-margin>60</top-margin>
<bottom-margin>60</bottom-margin></page-margins></page-layout></defaults>
<part-list><score-part id="P1"><part-name/></score-part></part-list><part id="P1">
<measure number="1" width="1000"><print new-page="yes">{lines}</print>
<attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time>
<clef><sign>G</sign><line>2</line></clef></attributes>
<direction placement="{side}"><direction-type><words {look}>dolce</words></direction-type>
</direction><note default-x="200"><pitch><step>C</step><octave>5</octave></pitch>
<duration>4</duration><type>whole</type></note></measure></part></score-partwise>"""
LINES = """<system-layout><system-margins><left-margin>0</left-margin><right-margin>0</right-margin>
</system-margins><top-system-distance>200</top-system-distance></system-layout>"""


def _read(look: str, side: str = "above", lines: str = LINES):
    return read_musicxml(PAGE.format(look=look, side=side, lines=lines).encode())


def _mark(score) -> TextMark:
    return score.staves[0].voices[0].events[0].texts[0]


def _set(score) -> tuple[float, float]:
    """Where the words begin beside their note, and their line over the middle of the staff."""
    again = parse(write_score(score)).score
    line = layout_score(again, LayoutOptions(width=108.0, title=False)).systems[0]
    words = next(item for item in line.items if isinstance(item, Text) and item.text == "dolce")
    head = next(item for item in line.items if getattr(item, "name", "") == "noteheadWhole")
    return words.x - head.x, line.staff_tops[0] + 2.0 - words.y


@pytest.mark.parametrize(
    ("look", "side", "where"),
    [
        ('default-y="40"', "above", (0.0, 6.0)),
        ('default-y="-95"', "below", (0.0, -7.5)),
        ('default-y="40" relative-y="10" relative-x="-30"', "above", (-3.0, 7.0)),
        ('relative-x="25"', "above", (2.5, 2.55)),
    ],
)
def test_words_stand_where_the_page_has_them(look, side, where):
    score = _read(look, side)
    assert type(_mark(score)) is TextMark
    assert _set(score) == pytest.approx(where, abs=0.1)


def test_words_of_a_lower_staff_are_measured_from_it():
    """A piano's words under its lower staff, as far under it as a page has them."""
    two = PAGE.replace("<clef>", "<staves>2</staves><clef>")
    two = two.replace("</direction-type>", "</direction-type><staff>2</staff>")
    first = "<note><rest/><duration>4</duration><voice>1</voice><staff>1</staff></note>"
    two = two.replace("<direction ", first + "<backup><duration>4</duration></backup><direction ")
    two = two.replace("<type>whole</type>", "<voice>5</voice><type>whole</type><staff>2</staff>")
    xml = two.format(look='default-y="-95"', side="below", lines=LINES)
    again = parse(write_score(read_musicxml(xml.encode()))).score
    line = layout_score(again, LayoutOptions(width=108.0, title=False)).systems[0]
    words = next(item for item in line.items if isinstance(item, Text) and item.text == "dolce")
    assert line.staff_tops[1] - words.y == pytest.approx(-9.5, abs=0.1)


def test_words_that_stand_there_by_themselves_say_nothing():
    text = write_score(_read('default-y="7" relative-x="2"'))
    assert "extra-offset" not in text
    assert '^"dolce"' in text


def test_words_are_set_as_the_page_has_them():
    # Plain words are 2.2 spaces of 1.75 mm, or 10.91 points: 12.25 are LilyPond's next size.
    look = 'font-size="12.25" font-weight="bold" font-style="italic"'
    mark = _mark(_read(look))
    assert (mark.size, mark.bold, mark.italic) == (1.0, True, True)
    again = parse(write_score(_read(look))).score
    assert _mark(again).size == 1.0
    line = layout_score(again, LayoutOptions(width=108.0, title=False)).systems[0]
    words = next(item for item in line.items if isinstance(item, Text) and item.text == "dolce")
    assert words.style is TextStyle.BOLD_ITALIC


def test_a_page_that_places_no_line_places_no_words():
    mark = _mark(_read('default-y="40" font-size="20"', lines=""))
    assert mark == TextMark("dolce")
    assert type(mark) is TextMark


def test_words_as_a_file_has_them():
    element = ElementTree.fromstring('<words relative-x="5" default-y="10"> a tempo </words>')
    assert read_words(element, True) == PrintedWords("a tempo", below=True, beside=0.5, height=3.0)
    assert read_words(ElementTree.fromstring("<words>rit.</words>"), False).height is None


def test_words_said_twice_at_one_moment_keep_their_heights():
    """Which of the two is which cannot be told: they are moved across alone."""
    twice = PAGE.replace("</direction>", "</direction>@", 1)
    begun = twice.index("<direction placement")
    direction = twice[begun : twice.index("@")]
    page = twice.replace("@", direction).format(
        look='default-y="60" relative-x="20"', side="above", lines=LINES
    )
    score = read_musicxml(page.encode())
    marks = score.staves[0].voices[0].events[0].texts
    assert [mark.shift for mark in marks] == [(2.0, 0.0)] * 2
    assert score.staves[0].voices[0].events[0].onset == Fraction(0)


def test_words_of_thin_letters_are_not_taken_to_reach_the_next_note():
    """How wide they are is reckoned by their letters: as printed, they clear the high note."""
    words = "little fillet"
    high = '<note default-x="310"><pitch><step>C</step><octave>7</octave></pitch>'
    high += "<duration>2</duration><type>half</type></note></measure>"
    page = PAGE.replace("dolce", words).replace("</measure>", high)
    page = page.replace("<duration>4</duration><type>whole", "<duration>2</duration><type>half")
    xml = page.format(look='default-y="40"', side="above", lines=LINES)
    again = parse(write_score(read_musicxml(xml.encode()))).score
    options = LayoutOptions(width=108.0, title=False, text_width=lambda text, _size: 8.6)
    line = layout_score(again, options).systems[0]
    mark = next(item for item in line.items if isinstance(item, Text) and item.text == words)
    assert line.staff_tops[0] + 2.0 - mark.y == pytest.approx(6.0, abs=0.1)

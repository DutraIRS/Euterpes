"""The titles of a page that was read: engraved again, they stand and look as printed."""

import copy
from dataclasses import replace
from fractions import Fraction
from xml.etree import ElementTree

import pytest

from euterpes.core.engraving import LayoutOptions, Text, layout_score
from euterpes.core.importers import partwise
from euterpes.core.importers.musicxml import (
    _piece_and_number,
    read_musicxml,
    read_musicxml_book,
)
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond.document import parse
from euterpes.core.model import FieldLook
from euterpes.core.pitch import Pitch

SPACE, TOP = 1.75, 10.0
"""The staff space and the top margin of the page read, in millimetres."""
PLAIN = 2.2 * SPACE * 72 / 25.4
"""LilyPond's size of plain words beside such staves, in points."""


def _line(steps, spaces, **style):
    """Words some steps larger than plain ones, so many staff spaces under the top margin."""
    return partwise.TitleLine(PLAIN * 2 ** (steps / 6), TOP + spaces * SPACE, **style)


def _xml(header, titles, margins=None):
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
    bar = partwise.Bar({"1": [note]}, time=(4, 4, ""), width=60.0)
    bar.place = partwise.LinePlace(0.0, 60.0, None, ())
    part = partwise.Part(name="", staves=1, bars=[bar])
    sheet = partwise.Sheet(210.0, 297.0, SPACE, (TOP, 10.0, 20.0, 20.0))
    return partwise.to_musicxml([part], header, sheet, partwise.Dress((), margins, titles))


def _read(header, titles, margins=None):
    return read_musicxml(_xml(header, titles, margins))


def _engraved(score):
    layout = layout_score(parse(write_score(score)).score, LayoutOptions(width=97.0))
    return {
        item.text: (round(item.y, 2), round(item.size, 2), item.style.bold, item.style.italic)
        for item in layout.header
        if isinstance(item, Text)
    }


HEADER = {"title": "Air", "subtitle": "in G", "composer": "Bach", "arranger": "Li"}


@pytest.mark.parametrize(
    "titles",
    [
        {  # a large plain title, high up, and a composer well under it
            "title": _line(6.0, 5.0),
            "composer": _line(0.0, 13.0, italic=True),
        },
        {  # every row nearer to the one over it than LilyPond's
            "title": _line(2.0, 4.0, bold=True),
            "subtitle": _line(-2.0, 6.0),
            "composer": _line(-1.0, 8.4, bold=True),
            "arranger": _line(-3.0, 10.2, italic=True),
        },
        {  # a composer level with the subtitle, and the arranger with nothing beside
            "title": _line(4.0, 6.6, bold=True),
            "subtitle": _line(1.0, 12.0, bold=True),
            "composer": _line(0.0, 16.0),
            "arranger": _line(0.0, 30.0),
        },
    ],
)
def test_titles_stand_and_look_as_printed(titles):
    engraved = _engraved(_read({name: HEADER[name] for name in titles}, titles))
    for name, line in titles.items():
        y, size, bold, italic = engraved[HEADER[name]]
        assert y == pytest.approx((line.base - TOP) / SPACE, abs=0.25), name
        assert size == pytest.approx(line.size * 25.4 / 72 / SPACE, abs=0.03), name
        assert (bold, italic) == (line.bold, line.italic), name


@pytest.mark.parametrize(
    "composer",
    [(3.0, 6.0), (-6.0, 7.0)],  # the second on the higher line, and no higher at its top
)
def test_names_beside_one_another_stand_each_at_its_own_height(composer):
    header = {"poet": "Heine", "composer": "Bach"}
    titles = {"poet": _line(0.0, 8.0), "composer": _line(*composer)}
    engraved = _engraved(_read(header, titles))
    assert engraved["Heine"][0] == pytest.approx(8.0, abs=0.1)
    assert engraved["Bach"][0] == pytest.approx(composer[1], abs=0.1)


def test_what_is_printed_as_lilypond_prints_it_is_written_plain():
    titles = {
        "title": _line(4.1, 6.7, bold=True),
        "composer": _line(-0.1, 10.25),
    }
    score = _read({"title": "Air", "composer": "Bach"}, titles)
    assert (score.header_looks, score.title_top) == ((), None)
    text = write_score(score)
    assert 'title = "Air"' in text and 'composer = "Bach"' in text


def test_a_size_between_two_steps_is_kept():
    score = _read({"composer": "Bach"}, {"composer": _line(1.42, 6.0)})
    assert score.header_look("composer") == FieldLook(1.4)


@pytest.mark.parametrize("height", [2.6, 3.4, 6.0])
def test_titles_as_high_as_the_running_head_stand_beside_it(height):
    head = partwise.Margins((partwise.MarginLine("head", "Flute", "left", size=6),))
    titles = {"title": _line(4.0, height, bold=True), "composer": _line(0.0, 12.0)}
    engraved = _engraved(_read({"title": "Air", "composer": "Bach"}, titles, head))
    assert engraved["Air"][0] == pytest.approx(height, abs=0.1)
    assert engraved["Bach"][0] == pytest.approx(12.0, abs=0.1)


def test_the_name_of_the_piece_and_its_opus_stand_as_printed():
    header = {"title": "Air", "piece": "Allegro", "opus": "Op. 4"}
    titles = {"title": _line(4.0, 6.6, bold=True), "piece": _line(1.0, 15.0, italic=True)}
    engraved = _engraved(_read(header, titles | {"opus": _line(0.0, 12.0)}))
    assert engraved["Allegro"][::3] == (pytest.approx(15.0, abs=0.1), True)
    assert engraved["Op. 4"][0] == pytest.approx(12.0, abs=0.1)
    text = write_score(_read(header, {"title": titles["title"], "piece": _line(0.0, 8.7)}))
    assert "markup-markup-spacing" not in text, "where LilyPond sets it"


def test_a_file_that_does_not_place_its_lines_keeps_plain_titles():
    data = _xml({"title": "Air"}, {"title": _line(6.0, 5.0)})
    score = read_musicxml(data.replace(b"top-system-distance", b"other"))
    assert score.header_looks == ()


def test_words_placed_by_their_top_are_placed_by_the_line_they_stand_on():
    """As MuseScore writes them, which gives no weight to words that are not bold."""
    data = _xml({"title": "Air"}, {"title": _line(4.0, 6.0)})
    score = read_musicxml(data.replace(b"default-y", b'valign="top" default-y'))
    assert score.header_look("title") == FieldLook(4.0)
    assert score.title_top == pytest.approx(6.0, abs=0.05)


@pytest.mark.parametrize("damage", [(b"font-size", b"font"), (b'default-y="', b'default-y="x')])
def test_words_without_a_size_or_a_place_say_nothing(damage):
    data = _xml({"title": "Air"}, {"title": _line(6.0, 5.0)}).replace(*damage)
    assert read_musicxml(data).header_looks == ()


def test_what_the_readers_say_of_a_file_is_no_field_of_its_header():
    note = partwise.Sounding(Fraction(1, 8), (Pitch(0, 0, 4),), beam="begin")
    end = partwise.Sounding(Fraction(1, 8), (Pitch(0, 0, 4),), beam="end")
    bar = partwise.Bar({"1": [note, end]}, time=(1, 4, ""))
    data = partwise.to_musicxml([partwise.Part(name="", staves=1, bars=[bar])], {"title": "Air"})
    assert b"euterpes-beams" in data
    assert read_musicxml(data).header == (("title", "Air"),)


def test_titles_stand_as_printed_whatever_the_reader_calls_them_in_the_end():
    """The words of a scan are sorted once more: what was a subtitle is what the music is for."""
    titles = {
        "title": _line(4.0, 5.0, bold=True),
        "subtitle": _line(0.0, 9.0),
        "composer": _line(0.0, 9.0),
    }
    data = _xml({**HEADER, "title": "Nocturne"} | {"arranger": ""}, titles)

    def finish(_number, score):
        renamed = (("title", "Noctume"), ("instrument", "in G"), ("composer", "Bach"))
        return replace(score, header=renamed)

    (score,) = read_musicxml_book(data, finish=finish)
    engraved = _engraved(score)
    heights = {words: engraved[words][0] for words in ("Noctume", "in G", "Bach")}
    assert heights == pytest.approx({"Noctume": 5.0, "in G": 9.0, "Bach": 9.0}, abs=0.25)


def test_other_words_than_those_printed_are_set_as_lilypond_sets_them():
    titles = {"title": _line(8.0, 5.0)}

    def finish(_number, score):
        return replace(score, header=(("title", "Sonata"),))

    (score,) = read_musicxml_book(_xml({"title": "Air"}, titles), finish=finish)
    assert (score.header_looks, score.title_top) == ((), None)


def test_the_words_most_alike_are_a_fields():
    """The tempo has nearly the title's words, and stands elsewhere."""
    root = ElementTree.fromstring(_xml({"title": "3. Allegretto"}, {"title": _line(4.0, 5.0)}))
    tempo = copy.deepcopy(root.find("credit"))
    tempo.find("credit-type").text = "other"
    tempo.find("credit-words").text = "Allegretto"
    tempo.find("credit-words").set("default-y", "2000")
    root.insert(0, tempo)
    engraved = _engraved(read_musicxml(ElementTree.tostring(root)))
    assert engraved["3. Allegretto"][0] == pytest.approx(5.0, abs=0.25)


def test_words_printed_once_are_of_one_field():
    header = {"title": "Air", "subtitle": "Air"}
    score = _read(header, {"title": _line(8.0, 5.0)})
    assert dict(score.header_looks) == {"title": FieldLook(8.0)}


def test_a_name_over_its_years_keeps_how_each_is_printed():
    faces = (PLAIN * 2**0.5, True, False), (PLAIN / 2 ** (1 / 6), False, True)
    composer = _line(3.0, 13.0, bold=True, lines=("Bach", "1685"), align="right", faces=faces)
    xml = _xml(HEADER | {"composer": "Bach 1685"}, {"composer": composer})
    score = read_musicxml(xml)
    look = score.header_look("composer")
    assert look.line_looks == (FieldLook(3.0, bold=True), FieldLook(-1.0, italic=True))
    assert (look.lines, look.align) == (("Bach", "1685"), "right")
    names = _engraved(score)
    assert names["Bach"][1:] == (round(2.2 * 2**0.5, 2), True, False)
    assert names["1685"][1:] == (round(2.2 / 2 ** (1 / 6), 2), False, True)
    apart = xml.replace(b"\n1685", b"1685")  # no line begins there: another program's words
    alone = read_musicxml(apart).header_look("composer")
    assert (alone.lines, alone.line_looks) == ((), ())


def test_a_name_printed_on_two_lines_keeps_them():
    composer = _line(0.0, 13.0, lines=("Bach", '"1685"'), align="center")
    score = _read(HEADER | {"composer": 'Bach "1685"'}, {"composer": composer})
    text = write_score(score)
    assert r'\center-column { "Bach" "\"1685\"" }' in text
    look = parse(text).score.header_look("composer")
    assert (look.lines, look.align) == (("Bach", '"1685"'), "center")
    names = _engraved(score)
    assert names['"1685"'][0] - names["Bach"][0] == pytest.approx(3.5)
    assert names["Bach"][0] == pytest.approx(13.0, abs=0.1)


def test_a_text_of_several_lines_in_the_last_row_of_a_heading_is_no_name_of_the_piece():
    def row(*lines):
        texts = [(text, side) for text, side in zip(lines, ("left", "right"), strict=True)]
        words = [ElementTree.Element("credit-words", justify=side) for _text, side in texts]
        for element, (text, _side) in zip(words, texts, strict=True):
            element.text = text
            element.set("default-y", "100")
        return {name: found.text for name, found in _piece_and_number(words).items()}

    assert row("Allegro", "Op. 4") == {"piece": "Allegro", "opus": "Op. 4"}
    assert row("Play it slowly\nat first.", "Op. 4") == {}

"""Rests of several bars printed as one: written by the importers, and carried by MusicXML."""

from fractions import Fraction

import pytest

from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.partwise import Bar, Part, Sounding, to_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse

LIMIT = "\\override MultiMeasureRest.expand-limit = #1 "


def _score(music: str):
    return parse(f'\\version "2.24.0"\n{music}').score


def _through_musicxml(music: str, change=lambda xml: xml):
    return read_musicxml(change(write_musicxml(_score(music))).encode())


def test_a_long_rest_is_written_as_one_and_read_back():
    score = _score("{ \\compressEmptyMeasures c'1 R1*12 d'1 \\time 3/4 R2.*4 e'2. R2. R2. }")
    text = write_score(score)
    assert text.count("\\compressEmptyMeasures") == 1
    assert "R1*12 |" in text
    assert "R2.*4 |" in text
    assert "\\partial" not in text  # its bars are whole ones
    again = parse(text).score
    assert again.joined == score.joined == ((1, 12), (14, 4))
    assert [bar.start for bar in again.bars] == [bar.start for bar in score.bars]


def test_a_score_without_long_rests_does_not_ask_for_them():
    assert "compress" not in write_score(_score("{ c'1 R1 R1 }"))


def test_every_staff_writes_the_same_long_rest():
    music = "<< \\new Staff { \\compressEmptyMeasures c'1 R1*8 } \\new Staff { c'1 R1*8 } >>"
    text = write_score(_score(music))
    assert text.count("R1*8 |") == 2
    assert parse(text).score.joined == ((1, 8),)


def test_a_voice_with_nothing_to_say_beside_a_long_rest_is_one_spacer_as_long():
    """The bars are drawn as one: a spacer to each of them would have no place to stand in."""
    rests = "\\time 3/4 \\compressMMRests R2.*3 | g'2. | R2."
    music = f"{{ << {{ {rests} }} \\\\ {{ s1*9/4 | c'2. | s2. }} >> }}"
    score = _through_musicxml(music)
    text = write_score(score)
    assert "s1*9/4" in text and text.count("R2.*3") == 1
    again = parse(text).score
    assert again.joined == score.joined == ((0, 3),)


def test_the_thick_bar_of_a_few_bars_is_asked_for_and_taken_back():
    back = "\\revert MultiMeasureRest.expand-limit "
    music = f"\\compressEmptyMeasures {LIMIT} R1*2 c'1 R1*3 {back} R1*2"
    score = _score(f"{{ {music} }}")
    text = write_score(score)
    assert text.count(LIMIT.strip()) == 1
    assert text.index(LIMIT.strip()) < text.index("R1*2") < text.index("\\revert Multi")
    limits = [
        [event.place("MultiMeasureRest.expand-limit") for event in each.events()]
        for each in (score, parse(text).score)
    ]
    assert limits[0] == limits[1]
    assert limits[0][0] == (1.0,) and limits[0][-1] == ()


def test_long_rests_go_through_musicxml():
    music = "{ \\compressEmptyMeasures c'1 R1*12 d'1 R1*4 }"
    assert "<multiple-rest>12</multiple-rest>" in write_musicxml(_score(music))
    assert _through_musicxml(music).joined == ((1, 12), (14, 4))


def test_a_rest_of_musicxml_is_a_thick_bar_unless_it_asks_for_the_signs():
    music = "{ \\compressEmptyMeasures c'1 R1*4 }"
    signs = '<multiple-rest use-symbols="yes">'
    plain = _through_musicxml(music)
    old = _through_musicxml(music, lambda xml: xml.replace("<multiple-rest>", signs))
    assert LIMIT in write_score(plain)
    assert LIMIT not in write_score(old)
    assert plain.joined == old.joined == ((1, 4),)


@pytest.mark.parametrize(
    "music",
    [
        "<< \\new Staff { R1*4 } \\new Staff { R1*2 c'1 R1 } >>",  # another part plays there
        "{ R1*2 \\key d \\major R1*2 }",
        "{ R1*2 \\time 2/2 R1*2 }",
        "{ R1*2 \\clef bass R1*2 }",
        '{ R1*2 \\bar "||" R1*2 }',
        "{ R1*2 \\tempo 4 = 90 R1*2 }",
        "{ R1*3 }",  # it says more bars than there are
    ],
)
def test_a_rest_with_anything_inside_it_stays_as_it_is_written(music):
    def asked(xml: str) -> str:
        where = xml.index("</attributes>")
        rest = "<measure-style><multiple-rest>4</multiple-rest></measure-style>"
        return xml[:where] + rest + xml[where:]

    assert _through_musicxml(music, asked).joined == ()


def test_a_rest_is_not_joined_over_the_end_of_a_line():
    def broken(xml: str) -> str:
        third = xml.index(">", xml.index('<measure number="3"')) + 1
        return xml[:third] + '<print new-system="yes"/>' + xml[third:]

    music = "{ \\compressEmptyMeasures R1*4 c'1 }"
    assert _through_musicxml(music).joined == ((0, 4),)
    assert _through_musicxml(music, broken).joined == ()


def test_a_rest_of_one_bar_joins_nothing():
    xml = _through_musicxml(
        "{ \\compressEmptyMeasures c'1 R1*2 }",
        lambda xml: xml.replace("<multiple-rest>2<", "<multiple-rest>1<"),
    )
    assert xml.joined == ()


def test_a_part_read_from_a_page_says_which_rests_print_as_one():
    def rest() -> Bar:
        return Bar({"1": [Sounding(length=Fraction(1), whole_bar=True)]})

    bars = [rest() for _ in range(6)]
    bars[0].time = (4, 4, "")
    bars[0].rested, bars[3].rested = (3, False), (2, True)
    score = read_musicxml(to_musicxml([Part(bars=bars)], {}))
    assert score.joined == ((0, 3), (3, 2))
    limits = [event.place("MultiMeasureRest.expand-limit") for event in score.events()]
    assert limits == [(1.0,), (), (), (), (), ()]

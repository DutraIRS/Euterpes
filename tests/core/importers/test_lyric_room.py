"""The room a page leaves between low notes and the words sung under them."""

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Text
from euterpes.core.importers.lyric_room import _fitted, with_lyric_room
from euterpes.core.lilypond import parse
from euterpes.core.model import LyricLook

LINE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details "
    r"= #'((Y-offset . {at})) "
)
SONG = (
    r"<< \new Staff { \new Voice = v { \time 4/4 "
    + LINE.format(at=10)
    + r"g'2 a' | \break "
    + LINE.format(at=30)
    + r"g'2 g | \break "
    + LINE.format(at=50)
    + r"a'2 e } } \new Lyrics \lyricsto v { one two three four five six } >>"
)
WIDTH = 60.0


def _heights(score):
    """How far under the middle of its staff the words of each line of music are engraved."""
    layout = layout_score(score, LayoutOptions(width=WIDTH, title=False))
    words = {"one", "two", "three", "four", "five", "six"}
    return [
        next(i.y for i in system.items if isinstance(i, Text) and i.text in words)
        - system.staff_tops[0]
        - 2.0
        for system in layout.systems
    ]


def _read(heights, song=SONG):
    """The song read from a page that has the words of its lines of music so low."""
    score = parse(song).score
    sung = {
        event.id: heights[number]
        for event in score.staves[0].voices[0].events
        for number, place in enumerate(score.system_places)
        if place.position <= event.onset < place.position + 1
    }
    return with_lyric_room(score, score, sung, WIDTH)


def test_words_keep_the_room_from_low_notes_that_the_page_shows():
    usual = _heights(parse(SONG).score)
    assert usual[0] == 5.5 and usual[1] > 6.5 and usual[2] > usual[1]
    lower = [5.5, usual[1] + 0.7, usual[2] + 0.7]
    read = _read(lower)
    assert read.lyric_look == LyricLook(room=1.2)
    assert _heights(read) == pytest.approx(lower, abs=0.05)


def test_words_where_lilypond_sets_them_ask_for_nothing():
    usual = _heights(parse(SONG).score)
    assert _read(usual).lyric_look == LyricLook()
    assert _read([5.5, 5.5, 5.5]).lyric_look == LyricLook(), "nothing pushes them"


def test_one_line_of_words_out_of_its_place_does_not_move_the_others():
    usual = _heights(parse(SONG).score)
    assert _read([usual[0] + 1.6, usual[1], usual[2]]).lyric_look == LyricLook()
    slightly = [usual[0], usual[1] + 0.1, usual[2]]
    assert _read(slightly).lyric_look == LyricLook(), "no more than the page is measured by"


def test_lines_of_words_that_stand_as_usual_over_low_notes_say_there_is_no_more_room():
    song = SONG.replace("g'2 g ", "g'2 d' ").replace("a'2 e ", "a'2 d' ")
    usual = _heights(parse(song).score)
    assert usual == [5.5, 5.5, 5.5]
    assert _read([5.7, 5.5, 5.5], song).lyric_look == LyricLook()


OVER = (
    r"<< \new Staff { \new Voice = v { \time 4/4 "
    + LINE.format(at="10) (alignment-distances . (10)")
    + r"g'2 g' | \break "
    + LINE.format(at="30) (alignment-distances . (10)")
    + r"g'2 g' | \break "
    + LINE.format(at="50) (alignment-distances . (14)")
    + r"g'2 g' } } \new Lyrics \lyricsto v { one two three four five six } "
    r"\new Staff { d''2 d'' | b'' b'' | d'' d'' } >>"
)
"""The staff under the song is near its first two lines, and has high notes in the second."""


def test_words_stand_as_near_the_next_staff_as_the_page_has_them():
    usual = _heights(parse(OVER).score)
    assert usual == pytest.approx([5.5, 4.47, 5.5], abs=0.05)
    assert _read(usual, OVER).lyric_look == LyricLook()
    read = _read([5.5, 5.2, 5.5], OVER)
    assert read.lyric_look == LyricLook(next_room=0.7)
    assert _heights(read) == pytest.approx([5.5, 5.2, 5.5], abs=0.1)


def test_words_that_their_own_low_notes_hold_say_nothing_of_the_next_staff():
    song = OVER.replace("14", "8").replace("g'2 g' }", "c'2 c' }")
    usual = _heights(parse(song).score)
    assert usual[2] == pytest.approx(5.83, abs=0.05)
    assert _read([5.5, 5.2, usual[2] - 0.05], song).lyric_look == LyricLook(next_room=0.7)
    assert _read([5.5, 5.5, usual[2] - 0.05], song).lyric_look == LyricLook(next_room=0.4)


def test_words_out_of_their_place_do_not_change_the_room_to_the_next_staff():
    among_the_notes = OVER.replace("b''", "e'''")
    assert _read([5.5, 5.5, 5.5], among_the_notes).lyric_look == LyricLook()
    usual = _heights(parse(OVER).score)
    assert _read([usual[0], usual[1] + 0.1, usual[2]], OVER).lyric_look == LyricLook()
    lower = [usual[0], usual[1], usual[2] + 1.5]
    assert _read(lower, OVER).lyric_look.next_room == 1.5, "no staff is near these"
    single = parse(SONG).score
    assert with_lyric_room(single, single, {}, WIDTH).lyric_look == LyricLook()


def test_lines_of_words_that_nothing_pushes_say_nothing_of_the_room():
    """Each line is how low it is printed, and how low it is with no room at all."""
    unmoved, pushed = [(5.52, 3.9)] * 4, (7.2, 6.0)
    assert _fitted(LyricLook(), [*unmoved, pushed]) == 1.2
    assert _fitted(LyricLook(), [*unmoved, pushed, pushed, (12.0, 4.0)]) == 1.2

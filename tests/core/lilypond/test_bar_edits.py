"""Whole bars copied, taken out and moved, as text edits."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.bar_edits import (
    clear_bars,
    delete_bars,
    duplicate_bars,
    insert_bar,
    move_bars,
)
from euterpes.core.lilypond.note_edits import EditError


def _pitches(text):
    return [
        "+".join(n.pitch.name() for n in e.notes) if e.notes else "r"
        for e in parse(text).score.events()
    ]


def _bars_add_up(text):
    score = parse(text).score
    for staff in score.staves:
        for voice in staff.voices:
            for bar in score.bars:
                inside = sum(e.length for e in voice.events if bar.start <= e.onset < bar.end)
                assert inside in (0, bar.end - bar.start)


def test_a_bar_is_written_again_after_itself_and_sounds_the_same():
    text = r"\relative c'' { \time 3/4 d4 g, g | a2. | b4 c d }"
    done = duplicate_bars(parse(text), 0, 0).apply(text)
    assert _pitches(done) == ["D5", "G4", "G4", "D5", "G4", "G4", "A4", "B4", "C5", "D5"]
    assert len(parse(done).score.bars) == 4
    _bars_add_up(done)


def test_bars_are_duplicated_in_every_staff_at_once():
    text = (
        r"\new PianoStaff << \new Staff \relative c' { c4 d e f | g1 }"
        r" \new Staff \relative c { \clef bass c1 | g1 } >>"
    )
    done = duplicate_bars(parse(text), 0, 0).apply(text)
    treble = ["C4", "D4", "E4", "F4", "C4", "D4", "E4", "F4", "G4"]
    assert _pitches(done) == [*treble, "C3", "C3", "G2"]
    _bars_add_up(done)


def test_a_bar_copied_on_one_staff_leaves_a_rest_at_the_end_of_the_other():
    text = r"<< \new Staff { c'1 | d'1 } \new Staff { e1 | f1 } >>"
    done = duplicate_bars(parse(text), 0, 0, 0).apply(text)
    assert _pitches(done) == ["C4", "C4", "D4", "E3", "F3", "r"]


def test_several_bars_are_copied_in_order():
    text = r"\relative c' { c1 | d1 | e1 }"
    done = duplicate_bars(parse(text), 0, 1).apply(text)
    assert _pitches(done) == ["C4", "D4", "C4", "D4", "E4"]
    _bars_add_up(done)


def test_bars_are_deleted_and_the_notes_after_keep_their_octaves():
    text = r"\relative c' { c4 d e f | c''1 | g,,1 }"
    done = delete_bars(parse(text), 1, 1).apply(text)
    assert _pitches(done) == ["C4", "D4", "E4", "F4", "G3"]
    assert len(parse(done).score.bars) == 2


def test_a_length_the_next_note_took_from_a_deleted_one_is_written_out():
    text = r"{ c'1 | d'2 e' | f' g' }"
    done = delete_bars(parse(text), 1, 1).apply(text)
    assert _pitches(done) == ["C4", "F4", "G4"]
    assert "f'2" in done


def test_the_last_bars_are_kept():
    text = r"{ c'1 | d'1 }"
    with pytest.raises(EditError):
        delete_bars(parse(text), 0, 1)


def test_a_bar_moves_later_and_earlier_and_every_note_keeps_its_pitch():
    text = r"\relative c' { c4 d e f | g'1 | a,,1 }"
    later = move_bars(parse(text), 0, 0, 1).apply(text)
    assert _pitches(later) == ["G5", "C4", "D4", "E4", "F4", "A3"]
    back = move_bars(parse(later), 1, 1, 0).apply(later)
    assert _pitches(back) == _pitches(text)
    _bars_add_up(back)


def test_bars_move_several_places_at_once():
    text = r"\relative c' { c1 | d1 | e1 | f1 }"
    done = move_bars(parse(text), 0, 0, 3).apply(text)
    assert _pitches(done) == ["D4", "E4", "F4", "C4"]
    pair = move_bars(parse(text), 2, 3, 0).apply(text)
    assert _pitches(pair) == ["E4", "F4", "C4", "D4"]


def test_bars_move_in_every_staff_and_not_past_the_ends():
    text = (
        r"\new PianoStaff << \new Staff \relative c' { c1 | d1 }"
        r" \new Staff \relative c { \clef bass e1 | f1 } >>"
    )
    moved = move_bars(parse(text), 1, 1, 0).apply(text)
    assert _pitches(moved) == ["D4", "C4", "F3", "E3"]
    for place in (-1, 2):
        with pytest.raises(EditError):
            move_bars(parse(text), 1, 1, place)


def test_a_bar_in_two_voices_is_copied_whole():
    text = r"{ << { c''2 d'' } \\ { e'1 } >> | f'1 }"
    done = duplicate_bars(parse(text), 0, 0).apply(text)
    assert sorted(_pitches(done)) == sorted(["C5", "D5", "E4", "C5", "D5", "E4", "F4"])
    assert len(parse(done).score.bars) == 3


def test_a_bar_that_cannot_be_cut_out_of_the_text_is_refused():
    text = r"{ c'1 | R1*2 | d'1 }"  # one rest written for two bars: neither can go alone
    with pytest.raises(EditError):
        delete_bars(parse(text), 1, 1)


SONG = r"{ c'4 d' e' f' | g'2 a' | b'1 | } \addlyrics { one two three four five six seven }"
FIRST, SECOND, THIRD = ["one", "two", "three", "four"], ["five", "six"], ["seven"]


def _sung(text):
    return [s.text for event in parse(text).score.events() for s in event.lyrics]


@pytest.mark.parametrize(
    ("make", "arguments", "words"),
    [
        (delete_bars, (0, 0), SECOND + THIRD),
        (delete_bars, (1, 1), FIRST + THIRD),
        (clear_bars, (0, 0), SECOND + THIRD),
        (duplicate_bars, (0, 0), FIRST + FIRST + SECOND + THIRD),
        (duplicate_bars, (1, 2), FIRST + SECOND + THIRD + SECOND + THIRD),
        (move_bars, (0, 0, 1), SECOND + FIRST + THIRD),
        (move_bars, (2, 2, 0), THIRD + FIRST + SECOND),
        (insert_bar, (1,), FIRST + SECOND + THIRD),
    ],
    ids=[
        "delete first",
        "delete second",
        "clear",
        "copy",
        "copy two",
        "move",
        "to start",
        "insert",
    ],
)
def test_the_words_stay_with_their_notes(make, arguments, words):
    assert _sung(SONG) == FIRST + SECOND + THIRD
    done = make(parse(SONG), *arguments).apply(SONG)
    assert _sung(done) == words


def test_words_taken_out_with_their_bar_leave_the_rest_of_the_lyrics_as_written():
    text = (
        "{ c'2 d' | e' f' | g'1 | }\n"
        "\\addlyrics {\n  % verse\n  Ky -- ri -- % bar one\n  e e -- % bar two\n  lei\n}\n"
    )
    done = delete_bars(parse(text), 1, 1).apply(text)
    assert done == (
        "{ c'2 d' | g'1 | }\n\\addlyrics {\n  % verse\n  Ky -- ri -- % bar one\n % bar two\n"
        "  lei\n}\n"
    )
    assert _sung(done) == ["Ky", "ri", "lei"]


def test_words_of_one_staff_alone_move_with_its_bars():
    text = (
        r"<< \new Staff { c''1 | d''1 | } \addlyrics { high up }"
        r" \new Staff { c'1 | d'1 | } \addlyrics { low down } >>"
    )
    done = delete_bars(parse(text), 0, 0).apply(text)
    assert _sung(done) == ["up", "down"]
    one = clear_bars(parse(text), 0, 0, 1).apply(text)
    assert _sung(one) == ["high", "up", "down"]

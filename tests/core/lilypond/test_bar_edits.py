"""Bar tools (A6): duplicate and delete whole bars in every voice, as text edits."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import EditError, delete_bars, duplicate_bars, move_bars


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


def test_bars_are_deleted_and_the_notes_after_keep_their_octaves():
    text = r"\relative c' { c4 d e f | c''1 | g,,1 }"
    done = delete_bars(parse(text), 1, 1).apply(text)
    assert _pitches(done) == ["C4", "D4", "E4", "F4", "G3"]
    assert len(parse(done).score.bars) == 2


def test_the_last_bars_are_kept():
    text = r"{ c'1 | d'1 }"
    with pytest.raises(EditError):
        delete_bars(parse(text), 0, 1)


def test_a_bar_moves_later_and_earlier_and_every_note_keeps_its_pitch():
    text = r"\relative c' { c4 d e f | g'1 | a,,1 }"
    later = move_bars(parse(text), 0, 0, 1).apply(text)
    assert _pitches(later) == ["G5", "C4", "D4", "E4", "F4", "A3"]
    back = move_bars(parse(later), 1, 1, -1).apply(later)
    assert _pitches(back) == _pitches(text)
    _bars_add_up(back)


def test_bars_move_in_every_staff_and_not_past_the_ends():
    text = (
        r"\new PianoStaff << \new Staff \relative c' { c1 | d1 }"
        r" \new Staff \relative c { \clef bass e1 | f1 } >>"
    )
    moved = move_bars(parse(text), 1, 1, -1).apply(text)
    assert _pitches(moved) == ["D4", "C4", "F3", "E3"]
    with pytest.raises(EditError):
        move_bars(parse(text), 0, 0, -1)
    with pytest.raises(EditError):
        move_bars(parse(text), 1, 1, 1)

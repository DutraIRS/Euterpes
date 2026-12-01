"""Moving a note to another beat of its voice (A19): it replaces what is there, leaves a rest."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import EditError, move_in_time


def _events(text):
    return list(parse(text).score.events())


def _move(text, index, target):
    events = _events(text)
    return move_in_time(parse(text), events[index].id, events[target].id).apply(text)


def _pitches(text):
    return ["+".join(n.pitch.name() for n in e.notes) if e.notes else "r" for e in _events(text)]


def _bars_add_up(text):
    score = parse(text).score
    for staff in score.staves:
        for voice in staff.voices:
            for bar in score.bars:
                inside = sum(e.length for e in voice.events if bar.start <= e.onset < bar.end)
                assert inside in (0, bar.end - bar.start), f"bar {bar.number} does not add up"


def test_a_note_moves_one_beat_right_and_its_old_place_becomes_a_rest():
    text = r"\relative c'' { \time 3/4 d4 g, g | a2. }"
    moved = _move(text, 0, 1)
    assert _pitches(moved) == ["r", "D5", "G4", "A4"]
    _bars_add_up(moved)


def test_a_note_moves_one_beat_left_onto_a_rest():
    text = r"\relative c' { \time 4/4 c4 r e f | g1 }"
    moved = _move(text, 2, 1)
    assert _pitches(moved) == ["C4", "E4", "r", "F4", "G4"]
    _bars_add_up(moved)


def test_a_chord_moves_whole_and_the_notes_after_keep_their_octaves():
    text = r"\relative c' { c4 <e g> c'' d | c,1 }"
    moved = _move(text, 1, 3)
    assert _pitches(moved) == ["C4", "r", "C6", "E4+G4", "C5"]
    _bars_add_up(moved)


@pytest.mark.parametrize(
    ("text", "index", "target"),
    [
        (r"\relative c' { c4 d2 e4 }", 0, 1),  # lengths differ
        (r"<< \new Staff { c'4 d' } \new Staff { e'4 f' } >>", 0, 3),  # another staff
        (r"{ c'4 d' }", 0, 0),  # the same note
    ],
)
def test_a_move_that_would_not_add_up_is_refused(text, index, target):
    with pytest.raises(EditError):
        _move(text, index, target)


def test_a_note_moves_in_time_and_pitch_at_once():
    text = r"\relative c' { \key g \major c4 r e g | c,1 }"
    events = _events(text)
    moved = move_in_time(parse(text), events[0].id, events[1].id, 3, 0).apply(text)
    assert _pitches(moved) == ["r", "F#4", "E4", "G4", "C4"]


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        (2, ["r", "r", "C4", "D4", "G4"]),
        (1, ["r", "C4", "D4", "r", "G4"]),  # onto itself, a beat later
    ],
)
def test_a_run_of_notes_moves_together(target, expected):
    text = r"\relative c' { c4 d r r | g1 }"
    events = _events(text)
    block = [events[0].id, events[1].id]
    moved = move_in_time(parse(text), events[0].id, events[target].id, block=block).apply(text)
    assert _pitches(moved) == expected
    _bars_add_up(moved)


def test_notes_apart_from_each_other_do_not_move_together():
    text = r"{ c'4 d' e' r }"
    events = _events(text)
    block = [events[0].id, events[2].id]
    with pytest.raises(EditError):
        move_in_time(parse(text), events[0].id, events[1].id, block=block)

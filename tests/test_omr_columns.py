"""A bar that does not come out whole is timed by those of its voices that do."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

import pytest

from euterpes.core.reading.notes import Chord, Head
from euterpes.core.reading.page import Box, Glyph
from euterpes.omr_columns import Loose, Voices, by_columns
from euterpes.omr_timing import TimedChord

SPACE = 20.0
HALF, QUARTER, EIGHTH, SIXTEENTH = 1, 2, 3, 4
UP, DOWN = 1, -1
TRIPLET = (3, 2)
WHOLE_BAR = Fraction(1)


def _chord(x: float, value: int, stem: int = UP, *, staff: int = 0, **more) -> Chord:
    """A note whose head's left edge is at a column."""
    head = Glyph("noteheads.s2", Box(x, 0.0, x + 24, 20.0), x, 10.0, 20.0, "")
    return Chord(x, staff, (Head(head, 0),), None, value, more.pop("dots", 0), stem, **more)


def _rest(x: float, value: int, *, staff: int = 0, **more) -> Chord:
    sign = Glyph("rests", Box(x, 0.0, x + 20, 20.0), x, 10.0, 20.0, "")
    return Chord(x, staff, (), sign, value, more.pop("dots", 0), 0, **more)


def _place(chord: Chord) -> tuple[tuple[int, int], ...]:
    return ((round(chord.x), chord.staff),)


def _filled(*chords: Chord, staff: int = 1, unseen: Sequence[float] = ()) -> Voices:
    """A voice that fills its bar, its chords one after another."""
    now, voice = Fraction(0), []
    for chord in chords:
        voice.append(
            TimedChord(_place(chord), now, chord.length, chord, seen=chord.x not in unseen)
        )
        now += chord.length
    return ((staff, tuple(voice)),)


def _loose(*chords: Chord, voice: int = 7, tuplet: int = -1, seen: bool = True) -> list[Loose]:
    return [Loose(chord, voice, _place(chord), tuplet, seen) for chord in chords]


def _begin(
    sure: Sequence[Voices], loose: Sequence[Loose], staff: int = 0, length: Fraction = WHOLE_BAR
) -> dict[int, str]:
    """When each chord of a staff begins, and for how long it sounds, by its column."""
    bar = by_columns(sure, loose, length, SPACE)
    assert bar is not None
    return {
        round(each.chord.x): f"{each.onset} {each.length}"
        for on, voice in bar.voices
        for each in voice
        if on == staff
    }


CROTCHETS = _filled(*(_chord(x, QUARTER) for x in (100, 200, 300, 400)))


def test_what_stands_in_a_column_begins_with_it():
    """The second crotchet was not read: what comes after it is not early for that."""
    loose = _loose(*(_chord(x, QUARTER) for x in (100, 302, 400)))
    assert _begin([CROTCHETS], loose) == {100: "0 1/4", 302: "1/2 1/4", 400: "3/4 1/4"}


def test_a_bar_with_no_voice_that_fills_it_is_not_timed():
    assert by_columns([], _loose(_chord(100, QUARTER)), WHOLE_BAR, SPACE) is None


def test_a_note_between_two_columns_goes_on_from_the_one_it_shares_a_beam_with():
    """Whatever voice homr read it in; and a beam passes over the rests of its voice."""
    first, last = _chord(200, EIGHTH, group=3), _chord(250, EIGHTH, group=3)
    assert _begin([CROTCHETS], [*_loose(first), *_loose(last, voice=8)])[250] == "3/8 1/8"
    beam = [
        _chord(200, SIXTEENTH, group=3),
        _rest(225, SIXTEENTH),
        _chord(250, SIXTEENTH, group=3),
    ]
    assert _begin([CROTCHETS], _loose(*beam))[250] == "3/8 1/16"


def test_a_note_under_no_beam_goes_on_from_the_last_of_its_staff_with_its_stem_that_way():
    one, other = _chord(200, EIGHTH, DOWN, dots=1), _chord(200, EIGHTH, UP)
    note = _chord(260, SIXTEENTH, DOWN)
    begun = _begin([CROTCHETS], [*_loose(one), *_loose(other, voice=8), *_loose(note, voice=8)])
    assert begun[260] == "7/16 1/16"


def test_a_rest_goes_on_from_what_was_read_before_it_in_its_voice():
    voice = _loose(_chord(200, EIGHTH), _rest(240, EIGHTH))
    assert _begin([CROTCHETS], voice)[240] == "3/8 1/8"


def test_a_note_that_goes_on_from_none_leads_to_the_next_column():
    assert _begin([CROTCHETS], _loose(_chord(270, SIXTEENTH)))[270] == "7/16 1/16"


def test_a_note_does_not_go_on_from_one_that_sounds_past_the_next_column():
    voice = _loose(_chord(200, HALF), _chord(270, EIGHTH))
    assert _begin([CROTCHETS], voice)[270] == "3/8 1/8"


def test_a_note_sounds_no_longer_than_the_bar():
    assert _begin([CROTCHETS], _loose(_chord(400, HALF))) == {400: "3/4 1/4"}


def test_a_note_moved_aside_in_a_column_begins_with_it_where_nothing_else_tells():
    """A quarter that leads to no column: there is no room for it before the next one."""
    assert _begin([CROTCHETS], _loose(_chord(225, QUARTER)))[225] == "1/4 1/4"
    assert _begin([CROTCHETS], _loose(_chord(250, QUARTER)))[250] == "3/8 1/4"


def test_a_note_that_goes_on_to_the_column_it_is_moved_aside_in_begins_with_it():
    """Left of the column, as another voice's note stands: not before it."""
    loose = _loose(_chord(200, QUARTER, DOWN), _chord(280, SIXTEENTH, DOWN))
    assert _begin([CROTCHETS], loose)[280] == "1/2 1/16"


def test_the_notes_of_a_whole_tuplet_go_on_from_each_other():
    """Its second begins a 48th before what all but shares its column."""
    dotted = _filled(_chord(100, QUARTER, dots=1), _chord(300, HALF, dots=0), _chord(400, EIGHTH))
    three = [_chord(x, QUARTER, ratio=TRIPLET) for x in (200, 295, 380)]
    sure = [_filled(_chord(100, QUARTER), _chord(200, HALF), _chord(395, QUARTER)), dotted]
    begun = _begin(sure[:1], _loose(*three, tuplet=0))
    assert begun == {200: "1/4 1/6", 295: "5/12 1/6", 380: "7/12 1/6"}
    beside = _begin(sure[1:], _loose(_chord(100, QUARTER), *three, tuplet=0))
    assert beside[295] == "5/12 1/6"


def test_a_tuplet_that_would_go_on_past_the_bar_goes_with_the_columns():
    three = [_chord(x, QUARTER, ratio=TRIPLET) for x in (300, 400, 420, 440)]
    begun = _begin([CROTCHETS], _loose(*three, tuplet=0))
    assert all(Fraction(each.split()[0]) < 1 for each in begun.values())


def test_a_note_that_is_nowhere_on_the_page_goes_on_from_its_voice():
    voice = [*_loose(_chord(100, QUARTER)), *_loose(_chord(300, QUARTER), seen=False)]
    assert _begin([CROTCHETS], voice)[300] == "1/4 1/4"


def test_a_bars_rest_begins_with_the_bar_wherever_it_stands():
    """homr reads that of a bar of three crotchets as a dotted half, too."""
    sure = [_filled(*(_chord(x, QUARTER) for x in (100, 200, 300)))]
    three = Fraction(3, 4)
    assert _begin(sure, _loose(_rest(210, HALF, dots=1)), length=three) == {210: "0 3/4"}
    assert _begin(sure, _loose(_rest(210, 0)), length=three) == {210: "0 3/4"}


def test_a_bars_rest_tells_nothing_of_when_a_column_begins():
    empty = _filled(_rest(270, 0), staff=2)
    assert _begin([CROTCHETS, empty], _loose(_chord(270, EIGHTH)))[270] == "3/8 1/8"


def test_a_note_that_is_nowhere_on_the_page_tells_nothing_of_its_column():
    own = _filled(*(_chord(x, QUARTER) for x in (100, 200, 270, 400)), unseen=[270])
    assert _begin([own], _loose(_chord(270, EIGHTH, DOWN)))[270] == "5/8 1/8"


@pytest.mark.parametrize("first", [0, 1])
def test_of_voices_that_do_not_agree_those_that_most_bear_out_are_taken(first: int):
    """One staff fills its bar by a note misread; the two others say so."""
    wrong = _filled(_chord(100, QUARTER), _chord(200, HALF), _chord(300, QUARTER), staff=0)
    lower = _filled(*(_chord(x, QUARTER, staff=2) for x in (100, 200, 300, 400)), staff=2)
    sure = [CROTCHETS, lower]
    sure.insert(first, wrong)
    assert _begin(sure, []) == {100: "0 1/4", 200: "1/4 1/2", 300: "1/2 1/4"}


def test_a_tuplets_note_that_all_but_shares_a_column_does_not_go_against_it():
    dotted = _filled(_chord(100, QUARTER, dots=1), _chord(300, HALF), _chord(450, EIGHTH), staff=1)
    three = [_chord(x, QUARTER, ratio=TRIPLET) for x in (200, 295, 380)]
    own = _filled(_chord(100, QUARTER), *three, _chord(420, QUARTER), staff=0)
    assert _begin([dotted, own], [])[295] == "5/12 1/6"
    assert _begin([dotted, own], [], staff=1)[300] == "3/8 1/2"


def test_a_note_seen_nowhere_does_not_set_its_voice_against_the_others():
    own = _filled(*(_chord(x, QUARTER) for x in (100, 200, 210, 400)), staff=0, unseen=[210])
    wrong = _filled(_chord(100, QUARTER), _chord(200, HALF), _chord(300, QUARTER), staff=2)
    begun = _begin([wrong, own, CROTCHETS], [])
    assert begun == {100: "0 1/4", 200: "1/4 1/4", 210: "1/2 1/4", 400: "3/4 1/4"}
    assert _begin([wrong, own, CROTCHETS], [], staff=2)[300] == "1/2 1/4"


def test_a_voice_that_is_not_taken_is_timed_on_its_own_staff_what_is_seen_nowhere_by_its_order():
    """The solver counts the staves of a voice it times by itself from 0."""
    wrong = _filled(
        *(_chord(100, QUARTER), _chord(200, HALF), _chord(310, EIGHTH), _chord(400, EIGHTH)),
        staff=2,
        unseen=[310],
    )
    lower = _filled(*(_chord(x, QUARTER) for x in (100, 200, 300, 400)), staff=0)
    late = _filled(_chord(100, HALF), _chord(300, QUARTER), _chord(400, QUARTER), staff=3)
    begun = _begin([CROTCHETS, lower, late, wrong], [], staff=2)
    assert begun[200] == "1/4 1/2"
    assert begun[310] == "3/4 1/8"


def test_plain_notes_that_share_a_column_begin_together_however_long_they_are():
    late = _filled(
        *(_chord(100, QUARTER), _rest(170, SIXTEENTH), _chord(200, EIGHTH, dots=1)),
        *(_chord(300, QUARTER), _chord(400, QUARTER)),
        staff=0,
    )
    lower = _filled(*(_chord(x, QUARTER) for x in (100, 200, 300, 400)), staff=2)
    assert _begin([late, CROTCHETS, lower], [])[200] == "1/4 3/16"


def test_a_dot_with_which_a_note_sounds_on_beside_the_next_of_its_voice_is_none():
    loose = _loose(_chord(100, QUARTER, dots=1), _chord(200, QUARTER, dots=1))
    assert _begin([CROTCHETS], loose) == {100: "0 1/4", 200: "1/4 3/8"}
    other = [*loose[:1], *_loose(_chord(200, QUARTER, DOWN))]
    assert _begin([CROTCHETS], other)[100] == "0 3/8"  # another voice's note, by its stem
    short = _loose(_chord(100, HALF, dots=1), _chord(200, QUARTER))
    assert _begin([CROTCHETS], short)[100] == "0 3/4"  # nor would it end there without its dot


def test_a_note_goes_on_from_one_without_its_dot_where_it_cannot_with_it():
    sure = [_filled(_chord(100, HALF), _chord(300, QUARTER, dots=1), _chord(450, EIGHTH))]
    loose = _loose(_chord(300, QUARTER, dots=1), _chord(400, QUARTER))
    assert _begin(sure, loose) == {300: "1/2 1/4", 400: "3/4 1/4"}

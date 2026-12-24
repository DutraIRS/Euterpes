"""Each hairpin of a page written in one voice, where LilyPond ends it."""

from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.importers.hairpins import HAIRPIN_END, Marks, end_where_begun, taken_out
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import EventKind
from euterpes.core.pitch import Pitch

HALF, QUARTER, EIGHTH = Fraction(1, 2), Fraction(1, 4), Fraction(1, 8)


def _note(length, octave=5, **marks):
    return partwise.Sounding(length, (Pitch(0, 0, octave),), **marks)


def _voices(*voices):
    """The voices of a bar read from a page, written as text and read again: their hairpins."""
    notes = {str(number): list(voice) for number, voice in enumerate(voices, 1)}
    data = partwise.to_musicxml([partwise.Part(bars=[partwise.Bar(voices=notes)])], {})
    (staff,) = parse(write_score(read_musicxml(data))).score.staves
    return [
        [
            (
                event.onset,
                "<" if event.hairpin_start == "cresc" else ">" * bool(event.hairpin_start),
            )
            for event in voice.events
            if event.hairpin_start or event.hairpin_end
        ]
        for voice in staff.voices
    ], staff


def test_a_hairpin_that_ends_inside_its_voices_note_is_written_on_spacers():
    top = [_note(QUARTER), _note(QUARTER, hairpin="stop"), _note(HALF)]
    low = [_note(HALF, 4, hairpin="diminuendo", dynamic="f"), _note(HALF, 4)]
    found, staff = _voices(top, low)
    assert found == [[], [], [(0, ">"), (QUARTER, "")]]
    spacers = staff.voices[2].events
    assert {event.kind for event in spacers} == {EventKind.SKIP}
    assert [event.dynamic for event in spacers if event.dynamic] == ["f"], "it is on one line"
    assert not any(event.dynamic for event in staff.voices[1].events)


def test_an_end_goes_to_the_note_its_own_voice_has_there():
    top = [_note(QUARTER), _note(QUARTER, hairpin="stop"), _note(HALF)]
    low = [_note(QUARTER, 4, hairpin="crescendo"), _note(QUARTER, 4), _note(HALF, 4)]
    found, _staff = _voices(top, low)
    assert found == [[], [(0, "<"), (QUARTER, "")]]


def test_each_of_two_voices_keeps_its_hairpin():
    marks = [{"hairpin": "crescendo"}, {"hairpin": "stop"}, {}]
    voice = [(QUARTER, marks[0]), (QUARTER, marks[1]), (HALF, marks[2])]
    found, _staff = _voices(
        [_note(length, 5, **each) for length, each in voice],
        [_note(length, 4, **each) for length, each in voice],
    )
    assert found == [[(0, "<"), (QUARTER, "")]] * 2


def _lane(*marks):
    (staff,) = parse(r"{ c'4 c' c' c' }").score.staves
    return [replace(e, **each) for e, each in zip(staff.voices[0].events, marks, strict=False)]


def test_an_end_with_no_hairpin_open_anywhere_stays_where_it_is():
    lanes = {"1": _lane({}, {"hairpin_end": True}), "2": _lane({}, {}, {"hairpin_start": "dim"})}
    spacers = []
    end_where_begun(lanes, spacers)
    assert lanes["1"][1].hairpin_end and not spacers
    lanes = {
        "1": _lane({"hairpin_start": "dim"}, {"hairpin_end": True}, {}),
        "2": _lane({}, {}, {"hairpin_end": True}),
    }
    end_where_begun(lanes, spacers)
    assert not lanes["1"][2].hairpin_end, "one that has ended does not end again"


def test_an_end_leaves_the_note_it_stood_at_and_passes_over_a_grace_note():
    own = _lane({"hairpin_start": "cresc"}, {}, {})
    grace = replace(own[1], grace=True)
    lanes = {"1": [own[0], grace, *own[1:]], "2": _lane({}, {"hairpin_end": True})}
    end_where_begun(lanes, [])
    assert [event.hairpin_end for event in lanes["1"]] == [False, False, True, False]
    assert not any(event.hairpin_end for event in lanes["2"])


def test_an_end_on_a_spacer_goes_to_the_voice_of_the_hairpin():
    lanes = {"1": _lane({"hairpin_start": "cresc"}, {}, {}), "2": []}
    words = Marks(dynamic="p", hairpin_end=True)
    spacers = [(QUARTER, words, "2")]
    end_where_begun(lanes, spacers)
    assert lanes["1"][1].hairpin_end
    assert spacers == [(QUARTER, Marks(dynamic="p"), "2")], "what else it carries stays"
    spacers = [(EIGHTH, HAIRPIN_END, "2")]
    end_where_begun({"1": _lane({"hairpin_start": "cresc"}), "2": []}, spacers)
    assert spacers == [(EIGHTH, HAIRPIN_END, "1")]


@pytest.mark.parametrize(
    ("marks", "found"),
    [
        ([{"hairpin_start": "dim"}, {}], [(0, "dim")]),
        ([{"hairpin_start": "dim"}, {"hairpin_end": True}], []),
        (
            [{"hairpin_start": "dim"}, {"hairpin_end": True, "hairpin_start": "cresc"}],
            [(QUARTER, "cresc")],
        ),
        ([{}, {}], []),
    ],
)
def test_the_last_hairpin_open_is_taken_off_its_note(marks, found):
    lane = _lane(*marks)
    taken = taken_out(lane, 3 * EIGHTH)
    assert [(at, each.hairpin_start) for at, each in taken] == found
    left = [event.hairpin_start for event in lane if event.hairpin_start]
    assert len(left) == sum("hairpin_start" in each for each in marks) - len(found)
    assert [event.hairpin_end for event in lane] == ["hairpin_end" in each for each in marks]

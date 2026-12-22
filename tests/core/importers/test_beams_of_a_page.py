"""Beams read on a page: kept as the page shows them, across bar lines and staves too."""

from fractions import Fraction

import pytest

from euterpes.core.engraving.notation import beamable, score_beams
from euterpes.core.importers import partwise, read_musicxml, write_score
from euterpes.core.importers.beaming import own_beams
from euterpes.core.lilypond import parse
from euterpes.core.model import BeamMark
from euterpes.core.pitch import Pitch

EIGHTH = Fraction(1, 8)


def _note(length=EIGHTH, beam="", staff=1, octave=4, **more):
    return partwise.Sounding(length, (Pitch(0, 0, octave),), beam=beam, staff=staff, **more)


def _score(*bars, staves=1):
    part = partwise.Part(staves=staves, bars=list(bars))
    return read_musicxml(partwise.to_musicxml([part], {}))


def _written(score):
    return write_score(own_beams(score, sure=True))


def _beams(text):
    """How many notes each beam of a source joins, and the staves they stand on."""
    score = parse(text).score
    staff_of = {e.id: s.number for s in score.staves for v in s.voices for e in v.events}
    return [tuple(staff_of[event.id] for event in beam) for beam in score_beams(score)]


def _four_four(*notes):
    return partwise.Bar(voices={"1": list(notes)}, time=(4, 4, ""))


def test_eighths_beamed_as_the_metre_beams_them_need_no_marks():
    four = [_note(beam="begin"), _note(), _note(), _note(beam="end")]
    text = _written(_score(_four_four(*four, *four)))
    assert "[" not in text and "noBeam" not in text


def test_a_note_the_page_shows_with_a_flag_is_kept_out_of_the_beam():
    beamed = [_note(beam="begin"), _note(), _note(), _note(beam="end")]
    flagged = [_note(), _note(beam="begin"), _note(), _note(beam="end")]
    text = _written(_score(_four_four(*beamed, *flagged)))
    assert text.count("\\noBeam") == 1
    assert _beams(text) == [(0,) * 4, (0,) * 3]


def test_a_beam_may_run_on_over_a_bar_line():
    first = _four_four(_note(Fraction(3, 4)), _note(beam="begin"), _note())
    second = partwise.Bar(voices={"1": [_note(), _note(beam="end"), _note(Fraction(3, 4))]})
    assert _beams(_written(_score(first, second))) == [(0,) * 4]


@pytest.mark.parametrize(
    ("marks", "joined"),
    [
        (["begin", "", "", ""], [4]),  # to the quarter that follows
        (["begin", "", "begin", "end"], [2, 2]),  # to the beam that follows
        (["", "", "begin", ""], [2]),
        (["", "begin", "", ""], [3]),
        (["", "", "", "begin"], []),  # nothing is left for it to join
        (["", "end", "begin", "end"], [2]),
    ],
)
def test_a_beam_that_lost_its_first_or_last_note_is_begun_and_ended(marks, joined):
    """As where that note was read in another voice."""
    eighths = [_note(beam=mark) for mark in marks]
    quarters = [_note(Fraction(1, 4)), _note(Fraction(1, 4))]
    score = own_beams(_score(_four_four(*eighths, *quarters)))
    marked = [
        e for e in score.staves[0].voices[0].events if e.beam in (BeamMark.START, BeamMark.END)
    ]
    assert all(beamable(event) for event in marked)
    text = write_score(score)
    assert text.count("[") == text.count("]")
    assert [len(beam) for beam in _beams(text)] == joined


def test_a_beam_with_no_end_does_not_run_on_into_the_next_bar():
    first = _four_four(_note(Fraction(3, 4)), _note(beam="begin"), _note())
    second = _four_four(_note(), _note(), _note(Fraction(3, 4)))
    text = write_score(own_beams(_score(first, second)))
    assert [len(beam) for beam in _beams(text)] == [2, 2]


def _across():
    beam = [_note(beam="begin", staff=2, octave=3), _note(staff=2, octave=3)]
    beam += [_note(octave=5), _note(beam="end", octave=5)]
    rest = [partwise.Sounding(Fraction(1, 2), staff=2)]
    upper = [partwise.Sounding(Fraction(1), (Pitch(0, 0, 6),))]
    return partwise.Bar(voices={"1": upper, "3": [*beam, *rest]}, time=(4, 4, ""))


def test_a_beam_across_two_staves_is_one_voice_that_changes_staff():
    text = _written(_score(_across(), staves=2))
    assert text.count("\\change Staff") == 2
    assert _beams(text) == [(1, 1, 0, 0)]


@pytest.mark.parametrize("signs", [1, 2])
def test_an_octave_sign_is_the_staffs_and_is_written_once(signs):
    """A voice that goes to and fro between two staves finds the sign of each still in force."""
    beam = [_note(beam="begin", staff=2, octave=3), _note(octave=6)]
    beam += [_note(staff=2, octave=3), _note(beam="end", octave=6)]
    rest = [partwise.Sounding(Fraction(1, 2), staff=2)]
    top = [partwise.Sounding(Fraction(1), (Pitch(0, 0, 7),), octave=1)]
    bars = [
        partwise.Bar(voices={"1": list(top), "3": [*beam, *rest]}, time=(4, 4, ""))
        for _bar in range(signs)
    ]
    text = _written(_score(*bars, staves=2))
    score = parse(text).score
    shown = {
        (staff.number, event.ottava)
        for staff in score.staves
        for voice in staff.voices
        for event in voice.events
        if event.notes
    }
    assert shown == {(0, 1), (1, 0)}


def test_a_staff_of_one_line_is_written_as_a_rhythmic_staff():
    bar = _four_four(_note(Fraction(1)))
    bar.rhythms.add(1)
    text = _written(_score(bar))
    assert "\\new RhythmicStaff" in text
    assert [staff.rhythm for staff in parse(text).score.staves] == [True]


def test_a_bar_of_a_page_stays_a_bar_though_its_last_note_is_too_long():
    long = _four_four(_note(Fraction(3, 4)), _note(Fraction(1, 2)))
    score = _score(long, partwise.Bar(voices={"1": [_note(Fraction(1))]}))
    assert [bar.length for bar in score.bars] == [Fraction(5, 4), Fraction(1)]


def test_a_hairpin_of_a_page_ends_in_its_own_voice_though_a_rest_stands_there():
    quarter = Fraction(1, 4)
    top = [_note(quarter, hairpin="diminuendo"), partwise.Sounding(quarter), _note(quarter * 2)]
    low = [_note(quarter, octave=3), _note(quarter, octave=3, hairpin="stop"), _note(quarter * 2)]
    score = _score(partwise.Bar(voices={"1": top, "2": low}, time=(4, 4, "")))
    first = score.staves[0].voices[0].events
    assert [event.onset for event in first if event.hairpin_end] == [quarter]
    others = [e for voice in score.staves[0].voices[1:] for e in voice.events]
    assert not any(event.hairpin_end for event in others)

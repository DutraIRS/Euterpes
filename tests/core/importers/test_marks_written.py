"""Marks read from a page, written as MusicXML, read back and written as LilyPond's text."""

from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.pitch import Pitch

NOTE = partwise.Sounding(Fraction(1, 2), (Pitch(0, 0, 4),))


def _score(*notes):
    bar = partwise.Bar(voices={"1": list(notes)})
    return read_musicxml(partwise.to_musicxml([partwise.Part(bars=[bar])], {}))


def _again(score):
    """The notes of a score after it is written as text and read from it."""
    result = parse(write_score(score))
    assert not [d for d in result.diagnostics if d.severity.value == "error"]
    return [event for event in result.score.events() if event.notes]


def test_a_dynamic_lilypond_has_no_command_for_is_written_by_its_letters():
    text = write_score(_score(replace(NOTE, dynamic="ffz"), NOTE))
    assert r'\markup \dynamic "ffz"' in text


def test_fingers_beyond_one_for_each_head_and_changes_of_finger_go_through():
    fingered = replace(
        NOTE, fingers=((1, True),), more_fingers=(("4", True), ("3-5", False))
    )
    (first, _second) = _again(_score(fingered, NOTE))
    (head,) = first.notes
    assert (head.finger, head.finger_below, head.extra_fingers) == (1, True, ((4, True),))
    assert [(t.text, t.below, t.fingering) for t in first.texts] == [("3-5", False, True)]


def test_the_sostenuto_pedal_goes_through():
    down, up = _again(
        _score(replace(NOTE, pedal="sostenuto down"), replace(NOTE, pedal="sostenuto up"))
    )
    assert down.pedal == ("sostenuto down",) and up.pedal == ("sostenuto up",)


def test_the_marks_of_a_grace_note_are_written_at_it():
    grace = partwise.Sounding(Fraction(1, 8), (Pitch(1, 0, 4),), grace=True, dynamic="f")
    first, second, _last = _again(_score(grace, NOTE, NOTE))
    assert first.grace and first.dynamic == "f" and second.dynamic == ""


def test_a_glissando_goes_through():
    first, _second = _again(_score(replace(NOTE, marks=("glissando",)), NOTE))
    assert "glissando" in first.articulations


@pytest.mark.parametrize("words", ["{ Ah __ men }", "{ Twin -- kle star }"])
def test_the_text_of_beams_by_hand_holds_syllables_as_the_score_does(words):
    # A beam by hand under \autoBeamOff holds one syllable; where each of its notes sings, the
    # text turns automatic beams on before it.
    music = r"\relative c' { \autoBeamOff c8[ d] e4 e2 } \addlyrics " + words
    sung = music if "Ah" in words else music.replace(r"\autoBeamOff c8[ d]", r"c8[ d] \autoBeamOff")
    before = [e for e in parse(sung).score.events() if e.notes]
    after = _again(parse(sung).score)
    assert [[s.text for s in e.lyrics] for e in after] == [
        [s.text for s in e.lyrics] for e in before
    ]

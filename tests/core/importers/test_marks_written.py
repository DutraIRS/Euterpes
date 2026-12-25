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


def test_a_hairpin_of_notes_that_join_a_chord_keeps_its_side():
    joined = parse(r"\new Voice << { e''4 f'' } { c''4^\< d''\! } >>").score
    first = next(event for event in joined.events() if event.notes)
    assert (len(first.notes), first.hairpin_start, first.hairpin_above) == (2, "cresc", True)


@pytest.mark.parametrize(("side", "above"), [("above", True), ("below", False), ("", False)])
@pytest.mark.parametrize("line", ["solid", "dashed"])
def test_a_hairpin_is_on_the_side_it_was_printed_on(side, above, line):
    note = "<note><pitch><step>C</step><octave>5</octave></pitch><duration>1</duration></note>"
    place = f' placement="{side}"' if side else ""
    begun, ended = (
        f'<direction{place}><direction-type><wedge type="{kind}" line-type="{line}"/>'
        "</direction-type></direction>"
        for kind in ("crescendo", "stop")
    )
    xml = (
        '<score-partwise><part id="P1"><measure number="1"><attributes><divisions>1</divisions>'
        f"</attributes>{begun}{note}{note}{ended}{note}{note}</measure></part></score-partwise>"
    )
    first, _second, third, _last = _again(read_musicxml(xml.encode()))
    assert (first.hairpin_start, first.hairpin_above) == ("cresc", above)
    assert third.hairpin_end


def test_fingers_beyond_one_for_each_head_and_changes_of_finger_go_through():
    fingered = replace(NOTE, fingers=((1, True),), more_fingers=(("4", True), ("3-5", False)))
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


@pytest.mark.parametrize("pitches", [(Pitch(5, 0, 4),), (Pitch(3, 0, 4), Pitch(5, 0, 4))])
def test_an_accidental_that_only_reminds_is_written_for_a_note_and_in_a_chord(pitches):
    told = tuple(pitch.step == 5 for pitch in pitches)
    first, second = _again(_score(replace(NOTE, pitches=pitches, reminders=told), NOTE))
    assert tuple(note.forced_accidental for note in first.notes) == told
    assert not second.notes[0].forced_accidental


def test_words_said_while_the_line_of_others_goes_on_begin_no_line():
    """A staff has one line of words at a time: what is said under it is said at a note."""

    def said(words, line="start"):
        return (
            f"<direction><direction-type><words>{words}</words></direction-type><direction-type>"
            f'<dashes type="{line}"/></direction-type></direction>'
        )

    note = "<note><pitch><step>C</step><octave>5</octave></pitch><duration>1</duration></note>"
    end = '<direction><direction-type><dashes type="stop"/></direction-type></direction>'
    music = said("rit.") + note + said("dim.") + note + end + note
    score = read_musicxml(
        (
            '<score-partwise><part-list><score-part id="P1"/></part-list><part id="P1">'
            f'<measure number="1"><attributes><divisions>1</divisions></attributes>{music}'
            "</measure></part></score-partwise>"
        ).encode()
    )
    notes = [event for event in score.events() if event.notes]
    assert [event.text_span for event in notes] == [("start:rit.",), (), ("stop",)]
    assert [[text.text for text in event.texts] for event in notes] == [[], ["dim."], []]


def test_grace_notes_slurred_by_their_command_stay_one_group_with_a_slur_among_them_too():
    for inside in ("d'16 e'16", "d'16( e'16)", "d'16 e'16("):
        source = f"\\appoggiatura {{ {inside} }} f'2" + (")" if inside.endswith("(") else "")
        assert source in write_score(parse(f"\\fixed c' {{ {source} }}").score)

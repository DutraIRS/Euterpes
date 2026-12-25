"""Whose voice a note held over a bar line is: that of the note it is held from."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.core.importers.musicxml import read_musicxml
from euterpes.omr_held import with_voices_held

HALF = "<duration>4</duration><voice>{voice}</voice><type>half</type><staff>{staff}</staff>"


def _bar(*voices: tuple[str, str], staff: int = 1) -> str:
    """A bar of voices of two halves each, by their names; ``~`` after one ties it on, before it
    from the last, and ``(`` and ``)`` are a slur's two ends."""
    out = ""
    for voice, notes in voices:
        out += "<backup><duration>8</duration></backup>" if out else ""
        for note in notes.split():
            marks = "".join(
                f'<{tag} type="{kind}"/>'
                for sign, tag, kind in (
                    (note[0] == "~", "tied", "stop"),
                    (note[-1] == "~", "tied", "start"),
                    (")" in note, "slur", "stop"),
                    ("(" in note, "slur", "start"),
                )
                if sign
            )
            tie = marks.replace("<tied", "<tie") if "tied" in marks else ""
            step, octave = note.strip("~()")
            out += (
                f"<note><pitch><step>{step}</step><octave>{octave}</octave></pitch>"
                f"{HALF.format(voice=voice, staff=staff)}{tie}"
                f"<notations>{marks}</notations></note>"
            )
    return out


def _score(*bars: str) -> ElementTree.Element:
    begins = (
        "<attributes><divisions>2</divisions><staves>2</staves>"
        "<clef number='1'><sign>G</sign><line>2</line></clef>"
        "<clef number='2'><sign>F</sign><line>4</line></clef></attributes>"
    )
    written = "".join(
        f'<measure number="{at}">{"" if at > 1 else begins}{bar}</measure>'
        for at, bar in enumerate(bars, 1)
    )
    return ElementTree.fromstring(
        '<score-partwise><part-list><score-part id="P1"><part-name/></score-part></part-list>'
        f'<part id="P1">{written}</part></score-partwise>'
    )


def _voices(score: ElementTree.Element) -> list[dict[str, str]]:
    """The notes of each voice, bar by bar."""
    return [
        {
            voice: " ".join(
                note.findtext("pitch/step", "") + note.findtext("pitch/octave", "")
                for note in measure.findall("note")
                if note.findtext("voice") == voice
            )
            for voice in sorted({note.findtext("voice", "") for note in measure.findall("note")})
        }
        for measure in score.iter("measure")
    ]


def test_a_note_held_over_the_bar_line_is_of_the_voice_it_is_held_from():
    score = _score(
        _bar(("1", "C5 D5"), ("2", "E4 F4~")),
        _bar(("1", "~F4 G4~"), ("2", "D5 E5")),
        _bar(("1", "C5 D5"), ("2", "E4 F4"), ("3", "~G4 A4")),
    )
    assert with_voices_held(score)
    assert _voices(score)[1:] == [
        {"1": "D5 E5", "2": "F4 G4"},
        {"1": "C5 D5", "2": "G4 A4", "3": "E4 F4"},
    ]


def test_a_tie_goes_before_a_slur_and_a_slur_before_the_name_read():
    tied = _score(_bar(("1", "C5 D5("), ("2", "E4 F4~")), _bar(("1", "~F4 G4"), ("2", "E5) F5")))
    with_voices_held(tied)
    assert _voices(tied)[1] == {"1": "E5 F5", "2": "F4 G4"}
    slurred = _score(_bar(("1", "C5 D5"), ("2", "E4 F4(")), _bar(("1", "G4) G4"), ("2", "E5 F5")))
    with_voices_held(slurred)
    assert _voices(slurred)[1] == {"1": "E5 F5", "2": "G4 G4"}


@pytest.mark.parametrize(
    "second",
    [
        _bar(("1", "D5 E5"), ("2", "~F4 G4")),  # called so already
        _bar(("1", "~F4 G4")) + _bar(("1", "C3 D3"), staff=2),  # a voice over two staves
        _bar(("1", "~F4 G4")) + _bar(("2", "C3 D3"), staff=2),  # its name is the other staff's
    ],
)
def test_a_voice_keeps_its_name_where_it_is_right_or_cannot_be_told(second):
    score = _score(_bar(("1", "C5 D5"), ("2", "E4 F4~")), second)
    before = ElementTree.tostring(score)
    assert not with_voices_held(score)
    assert ElementTree.tostring(score) == before


def test_a_tie_between_two_voices_is_one_of_a_voice_when_read():
    score = _score(_bar(("1", "C5 D5"), ("2", "E4 F4~")), _bar(("1", "~F4 G4"), ("2", "D5 E5")))
    with_voices_held(score)
    staff = read_musicxml(ElementTree.tostring(score)).staves[0]
    (held,) = [voice for voice in staff.voices if any(n.tie for e in voice.events for n in e.notes)]
    assert [note.pitch.midi for event in held.events for note in event.notes] == [64, 65, 65, 67]

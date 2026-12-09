r"""A transposing instrument stays one through MusicXML, MEI and the LilyPond an import writes."""

from fractions import Fraction

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_mei, read_musicxml, write_score
from euterpes.core.lilypond import parse

# Semitones from a written note to the note that sounds, and a \transposition that says so.
INSTRUMENTS = {
    "clarinet in B flat": (-2, "bes"),
    "clarinet in A": (-3, "a"),
    "horn in F": (-7, "f"),
    "alto saxophone": (-9, "es"),
    "tenor saxophone": (-14, "bes,"),
    "baritone saxophone": (-21, "es,"),
    "clarinet in E flat": (3, "es'"),
    "double bass": (-12, "c"),
    "piccolo": (12, "c''"),
}


def _heard(score):
    """Each staff's written notes with the transposition in force at each."""
    return [
        sorted(
            (event.onset, note.pitch.midi, staff.sounding_at(event.onset))
            for voice in staff.voices
            for event in voice.events
            for note in event.notes
        )
        for staff in score.staves
    ]


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_a_transposing_staff_comes_back_from_musicxml_and_lilypond(name):
    semitones, pitch = INSTRUMENTS[name]
    text = f"<< \\new Staff {{ \\transposition {pitch} c''2 d'' }} \\new Staff {{ c'1 }} >>"
    original = parse(text).score
    assert original.staves[0].sounding == semitones
    exported = write_musicxml(original)
    assert "<transpose>" in exported
    back = read_musicxml(exported.encode())
    assert _heard(back) == _heard(original)
    written = write_score(back)
    assert _heard(parse(written).score) == _heard(original)
    assert not parse(written).diagnostics


def test_a_change_of_instrument_is_kept_where_it_happens():
    text = r"\new Staff { \transposition f c''1 | d''1 | \transposition es e''2 f'' | g''1 | }"
    original = parse(text).score
    back = read_musicxml(write_musicxml(original).encode())
    assert _heard(back) == _heard(original)
    assert _heard(parse(write_score(back)).score) == _heard(original)


def test_a_change_back_to_concert_pitch_is_kept():
    text = r"\new Staff { \transposition f c''1 | \transposition c' d''1 | }"
    original = parse(text).score
    back = read_musicxml(write_musicxml(original).encode())
    assert back.staves[0].sounding_at(Fraction(1)) == 0
    assert _heard(parse(write_score(back)).score) == _heard(original)


def test_a_musicxml_transpose_with_an_octave_change_is_read():
    data = (
        b"<score-partwise version='4.0'><part-list><score-part id='P1'><part-name>Sax</part-name>"
        b"</score-part></part-list><part id='P1'><measure number='1'><attributes>"
        b"<divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time>"
        b"<transpose><diatonic>-1</diatonic><chromatic>-2</chromatic>"
        b"<octave-change>-1</octave-change></transpose></attributes>"
        b"<note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration>"
        b"<type>whole</type></note></measure></part></score-partwise>"
    )
    score = read_musicxml(data)
    assert score.staves[0].sounding == -14
    assert "\\transposition bes," in write_score(score)


def test_an_mei_transposing_staff_is_read():
    data = (
        b'<mei xmlns="http://www.music-encoding.org/ns/mei"><music><body><mdiv><score>'
        b'<scoreDef meter.count="4" meter.unit="4"><staffGrp>'
        b'<staffDef n="1" lines="5" clef.shape="G" clef.line="2" trans.diat="-1" trans.semi="-2"/>'
        b'<staffDef n="2" lines="5" clef.shape="G" clef.line="2"/></staffGrp></scoreDef>'
        b'<section><measure n="1"><staff n="1"><layer n="1">'
        b'<note pname="c" oct="5" dur="1"/></layer></staff><staff n="2"><layer n="1">'
        b'<note pname="c" oct="4" dur="1"/></layer></staff></measure>'
        b'<staffDef n="1" trans.diat="-4" trans.semi="-7"/>'
        b'<measure n="2"><staff n="1"><layer n="1"><note pname="c" oct="5" dur="1"/></layer>'
        b'</staff><staff n="2"><layer n="1"><note pname="c" oct="4" dur="1"/></layer></staff>'
        b"</measure></section></score></mdiv></body></music></mei>"
    )
    score = read_mei(data)[0]
    assert [score.staves[0].sounding_at(Fraction(n)) for n in (0, 1)] == [-2, -7]
    assert score.staves[1].sounding == 0

"""Writing records as partwise MusicXML, and reading them back."""

from fractions import Fraction

from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.pitch import Pitch


def test_a_hidden_rest_is_written_as_not_printed():
    bar = partwise.Bar(
        voices={
            "1": [
                partwise.Sounding(Fraction(1, 4), hidden=True),
                partwise.Sounding(Fraction(3, 4), (Pitch(0, 0, 4),)),
            ]
        }
    )
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {})
    assert b'print-object="no"' in data
    score = read_musicxml(data)
    notes = [event for event in score.events() if event.notes]
    assert [event.onset for event in notes] == [Fraction(1, 4)]


def _one_bar(*notes):
    bar = partwise.Bar(voices={"1": list(notes)})
    return read_musicxml(partwise.to_musicxml([partwise.Part(bars=[bar])], {}))


def test_a_finger_is_written_on_its_own_note_of_a_chord():
    chord = partwise.Sounding(
        Fraction(1), (Pitch(0, 0, 4), Pitch(2, 0, 4)), fingers=(None, (3, False))
    )
    event = next(event for event in _one_bar(chord).events() if event.notes)
    fingers = {note.pitch.midi: note.finger for note in event.notes}
    assert fingers == {60: None, 64: 3}


def test_a_pedal_is_written_and_read_back():
    score = _one_bar(
        partwise.Sounding(Fraction(1, 2), (Pitch(0, 0, 4),), pedal="start"),
        partwise.Sounding(Fraction(1, 2), (Pitch(0, 0, 4),), pedal="stop"),
    )
    events = [event for event in score.events() if event.notes]
    assert events[0].pedal == ("down",) and events[1].pedal == ("up",)


def test_an_octave_sign_is_written_and_read_back():
    quarter = Fraction(1, 4)
    score = _one_bar(
        partwise.Sounding(quarter, (Pitch(0, 0, 4),)),
        partwise.Sounding(quarter, (Pitch(0, 0, 5),), octave=1),
        partwise.Sounding(quarter, (Pitch(0, 0, 5),), octave=0),
    )
    events = [event for event in score.events() if event.notes]
    assert [event.ottava for event in events] == [0, 1, 0]
    assert events[1].notes[0].pitch.midi == 72


def test_an_italic_word_is_written_italic():
    score = _one_bar(
        partwise.Sounding(
            Fraction(1),
            (Pitch(0, 0, 4),),
            words=(("dolce", False),),
            word_styles=("italic",),
        )
    )
    event = next(event for event in score.events() if event.notes)
    assert event.texts[0].italic


def test_a_dedication_is_written_as_a_credit():
    bar = partwise.Bar(voices={"1": [partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))]})
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {"dedication": "To X"})
    assert b"<credit-type>dedication</credit-type>" in data

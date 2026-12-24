"""Which side of its note a sign of a scanned page stands on."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_sides import is_under, say_sides


def _chord(*marks: tuple[str, ...], heights=(100.0, 130.0)):
    notes = []
    for names, y in zip(marks, heights, strict=False):
        note = ElementTree.Element("note")
        signs = ElementTree.SubElement(ElementTree.SubElement(note, "notations"), "articulations")
        for name in names:
            ElementTree.SubElement(signs, name)
        notes.append((note, (50.0, y)))
    return notes


@pytest.mark.parametrize(("y", "under"), [(80, False), (112, False), (118, True), (150, True)])
def test_a_sign_is_on_the_side_of_the_end_of_the_chord_it_is_nearer(y, under):
    assert is_under(y, _chord((), ())) is under


def test_each_sign_is_said_to_stand_where_it_does_on_whichever_note_it_was_written():
    chords = [_chord(("accent",), ("staccato",)), _chord(("accent",))]
    say_sides(chords, [(0, "accent", 60.0), (0, "staccato", 160.0), (1, "tenuto", 60.0)])
    marks = [mark for chord in chords for note, _where in chord for mark in note.iter()]
    told = [
        (mark.tag, mark.get("placement")) for mark in marks if mark.tag in ("accent", "staccato")
    ]
    assert told == [("accent", "above"), ("staccato", "below"), ("accent", None)]

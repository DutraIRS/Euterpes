"""Which side of its note a sign of a scanned page stands on, and where there."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_lines import Lines
from euterpes.omr_sides import is_under, say_sides
from euterpes.omr_words import Staff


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
    signs = [(0, "accent", (50.0, 60.0)), (0, "staccato", (50.0, 160.0))]
    say_sides(chords, [*signs, (1, "tenuto", (50.0, 60.0))])
    marks = [mark for chord in chords for note, _where in chord for mark in note.iter()]
    told = [
        (mark.tag, mark.get("placement")) for mark in marks if mark.tag in ("accent", "staccato")
    ]
    assert told == [("accent", "above"), ("staccato", "below"), ("accent", None)]


def _lines(top, left=0.0, right=400.0, space=10.0):
    staff = Staff(left, top, right, top + 4 * space)
    return Lines(staff, (left, right), (top, top), space)


def _place(mark):
    return float(mark.get("relative-x")), float(mark.get("default-y"))


def test_a_sign_is_said_to_stand_so_far_beside_its_head_and_off_the_top_of_its_staff():
    chord = _chord(("accent",), ())
    say_sides([chord], [(0, "accent", (53.0, 75.0))], [_lines(300.0), _lines(90.0)])
    # three pixels to the right and fifteen over the nearer staff's top line, in tenths
    assert _place(chord[0][0].find("notations/articulations/accent")) == (3.0, 15.0)


def test_the_nearest_head_of_a_chord_is_measured_from():
    chord = _chord((), ("staccato",))
    chord[1] = (chord[1][0], (62.0, 130.0))
    say_sides([chord], [(0, "staccato", (60.0, 150.0))], [_lines(90.0)])
    assert _place(chord[1][0].find("notations/articulations/staccato")) == (-2.0, -60.0)


def test_nothing_is_said_of_where_a_sign_stands_beside_every_staff():
    chord = _chord(("accent",), ())
    say_sides([chord], [(0, "accent", (53.0, 75.0))], [_lines(90.0, left=100.0)])
    assert chord[0][0].find("notations/articulations/accent").get("default-y") is None

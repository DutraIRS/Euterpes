r"""Dynamics and hairpins set where a page has them: ``DynamicLineSpanner.Y-offset``."""

import re
from dataclasses import replace
from fractions import Fraction
from xml.etree import ElementTree

import pytest

from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.importers.mark_places import Spot, dynamic_spot, hairpin_spot
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.pitch import Pitch

_SAID = re.compile(
    r"\\once \\override DynamicLineSpanner\.Y-offset = #(\S+) ([^\\\s]+)|extra-offset #'(\(.*?\))"
)
C5 = Pitch(0, 0, 5)


def _element(tag, **look):
    return ElementTree.Element(tag, {name.replace("_", "-"): value for name, value in look.items()})


@pytest.mark.parametrize(
    ("look", "shift", "height"),
    [
        ({"default_y": "-80"}, 0.0, -5.38),
        ({"default_y": "20", "relative_x": "2"}, 0.0, 4.62),
        ({"default_y": "-80", "relative_x": "-7"}, -0.7, -5.38),
        ({"default_y": "-80", "relative_x": "-7", "halign": "center"}, -0.42, -5.38),
        ({"default_y": "-80", "relative_x": "-2.8", "halign": "center"}, 0.0, -5.38),
        ({"default_y": "far"}, 0.0, None),
        ({}, 0.0, None),
    ],
)
def test_where_musicxml_has_a_dynamic(look, shift, height):
    spot = dynamic_spot(_element("dynamics", **look), "p")
    assert spot.shift == (pytest.approx(shift, abs=0.011), 0.0)
    places = [numbers for _name, numbers in spot.places]
    assert places == ([] if height is None else [(pytest.approx(height),)])


def test_where_musicxml_has_a_hairpin():
    assert hairpin_spot(_element("wedge", default_y="-80")).places[0][1] == (-6.0,)
    assert hairpin_spot(_element("wedge")) == Spot()


def _note(length=4, pitch=C5, **marks):
    return partwise.Sounding(Fraction(1, length), (pitch,), **marks)


def _score(*voices, placed=True):
    """A score of one bar of voices, on a page that places its lines of music."""
    notes = {str(number): list(voice) for number, voice in enumerate(voices, 1)}
    bar = partwise.Bar(voices=notes, new_line=True, new_page=True)
    bar.place = partwise.LinePlace(0.0, 60.0, None, ())
    sheet = partwise.Sheet(210.0, 297.0, 1.75, (10.0, 10.0, 10.0, 10.0)) if placed else None
    score = read_musicxml(partwise.to_musicxml([partwise.Part(bars=[bar])], {}, sheet))
    assert score.places_lines is placed
    return score


def _said(*voices):
    """What the text of a bar says of where its dynamics are: a height and the note, or a move."""
    found = _SAID.findall(write_score(_score(*voices)))
    return [tuple(part for part in each if part) for each in found]


def test_a_dynamic_set_elsewhere_than_lilypond_would_is_said_with_its_height():
    near, far = (
        _note(2, dynamic="f", dynamic_at=(0.03, 6.6)),
        _note(2, dynamic="f", dynamic_at=(0.03, 8.0)),
    )
    assert _said([near, far]) == [("-5.38", "c'")]
    assert _said([far, near]) == [("-5.38", "c'2")]
    assert _said([near, replace(far, dynamic_above=True, dynamic_at=(0.03, -1.3))]) == []


def test_a_dynamic_far_beside_its_note_is_moved():
    aside = _note(1, dynamic="f", dynamic_at=(-0.62, 6.6))
    assert _said([aside]) == [("(-0.65 . 0)",)]
    (event,) = [e for e in parse(write_score(_score([aside]))).score.events() if e.notes]
    assert (event.dynamic, event.dynamic_shift) == ("f", (-0.65, 0.0))
    above = replace(aside, dynamic_above=True, dynamic_at=(-0.62, -1.3))
    (event,) = [e for e in parse(write_score(_score([above]))).score.events() if e.notes]
    assert (event.dynamic_above, event.dynamic_shift) == (True, (-0.65, 0.0))


@pytest.mark.parametrize(
    ("notes", "under"),
    [
        ([Pitch(0, 0, 4)], 7.96),
        ([Pitch(1, 0, 5)], 6.55),
        ([Pitch(6, 0, 3), Pitch(1, 0, 4)], 8.46),
    ],
    ids=["a head under the staff", "a stem down", "a chord"],
)
def test_nothing_is_said_of_a_dynamic_as_near_its_note_as_lilypond_sets_it(notes, under):
    note = replace(_note(1), pitches=tuple(notes), dynamic="f")
    quarter = [replace(note, length=Fraction(1, 4)), _note(4), _note(2)]
    assert _said([replace(quarter[0], dynamic_at=(0.03, under)), *quarter[1:]]) == []
    assert _said([replace(quarter[0], dynamic_at=(0.03, under + 0.5)), *quarter[1:]]) != []


def test_a_stem_counts_where_it_is_beside_the_dynamic():
    note = _note(4, Pitch(1, 0, 5), dynamic="p", dynamic_at=(-0.28, 6.22))
    rest = [_note(4), _note(2)]
    assert _said([note, *rest]) == []
    assert _said([replace(note, dynamic_at=(-0.28, 5.82)), *rest]) != []


def test_a_hairpin_and_the_dynamics_at_its_ends_say_their_height_once():
    low = {"dynamic_at": (-0.28, 9.0)}
    notes = [
        _note(4, dynamic="p", hairpin="crescendo", hairpin_at=8.4, **low),
        _note(4, dynamic="f", dynamic_at=(0.03, 9.0), hairpin="diminuendo", hairpin_at=8.4),
        _note(4, hairpin="stop"),
        _note(4, dynamic="p", **low),
    ]
    assert _said(notes) == [("-6.38", "c'4"), ("-6.38", "c'")]


def test_a_hairpin_opens_toward_its_louder_end():
    low = Pitch(0, 0, 4)  # its head reaches 1.5 spaces under the staff
    ends = [_note(4, low, hairpin="crescendo", hairpin_at=6.2), *[_note(4)] * 2]
    assert _said([*ends, _note(4, hairpin="stop")]) == []
    falling = replace(ends[0], hairpin="diminuendo", hairpin_at=6.8)
    assert _said([falling, *ends[1:], _note(4, hairpin="stop")]) == []


def test_a_dynamic_at_a_rest_on_a_bare_staff():
    rest = replace(_note(1), pitches=())
    assert _said([replace(rest, dynamic="f", dynamic_at=(0.0, 6.6))]) == []
    assert _said([replace(rest, dynamic="f", dynamic_at=(0.0, 8.6))]) == [("-5.98", "r1")]


def test_a_file_that_does_not_place_its_lines_says_nothing_of_heights():
    far = _note(1, dynamic="f", dynamic_at=(0.03, 8.0))
    assert "DynamicLineSpanner" not in write_score(_score([far], placed=False))


def test_the_heights_are_read_back():
    far = _note(1, dynamic="f", dynamic_at=(0.03, 8.0))
    (event,) = [e for e in parse(write_score(_score([far]))).score.events() if e.notes]
    assert event.place("DynamicLineSpanner.Y-offset") == (-5.38,)

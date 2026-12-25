"""Among several voices each voice's marks stand on its own side, past its stems.

The sides, the order and the places are those LilyPond 2.26 gives the same music.
"""

from itertools import pairwise

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Line, layout_score
from euterpes.core.engraving.canvas import ink_box
from euterpes.core.engraving.primitives import Text
from euterpes.core.lilypond import parse


def _items(music):
    layout = layout_score(parse(music).score, LayoutOptions(width=60, title=False))
    (system,) = layout.systems
    return system


def _marks(system):
    """The marks of a line, as name and ink, from left to right."""
    found = [
        (item.name, ink_box(item))
        for item in system.items
        if isinstance(item, Glyph)
        and item.name.startswith(("artic", "fermata", "ornament", "strings", "fingering"))
    ]
    return sorted(found, key=lambda each: each[1][0])


def _stems(system):
    """The two ends of each stem, higher first."""
    return [
        sorted((item.y1, item.y2))
        for item in system.items
        if isinstance(item, Line) and item.x1 == item.x2 and item.event_id is not None
    ]


@pytest.mark.parametrize(
    ("mark", "over", "under"),
    [
        ("-.", "articStaccatoAbove", "articStaccatoBelow"),
        ("->", "articAccentAbove", "articAccentBelow"),
        ("--", "articTenutoAbove", "articTenutoBelow"),
        ("-^", "articMarcatoAbove", "articMarcatoBelow"),
        (r"\fermata", "fermataAbove", "fermataBelow"),
        (r"\shortfermata", "fermataShortAbove", "fermataShortBelow"),
        (r"\trill", "ornamentTrill", "ornamentTrill"),
        (r"\upbow", "stringsUpBow", "stringsUpBowTurned"),
    ],
)
def test_each_voice_has_its_marks_past_its_own_stems(mark, over, under):
    system = _items(rf"<< {{ e''4{mark} s2. }} \\ {{ e'4{mark} s2. }} >>")
    marks = dict(
        (name + "+" * (ink[2] > system.staff_tops[0] + 2), ink) for name, ink in _marks(system)
    )
    assert set(marks) == {over, under + "+"}
    upper, lower = sorted(_stems(system))
    assert marks[over][3] < upper[0]
    assert marks[under + "+"][2] > lower[1]


def test_a_mark_with_a_written_side_keeps_it():
    system = _items(r"<< { e''4_. s2. } \\ { e'4^> s2. } >>")
    names = [name for name, _ink in _marks(system)]
    assert sorted(names) == ["articAccentAbove", "articStaccatoBelow"]


def test_an_ornament_is_set_under_a_note_where_the_file_says_so():
    system = _items(r"{ b'4_\fermata c'4_\trill r2 }")
    (name, fermata), (_trill, trill) = _marks(system)
    assert name == "fermataBelow"
    foot = system.staff_tops[0] + 4
    assert fermata[2] > max(foot, _stems(system)[0][1])
    assert trill[2] > foot


def test_the_marks_of_a_whole_note_stand_by_its_head():
    system = _items(r"<< { c''1-. } \\ { a'1-- } >>")
    (_dot, dot), (_dash, dash) = sorted(_marks(system))
    top = system.staff_tops[0]
    assert dot[3] < top + 1.5 and dot[2] > top
    assert top + 2.5 < dash[2] < top + 4


def test_a_dot_past_a_stem_stands_over_it_and_in_a_space():
    system = _items(r"<< { e'4-. s2. } \\ { s1 } >>")
    ((_name, dot),) = _marks(system)
    ((end, _foot),) = _stems(system)
    (stem,) = {item.x1 for item in system.items if isinstance(item, Line) and item.event_id == 0}
    assert (dot[0] + dot[1]) / 2 == pytest.approx(stem, abs=0.02)
    middle = (dot[2] + dot[3]) / 2 - system.staff_tops[0]
    assert middle % 1 == pytest.approx(0.5)
    assert dot[3] < end


def test_several_marks_go_out_from_the_dot_to_the_fingering_to_the_fermata():
    system = _items(r"<< { e''4->-3-.\fermata s2. } \\ { e'4->-3-.\fermata s2. } >>")
    middle = system.staff_tops[0] + 2
    inks = [(name, ink) for name, ink in _marks(system)]
    over = sorted((each for each in inks if each[1][3] < middle), key=lambda each: -each[1][3])
    under = sorted((each for each in inks if each[1][2] > middle), key=lambda each: each[1][2])
    order = ["articStaccato", "articAccent", "fingering3", "fermata"]
    assert [name.removesuffix("Above") for name, _ink in over] == order
    assert [name.removesuffix("Below") for name, _ink in under][:2] == order[:2]
    dot, accent = over[0][1], over[1][1]
    assert dot[0] + dot[1] == pytest.approx(accent[0] + accent[1], abs=0.05)  # over the head
    for stack in (over, under):
        inks = sorted((ink for _name, ink in stack), key=lambda ink: ink[2])
        assert all(first[3] < second[2] for first, second in pairwise(inks))


def test_an_accent_keeps_out_of_the_staff_where_its_stem_ends_inside():
    system = _items(r"<< { d'4-> s2. } \\ { s1 } >>")
    ((_name, accent),) = _marks(system)
    assert accent[3] <= system.staff_tops[0] - 0.2


def test_words_over_a_note_clear_the_marks_past_its_stem():
    system = _items(r"<< { e''4->\fermata^\markup { dolce } s2. } \\ { s1 } >>")
    highest = min(ink[2] for _name, ink in _marks(system))
    (words,) = (item for item in system.items if isinstance(item, Text) and item.text == "dolce")
    assert words.y < highest

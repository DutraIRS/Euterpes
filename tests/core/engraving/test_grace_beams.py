r"""The stems and beams of grace notes, in a file that places its own lines, as LilyPond has them.

Every number is LilyPond 2.26's, in staff spaces: the beams read from its PDF of the same bar,
the ends of the lone stems as LilyPond itself gives them (``tools/probes/beam_probe.py``), which
is where their ink ends; the outline in the PDF stops 0.04 short of it.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, Line, layout_score
from euterpes.core.engraving.canvas import STEM_THICKNESS
from euterpes.core.lilypond import parse
from tests.core.engraving.test_beam_room import PLACE, _close, _outermost


def _stem_end(music, up=True, place=PLACE):
    """How far under the staff's top line the first of the notes' stems ends."""
    system = layout_score(
        parse(f"\\new Staff {{ {place} {music} }}").score, LayoutOptions(width=200.0)
    ).systems[0]
    stems = [
        item
        for item in system.items
        if isinstance(item, Line)
        and item.x1 == item.x2
        and item.width == STEM_THICKNESS
        and item.event_id is not None
    ]
    first = min(stems, key=lambda stem: stem.x1)
    return (min if up else max)(first.y1, first.y2) - system.staff_tops[0]


@pytest.mark.parametrize(
    ("note", "end"),
    [
        ("f8", 4.20),
        ("a'8", -0.30),
        ("b'8", -0.70),
        ("d''8", -1.50),
        ("c'''8", -4.40),
        ("d''16", -1.60),
        ("c'''16", -4.60),
        ("a'32", -0.90),
        ("f''32", -3.20),
        ("a'4", -0.30),
        ("c'''4", -4.00),
    ],
)
def test_the_stem_of_a_lone_grace_note_is_four_fifths_of_a_full_one(note, end):
    assert _stem_end(rf"\grace {note} b'1") == pytest.approx(end, abs=0.03)


@pytest.mark.parametrize(
    ("notes", "left", "right"),
    [
        ("c''16 c''", -0.50, -0.50),
        ("a'16 g'", 0.14, 0.50),
        ("e''16 f'' g''", -1.86, -2.50),
        ("g''16 a''", -2.86, -3.14),
        ("c''8 d''", -0.50, -0.86),
        ("a'8 g'", 0.14, 0.50),
        ("a8 b", 3.50, 3.14),
        ("b'16 c'' b' a'", -0.86, -0.50),
        ("f''16 e'' d''", -2.14, -1.50),
    ],
)
def test_the_beam_of_grace_notes_slants_with_them(notes, left, right):
    assert _outermost(rf"\stemUp \grace {{ {notes} }} b'2") == _close(left, right)


@pytest.mark.parametrize(
    ("notes", "left", "right"),
    [("c''16 d''", 3.86, 3.50), ("e'16 f' g'", 6.14, 5.50), ("d'8 c'", 6.50, 6.86)],
)
def test_those_of_a_lower_voice_are_joined_under_them(notes, left, right):
    music = rf"<< {{ \voiceOne g''2 }} \\ {{ \voiceTwo b'4 \grace {{ {notes} }} b'4 }} >>"
    assert _outermost(music, up=False) == _close(left, right)


@pytest.mark.parametrize("notes", ["a'4 g'8", "a'8 g'4"])
def test_no_beam_joins_them_where_one_has_no_flag(notes):
    assert _stem_end(rf"\grace {{ {notes} }} b'1") == pytest.approx(-0.30, abs=0.03)


def test_the_house_manner_has_them_level():
    left, right = _outermost(r"\grace { e''16 f'' g'' } b'2", place="")
    assert left == pytest.approx(right)

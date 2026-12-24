r"""The marks of the notes under a slur, in a file that places its own lines, as LilyPond has them.

The numbers are LilyPond 2.26's, read from its PDF of the same music in staff spaces: how far
under the staff's top line the middle of each mark is, but for the size of its own font.
"""

import pytest

from euterpes.core.engraving import Curve, Glyph, LayoutOptions, layout_score, metrics
from euterpes.core.lilypond import parse

PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
)


def _system(music):
    text = f"\\new Staff {{ \\time 4/4 {PLACE} {music} }}"
    return layout_score(parse(text).score, LayoutOptions(width=200.0)).systems[0]


def _marks(music):
    """The marks of a line of music from the left, the nearest to the top first: their edges."""
    system = _system(music)
    kinds = ("artic", "fermata", "ornament", "strings", "fingering", "brass", "segno", "coda")
    found = []
    for item in system.items:
        if isinstance(item, Glyph) and item.name.startswith(kinds):
            box = metrics.box(item.name)
            middle = item.x + (box.left + box.right) / 2
            y = item.y - system.staff_tops[0]
            found.append((round(middle, 1), y + box.top, y + box.bottom))
    return [(top, foot) for _x, top, foot in sorted(found)]


def _feet(music):
    return [foot for _top, foot in _marks(music)]


@pytest.mark.parametrize(
    ("mark", "foot"),
    [
        (r"\prall", -0.55),
        (r"\prallprall", -0.55),
        (r"\mordent", -0.55),
        ("->", -0.55),
        (r"\upbow", -0.55),
        (r"\downbow", -0.55),
        (r"\flageolet", -0.55),
        (r"\thumb", -0.55),
        (r"\trill", -0.5),
        (r"\open", -0.55),
        (r"\halfopen", -0.55),
        (r"\segno", -0.55),
        ("-3", -0.55),
        (r"\fermata", -0.89),
    ],
)
def test_a_mark_that_a_slur_would_run_through_stands_past_it(mark, foot):
    assert _feet(rf"\stemDown b'4( c''{mark} b') r") == [pytest.approx(foot, abs=0.08)]


@pytest.mark.parametrize(
    ("mark", "foot"),
    [("->", -0.25), (r"\prall", -0.25), (r"\flageolet", -0.25), (r"\upbow", -0.3), ("-3", -0.55)],
)
def test_a_mark_with_room_under_a_slur_stays_by_its_note(mark, foot):
    music = rf"\time 6/4 \stemDown c''4( a'' b'' a'{mark} b'' c'')"
    assert _feet(music) == [pytest.approx(foot, abs=0.08)]


@pytest.mark.parametrize(
    ("mark", "foot"),
    [(r"\trill", -3.56), (r"\open", -3.57), (r"\segno", -3.61), (r"\fermata", -3.96)],
)
def test_a_trill_and_its_like_stand_past_a_slur_that_leaves_them_room(mark, foot):
    music = rf"\time 6/4 \stemDown c''4( a'' b'' a'{mark} b'' c'')"
    assert _feet(music) == [pytest.approx(foot, abs=0.22)], "our slur is a little lower"


def test_a_slur_that_rises_beside_a_mark_is_cleared_where_it_is_highest():
    (over,) = _feet(r"\stemDown a''4( b'->) r2")
    assert over == pytest.approx(-1.4, abs=0.25), "our slur falls a little sooner"
    (over,) = _feet(r"\stemDown a''4( b'\open) r2")
    assert over == pytest.approx(-1.03, abs=0.25), "Bravura's ring is wider"


def test_what_is_stacked_past_a_mark_goes_with_it():
    (_, dot), (accent_top, accent) = sorted(_marks(r"\stemDown b'4( d''-.->) r2"), reverse=True)
    assert dot == pytest.approx(-0.33, abs=0.05)
    assert accent == pytest.approx(-1.56, abs=0.1)
    near, far = sorted(_marks(r"\stemDown b'4( c''\prall-3 b') r"), reverse=True)
    assert near[1] == pytest.approx(-0.55, abs=0.08)
    assert far[1] - near[0] == pytest.approx(_gap(r"\stemDown b'4 c''\prall-3 b' r"), abs=0.01), (
        "they keep their distance"
    )
    assert accent_top < accent


def _gap(music):
    near, far = sorted(_marks(music), reverse=True)
    return far[1] - near[0]


def test_under_the_notes_they_go_down():
    tops = [top for top, _foot in _marks(r"\stemUp g'4_>( e'_\prall a' g'_\open)")]
    assert tops == [pytest.approx(y, abs=0.1) for y in (4.81, 5.42, 4.85)]


def test_the_marks_of_another_voice_stay():
    alone = _feet(r"<< { r4 c''_3 c''_> r } \\ { r1 } >>")
    slurred = _feet(r"<< { r4 c''_3 c''_> r } \\ { \slurUp g4( g g g) } >>")
    assert slurred == [pytest.approx(y, abs=0.01) for y in alone]


def test_a_mark_on_the_other_side_of_its_note_stays():
    (foot,) = _feet(r"\stemDown \slurUp b'4( c''_\open b') r")
    assert foot == _feet(r"\stemDown b'4 c''_\open b' r")[0]


def test_a_slur_goes_round_a_haydn_turn():
    music = r"\stemDown b'4( c''\haydnturn b') r"
    ((top, _foot),) = _marks(music)
    system = _system(music)
    (slur,) = (item for item in system.items if isinstance(item, Curve))
    assert max(slur.control1[1], slur.control2[1]) - system.staff_tops[0] < top - 0.2


def test_a_fermata_stands_past_all_the_ink_there():
    (over,) = _feet(r"<< { a''4( g'' f'' e'') } \\ { d''4 d'' d''^\fermata r } >>")
    assert over == pytest.approx(-4.11, abs=0.15)
    (tied,) = _feet(r"\stemDown a''4\fermata~ a'' r2")
    assert tied == pytest.approx(-2.73, abs=0.15)


def test_a_fermata_stands_with_its_arch_over_the_stem_of_another_voice():
    (foot,) = _feet(r"<< { r4 e''4 r2 } \\ { r4 c''^\fermata r2 } >>")
    assert foot == pytest.approx(-1.99, abs=0.1), "lower than the stem's end, at -2.33"


def test_a_bow_stands_past_the_fermata_of_its_note():
    (_, fermata), (top, bow) = sorted(_marks(r"\stemDown b'4\upbow\fermata r r2"), reverse=True)
    assert fermata == pytest.approx(-0.51, abs=0.05)
    assert bow == pytest.approx(-2.31, abs=0.1)
    assert top < bow


@pytest.mark.parametrize(
    ("music", "middle"),
    [
        (r"\stemUp a'4_-~ a'", 4.50),
        (r"\stemUp a'4~ a'_-", 4.50),
        (r"\stemUp a'4_.~ a'", 4.50),
        (r"\stemUp c''4_-~ c''", 3.50),
        (r"\stemDown c''4^.~ c''", -0.50),
        (r"\stemDown a'4^-~ a'", 0.50),
        (r"\stemUp a'4_^~ a'", 5.05),
        (r"\stemUp a'4_!~ a'", 5.05),
        (r"\stemUp <c' a'>4_-~ q", 6.40),
        (r"\stemUp b'4_-~ b'", 3.50),
        (r"\stemUp f'4_-~ f'", 4.50),
        (r"\stemUp a'4_- a'", 3.50),
    ],
)
def test_a_mark_that_a_tie_would_touch_goes_to_the_next_space(music, middle):
    ((top, foot),) = _marks(music)
    assert (top + foot) / 2 == pytest.approx(middle, abs=0.09)


@pytest.mark.parametrize(("marks", "middle"), [("_-_>", 5.18), ("_._2", 5.76)])
def test_what_is_stacked_past_such_a_mark_makes_room_for_it(marks, middle):
    top, foot = max(_marks(rf"\stemUp a'4{marks}~ a'"))
    assert (top + foot) / 2 == pytest.approx(middle, abs=0.12)

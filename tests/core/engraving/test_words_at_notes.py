r"""Words at the notes of a file that places its lines, held against LilyPond 2.26.

Each height is where the letters of some words stood in a PDF engraved by it: their line over the
middle of the staff, in staff spaces, the tails of letters under it left out.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Glyph, Line, Text
from euterpes.core.lilypond import parse

PLACED = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30)) "
)


def _line(music: str):
    score = parse(rf"\new Staff {{ \time 4/4 {PLACED} {music} }}").score
    return layout_score(score, LayoutOptions(width=200.0, title=False)).systems[0]


def _heights(music: str) -> dict[str, float]:
    line = _line(music)
    middle = line.staff_tops[0] + 2.0
    return {item.text: middle - item.y for item in line.items if isinstance(item, Text)}


@pytest.mark.parametrize(
    ("music", "words", "height"),
    [
        ("""r1^"Aaa" """, "Aaa", 2.55),  # over the staff
        ("""r1^"gxp" """, "gxp", 2.95),  # its tails keep off the staff too
        ("""g'1_"Aaa" """, "Aaa", -4.14),
        ("""g'1_"acx" """, "acx", -3.6),  # low letters come nearer
        ("""g'4^"Eee" r4 r2""", "Eee", 2.96),  # over a stem
        ("""c'''4^"Aaa" r4 r2""", "Aaa", 4.98),
        ("""g'2^\\markup \\fontsize #-2 "Ccc" r2""", "Ccc", 2.93),
        ("""<g' bes'>4_"Eee" r4 r2""", "Eee", -4.13),
        ("""g'2 r^"Aaa"^"Bbb" """, "Bbb", 4.64),  # two of a note: one over the other
        ("""g'2 r^"acx"^"Bbb" """, "Bbb", 4.07),  # by the letters of the one it stands over
        ("""g'2 r^"gpq"^"Ccc" """, "Ccc", 4.51),
        ("""g'2 r_"Ddd"_"acx" """, "acx", -5.68),
        ("""c''1^\\markup \\box "gpq" """, "gpq", 3.25),
        ("""c''1^\\markup \\circle "Ccc" """, "Ccc", 3.83),
        ("""g''1^\\markup \\box "acx" """, "acx", 3.81),
    ],
)
def test_words_stand_as_near_as_their_letters_let_them(music, words, height):
    assert _heights(music)[words] == pytest.approx(height, abs=0.13)


@pytest.mark.parametrize(("words", "under", "high"), [("gpq", 0.69, 2.04), ("acx", 0.25, 1.59)])
def test_a_box_is_drawn_about_the_letters_that_are_there(words, under, high):
    line = _line(f"""c''1^\\markup \\box "{words}" """)
    baseline = next(item.y for item in line.items if isinstance(item, Text))
    levels = {
        item.y1 for item in line.items if isinstance(item, Line) and item.event_id is not None
    }
    top, bottom = min(levels), max(levels)
    assert (bottom - baseline, bottom - top) == pytest.approx((under, high), abs=0.06)


@pytest.mark.parametrize("note", ["g'1", "g'4", "r1", "r4", "r8"])
def test_words_begin_at_the_left_of_their_head_or_rest(note):
    line = _line(f'{note}^"Aaa"')
    sign = next(
        item
        for item in line.items
        if isinstance(item, Glyph) and item.name.startswith(("notehead", "rest"))
    )
    words = next(item for item in line.items if isinstance(item, Text))
    assert words.x == pytest.approx(sign.x, abs=0.06)


def test_words_at_a_bar_of_rest_stand_over_its_middle():
    line = _line('R1^"Aaa"')
    sign = next(item for item in line.items if getattr(item, "name", "") == "restWhole")
    words = next(item for item in line.items if isinstance(item, Text))
    assert sign.x - 2.5 < words.x < sign.x - 0.5


def test_words_are_set_from_the_left_each_past_the_ones_it_would_run_into():
    """Of three each reaching over the next, the third stands as near as the first."""
    line = _line("""c''4^"Aaa1" c''^"Aaa2" c''^"Aaa3" c''""")
    middle = line.staff_tops[0] + 2.0
    heights = [middle - item.y for item in line.items if isinstance(item, Text)]
    one, three, two = heights
    assert one == pytest.approx(three)
    assert two > one + 1.2


def test_words_moved_by_the_file_push_nothing_and_count_for_nothing():
    r"""``extra-offset`` moves them once all has its place, as LilyPond says of it."""
    moved = """c''4-\\tweak extra-offset #'(2 . 9) ^"Aaa" c''^"Bbb" c''2"""
    plain = moved.replace("-\\tweak extra-offset #'(2 . 9) ", "")
    one, other = _line(moved), _line(plain)
    assert one.skyline == pytest.approx((other.top, other.bottom))
    (far, near), (first, second) = (
        [item for item in line.items if isinstance(item, Text)] for line in (one, other)
    )
    assert (far.x - first.x, first.y - far.y) == pytest.approx((2.0, 9.0))
    assert (near.x, near.y) == pytest.approx((second.x, second.y))
    assert one.top < other.top - 5.0

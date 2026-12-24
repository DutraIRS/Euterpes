"""Ties take the side, the place and the shape LilyPond gives them.

The sides and the distances asked for here are what LilyPond 2.26 draws for the same music.
"""

import pytest

from euterpes.core.engraving import Curve, Glyph, LayoutOptions, layout_score
from euterpes.core.lilypond import parse


def _drawn(music, width=60):
    layout = layout_score(parse(music).score, LayoutOptions(width=width, title=False))
    return [
        (
            [item for item in system.items if isinstance(item, Curve)],
            [
                item
                for item in system.items
                if isinstance(item, Glyph) and item.name.startswith("notehead")
            ],
        )
        for system in layout.systems
    ]


def _bows(music):
    """Each tie as ``^`` or ``_``, from the top one down."""
    ((ties, _heads),) = _drawn(music)
    ties = sorted(ties, key=lambda tie: tie.start[1])
    return "".join("^" if tie.control1[1] < tie.start[1] else "_" for tie in ties)


@pytest.mark.parametrize(
    ("music", "bows"),
    [
        (r"{ e'2~ e'2 }", "_"),  # away from the stems
        (r"{ d''2~ d''2 }", "^"),
        (r"{ c'1~ | \voiceTwo c'2 r2 }", "^"),  # a whole note leaves it to the other's stem
        (r"{ \voiceTwo c'2 r2 | \oneVoice b'1~ | \voiceOne b'2 r2 }", "_"),
        (r"{ b'2~ | \voiceOne b'2 }", "^"),  # stems that differ leave it to the staff
        (r"{ a'2~ | \voiceTwo a'2 }", "_"),
        (r"{ a'1~ | a'1 }", "_"),  # no stems: into the note's half of the staff
        (r"{ b'1~ | b'1 }", "^"),
        (r"{ c''1~ | c''1 }", "^"),
        (r"{ <f' a'>2~ <f' a'>2 }", "^_"),  # a chord's outer ties bow outwards
        (r"{ <c'' e'' g''>2~ <c'' e'' g''>2 }", "^^_"),  # its inner ones into their half
        (r"{ <e' g' b' d''>1~ | <e' g' b' d''>1 }", "^___"),
        (r"{ <c'' g'' a''>2~ <c'' g'' a''>2 }", "^__"),  # and those of a second part
        (r"{ <c' e'~ g'>2 <c' e' g'>2 }", "_"),  # the one note tied is a tie alone
        (r"{ <c'^~ c''_~>2 <c' c''>2 }", "_^"),  # the side written with a note wins
        (r"<< { <c'' e''>2~ <c'' e''>2 } \\ { r1 } >>", "^^"),  # a voice's ties on its side
    ],
)
def test_the_side_a_tie_bows_to(music, bows):
    assert _bows(music) == bows


def _ends(music):
    """Where the only tie of two notes stands from their heads: its ends across, and its height."""
    ((ties, heads),) = _drawn(music)
    (tie,) = ties
    first, last = heads
    return tie.start[0] - first.x, last.x - tie.end[0], tie.start[1] - first.y


def test_a_tie_stands_over_its_heads_and_starts_past_their_middle():
    left, right, height = _ends(r"{ c''1~ | c''1 }")
    middle = 1.688 / 2  # half a whole note's head
    assert left == pytest.approx(middle + 0.2, abs=0.01)
    assert right == pytest.approx(-(middle - 0.2), abs=0.01)
    assert height == pytest.approx(-0.75)


def test_a_short_tie_on_an_inner_line_stands_between_its_heads():
    ((ties, heads),) = _drawn(r"{ b'4~ b'4 b' b' b' b' b' b' }", 40)
    (tie,), (first, last, *_rest) = ties, heads
    assert tie.start[0] > first.x + 1.18
    assert tie.end[0] < last.x
    assert abs(tie.start[1] - first.y) < 0.3
    assert abs(tie.control1[1] - first.y) * 0.75 < 0.9  # and keeps off the next line


@pytest.mark.parametrize("note", ["c''", "f''"])
def test_one_in_a_space_or_on_an_outer_line_stands_over_them(note):
    ((ties, heads),) = _drawn(rf"{{ {note}4~ {note}4 b' b' b' b' b' b' }}", 40)
    assert ties[0].start[1] - heads[0].y == pytest.approx(-0.75)


def test_a_long_one_stands_over_them_clear_of_the_next_line():
    assert _ends(r"{ b'1~ | b'1 }")[2] == pytest.approx(-0.75)


def test_an_inner_tie_of_a_chord_keeps_out_of_the_other_heads():
    ((ties, heads),) = _drawn(r"{ <g' b' d''>1~ | <g' b' d''>1 }")
    inner = sorted(ties, key=lambda tie: tie.start[1])[1]
    assert inner.start[0] > max(head.x + 1.688 for head in heads[:3])
    assert inner.end[0] < min(head.x for head in heads[3:])
    assert abs(inner.start[1] - heads[1].y) < 0.3


def test_a_tie_on_the_stems_side_starts_past_the_stem():
    beside, _right, _height = _ends(r"{ e'2^~ e'2 }")
    assert beside > 1.18 + 0.2


def test_a_tie_bows_as_far_as_lilypond_bows_one_of_its_length():
    for music, width in ((r"{ c''1~ | c''1 }", 60), (r"{ e''8~ e''8 r4 r2 }", 40)):
        ((tie,), _heads) = _drawn(music, width)[0]
        length = tie.end[0] - tie.start[0]
        bow = tie.start[1] - tie.control1[1]
        known = {1.3: 0.38, 1.71: 0.46, 2.5: 0.58, 3.85: 0.70, 5.79: 0.79, 7.75: 0.85, 1000: 1.0}
        shorter = max((at for at in known if at <= length), default=1.3)
        longer = min(at for at in known if at >= length)
        assert known[shorter] - 0.02 <= bow <= known[longer] + 0.02


def test_a_tie_over_a_line_break_is_two_and_the_second_starts_with_the_music():
    first, second = _drawn(r"{ c''1~ \break c''2 r2 }")
    ((before,), (head,)), ((after,), (landing,)) = first, second
    assert before.start[0] > head.x
    assert before.end[0] - before.start[0] >= 1.0
    assert after.end[0] - after.start[0] >= 1.0
    assert after.end[0] < landing.x + 1.18
    assert before.start[1] - head.y == pytest.approx(after.start[1] - landing.y)
    _first, ((far,), _heads) = _drawn(r"{ cis''1~ \break cis''!2 r2 }")
    assert far.end[0] - far.start[0] > 1.1  # the note stands further in, the tie does not

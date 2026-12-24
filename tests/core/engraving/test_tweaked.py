r"""The marks and the fingerings that ``extra-offset`` moves, as LilyPond 2.26 moves them."""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score
from euterpes.core.lilypond import parse

PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
)


def _places(music, placed=True):
    """Where each mark of a line of music is, off the top of its staff, by its glyph's name."""
    text = f"\\new Staff {{ \\time 4/4 {PLACE if placed else ''} {music} }}"
    system = layout_score(parse(text).score, LayoutOptions(width=200.0)).systems[0]
    return {
        item.name: (item.x, item.y - system.staff_tops[0])
        for item in system.items
        if isinstance(item, Glyph) and item.name.startswith(("artic", "orna", "finger", "fermata"))
    }


@pytest.mark.parametrize("placed", [True, False])
@pytest.mark.parametrize(
    ("mark", "glyph"),
    [
        (r"\accent", "articAccentAbove"),
        (r"\trill", "ornamentTrill"),
        (r"\fermata", "fermataAbove"),
        ("-3", "fingering3"),
    ],
)
def test_a_mark_is_moved_as_far_as_its_tweak_says(mark, glyph, placed):
    x, y = _places(rf"\stemDown c''4{mark} b' c'' r", placed)[glyph]
    moved = _places(rf"\stemDown c''4-\tweak extra-offset #'(1.5 . 2) {mark} b' c'' r", placed)
    assert moved[glyph] == pytest.approx((x + 1.5, y - 2.0))


def test_what_is_stacked_past_a_moved_mark_stays():
    still = _places(r"\stemDown c''4-.-> b' c'' r")
    moved = _places(r"\stemDown c''4-\tweak extra-offset #'(0 . 2) \staccato-> b' c'' r")
    assert moved["articAccentAbove"] == still["articAccentAbove"]
    assert moved["articStaccatoAbove"][1] == pytest.approx(still["articStaccatoAbove"][1] - 2.0)


def test_only_the_finger_that_is_moved_moves():
    still = _places(r"\stemUp <a'-1 c''-3>4 b' c'' r")
    moved = _places(r"\stemUp <a'-\tweak extra-offset #'(0 . 1.5) -1 c''-3>4 b' c'' r")
    assert moved["fingering3"] == still["fingering3"]
    assert moved["fingering1"][1] == pytest.approx(still["fingering1"][1] - 1.5)

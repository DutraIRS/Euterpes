r"""The moves that ``extra-offset`` asks of the marks and the fingerings of a note."""

import pytest

from euterpes.core.lilypond import parse


def _event(music, index=0):
    return parse(f"{{ {music} }}").score.staves[0].voices[0].events[index]


@pytest.mark.parametrize(
    ("music", "offsets"),
    [
        (r"c'4-\tweak extra-offset #'(1 . 2) \accent", (("Script.accent", 1.0, -2.0),)),
        (r"c'4-\tweak extra-offset #'(1 . 2) ->", (("Script.accent", 1.0, -2.0),)),
        (r"c'4_\tweak extra-offset #'(0 . -1) --", (("Script.tenuto", 0.0, 1.0),)),
        (r"c'4-\tweak extra-offset #'(0 . 1) \trill", (("Script.trill", 0.0, -1.0),)),
        (r"c'4-\tweak extra-offset #'(0 . 1) -3-1", (("Fingering.3", 0.0, -1.0),)),
        (r"<c'-\tweak extra-offset #'(0 . 1) -1 e'-3>4", (("Fingering.1", 0.0, -1.0),)),
        (r"\once \override Script.extra-offset = #'(0 . 1) c'4->", (("Script", 0.0, -1.0),)),
    ],
)
def test_a_move_is_of_the_mark_it_is_written_before(music, offsets):
    event = _event(music)
    assert event.offsets == offsets
    assert event.dynamic_shift == (0.0, 0.0)


@pytest.mark.parametrize("mark", ["->", r"\accent"])
@pytest.mark.parametrize(("side", "above", "below"), [("^", 1, 0), ("_", 0, 1), ("-", 0, 0)])
def test_a_moved_mark_keeps_the_side_before_the_tweak(mark, side, above, below):
    event = _event(rf"c'4{side}\tweak extra-offset #'(0 . 1) {mark}")
    assert event.articulations == ("accent",)
    assert (len(event.forced_above), len(event.forced_below)) == (above, below)


def test_a_moved_fingering_keeps_the_side_before_the_tweak():
    (under,) = _event(r"c'4_\tweak extra-offset #'(0 . 1) -3").notes
    assert (under.finger, under.finger_below) == (3, True)


def test_the_move_of_one_mark_goes_before_that_of_all():
    event = _event(
        r"\override Script.extra-offset = #'(0 . 1) c'4->-\tweak extra-offset #'(0 . 2) \trill"
    )
    assert event.offset("Script.trill") == (0.0, -2.0)
    assert event.offset("Script.accent") == (0.0, -1.0)
    assert event.offset("Fingering.3") == (0.0, 0.0)

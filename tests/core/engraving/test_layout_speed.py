"""What the layout keeps or holds back to be fast leaves nothing behind."""

import contextlib
import gc

from euterpes.core.engraving import LayoutOptions, analysis, layout_score
from euterpes.core.lilypond import parse

MUSIC = r"{ \clef treble c'8[ e' g' e'] \clef bass c8[ e g e] | c'1 }"


def test_staff_positions_are_kept_only_while_a_layout_runs():
    score = parse(MUSIC).score
    staff = score.staves[0]
    events = staff.voices[0].events
    outside = [analysis.positions(event, staff) for event in events]
    with analysis.positions_kept():
        first = [analysis.positions(event, staff) for event in events]
        first[0].append(99)  # a caller's own list: changing it changes nothing kept
        again = [analysis.positions(event, staff) for event in events]
    assert again == outside
    assert analysis._found.get() is None
    layout_score(score, LayoutOptions(width=60.0))
    assert analysis._found.get() is None


def test_the_cycle_search_is_back_after_a_layout_even_one_that_fails():
    score = parse(MUSIC).score
    assert gc.isenabled()
    layout_score(score, LayoutOptions(width=60.0))
    assert gc.isenabled()
    with contextlib.suppress(AttributeError):
        layout_score(score, None)  # type: ignore[arg-type]
    assert gc.isenabled()
    gc.disable()
    try:
        layout_score(score, LayoutOptions(width=60.0))
        assert not gc.isenabled()  # left as the caller had it
    finally:
        gc.enable()

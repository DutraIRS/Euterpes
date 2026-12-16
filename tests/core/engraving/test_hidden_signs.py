r"""Bar lines and time signatures a score takes away, as music written without bars does."""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Line
from euterpes.core.lilypond import parse

MUSIC = r"{ \time 3/4 c'4 d' e' f' g' a' \time 2/4 b' c'' }"


def _drawn(text: str) -> tuple[int, int]:
    """How many upright lines (bar lines) and time signature figures the music shows."""
    layout = layout_score(parse(text).score, LayoutOptions(width=200.0, title=False), None)
    items = [item for system in layout.systems for item in system.items]
    upright = sum(
        1
        for item in items
        if isinstance(item, Line) and item.x1 == item.x2 > 1.0 and item.event_id is None
    )
    figures = sum(
        1 for item in items if isinstance(item, Glyph) and item.name.startswith("timeSig")
    )
    return upright, figures


def test_bar_lines_and_time_signatures_are_drawn_unless_taken_away():
    lines, figures = _drawn(MUSIC)
    assert lines >= 3 and figures == 4


@pytest.mark.parametrize(
    "setting",
    [
        r"\layout { \context { \Score \hide BarLine } }",
        r'\layout { \context { \Staff \remove "Bar_engraver" } }',
        r"\layout { \context { \Score \override BarLine.stencil = ##f } }",
    ],
)
def test_a_layout_without_bar_lines_draws_none(setting: str):
    score = parse(rf"\score {{ {MUSIC} {setting} }}").score
    assert not score.bar_lines and score.time_signatures
    assert _drawn(rf"\score {{ {MUSIC} {setting} }}")[0] == 0


@pytest.mark.parametrize(
    "setting",
    [
        r'\layout { \context { \Staff \remove "Time_signature_engraver" } }',
        r"\layout { \context { \Staff \omit TimeSignature } }",
    ],
)
def test_a_layout_without_time_signatures_draws_none(setting: str):
    score = parse(rf"\score {{ {MUSIC} {setting} }}").score
    assert score.bar_lines and not score.time_signatures
    assert _drawn(rf"\score {{ {MUSIC} {setting} }}")[1] == 0


def test_in_the_music_they_go_for_good_but_once_only_for_one():
    assert not parse(r"{ \omit Staff.TimeSignature c'1 }").score.time_signatures
    assert not parse(r"{ \hide Staff.BarLine c'1 }").score.bar_lines
    assert parse(r"{ \once \omit Staff.TimeSignature c'1 }").score.time_signatures


def test_a_staff_hides_its_own_signs_only():
    """One staff's ``\\with`` takes the time signature and bar lines off that staff alone."""
    hidden = r"\with { \omit TimeSignature \hide BarLine }"
    two = r"<< \new Staff " + hidden + r" { \time 3/4 c'2. d' } \new Staff { c'2. d' } >>"
    lines, figures = _drawn(two)
    plain_lines, plain_figures = _drawn(two.replace(hidden, ""))
    assert figures == plain_figures // 2
    assert lines == plain_lines - 2  # the bar line between the bars and the last one


@pytest.mark.parametrize(
    "setting",
    [
        r"\omit TimeSignature \hide BarLine",
        r'\remove "Time_signature_engraver" \remove "Bar_engraver"',
        r"\remove Time_signature_engraver \remove Bar_engraver",
    ],
)
def test_a_lone_staff_without_signs_keeps_no_room_for_them(setting: str):
    plain = parse(r"\new Staff { \time 3/4 c'2. d' }").score
    bare = parse(r"\new Staff \with { " + setting + r" } { \time 3/4 c'2. d' }").score
    assert not (bare.bar_lines or bare.time_signatures)
    assert plain.bar_lines and plain.time_signatures

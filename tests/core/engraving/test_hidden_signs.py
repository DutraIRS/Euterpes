r"""Bar lines and time signatures a score takes away, as music written without bars does."""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score
from euterpes.core.engraving.notation import CLEF_GLYPHS, MIDDLE_LINE, key_positions
from euterpes.core.engraving.primitives import Line
from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.importers.writing import CLEF_NAMES
from euterpes.core.lilypond import parse
from euterpes.core.pitch import Key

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


def test_a_rhythmic_staff_is_one_line_with_no_clef_or_key():
    """Every note stands on the line, whatever its pitch; the time signature is printed."""
    music = r"{ \key ees \major c'4 g'' r2 | \clef bass \key d \major c'1 }"
    layout = layout_score(
        parse(rf"\new RhythmicStaff {music}").score, LayoutOptions(title=False), None
    )
    items = [item for system in layout.systems for item in system.items]
    level = [i for i in items if isinstance(i, Line) and i.y1 == i.y2 and i.x2 - i.x1 > 10]
    names = [item.name for item in items if isinstance(item, Glyph)]
    assert len(level) == len(layout.systems)
    assert not [name for name in names if "Clef" in name or "accidental" in name]
    heads = {i.y for i in items if isinstance(i, Glyph) and i.name.startswith("notehead")}
    assert heads == {level[0].y1}


def test_bar_lines_and_time_signatures_are_drawn_unless_taken_away():
    lines, figures = _drawn(MUSIC)
    assert lines >= 3 and figures == 4


def test_bars_that_only_change_their_length_print_no_time_signature():
    r"""``\set Timing.measureLength``: bars as long as it says, under the numbers in force."""
    length = r"\set Timing.measureLength = #1/4"
    music = rf"{{ \time 3/8 c'8 d' e' {length} g'4 a'4 }}"
    assert _drawn(music)[1] == 2
    assert _drawn(music.replace(length, r"\time 2/8"))[1] == 4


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


@pytest.mark.parametrize("clef", list(CLEF_GLYPHS))
def test_every_clef_puts_the_signs_of_a_key_on_their_notes(clef):
    """And the clef's sign on its own: middle C, or the G or the F it is named for."""
    for fifths, steps in ((7, [3, 0, 4, 1, 5, 2, 6]), (-7, [6, 2, 5, 1, 4, 0, 3])):
        places = key_positions(Key(fifths), clef)
        assert [(MIDDLE_LINE[clef] + place) % 7 for place in places] == steps
        assert all(-5 <= place <= 5 for place in places)
    glyph, _small, line = CLEF_GLYPHS[clef]
    assert (MIDDLE_LINE[clef] + line) % 7 == {"g": 4, "f": 3, "c": 0}[glyph[0]]


@pytest.mark.parametrize("clef", list(CLEF_NAMES))
def test_every_clef_comes_back_through_musicxml_and_through_text(clef):
    score = parse(rf"{{ \clef {CLEF_NAMES[clef]} c'1 }}").score
    through = read_musicxml(write_musicxml(score).encode())
    for each in (score, through, parse(write_score(through)).score):
        assert each.staves[0].clefs[0].clef is clef

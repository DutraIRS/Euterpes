"""Faults recorded by the library's makers: notation Euterpes leaves out or draws wrongly.

Each fault has a small file in ``tests/fixtures/defects`` and a test that states what
LilyPond draws. A test marked ``xfail`` (strict) fails today; when the fault is fixed the mark
must come off. The status of every fault is in ``status-notation-missing.json`` beside them.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Glyph, Line
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.document import book

DEFECTS = Path(__file__).resolve().parents[2] / "fixtures" / "defects"
STAFF_HEIGHT = 4.0


def _layout(name: str):
    text = (DEFECTS / f"{name}.ly").read_text(encoding="utf-8")
    return layout_score(parse(text).score, LayoutOptions(width=60))


def _items(name: str, system: int | None = None) -> list:
    layout = _layout(name)
    systems = layout.systems if system is None else layout.systems[system : system + 1]
    return [item for each in systems for item in each.items]


def _heads(items: list) -> list[Glyph]:
    found = [item for item in items if isinstance(item, Glyph) and "notehead" in item.name]
    return sorted(found, key=lambda glyph: glyph.x)


def _bar_lines(items: list) -> list[Line]:
    """The upright lines as tall as a staff and as thin as a thin bar line, left to right."""
    found = [
        item
        for item in items
        if isinstance(item, Line)
        and item.x1 == item.x2
        and abs(abs(item.y2 - item.y1) - STAFF_HEIGHT) < 0.01
        and item.width < 0.3
    ]
    return sorted(found, key=lambda line: line.x1)


def _glyphs(items: list, fragment: str) -> list[Glyph]:
    return sorted(
        (item for item in items if isinstance(item, Glyph) and fragment in item.name),
        key=lambda glyph: glyph.x,
    )


def _bar_line_after(items: list, head: Glyph) -> Line:
    return next(line for line in _bar_lines(items) if line.x1 > head.x)


@pytest.mark.xfail(strict=True, reason="F007")
def test_f007_a_clef_change_at_a_bar_end_stands_before_the_bar_line():
    items = _items("F007", 0)
    heads = _heads(items)
    (clef,) = _glyphs(items, "ClefChange")
    assert clef.x < _bar_line_after(items, heads[3]).x1


def test_f027_a_repeated_time_signature_is_printed_each_time():
    """The fault was reported the other way round: LilyPond 2.26 prints one at every ``\\time``."""
    assert len(_glyphs(_items("F027"), "timeSig")) == 3


@pytest.mark.xfail(strict=True, reason="F047")
def test_f047_a_clef_change_at_a_bar_end_stands_before_the_bar_line_of_a_whole_note():
    items = _items("F047")
    heads = _heads(items)
    (clef,) = _glyphs(items, "ClefChange")
    assert clef.x < _bar_line_after(items, heads[1]).x1


def test_f063_a_repeat_bar_in_mid_measure_is_drawn_between_its_notes():
    items = _items("F063")
    heads = _heads(items)
    dots = [glyph for glyph in _glyphs(items, "repeatDots") if heads[1].x < glyph.x < heads[2].x]
    assert dots


@pytest.mark.xfail(strict=True, reason="F079")
def test_f079_a_cross_staff_chord_puts_one_head_in_each_staff():
    layout = _layout("F079")
    system = layout.systems[0]
    heads = _heads(list(system.items))
    assert any(head.y < system.staff_tops[1] for head in heads)
    assert any(head.y > system.staff_tops[1] for head in heads)


@pytest.mark.xfail(strict=True, reason="F087")
def test_f087_a_clef_at_the_end_of_a_line_is_drawn_after_its_last_note():
    items = _items("F087", 0)
    clefs = _glyphs(items, "ClefChange")
    assert clefs
    assert clefs[0].x > _heads(items)[-1].x


def test_f098_a_double_repeat_bar_is_two_thick_lines_with_no_thin_one_between():
    items = _items("F098")
    dots = _glyphs(items, "repeatDots")
    low, high = dots[0].x, dots[1].x
    between = [
        item
        for item in items
        if isinstance(item, Line)
        and item.x1 == item.x2
        and abs(abs(item.y2 - item.y1) - STAFF_HEIGHT) < 0.01
        and low < item.x1 < high
    ]
    assert [line.width > 0.3 for line in between] == [True, True]


@pytest.mark.xfail(strict=True, reason="F099")
def test_f099_a_clef_change_before_a_break_draws_a_cautionary_clef_at_the_line_end():
    items = _items("F099", 0)
    clefs = _glyphs(items, "ClefChange")
    assert clefs
    assert clefs[0].x > _heads(items)[-1].x


def test_f146_a_tweaked_duration_log_opens_only_the_head_it_is_on():
    heads = _heads(_items("F146"))
    first_chord = [head for head in heads if head.x == heads[0].x]
    assert sorted(head.name for head in first_chord) == ["noteheadBlack", "noteheadHalf"]


def test_f152_a_start_repeat_opens_the_first_line_before_its_first_note():
    items = _items("F152")
    first = _heads(items)[0]
    dots = _glyphs(items, "repeatDots")
    thick = [line for line in _bar_lines(items) if line.width > 0.3 or line.x1 < dots[0].x]
    assert dots[0].x < first.x
    assert thick
    assert thick[0].x1 < dots[0].x


@pytest.mark.xfail(strict=True, reason="F203")
def test_f203_a_horizontal_bracket_is_drawn_above_its_group_of_notes():
    items = _items("F203")
    heads = _heads(items)
    top = min(head.y for head in heads)
    reach = heads[-1].x - heads[0].x
    brackets = [
        item
        for item in items
        if isinstance(item, Line)
        and item.y1 == item.y2
        and item.y1 < top
        and abs(item.x2 - item.x1) >= reach
    ]
    assert brackets


def test_f216_a_horizontal_draw_line_is_drawn_between_the_words_either_side():
    header = _layout("F216").header
    lines = [item for item in header if isinstance(item, Line)]
    assert len(lines) == 1
    assert lines[0].y1 == lines[0].y2
    assert lines[0].x2 - lines[0].x1 > 1.0


def test_f225_a_repeat_bar_given_inside_a_cadenza_is_drawn():
    assert len(_glyphs(_items("F225"), "repeatDots")) >= 2


def test_a_plain_bar_line_in_mid_measure_is_one_thin_line_between_its_notes_and_adds_no_bar():
    score = parse("{ c'4 d' \\bar \"|\" e' f' | g'1 | }").score
    layout = layout_score(score, LayoutOptions(width=60))
    items = [item for system in layout.systems for item in system.items]
    heads = _heads(items)
    inside = [line for line in _bar_lines(items) if heads[1].x < line.x1 < heads[2].x]
    assert len(inside) == 1
    assert len(score.bars) == 2


def test_a_mid_measure_bar_line_that_asks_for_nothing_is_not_drawn():
    score = parse("{ c'4 d' \\bar \"\" e' f' | }").score
    layout = layout_score(score, LayoutOptions(width=60))
    items = [item for system in layout.systems for item in system.items]
    heads = _heads(items)
    assert not [line for line in _bar_lines(items) if heads[1].x < line.x1 < heads[2].x]


def test_the_double_repeat_bar_with_two_thick_lines_is_not_the_thin_thick_thin_one():
    thick = parse("{ c'1 \\bar \":..:\" c'1 | }").score.bars[0].barline
    thin = parse("{ c'1 \\bar \":|.|:\" c'1 | }").score.bars[0].barline
    assert thick is not thin
    assert thick.value == ":..:"


@pytest.mark.xfail(strict=True, reason="F231")
def test_f231_a_hairpin_ends_where_after_puts_its_end_mark():
    items = _items("F231")
    heads = _heads(items)
    bar = _bar_line_after(items, heads[1])
    hairpins = [item for item in items if isinstance(item, Line) and item.y1 != item.y2]
    reach = max(max(line.x1, line.x2) for line in hairpins if line.x1 != line.x2)
    assert reach > (heads[1].x + bar.x1) / 2


def test_every_fault_of_the_group_has_a_fixture_that_parses():
    for name in ("F007", "F027", "F047", "F063", "F087", "F098", "F099", "F146", "F152"):
        text = (DEFECTS / f"{name}.ly").read_text(encoding="utf-8")
        assert text.splitlines()[0].startswith(f"% {name}")
        assert book(text)

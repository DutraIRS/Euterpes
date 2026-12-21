r"""Faults of the group "ignored-setting" recorded by the library's makers (E0-5).

Each fault has a small file in ``tests/fixtures/defects`` and one test that says what
LilyPond draws. A test marked ``xfail(strict=True)`` fails today; when the fault is fixed the
mark must be removed. A test without the mark guards a fault that was fixed since it was written.
The statuses are in ``status-ignored-setting.json``.
"""

from __future__ import annotations

import re
from itertools import pairwise
from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.layout import Layout
from euterpes.core.engraving.primitives import Curve, Glyph, Line, Text
from euterpes.core.lilypond import Severity, parse
from euterpes.core.page_scale import staff_space_mm

FIXTURES = Path(__file__).parents[2] / "fixtures" / "defects"
A4_WIDTH_MM = 210.0


def _text(fault: str) -> str:
    return (FIXTURES / f"{fault}.ly").read_text(encoding="utf-8")


def _blocks(fault: str) -> list[str]:
    """The fixture's scores, each one with the file's version line before it."""
    first, _, rest = _text(fault).partition("\n\n")
    header = "\n".join(first.splitlines()[:2])
    body = "\n".join(first.splitlines()[2:])
    return [f"{header}\n{body}\n"] + [
        f"{header}\n{block}\n" for block in rest.split("\n\n") if block
    ]


def _without(text: str, pattern: str) -> str:
    """The same score with the setting ``pattern`` (a regular expression) taken out."""
    return re.sub(pattern, "", text)


def _indent_zero(text: str) -> str:
    """The same score with its negative ``indent`` set to nothing."""
    return re.sub(r"(?<!short-)indent = -[\d.]+\\mm", r"indent = 0\\mm", text)


def _laid(text: str) -> Layout:
    return layout_score(parse(text).score, LayoutOptions(width=90.0, title=False))


def _items(layout: Layout) -> list[object]:
    return [item for system in layout.systems for item in system.items]


def _glyphs(layout: Layout, prefix: str) -> list[Glyph]:
    return [i for i in _items(layout) if isinstance(i, Glyph) and i.name.startswith(prefix)]


def _texts(layout: Layout) -> list[Text]:
    return [i for i in _items(layout) if isinstance(i, Text) and i.text]


def _stems(layout: Layout) -> list[Line]:
    """The stems, left to right: thin upright lines not as long as a line of music is high."""
    found = [
        i
        for i in _items(layout)
        if isinstance(i, Line) and i.x1 == i.x2 and i.width < 0.14 and abs(i.y2 - i.y1) < 12
    ]
    return sorted(found, key=lambda line: line.x1)


def _dashes(layout: Layout) -> list[Line]:
    """The short level strokes of a dashed spanner, left to right."""
    found = [
        i
        for i in _items(layout)
        if isinstance(i, Line) and i.y1 == i.y2 and i.width < 0.15 and i.x2 - i.x1 < 1.5
    ]
    return sorted(found, key=lambda line: line.x1)


def _fingers_beside_heads(layout: Layout) -> list[tuple[Glyph, list[Glyph]]]:
    heads = _glyphs(layout, "notehead")
    return [
        (finger, [head for head in heads if head.event_id == finger.event_id])
        for finger in _glyphs(layout, "fingering")
    ]


def _first_left(text: str) -> float:
    return _laid(text).systems[0].left


def _right_margin_mm(text: str) -> float:
    score = parse(text).score
    assert score.margins_mm is not None
    return score.margins_mm[3]


def _line_width_gap_mm(text: str, line_width_mm: float) -> float:
    """How far the right margin is from what the paper's width and ``line-width`` leave."""
    score = parse(text).score
    assert score.margins_mm is not None
    assert score.line_width_mm == pytest.approx(line_width_mm)
    paper_width = score.paper_mm[0] if score.paper_mm else A4_WIDTH_MM
    return score.margins_mm[3] - (paper_width - score.margins_mm[2] - line_width_mm)


def test_f002_a_negative_indent_moves_the_first_line_left_into_the_margin():
    text = _text("F002")
    assert _first_left(text) < _first_left(_indent_zero(text))


def test_f008_fingering_orientation_up_puts_every_digit_of_a_chord_above_it():
    for finger, heads in _fingers_beside_heads(_laid(_text("F008"))):
        assert finger.y < min(head.y for head in heads)


def test_f013_a_metronome_mark_follows_its_extra_offset():
    text = _text("F013")
    moved = [t for t in _texts(_laid(text)) if "=" in t.text]
    kept = [
        t
        for t in _texts(_laid(_without(text, r"\\once \\override \S+ = #'\([^)]*\)")))
        if "=" in t.text
    ]
    assert abs(moved[0].x - kept[0].x) > 1.0


@pytest.mark.xfail(strict=True, reason="F019")
def test_f019_a_rest_follows_its_staff_position_and_a_pitched_rest_stands_at_its_pitch():
    rests = _glyphs(_laid(_blocks("F019")[0]), "rest")
    assert len({round(rest.y, 3) for rest in rests}) > 1


def test_f019_two_rests_of_two_voices_in_one_staff_stand_apart():
    rests = _glyphs(_laid(_blocks("F019")[1]), "rest")
    assert len(rests) == 2
    assert rests[0].y != rests[1].y


def test_f021_a_tempo_follows_the_extra_offset_of_the_metronome_mark():
    text = _text("F021")
    moved = [t for t in _texts(_laid(text)) if "=" in t.text]
    kept = [
        t
        for t in _texts(_laid(_without(text, r"\\once \\override \S+ = #'\([^)]*\)")))
        if "=" in t.text
    ]
    assert abs(moved[0].x - kept[0].x) > 1.0


def test_f030_fingering_orientation_up_puts_the_digits_of_a_stem_down_chord_above_it():
    for finger, heads in _fingers_beside_heads(_laid(_text("F030"))):
        assert finger.y < min(head.y for head in heads)


def test_f041_a_negative_indent_moves_the_first_line_left_into_the_margin():
    text = _text("F041")
    assert _first_left(text) < _first_left(_indent_zero(text))


def test_f042_fingering_orientation_right_puts_the_digits_right_of_the_chord():
    pairs = _fingers_beside_heads(_laid(_text("F042")))
    assert pairs
    for finger, heads in pairs:
        assert finger.x > max(head.x for head in heads)


def test_f046_the_line_width_of_the_paper_sets_the_width_of_the_line():
    assert _line_width_gap_mm(_text("F046"), 150.0) == pytest.approx(0.0, abs=0.5)


def test_f065_a_tweaked_extra_offset_moves_a_fingering_inside_a_chord():
    text = _text("F065")
    moved = {g.name: g.x for g in _glyphs(_laid(text), "fingering")}
    kept = {
        g.name: g.x
        for g in _glyphs(_laid(_without(text, r"-\\tweak extra-offset #'\([^)]*\) ")), "fingering")
    }
    assert any(abs(moved[name] - kept[name]) > 1.0 for name in kept)


@pytest.mark.xfail(strict=True, reason="F086")
def test_f086_an_empty_staff_padding_keeps_a_fingering_inside_the_staff():
    layout = _laid(_text("F086"))
    top = layout.systems[0].staff_tops[0]
    fingers = _glyphs(layout, "fingering")
    assert fingers
    assert all(top < finger.y < top + 4 for finger in fingers)


@pytest.mark.xfail(strict=True, reason="F095")
def test_f095_a_markup_ottavation_is_printed_instead_of_the_default_text():
    words = [t.text for t in _texts(_laid(_text("F095")))]
    assert "Octave" in words
    assert "8vb" not in words


def test_f114_a_tweaked_extra_offset_moves_the_diminuendo_word():
    text = _text("F114")
    moved = [t for t in _texts(_laid(text)) if t.text.startswith("dim")]
    kept = [
        t
        for t in _texts(_laid(_without(text, r"-\\tweak extra-offset #'\([^)]*\) ")))
        if t.text.startswith("dim")
    ]
    assert abs(moved[0].y - kept[0].y) > 1.0


@pytest.mark.xfail(strict=True, reason="F119")
def test_f119_a_column_follows_its_baseline_skip():
    text = _text("F119")

    def gap(source: str) -> float:
        ys = sorted(t.y for t in _texts(_laid(source)) if t.text in {"1", "2", "3"})
        assert len(ys) == 3
        return ys[1] - ys[0]

    assert gap(text) < gap(_without(text, r"\\override #'\(baseline-skip \. [\d.]+\)"))


def test_f120_the_line_width_of_the_paper_sets_the_width_of_the_line():
    assert _line_width_gap_mm(_text("F120"), 150.0) == pytest.approx(0.0, abs=0.5)


def test_f120_the_orientation_set_before_each_chord_decides_its_digits_side():
    heads = {h.event_id: h.y for h in _glyphs(_laid(_text("F120")), "notehead")}
    pairs = _fingers_beside_heads(_laid(_text("F120")))
    assert pairs
    for finger, beside in pairs:
        if finger.event_id == 0:
            assert finger.y < min(head.y for head in beside)
        else:
            assert finger.y > max(head.y for head in beside)
    assert heads


@pytest.mark.xfail(strict=True, reason="F129")
def test_f129_a_dynamic_spanner_follows_its_dash_period():
    starts = [dash.x1 for dash in _dashes(_laid(_text("F129")))]
    assert len(starts) >= 2
    assert min(b - a for a, b in pairwise(starts)) >= 3.5


def test_f139_a_negative_indent_moves_the_first_line_left_into_the_margin():
    text = _text("F139")
    assert _first_left(text) < _first_left(_indent_zero(text))


def test_f139_the_line_width_of_the_paper_sets_the_width_of_the_line():
    assert _line_width_gap_mm(_text("F139"), 200.0) == pytest.approx(0.0, abs=0.5)


@pytest.mark.xfail(strict=True, reason="F153")
def test_f153_accidental_style_voice_prints_no_natural_for_another_voices_sharp():
    assert not _glyphs(_laid(_text("F153")), "accidentalNatural")


def test_f164_an_indent_is_kept_on_a_staff_that_has_an_instrument_name():
    layout = _laid(_text("F164"))
    score = parse(_text("F164")).score
    indent = 6.95 / staff_space_mm(score)
    assert layout.systems[0].left - layout.systems[1].left >= indent - 0.5


@pytest.mark.xfail(strict=True, reason="F192")
def test_f192_a_layout_that_omits_the_tuplet_number_draws_none():
    assert not _glyphs(_laid(_text("F192")), "tuplet")


@pytest.mark.xfail(strict=True, reason="F204")
def test_f204_a_text_spanner_of_style_line_is_one_unbroken_line():
    dashes = _dashes(_laid(_text("F204")))
    level = [d for d in dashes if d.y1 == dashes[0].y1]
    assert level
    assert all(abs(b.x1 - a.x2) < 1e-6 for a, b in pairwise(level))


def test_f207_a_time_signature_style_belongs_to_its_own_staff():
    names = {g.name for g in _glyphs(_laid(_text("F207")), "timeSig")}
    assert {"timeSigCommon", "timeSig4"} <= names


@pytest.mark.xfail(strict=True, reason="F211")
def test_f211_a_staff_with_a_smaller_staff_space_has_closer_lines():
    layout = _laid(_text("F211"))
    ys = sorted(
        {i.y1 for i in _items(layout) if isinstance(i, Line) and i.y1 == i.y2 and i.x2 - i.x1 > 5}
    )
    assert ys[1] - ys[0] < 1.0


def test_f224_a_tweaked_extra_offset_moves_the_text_script():
    text = _text("F224")
    moved = [t for t in _texts(_laid(text)) if t.text == "Lent"]
    kept = [
        t
        for t in _texts(_laid(_without(text, r"-\\tweak extra-offset #'\([^)]*\) ")))
        if t.text == "Lent"
    ]
    assert abs(moved[0].x - kept[0].x) > 1.0


@pytest.mark.xfail(strict=True, reason="F226")
def test_f226_a_layout_that_removes_the_bar_number_engraver_prints_no_bar_numbers():
    layout = _laid(_blocks("F226")[0])
    assert not [t for t in _texts(layout) if t.text.isdigit()]


@pytest.mark.xfail(strict=True, reason="F226")
def test_f226_the_text_end_mark_command_is_known():
    problems = [d for d in parse(_blocks("F226")[1]).diagnostics if d.severity is not Severity.INFO]
    assert not problems


def test_f229_forcing_a_clef_prints_it_again():
    assert len(_glyphs(_laid(_blocks("F229")[0]), "gClef")) >= 2


@pytest.mark.xfail(strict=True, reason="F229")
def test_f229_an_omitted_clef_change_is_not_drawn():
    assert not _glyphs(_laid(_blocks("F229")[1]), "fClef")


@pytest.mark.xfail(strict=True, reason="F230")
def test_f230_a_set_measure_length_makes_the_bar_that_long():
    assert len(parse(_text("F230")).score.bars) == 1


def test_f243_a_caret_puts_the_accent_above_the_note():
    layout = _laid(_blocks("F243")[0])
    accent = _glyphs(layout, "articAccent")[0]
    assert accent.y < _glyphs(layout, "notehead")[0].y


@pytest.mark.xfail(strict=True, reason="F243")
def test_f243_a_script_direction_up_puts_the_accent_above_the_note():
    layout = _laid(_blocks("F243")[1])
    accent = _glyphs(layout, "articAccent")[0]
    assert accent.y < _glyphs(layout, "notehead")[0].y


def test_f244_a_caret_puts_a_slur_above_the_notes():
    layout = _laid(_text("F244"))
    curves = [i for i in _items(layout) if isinstance(i, Curve)]
    assert curves
    assert curves[0].start[1] < min(head.y for head in _glyphs(layout, "notehead"))


def test_f277_dynamic_up_puts_hairpins_above_the_staff():
    layout = _laid(_text("F277"))
    top = layout.systems[0].staff_tops[0]
    hairpins = [i for i in _items(layout) if isinstance(i, Line) and i.x1 != i.x2 and i.y1 != i.y2]
    assert hairpins
    assert all(max(line.y1, line.y2) < top for line in hairpins)


def test_f283_a_once_stem_up_holds_for_one_note_only():
    ups = [stem.y2 < stem.y1 for stem in _stems(_laid(_text("F283")))]
    assert ups == [True, False, False, False]


@pytest.mark.xfail(strict=True, reason="F284")
def test_f284_a_stem_down_after_a_stem_up_makes_a_kneed_beam():
    ups = [stem.y2 < stem.y1 for stem in _stems(_laid(_text("F284")))]
    assert ups == [True, False]


def test_f290_a_tweaked_x_offset_moves_a_dynamic():
    text = _text("F290")
    moved = _glyphs(_laid(text), "dynamicMF")
    kept = _glyphs(_laid(_without(text, r"-\\tweak X-offset #4 ")), "dynamicMF")
    assert abs(moved[0].x - kept[0].x) > 1.0


def test_f290_a_dynamic_after_an_override_of_its_line_spanner_is_still_drawn():
    assert _glyphs(_laid(_text("F290")), "dynamicF")


def test_f303_tuplet_down_puts_the_number_below_the_notes():
    layout = _laid(_text("F303"))
    number = _glyphs(layout, "tuplet")[0]
    assert number.y > max(head.y for head in _glyphs(layout, "notehead"))


def test_f311_a_fingering_with_avoid_slur_outside_stands_above_the_slur():
    layout = _laid(_text("F311"))
    curve = next(i for i in _items(layout) if isinstance(i, Curve))
    finger = _glyphs(layout, "fingering")[0]
    assert finger.y < min(curve.start[1], curve.end[1])


@pytest.mark.xfail(strict=True, reason="F331")
def test_f331_a_text_spanner_with_direction_down_is_drawn_under_the_staff():
    layout = _laid(_text("F331"))
    bottom = layout.systems[0].staff_tops[0] + 4
    dashes = _dashes(layout)
    assert dashes
    assert all(dash.y1 > bottom for dash in dashes)

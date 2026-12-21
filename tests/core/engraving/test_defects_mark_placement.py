"""Where marks go: the faults of the library's makers in the group "mark-placement".

Each test lays out the small file ``tests/fixtures/defects/F###.ly`` and states what LilyPond
draws. A test marked ``xfail`` names a fault that still holds; when it is fixed, ``strict``
makes the file complain until the mark is removed. See ``status-mark-placement.json``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.layout import Layout, System
from euterpes.core.engraving.primitives import Glyph, Line, Polygon, Text
from euterpes.core.lilypond import parse

DEFECTS = Path(__file__).resolve().parents[2] / "fixtures" / "defects"


def _layout(fault: str) -> Layout:
    text = (DEFECTS / f"{fault}.ly").read_text(encoding="utf-8")
    return layout_score(parse(text).score, LayoutOptions(width=90))


def _items(layout: Layout, system: int = 0) -> list[object]:
    return list(layout.systems[system].items)


def _glyphs(system: System, prefix: str) -> list[Glyph]:
    return [i for i in system.items if isinstance(i, Glyph) and i.name.startswith(prefix)]


def _texts(system: System, words: str) -> list[Text]:
    return [i for i in system.items if isinstance(i, Text) and i.text == words]


def _bar_lines(system: System) -> list[float]:
    """The x of each bar line of the first staff, left to right."""
    top = system.staff_tops[0]
    xs = {
        round(i.x1, 3)
        for i in system.items
        if isinstance(i, Line)
        and i.x1 == i.x2
        and 0.15 <= i.width <= 0.17
        and abs(i.y1 - top) < 1e-6
        and i.y2 - i.y1 > 3.5
    }
    return sorted(xs)


def _dashes(system: System) -> list[Line]:
    """The short horizontal strokes of a dashed line, above or below the staves."""
    return [
        i
        for i in system.items
        if isinstance(i, Line)
        and i.y1 == i.y2
        and abs(i.width - 0.13) < 0.005
        and i.x2 - i.x1 < 1.5
    ]


def _hooks(system: System) -> list[Line]:
    """The short upright ends of a bracket (an octave line's hook)."""
    return [
        i
        for i in system.items
        if isinstance(i, Line)
        and i.x1 == i.x2
        and abs(i.width - 0.13) < 0.005
        and abs(i.y2 - i.y1) < 1.2
    ]


def _hairpin_end(system: System) -> float:
    ends = [
        max(i.x1, i.x2)
        for i in system.items
        if isinstance(i, Line) and i.x1 != i.x2 and i.y1 != i.y2 and abs(i.width - 0.13) < 0.005
    ]
    return max(ends)


@pytest.mark.xfail(strict=True, reason="F004")
def test_f004_an_ottavation_setting_gives_the_bracket_its_label() -> None:
    system = _layout("F004").systems[0]
    assert _texts(system, "8")


def test_f010_a_text_spanner_of_a_voice_on_the_other_staff_is_drawn_above_the_upper_staff() -> None:
    system = _layout("F010").systems[0]
    assert _texts(system, "8")
    assert max(dash.y1 for dash in _dashes(system)) < system.staff_tops[0]


@pytest.mark.xfail(strict=True, reason="F018")
def test_f018_a_tempo_stands_within_one_and_a_half_spaces_of_the_staff() -> None:
    system = _layout("F018").systems[0]
    tempo = next(i for i in system.items if isinstance(i, Text) and "Allegro" in i.text)
    assert system.staff_tops[0] - tempo.y < 1.5


@pytest.mark.xfail(strict=True, reason="F081")
def test_f081_a_tempo_is_set_in_the_size_lilypond_uses() -> None:
    system = _layout("F081").systems[0]
    tempo = next(i for i in system.items if isinstance(i, Text) and "Allegro" in i.text)
    assert tempo.size >= 2.0


def test_f084_a_markup_over_an_octave_line_does_not_move_the_bracket() -> None:
    with_markup = _layout("F084").systems[0]
    without = _layout("F025").systems[0]
    assert {dash.y1 for dash in _dashes(with_markup)} == {dash.y1 for dash in _dashes(without)}


@pytest.mark.xfail(strict=True, reason="F090")
def test_f090_an_octave_line_that_crosses_a_line_break_has_no_hook_at_the_first_line_end() -> None:
    layout = _layout("F090")
    assert len(layout.systems) >= 2
    assert not _hooks(layout.systems[0])


def test_f094_an_octave_line_over_a_repeat_bar_line_is_one_line_with_one_hook() -> None:
    system = _layout("F094").systems[0]
    assert len(_hooks(system)) == 1


def test_f102_a_markup_on_a_beamed_note_stands_above_the_staff() -> None:
    system = _layout("F102").systems[0]
    (dolce,) = _texts(system, "dolce")
    assert dolce.y < system.staff_tops[0]


@pytest.mark.xfail(strict=True, reason="F110")
def test_f110_a_markup_of_a_dynamic_placed_up_stands_above_the_staff() -> None:
    system = _layout("F110").systems[0]
    (piano,) = _glyphs(system, "dynamicPiano")
    assert piano.y < system.staff_tops[0]


def test_f111_a_dynamic_inside_a_line_markup_is_drawn_with_its_words() -> None:
    system = _layout("F111").systems[0]
    (forte,) = _glyphs(system, "dynamicForte")
    (words,) = _texts(system, "cresc.")
    assert forte.y < system.staff_tops[0]
    assert words.x > forte.x


def test_f115_a_dashed_text_line_stays_above_the_beams_of_cross_staff_notes() -> None:
    system = _layout("F115").systems[0]
    beams = [i for i in system.items if isinstance(i, Polygon)]
    assert beams
    highest_beam = min(y for beam in beams for _x, y in beam.points)
    assert max(dash.y1 for dash in _dashes(system)) < highest_beam


def test_f116_a_dynamic_up_on_the_lower_staff_stands_between_the_staves() -> None:
    system = _layout("F116").systems[0]
    (piano,) = _glyphs(system, "dynamicPiano")
    assert system.staff_tops[0] + 4 < piano.y < system.staff_tops[1]


def test_f117_dynamics_down_on_the_upper_staff_stand_between_the_staves() -> None:
    system = _layout("F117").systems[0]
    dynamics = _glyphs(system, "dynamic")
    assert len(dynamics) == 2
    for dynamic in dynamics:
        assert system.staff_tops[0] + 4 < dynamic.y < system.staff_tops[1]


def test_f138_a_text_up_on_a_lower_staff_note_stands_between_the_staves() -> None:
    system = _layout("F138").systems[0]
    (simile,) = _texts(system, "simile")
    assert system.staff_tops[0] + 4 < simile.y < system.staff_tops[1]


def test_f140_a_text_span_over_a_line_break_is_drawn_to_the_end_of_the_first_line() -> None:
    layout = _layout("F140")
    assert len(layout.systems) == 2
    first = layout.systems[0]
    assert _texts(first, "cresc.")
    assert max(dash.x2 for dash in _dashes(first)) >= _bar_lines(first)[-1] - 3


@pytest.mark.xfail(strict=True, reason="F158")
def test_f158_an_octave_line_open_at_a_line_break_has_no_hook_at_the_first_line_end() -> None:
    layout = _layout("F158")
    assert len(layout.systems) >= 2
    assert not _hooks(layout.systems[0])


def test_f193_a_forced_up_accent_on_a_staff_crossing_note_stands_above_the_top_staff() -> None:
    system = _layout("F193").systems[0]
    (accent,) = _glyphs(system, "articAccentAbove")
    assert accent.y < system.staff_tops[0]


@pytest.mark.xfail(strict=True, reason="F205")
def test_f205_a_breath_mark_in_a_spacer_voice_is_drawn() -> None:
    system = _layout("F205").systems[0]
    assert _glyphs(system, "breathMark")


@pytest.mark.xfail(strict=True, reason="F206")
def test_f206_a_breath_mark_before_a_bar_line_stands_by_the_bar_line() -> None:
    system = _layout("F206").systems[0]
    (breath,) = _glyphs(system, "breathMark")
    assert abs(_bar_lines(system)[0] - breath.x) < 3


@pytest.mark.xfail(strict=True, reason="F223")
def test_f223_a_mark_before_a_bar_line_stands_over_the_bar_line() -> None:
    system = _layout("F223").systems[0]
    (fermata,) = _glyphs(system, "fermata")
    assert abs(_bar_lines(system)[0] - fermata.x) < 2.5


@pytest.mark.xfail(strict=True, reason="F233")
def test_f233_a_tuplet_command_over_four_groups_gets_four_numbers() -> None:
    system = _layout("F233").systems[0]
    assert len(_glyphs(system, "tuplet3")) >= 4


def test_f273_a_dynamic_under_a_slur_stands_close_under_the_staff() -> None:
    system = _layout("F273").systems[0]
    (piano,) = _glyphs(system, "dynamicPiano")
    bottom = system.staff_tops[0] + 4
    assert bottom < piano.y < bottom + 5


def test_f306_a_dynamic_on_the_first_note_of_a_slur_below_stands_under_the_slur() -> None:
    from euterpes.core.engraving.primitives import Curve

    system = _layout("F306").systems[0]
    (forte,) = _glyphs(system, "dynamicForte")
    (slur,) = [i for i in system.items if isinstance(i, Curve)]
    assert forte.y > max(slur.control1[1], slur.control2[1])


@pytest.mark.xfail(strict=True, reason="F329")
def test_f329_after_grace_notes_stand_before_the_bar_line() -> None:
    system = _layout("F329").systems[0]
    grace_beams = [i for i in system.items if isinstance(i, Polygon)]
    assert grace_beams
    assert max(x for beam in grace_beams for x, _y in beam.points) < _bar_lines(system)[0]


@pytest.mark.xfail(strict=True, reason="F330")
def test_f330_a_hairpin_ended_inside_simultaneous_music_stops_in_the_second_bar() -> None:
    system = _layout("F330").systems[0]
    assert _hairpin_end(system) < _bar_lines(system)[1]


@pytest.mark.xfail(strict=True, reason="F336")
def test_f336_a_grace_slash_crosses_the_upper_half_of_the_stem() -> None:
    system = _layout("F336").systems[0]
    stem = next(
        i
        for i in system.items
        if isinstance(i, Line) and i.x1 == i.x2 and abs(i.width - 0.12) < 0.005
    )
    slash = next(
        i
        for i in system.items
        if isinstance(i, Line) and i.x1 != i.x2 and abs(i.width - 0.14) < 0.005
    )
    assert (slash.y1 + slash.y2) / 2 < (stem.y1 + stem.y2) / 2

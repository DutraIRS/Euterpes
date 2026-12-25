r"""Marks moved by ``extra-offset``, as a ``\tweak`` or an ``\override`` asks."""

from __future__ import annotations

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Glyph, Text
from euterpes.core.lilypond import Severity, parse


def _laid(text: str) -> tuple[list[object], float]:
    """The items of the first line, and the top of its staff."""
    layout = layout_score(parse(text).score, LayoutOptions(width=90.0, title=False))
    system = layout.systems[0]
    return list(system.items), system.staff_tops[0]


def _dynamics(text: str) -> list[float]:
    items, top = _laid(text)
    return [i.y - top for i in items if isinstance(i, Glyph) and i.name.startswith("dynamic")]


def _tempos(text: str) -> list[float]:
    items, top = _laid(text)
    return [i.y - top for i in items if isinstance(i, Text) and "=" in i.text]


def _fingers(text: str) -> list[float]:
    items, _top = _laid(text)
    return [i.x for i in items if isinstance(i, Glyph) and i.name.startswith("fingering")]


def test_an_override_of_the_fingering_offset_moves_only_the_next_note_fingering():
    kept = _fingers("{ c'4-1 d'4-2 }")
    moved = _fingers("{ \\once \\override Fingering.extra-offset = #'(2 . 0) c'4-1 d'4-2 }")
    assert moved[0] == pytest.approx(kept[0] + 2.0)
    assert moved[1] == pytest.approx(kept[1])


def test_a_tweaked_y_offset_moves_a_dynamic():
    kept = _dynamics("{ c'1\\mf }")
    moved = _dynamics("{ c'1-\\tweak Y-offset #2 \\mf }")
    assert moved[0] == pytest.approx(kept[0] - 2.0)


def test_a_persistent_override_of_the_tempo_offset_moves_every_tempo():
    plain = "{ \\tempo 4=60 c'1 \\tempo 4=80 c'1 }"
    move = "\\override Score.MetronomeMark.extra-offset = #'(0 . -3)"
    text = f"{{ {move} \\tempo 4=60 c'1 \\tempo 4=80 c'1 }}"
    kept, moved = _tempos(plain), _tempos(text)
    assert len(kept) == len(moved) == 2
    assert [m - k for k, m in zip(kept, moved, strict=True)] == pytest.approx([3.0, 3.0])


def test_a_tweaked_fingering_of_one_note_leaves_the_next_note_where_it_was():
    kept = _fingers("{ c'4-1 d'4-2 }")
    moved = _fingers("{ c'4-\\tweak extra-offset #'(2 . 0) -1 d'4-2 }")
    assert moved[0] == pytest.approx(kept[0] + 2.0)
    assert moved[1] == pytest.approx(kept[1])


def test_a_dynamic_standing_apart_from_its_note_is_read_and_not_warned_about():
    result = parse("{ c'1 \\once \\override DynamicLineSpanner.Y-offset = #6 \\f }")
    assert result.score.staves[0].voices[0].events[0].dynamic == "f"
    assert not [d for d in result.diagnostics if "Unknown" in d.message]
    assert all(d.severity is Severity.INFO for d in result.diagnostics)

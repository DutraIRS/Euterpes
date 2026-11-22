"""Slurs, articulations, fermatas, trills and dynamics are drawn on the staff."""

import itertools

import pytest

from euterpes.core.engraving import Curve, Glyph, LayoutOptions, Line, layout_score
from euterpes.core.engraving.notation import y_of
from euterpes.core.lilypond import parse


def _items(text, width=120.0):
    layout = layout_score(parse(text).score, LayoutOptions(width=width, title=False))
    return [item for system in layout.systems for item in system.items]


def _glyphs(items):
    return [item.name for item in items if isinstance(item, Glyph)]


def test_a_slur_is_one_curve_from_its_first_note_to_its_last():
    plain = _items(r"{ c'4 d' e' f' }")
    slurred = _items(r"{ c'4( d' e' f') }")
    assert (
        sum(isinstance(i, Curve) for i in slurred) == sum(isinstance(i, Curve) for i in plain) + 1
    )


def test_a_slur_sits_on_the_head_side_opposite_the_stems():
    (arc,) = [i for i in _items(r"{ c'4( d' e' f') }") if isinstance(i, Curve)]
    heads = [
        i for i in _items(r"{ c'4 d' e' f' }") if isinstance(i, Glyph) and "notehead" in i.name
    ]
    assert arc.control1[1] > max(head.y for head in heads)  # stems up: the slur is below


def test_nested_slurs_make_two_curves_and_a_slur_over_a_line_break_two_halves():
    nested = _items(r"{ c'4( d'( e' f') g') }")
    assert sum(isinstance(i, Curve) for i in nested) == 2
    long = r"{ " + " ".join("c'4" if i else "c'4(" for i in range(40)) + r" c'4) }"
    assert sum(isinstance(i, Curve) for i in _items(long, width=40)) >= 2


def test_articulations_fermata_trill_and_dynamics_are_drawn():
    names = _glyphs(_items(r"{ c'4-. d'->\f e'--\fermata f'\trill g'\pp }"))
    for wanted in (
        "articStaccatoBelow",
        "articAccentBelow",
        "articTenutoBelow",
        "fermataAbove",
        "ornamentTrill",
        "dynamicForte",
        "dynamicPP",
    ):
        assert wanted in names


def test_articulations_go_above_when_the_stem_points_down():
    assert "articStaccatoAbove" in _glyphs(_items(r"{ b''4-. }"))


def test_a_note_without_marks_draws_none():
    names = _glyphs(_items(r"{ c'4 d' }"))
    assert not [n for n in names if n.startswith(("artic", "dynamic", "fermata", "ornament"))]


def _boxes(items, event_id):
    from euterpes.core.engraving import metrics

    return [
        (g.name, g.y + metrics.box(g.name).top, g.y + metrics.box(g.name).bottom)
        for g in items
        if isinstance(g, Glyph) and g.event_id == event_id
    ]


def test_stacked_articulations_never_overlap_each_other():
    boxes = [
        (name, top, bottom)
        for name, top, bottom in _boxes(_items(r"{ c'4-.->-^ r1 }"), 0)
        if name.startswith("artic")
    ]
    nearest_first = sorted(boxes, key=lambda b: b[1])
    for (_, _t, bottom), (_, top, _b) in itertools.pairwise(nearest_first):
        assert top >= bottom  # each mark starts below the previous one ends


def test_a_fermata_sits_clear_above_the_head_side_articulations():
    boxes = _boxes(_items(r"\relative c' { c'4\fermata-.-> r1 }"), 0)
    fermata = next(b for b in boxes if b[0] == "fermataAbove")
    head_side = [b for b in boxes if b[0].startswith("artic")]
    assert all(fermata[2] <= b[1] for b in head_side)  # its lowest edge is above every mark


def test_a_clef_change_inside_a_bar_governs_only_the_notes_after_it():
    score = parse(r"{ \time 4/4 c'4 a f \clef bass d | c1 }").score
    items = [
        i
        for system in layout_score(score, LayoutOptions(width=120, title=False)).systems
        for i in system.items
    ]
    staff_lines = [i for i in items if isinstance(i, Line) and i.x2 - i.x1 > 5]
    top = min(i.y1 for i in staff_lines)
    heads = {i.event_id: i for i in items if isinstance(i, Glyph) and i.name.startswith("notehead")}
    assert heads[2].y == pytest.approx(y_of(-10, top))  # F3 in the treble clef: 3 ledgers down
    assert heads[3].y == pytest.approx(y_of(0, top))  # D3 after the change: the bass middle line
    small = next(i for i in items if isinstance(i, Glyph) and i.name == "fClefChange")
    assert heads[2].x < small.x < heads[3].x  # the small clef stands between the two

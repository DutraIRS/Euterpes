"""Slurs, articulations, fermatas, trills and dynamics are drawn on the staff."""

from euterpes.core.engraving import Curve, Glyph, LayoutOptions, layout_score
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

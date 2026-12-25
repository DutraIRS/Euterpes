r"""The marks at a note as LilyPond stacks them, in a file that places its own lines.

The numbers are LilyPond 2.26's, read from its PDF of the same music in staff spaces: how far
right of the head's middle each mark's own is, and how far under the staff's top line.
"""

from dataclasses import replace
from types import SimpleNamespace

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Line, layout_score, metrics
from euterpes.core.engraving.scripts import in_a_space, is_above
from euterpes.core.lilypond import parse

PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
)


def _items(music, near=True):
    text = f"\\new Staff {{ \\time 4/4 {PLACE if near else ''} {music} }}"
    system = layout_score(parse(text).score, LayoutOptions(width=200.0)).systems[0]
    top = system.staff_tops[0]
    return [replace(item, y=item.y - top) for item in system.items if isinstance(item, Glyph)]


def _marks(music, near=True):
    """The marks of each note from the left, from the top down: their names and places."""

    def middle(item):
        box = metrics.box(item.name)
        return item.x + (box.left + box.right) / 2, item.y + (box.top + box.bottom) / 2

    items = [item for item in _items(music, near) if item.event_id is not None]
    heads = sorted({round(middle(i)[0], 2) for i in items if i.name.startswith("notehead")})
    kinds = ("artic", "fermata", "ornament", "strings", "fingering")
    marks = [(*middle(item), item.name) for item in items if item.name.startswith(kinds)]
    return [
        [
            (name, x - head, y)
            for x, y, name in sorted(marks, key=lambda mark: mark[1])
            if abs(x - head) < 1.4
        ]
        for head in heads
    ]


@pytest.mark.parametrize(
    ("music", "heights"),
    [
        (r"g'4-. e'-. d''-. b''-.", [[4.5], [4.94], [-0.5], [-2.45]]),
        (r"g'4-- e'-- d''-- b''--", [[4.5], [4.82], [-0.5], [-2.33]]),
        (r"a'4-- a'-. b'-- c''-!", [[3.5], [3.5], [0.5], [0.02]]),
        (r"g'4-> e'-> d''-> b''->", [[4.67], [5.16], [-0.67], [-2.67]]),
        (r"g'4-^ e'-! d''-^ b''-!", [[5.05], [5.27], [-1.05], [-2.77]]),
        (r"g'4\fermata b''\turn e'\upbow r", [[-1.67], [-2.77], [-1.34]]),
        (
            r"g'4-.-> d''-.-> d''---. d''-.\fermata",
            [[4.5, 5.2], [-1.2, -0.5], [-0.98, -0.5], [-1.93, -0.5]],
        ),
        (r"g'4_\fermata d''_\fermata g'_. d''^\fermata", [[5.27], [5.66], [4.5], [-1.28]]),
        (r"g'8-.[ a'-.] d''8->[ e''->] r2", [[4.5], [3.5], [-0.67], [-0.67]]),
        (r"d''16-.[ e''-. f''-. g''-.] r4 r2", [[-0.5], [-0.5], [-0.95], [-1.45]]),
        (r"g'1->", [[4.67]]),
        (
            r"<< { g'4-> g'\fermata g'2-- } \\ { e'4-> e'\fermata e'2-- } >>",
            [[-1.12, 7.28], [-1.67, 7.83], [-0.78, 6.94]],
        ),
    ],
    ids=[
        "dots",
        "dashes",
        "spaces",
        "accents",
        "wedges",
        "signs",
        "stacks",
        "sides",
        "beams",
        "semiquavers",
        "whole",
        "voices",
    ],
)
def test_marks_stand_where_lilypond_has_them(music, heights):
    found = [[y for _name, _x, y in marks] for marks in _marks(music) if marks]
    assert found == [[pytest.approx(height, abs=0.15) for height in stack] for stack in heights], (
        "Bravura's marks are not quite as tall as Feta's"
    )


def test_a_dot_past_a_stem_stands_over_the_stem_and_other_marks_over_the_head():
    dot, wedge, accent, both = _marks(r"g'4^. d''_! g'^> g'^.^>")
    assert [x for _name, x, _y in dot + wedge] == pytest.approx([0.59, -0.58], abs=0.07)
    assert [y for _name, _x, y in dot + wedge] == pytest.approx([-0.9, 5.27], abs=0.1)
    assert [x for _name, x, _y in accent + both] == pytest.approx([0.0] * 3, abs=0.02)


def test_the_marks_of_a_note_are_in_lilyponds_order_whatever_the_files():
    (first,) = [
        [name for name, *_ in marks] for marks in _marks(r"d''1\fermata\upbow\trill-3->---.")
    ]
    assert first == [
        "stringsUpBow",
        "fermataAbove",
        "ornamentTrill",
        "fingering3",
        "articAccentAbove",
        "articTenutoAbove",
        "articStaccatoAbove",
    ]


def test_the_little_hairpins_of_an_espressivo_stand_off_the_staff():
    text = f"\\new Staff {{ \\time 4/4 {PLACE} d''1\\espressivo }}"
    system = layout_score(parse(text).score, LayoutOptions(width=200.0)).systems[0]
    sloped = [i for i in system.items if isinstance(i, Line) and i.y1 != i.y2 and i.x1 != i.x2]
    middles = {round((i.y1 + i.y2) / 2 - system.staff_tops[0], 1) for i in sloped}
    assert len(sloped) == 4
    assert max(max(i.y1, i.y2) for i in sloped) - system.staff_tops[0] == pytest.approx(
        -0.25, abs=0.02
    )
    assert len(middles) == 2


def test_the_page_of_the_program_keeps_its_own_places():
    assert _marks(r"d''4-> r r2", near=False) != _marks(r"d''4-> r r2")


@pytest.mark.parametrize(
    ("y", "away", "found"),
    [
        (12.2, 1, 12.5),
        (12.5, 1, 12.5),
        (12.2, -1, 11.5),
        (12.0, -1, 11.5),
        (14.5, 1, 14.5),
        (14.6, 1, 14.6),
        (9.5, -1, 9.5),
        (9.4, -1, 9.4),
    ],
)
def test_a_mark_goes_into_the_next_space_of_the_staff(y, away, found):
    assert in_a_space(y, 10.0, away) == found


@pytest.mark.parametrize(
    ("name", "forced", "number", "up", "above"),
    [
        ("accent", "", 0, True, False),
        ("accent", "", 0, False, True),
        ("accent", "above", 0, True, True),
        ("accent", "below", 0, False, False),
        ("fermata", "", 0, True, True),
        ("fermata", "", 2, False, False),
        ("accent", "", 1, True, True),
        ("accent", "above", 2, False, True),
    ],
)
def test_the_side_of_a_mark(name, forced, number, up, above):
    event = SimpleNamespace(
        forced_above=(name,) if forced == "above" else (),
        forced_below=(name,) if forced == "below" else (),
    )
    assert is_above(SimpleNamespace(event=event, number=number), name, up) is above

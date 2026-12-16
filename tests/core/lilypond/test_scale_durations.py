r"""``\scaleDurations`` changes how long notes last without marking them as a tuplet."""

from fractions import Fraction

import pytest

from euterpes.core.lilypond import parse


@pytest.mark.parametrize("factor", ["#'(4 . 5)", "4/5"])
def test_notes_take_the_scaled_length_and_print_no_number(factor):
    result = parse(rf"{{ \time 2/4 \scaleDurations {factor} {{ c'8 d' e' f' g' }} | a'2 }}")
    events = list(result.score.events())
    assert [event.length for event in events[:5]] == [Fraction(1, 10)] * 5
    assert events[5].onset == Fraction(1, 2)
    assert not events[0].tuplets[0].number and not events[0].tuplets[0].bracket
    assert not result.diagnostics


def test_the_first_group_is_numbered_with_simile_so_the_page_shows_what_they_are():
    """LilyPond prints nothing; a reader, or a scan reader, would take them for plain notes."""
    from euterpes.core.engraving import LayoutOptions, Text, layout_score
    from euterpes.core.engraving.primitives import Glyph

    bar = r"c''8[ d'' e'' f'' g''] a''[ g'' f'' e'' d'']"
    text = rf"{{ \time 2/2 \scaleDurations 4/5 {{ {bar} | {bar} }} }}"
    items = [
        item
        for system in layout_score(parse(text).score, LayoutOptions(width=110.0)).systems
        for item in system.items
    ]
    numbers = [item for item in items if isinstance(item, Glyph) and item.name == "tuplet5"]
    similes = [item for item in items if isinstance(item, Text) and item.text == "sim."]
    assert len(numbers) == 1 and len(similes) == 1
    assert similes[0].x > numbers[0].x and similes[0].y == numbers[0].y


def test_a_factor_that_is_not_one_is_reported_and_the_notes_kept():
    result = parse(r"{ \scaleDurations 0/5 { c'4 } }")
    assert [event.length for event in result.score.events()] == [Fraction(1, 4)]
    assert result.diagnostics

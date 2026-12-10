r"""Bar numbers start each line after the first, unless the score omits them."""

import pytest

from euterpes.core.engraving import LayoutOptions, Text, TextStyle, layout_score
from euterpes.core.lilypond import parse

MUSIC = r"{ c'1 d' e' \break f' g' }"


def _numbers(text: str) -> list[str]:
    layout = layout_score(parse(text).score, LayoutOptions(width=90.0, title=False), None)
    return [
        item.text
        for system in layout.systems
        for item in system.items
        if isinstance(item, Text) and item.style is TextStyle.ITALIC and item.size == 1.3
    ]


def test_each_line_after_the_first_starts_with_its_bar_number():
    assert _numbers(MUSIC) == ["4"]


@pytest.mark.parametrize(
    "setting",
    [
        r"\layout { \context { \Score \omit BarNumber } }",
        r"\layout { \context { \Score \override BarNumber.stencil = ##f } }",
        r"\layout { \context { \Score \hide BarNumber } }",
    ],
)
def test_a_layout_that_omits_bar_numbers_prints_none(setting: str):
    assert _numbers(rf"\score {{ {MUSIC} {setting} }}") == []


def test_bar_numbers_omitted_in_the_music_print_none():
    assert _numbers(r"{ \omit Score.BarNumber c'1 d' e' \break f' g' }") == []

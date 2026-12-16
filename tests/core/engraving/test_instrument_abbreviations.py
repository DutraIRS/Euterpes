"""Instrument names as LilyPond prints them: the full name on the first line, the short after."""

from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.pages import page_breaks
from euterpes.core.engraving.primitives import Text
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.paper import indents
from euterpes.paths import resource_path

SOURCE = r"""
<<
  \new Staff \with { shortInstrumentName = "Fl." instrumentName = "Flute" }
    { c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 }
  \new Staff \with { instrumentName = "Oboe" }
    { c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 c'1 }
>>
"""


def _words(system):
    return [item.text for item in system.items if isinstance(item, Text)]


def test_short_name_is_parsed_independently_of_the_full_name():
    flute, oboe = parse(SOURCE).score.staves
    assert (flute.instrument, flute.short_instrument) == ("Flute", "Fl.")
    assert (oboe.instrument, oboe.short_instrument) == ("Oboe", "")
    only_short = parse(r'\new Staff \with { shortInstrumentName = "Cl." } { c1 }').score.staves[0]
    assert (only_short.instrument, only_short.short_instrument) == ("", "Cl.")
    escaped = parse(r'\new Staff \with { shortInstrumentName = "V. \"I\"" } { c1 }')
    assert escaped.score.staves[0].short_instrument == 'V. "I"'


def test_short_name_set_in_a_staff_is_read_at_the_start():
    score = parse(
        r'<< \new Staff \with { instrumentName = "Flute" }'
        r' { \set Staff.shortInstrumentName = #"Fl." c1 }'
        r' \new Staff \with { instrumentName = "Oboe" } { c1 } >>'
    ).score
    assert [staff.short_instrument for staff in score.staves] == ["Fl.", ""]


def test_beethoven_score_has_full_names_first_then_short_ones():
    name = "beethoven-symphony-no-5-i-allegro-con-brio"
    text = (Path(resource_path("library_seed")) / name / f"{name}.ly").read_text(encoding="utf-8")
    score = parse(text).score
    assert [staff.short_instrument for staff in score.staves] == [
        "Fl",
        "Ob",
        "Cl",
        "Fa",
        "Co",
        "Tb",
        "Ti",
        "Vi1",
        "Vi2",
        "Va",
        "Vc",
        "Cb",
    ]
    layout = layout_score(score, LayoutOptions(width=90, title=False, hide_empty_staves=False))
    first, second = layout.systems[:2]
    assert "Flauti" in _words(first) and "Fl" not in _words(first)
    assert "Fl" in _words(second) and "Flauti" not in _words(second)


@pytest.mark.parametrize("repeat", [False, True])
def test_later_lines_show_the_short_name_or_nothing_unless_repeated(repeat):
    score = parse(SOURCE).score
    layout = layout_score(
        score, LayoutOptions(width=30, title=False, repeat_instrument_names=repeat)
    )
    assert len(layout.systems) >= 3
    first, *later = layout.systems
    assert {"Flute", "Oboe"} <= set(_words(first)) and "Fl." not in _words(first)
    for system in later:
        words = _words(system)
        assert "Fl." in words and "Flute" not in words
        assert ("Oboe" in words) == repeat


def test_the_last_page_keeps_its_footer():
    score = parse(r'\header { copyright = "Copyright" }' + SOURCE).score
    layout = layout_score(score, LayoutOptions(width=30, title=False))
    pages = page_breaks(layout, layout.systems[1].bottom + 0.1)
    assert len(pages) > 1
    assert "Copyright" in _words(pages[-1][-1])


def test_short_name_without_a_full_name_appears_only_after_the_first_line():
    score = parse(r'\new Staff \with { shortInstrumentName = "Cl." } { ' + "c1 " * 16 + "}").score
    layout = layout_score(score, LayoutOptions(width=30, title=False))
    first, *later = layout.systems
    assert later and "Cl." not in _words(first)
    assert all("Cl." in _words(system) for system in later)


def test_later_lines_make_room_for_a_short_name_wider_than_the_full_name():
    score = parse(
        r'\new Staff \with { instrumentName = "A" '
        r'shortInstrumentName = "Extraordinarilylongabbreviation" } { ' + "c1 " * 16 + "}"
    ).score

    def measure(text, size):
        return len(text) * size

    layout = layout_score(score, LayoutOptions(width=80, title=False, text_width=measure))
    assert len(layout.systems) > 1
    name = next(
        item
        for item in layout.systems[1].items
        if isinstance(item, Text) and item.text.startswith("Extra")
    )
    assert name.x - measure(name.text, name.size) >= 0
    assert layout.systems[1].left > layout.systems[0].left


def test_paper_indents_are_read_in_millimetres():
    assert indents(r"indent = 10\mm short-indent = #(* 2 cm)") == (10.0, 20.0)
    assert indents(r"top-margin = 5\mm") == (None, None)
    assert indents(r"short-indent = 1\in") == (None, 25.4)
    # The parser hands the block over with its tokens joined.
    assert indents(r"{indent=10\mmshort-indent=4\mm}") == (10.0, 4.0)
    assert indents(r"{indent=0short-indent=0\mm}") == (0.0, 0.0)  # a bare 0 needs no unit
    assert indents("indent = 0.5") == (None, None)  # any other length does


def test_the_files_indents_place_the_first_and_later_lines():
    text = r"\paper { indent = 10\mm short-indent = 4\mm }" + SOURCE
    score = parse(text).score
    assert score.indents_mm == (10.0, 4.0)
    layout = layout_score(score, LayoutOptions(width=30, title=False, space_mm=2.0))
    first, second = layout.systems[:2]
    assert first.left - second.left == pytest.approx((10.0 - 4.0) / 2.0)
    unnamed = parse(r"\paper { indent = 0\mm }" + r"\new Staff { " + "c'1 " * 12 + "}").score
    plain = layout_score(unnamed, LayoutOptions(width=30, title=False, space_mm=2.0))
    assert plain.systems[0].left == pytest.approx(plain.systems[1].left)

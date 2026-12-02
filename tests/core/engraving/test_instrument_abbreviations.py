"""Instrument names on physical pages rather than on subsequent systems."""

from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.pages import page_breaks
from euterpes.core.engraving.primitives import Text
from euterpes.core.lilypond import parse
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


def test_beethoven_score_supplies_short_names_with_staff_set():
    name = "beethoven-symphony-no-5-i-allegro-con-brio"
    text = (Path(resource_path("library_seed")) / name / f"{name}.ly").read_text(encoding="utf-8")
    score = parse(text).score
    staves = score.staves
    assert [staff.short_instrument for staff in staves] == [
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
    layout = layout_score(
        score,
        LayoutOptions(
            width=90, title=False, hide_empty_staves=False, abbreviate_instrument_names=True
        ),
    )
    pages = page_breaks(layout, layout.systems[1].bottom + 0.1)
    assert len(pages) > 1 and len(pages[0]) == 2
    assert all("Flauti" in _words(system) and "Fl" not in _words(system) for system in pages[0])
    assert "Fl" in _words(pages[1][0]) and "Flauti" not in _words(pages[1][0])


@pytest.mark.parametrize("enabled", [False, True])
def test_labels_follow_physical_pages_and_preserve_missing_abbreviations(enabled):
    score = parse(SOURCE).score
    layout = layout_score(
        score, LayoutOptions(width=30, title=False, abbreviate_instrument_names=enabled)
    )
    assert len(layout.systems) >= 4
    # Exactly two systems fit on the first physical page.
    height = layout.systems[1].bottom + 0.1
    pages = page_breaks(layout, height)
    assert len(pages) >= 2 and len(pages[0]) == 2
    for page_number, page in enumerate(pages):
        for system in page:
            words = _words(system)
            assert "Oboe" in words
            assert ("Fl." in words) == (enabled and page_number > 0)
            assert ("Flute" in words) == (not enabled or page_number == 0)
    assert all("Flute" in _words(system) for system in layout.systems)


def test_last_page_keeps_its_footer_when_using_short_names():
    source = r'\header { copyright = "Copyright" }' + SOURCE
    score = parse(source).score
    layout = layout_score(
        score, LayoutOptions(width=30, title=False, abbreviate_instrument_names=True)
    )
    pages = page_breaks(layout, layout.systems[1].bottom + 0.1)
    assert len(pages) > 1
    assert "Copyright" in _words(pages[-1][-1])


def test_short_name_without_a_full_name_appears_only_on_later_pages():
    score = parse(r'\new Staff \with { shortInstrumentName = "Cl." } { ' + "c1 " * 16 + "}").score
    layout = layout_score(
        score, LayoutOptions(width=30, title=False, abbreviate_instrument_names=True)
    )
    pages = page_breaks(layout, layout.systems[1].bottom + 0.1)
    assert len(pages) > 1
    assert all("Cl." not in _words(system) for system in pages[0])
    assert all("Cl." in _words(system) for page in pages[1:] for system in page)


def test_room_is_reserved_for_a_short_name_wider_than_the_full_name():
    score = parse(
        r'\new Staff \with { instrumentName = "A" '
        r'shortInstrumentName = "Extraordinarilylongabbreviation" } { c1 c1 c1 c1 }'
    ).score

    def measure(text, size):
        return len(text) * size

    layout = layout_score(
        score,
        LayoutOptions(width=80, title=False, text_width=measure, abbreviate_instrument_names=True),
    )
    pages = page_breaks(layout, layout.systems[0].bottom + 0.1)
    assert len(pages) > 1
    name = next(
        item
        for item in pages[1][0].items
        if isinstance(item, Text) and item.text.startswith("Extra")
    )
    assert name.x - measure(name.text, name.size) >= 0

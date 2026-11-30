"""A scanned page put right: its titles read from the words, its dashed lines from tenuto."""

from euterpes.core.importers.scanned import PageLine, tidy, titles
from euterpes.core.lilypond import parse

HEAD = [
    PageLine("flutetunes.com", 10.4, 0.44, 0.56, 0.07),
    PageLine("Badinerie", 16.5, 0.43, 0.57, 0.10),
    PageLine("from Orchestral Suite No. 2 in B minor", 11.7, 0.30, 0.70, 0.12),
    PageLine("Johann Sebastian Bach (1685–1750)", 10.4, 0.66, 0.95, 0.14),
    PageLine("BWV 1067", 10.4, 0.87, 0.95, 0.15),
]


def test_the_head_of_a_page_gives_title_subtitle_composer_and_catalogue_number():
    assert titles(HEAD) == {
        "title": "Badinerie",
        "subtitle": "from Orchestral Suite No. 2 in B minor",
        "composer": "Johann Sebastian Bach (1685–1750)",
        "opus": "BWV 1067",
    }
    assert titles([PageLine("mf", 18.0, 0.2, 0.23, 0.25)]) == {}


def test_tenuto_marks_in_a_row_become_the_dashed_crescendo_the_page_names():
    scanned = parse(
        r'\new Staff \with { instrumentName = "Voice" } '
        r"{ c'8 d'-- e' f'-- g'-- a' b'4\f c''-- }"
    ).score
    tidied = tidy(scanned, [*HEAD, PageLine("cresc.", 10.0, 0.2, 0.3, 0.5)])
    staff = tidied.staves[0]
    events = staff.voices[0].events
    assert staff.instrument == ""
    assert [e.articulations for e in events[:7]] == [()] * 7
    assert events[0].hairpin_start == "cresc" and events[0].hairpin_text
    assert events[6].hairpin_end
    assert events[7].articulations == ("tenuto",), "a lone tenuto is one"
    assert dict(tidied.header)["title"] == "Badinerie"


def test_without_a_dashed_line_named_the_tenuto_marks_stay():
    scanned = parse("{ c'8-- d'-- e'-- f'-- }").score
    events = tidy(scanned, HEAD).staves[0].voices[0].events
    assert all(e.articulations == ("tenuto",) for e in events)

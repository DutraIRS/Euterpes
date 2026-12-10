r"""The name of a braced pair of staves (a piano) stands in the middle of the pair."""

from euterpes.core.engraving import LayoutOptions, Text, layout_score
from euterpes.core.lilypond import parse

TEXT = r"""
\new PianoStaff <<
  \new Staff \with { instrumentName = "Piano" } { c'4 d' e' f' }
  \new Staff { \clef bass c4 d e f }
>>
"""


def test_the_piano_name_stands_between_its_two_staves():
    score = parse(TEXT).score
    system = layout_score(score, LayoutOptions(width=100.0), lambda _p: 0.0).systems[0]
    name = next(i for i in system.items if isinstance(i, Text) and i.text == "Piano")
    upper, lower = system.staff_tops[0], system.staff_tops[1]
    assert upper + 2.6 < name.y < lower + 2.6


def test_a_named_inner_staff_prevents_the_first_name_being_centred_over_the_group():
    score = parse(
        r"\new PianoStaff << "
        r'\new Staff \with { instrumentName = "Upper" } { c1 } '
        r'\new Staff \with { instrumentName = "Middle" } { c1 } '
        r"\new Staff { c1 } >>"
    ).score
    system = layout_score(score, LayoutOptions(width=100)).systems[0]
    names = {item.text: item for item in system.items if isinstance(item, Text)}
    assert names["Upper"].y == system.staff_tops[0] + 2.6
    assert names["Middle"].y == system.staff_tops[1] + 2.6


def test_a_name_given_to_the_piano_staff_itself_stands_between_its_staves():
    score = parse(
        r'\new PianoStaff \with { instrumentName = "1." shortInstrumentName = "Pno." } << '
        r"\new Staff { c'1 } \new Staff { \clef bass c1 } >>"
    ).score
    first = layout_score(score, LayoutOptions(width=100.0), lambda _p: 0.0).systems[0]
    name = next(i for i in first.items if isinstance(i, Text) and i.text == "1.")
    assert first.staff_tops[0] + 2.6 < name.y < first.staff_tops[1] + 2.6
    assert score.staves[0].short_instrument == "Pno."  # for the pages after the first


def test_a_name_written_as_a_markup_is_read_for_its_words():
    score = parse(
        r'\new PianoStaff \with { instrumentName = \markup \fontsize #6 "1." } << '
        r"\new Staff { c'1 } \new Staff { \clef bass c1 } >>"
    ).score
    assert score.staves[0].instrument == "1."
    staff = parse(r'\new Staff \with { shortInstrumentName = \markup { "Vl." } } { c1 }')
    assert staff.score.staves[0].short_instrument == "Vl."


def test_a_piano_staff_name_gives_way_to_names_of_its_own_staves():
    """Both are not drawn yet, so the group's is noted for ``check --left-out``."""
    document = parse(
        r'\new PianoStaff \with { instrumentName = "Piano" } << '
        r'\new Staff \with { instrumentName = "Right" } { c\'1 } '
        r'\new Staff \with { instrumentName = "Left" } { \clef bass c1 } >>'
    )
    assert [staff.instrument for staff in document.score.staves] == ["Right", "Left"]
    assert "Kept as written but not shown: instrumentName" in [
        d.text() for d in document.diagnostics
    ]

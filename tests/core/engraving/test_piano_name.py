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

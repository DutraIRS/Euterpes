"""How the staves of a score are joined at the left and what they are called, written and read."""

from fractions import Fraction

import pytest

from euterpes.core.importers import partwise, read_musicxml, write_score
from euterpes.core.lilypond.document import parse
from euterpes.core.model import GroupKind
from euterpes.core.pitch import Pitch

_SONG = r"""<<
  \new ChoirStaff <<
    \new Staff \with { instrumentName = "Canto" } { c''1 } \addlyrics { la }
    \new Staff \with { instrumentName = "Basso" shortInstrumentName = "B." } { c'1 } >>
  \new StaffGroup << \new Staff { c''1 }
    \new PianoStaff \with { instrumentName = "Harp" } << \new Staff { e''1 } \new Staff { c1 } >>
  >>
>>"""


def test_groups_within_groups_are_written_with_their_names():
    score = parse(_SONG).score
    text = write_score(score)
    assert text.count("\\new ChoirStaff <<") == text.count("\\new StaffGroup <<") == 1
    assert '\\new PianoStaff \\with { instrumentName = "Harp" } <<' in text
    again = parse(text).score
    assert again.groups == score.groups
    for name in ("instrument", "short_instrument"):
        assert [getattr(each, name) for each in again.staves] == [
            getattr(each, name) for each in score.staves
        ]


def _read(groups, names=()):
    """Four staves of one bar, with the groups and the names given."""
    notes = {
        str(staff): [partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),), staff=staff)]
        for staff in range(1, 5)
    }
    bar = partwise.Bar(voices=notes, staves=4, groups=groups, names=names)
    score = read_musicxml(partwise.to_musicxml([partwise.Part(staves=4, bars=[bar])], {}))
    return [(group.kind, group.staves) for group in score.groups], score.staves


@pytest.mark.parametrize(
    ("groups", "found"),
    [
        (None, [(GroupKind.BRACE, (0, 1, 2, 3))]),  # where nothing is said they are a keyboard's
        ((), []),
        (
            (("brace", 3, 4), ("bracket", 1, 4)),
            [(GroupKind.BRACE, (2, 3)), (GroupKind.BRACKET, (0, 1, 2, 3))],
        ),
    ],
)
def test_the_groups_of_a_page_are_written_and_read_back(groups, found):
    assert _read(groups)[0] == found


def test_the_names_of_staves_are_written_and_read_back():
    staves = _read((), ((1, "Violin 1", "Vl. 1"), (3, "Viola", "")))[1]
    assert [(staff.instrument, staff.short_instrument) for staff in staves] == [
        ("Violin 1", "Vl. 1"),
        ("", ""),
        ("Viola", ""),
        ("", ""),
    ]

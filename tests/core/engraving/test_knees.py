"""Beams between notes far apart, held against LilyPond 2.26.

Each group was engraved by it, and the ends of the stems read from its PDF.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.analysis import analyse
from euterpes.core.lilypond import parse


def _ups(music):
    """Which stems of each beam go up, as ``U`` and ``D``."""
    analysis = analyse(parse(rf"\new Staff {{ \time 4/4 {music} }}").score)
    return [
        "".join("U" if analysis.up[event.id] else "D" for event in group)
        for _staff, group in analysis.beams
    ]


@pytest.mark.parametrize(
    ("music", "stems"),
    [
        ("c'8[ c''']", "UD"),  # seven spaces apart
        ("a8[ g'']", "UU"),  # six and a half
        ("c'8[ e' g' c''']", "DDDD"),  # the notes between leave no room
        ("c'8[ c' c''' c']", "UUDU"),
        ("c'''8[ d''' e''' c']", "DDDU"),
        ("<c' e'>8[ <c''' e'''>]", "DD"),  # six from the chord below to the one above
        ("c'16[ d''']", "DD"),  # two beams need more room between them: seven and a half
        ("c'16[ e''']", "UD"),  # eight
        ("c'32[ d''']", "DD"),
        ("c'32[ f''']", "UD"),  # eight and a half for three
        ("c'16[ d''' c'8 d''']", "DDDD"),
        ("<c' a''>8[ e' c'''']", "DDD"),  # the chord fills what is under the highest
        (r"\voiceOne c'8[ d''']", "UU"),  # a voice among several has its own side
        (r"\voiceTwo c'8[ d''']", "DD"),
    ],
)
def test_a_beam_goes_between_notes_that_leave_it_room(music, stems):
    assert _ups(music) == [stems]


@pytest.mark.parametrize(
    ("music", "stems"),
    [
        (r"\stemUp c'8[ d' \stemDown e'' f'']", "UUDD"),
        (r"\stemUp c'8[ \stemDown f'' \stemUp d' \stemDown f'']", "UDUD"),
        (r"\stemUp c'8[ \stemNeutral f'' e'' f'']", "UDDD"),  # most of the notes are high
        (r"\stemUp c'8[ d' \stemNeutral e'' f'']", "UUUU"),  # and here the low ones lower
        (r"\stemDown f''8[ \stemNeutral c' d' c']", "DUUU"),
        (r"\stemDown c'8[ \stemNeutral f'' e'' f'']", "DDDD"),
        (r"\stemNeutral c'8[ \stemUp f'' \stemNeutral e'' f'']", "DDDD"),
        (r"\stemUp c''8[ \stemNeutral d'']", "UD"),
    ],
)
def test_stems_turned_by_hand_share_a_beam_with_the_others(music, stems):
    assert _ups(music) == [stems]


@pytest.mark.parametrize(
    ("music", "stems"),
    [
        ("f'8[ d'' f' e'']", "UUUU"),  # the highest is as far away as the lowest
        ("e''8[ f' d'' g']", "DDDD"),
        ("c''8[ a']", "DD"),
        ("<c' a''>8[ g']", "DD"),  # the high note of a chord counts before a low one as far
        ("g'8[ c'' <c' g'> a'']", "UUUU"),
        ("<g' e'' a''>8[ <c' e' b'>]", "DD"),
    ],
)
def test_notes_as_far_over_the_middle_line_as_under_it(music, stems):
    place = r"NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
    assert _ups(rf"\once \override Score.{place} {music}") == [stems]


def test_a_group_by_the_metre_does_as_well():
    assert _ups("c'8 c''' c' c''' r2") == ["UDUD"]


def test_the_stems_meet_the_beam_between_the_heads():
    line = layout_score(
        parse(r"\new Staff { c'8[ c'''] r4 r2 }").score, LayoutOptions(title=False)
    ).systems[0]
    beams = [item for item in line.items if type(item).__name__ == "Polygon"]
    heads = [item for item in line.items if getattr(item, "name", "") == "noteheadBlack"]
    assert len(heads) == 2 and beams
    high, low = min(head.y for head in heads), max(head.y for head in heads)
    assert all(high + 2 < y < low - 2 for beam in beams for _x, y in beam.points)

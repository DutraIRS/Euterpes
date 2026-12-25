r"""Which way the short beams point, held against LilyPond 2.26.

For each rhythm: the notes with a short beam, counted from 1, and whether it points back (``<``)
at the note before or on (``>``), read from a PDF engraved by LilyPond.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.beamlets import stretches
from euterpes.core.engraving.primitives import Line, Polygon
from euterpes.core.lilypond import parse

RHYTHMS = [
    ("6/8", "c''8. c''16 c''8", "2<"),
    ("6/8", "c''8 c''16 c''8.", "2>"),
    ("6/8", "c''16 c''8 c''16 c''8", "1> 3<"),
    ("6/8", "c''8 c''16 c''8 c''16", "2> 4<"),
    ("2/4", "c''8. c''16", "2<"),
    ("2/4", "c''16 c''8 c''16", "1> 3<"),
    ("4/4", "c''8[ c''8. c''16 c''8]", "3<"),
    ("4/4", "c''16[ c''8. c''16 c''8.]", "1> 3>"),
    ("4/4", "c''8. c''16[ c''8 c''8]", "2>"),
    ("2/4", "c''8.. c''32", "2< 2<"),
    ("2/4", "c''16. c''32 c''8", "2<"),
    ("2/4", "c''8 c''32 c''16.", "2>"),
    ("2/4", "c''16 c''32 c''16 c''32 c''16", "2> 4<"),
    ("3/4", "c''8[ c''8 c''16 c''8. c''8]", "3>"),
    ("9/8", "c''8. c''16 c''8 c''16 c''8. c''8 c''8 c''16 c''8.", "2< 4> 8>"),
    ("2/4", r"\tuplet 3/2 { c''8. c''16 c''8 } r4", "2<"),
    ("2/4", r"\tuplet 3/2 { c''8 c''16 c''8 c''16 } r4", "2> 4<"),
    ("2/4", r"r8. \tuplet 3/2 { c''32 c''16[ c''32 c''16] }", "3>"),
    ("6/8", r"\partial 8. c''8[ c''16] | c''8. c''16 c''8", "2< 4<"),
    # a beat inside a triplet, the values other tuplets count, their halves and quarters
    ("4/4", r"r8 \tuplet 3/2 { c''8[ c''16 c''8 c''16] }", "2< 4<"),
    ("4/4", r"r8 \tuplet 3/2 { c''8.[ c''16 c''8] }", "2>"),
    ("4/4", r"\tuplet 5/4 { c''8[ c''16 c''8] }", "2<"),
    ("4/4", r"\tuplet 5/4 { c''16[ c''32 c''16 c''16 c''32 c''16] }", "2> 5<"),
    ("4/4", r"\tuplet 7/4 { c''8[ c''8 c''16 c''8] }", "3<"),
    ("4/4", r"\tuplet 6/4 { c''8.[ c''16 c''8] }", "2>"),
    ("4/4", r"\tuplet 6/4 { c''8[ c''16 c''8.] }", "2<"),
    ("4/4", r"\tuplet 9/8 { c''8.[ c''16 c''8 c''8.] }", "2<"),
    ("4/4", r"\tuplet 12/8 { c''8.[ c''16 c''8 c''8 c''16 c''8 c''16] }", "2> 5< 7<"),
    ("3/8", r"\tuplet 2/3 { c''16[ c''32 c''16 c''32] }", "2< 4<"),
    ("6/8", r"\tuplet 4/3 { c''8[ c''16 c''8 c''16 c''8] }", "2> 4<"),
    (
        "4/4",
        r"\tuplet 3/2 { c''8[ c''16 c''8 c''16 c''8. c''16 c''8 c''8 c''16 c''8.] }",
        "2> 4< 6< 9>",
    ),
    ("4/4", r"\tuplet 3/2 { c''8[ \tuplet 3/2 { c''16 c''32 c''16 c''32 } c''8] }", "3> 5<"),
    # between places as strong it points back
    ("4/4", "c''8[ r32 c''16 c''8 r32 c''8]", "2<"),
    ("4/4", "c''8.[ r32 c''16 r32 c''8]", "2<"),
    # metres with beats of their own
    ("9/16", "c''8.[ c''16 c''8 c''8]", "2>"),
    ("5/8", "c''8[ c''16 c''8 c''16 c''8 c''16 c''8]", "2> 4< 6>"),
    # grace notes count from the note they lead to
    ("4/4", r"\grace { c''8[ c''16 c''8] } c''1", "2<"),
    ("4/4", r"\grace { c''8[ c''16 c''8.] } c''1", "2>"),
    ("4/4", r"\grace { c''8[ c''16 c''8 c''16] } c''1", "2> 4<"),
]


def _short_beams(time, notes):
    score = parse(f"{{ \\time {time} {notes} }}").score
    (line,) = layout_score(score, LayoutOptions(width=200, title=False)).systems
    beams = [item.points for item in line.items if isinstance(item, Polygon)]
    stems = sorted(
        item.x1
        for item in line.items
        if isinstance(item, Line) and item.x1 == item.x2 and item.event_id is not None
    )
    found = []
    for beam in beams:
        if any(beam[1] == other[0] or beam[0] == other[1] for other in beams):
            continue  # a stretch of a longer one
        away = {end: min(abs(stem - beam[end][0]) for stem in stems) for end in (0, 1)}
        near = min(away, key=away.get)
        at = min(range(len(stems)), key=lambda index: abs(stems[index] - beam[near][0]))
        found.append(f"{at + 1}{'<' if near else '>'}")
    return " ".join(sorted(found))


@pytest.mark.parametrize(("time", "notes", "expected"), RHYTHMS)
def test_a_short_beam_points_at_the_note_whose_beat_it_shares(time, notes, expected):
    assert _short_beams(time, notes) == expected


@pytest.mark.parametrize(
    ("notes", "expected"),
    [
        (r"c''8.[ \set stemLeftBeamCount = 1 c''16 c''8]", "2>"),
        (r"c''8[ \set stemRightBeamCount = 1 c''16 c''8.]", "2<"),
    ],
)
def test_the_file_may_say_which_side_has_fewer_beams(notes, expected):
    assert _short_beams("6/8", notes) == expected


@pytest.mark.parametrize("side", ["stemRightBeamCount = 1 c''16", "stemLeftBeamCount = 1 c''16"])
def test_a_beam_is_cut_where_the_file_asks_for_fewer_on_a_side(side):
    at = "Right" in side
    notes = ["c''16[", "c''16", "c''16", "c''16]"]
    notes[1 if at else 2] = rf"\set {side}"
    (voice,) = parse(f"{{ {' '.join(notes)} }}").score.staves[0].voices
    assert stretches(voice.events, [2, 2, 2, 2], 0) == [[0, 1, 2, 3]]
    assert stretches(voice.events, [2, 2, 2, 2], 1) == [[0, 1], [2, 3]]


def test_a_short_beam_leaves_room_before_a_near_stem():
    score = parse(r"{ \grace { c''8[ c''16 c''8] } c''1 }").score
    (line,) = layout_score(score, LayoutOptions(width=200, title=False)).systems
    stems = sorted(item.x1 for item in line.items if isinstance(item, Line) and item.x1 == item.x2)
    short = next(
        item.points
        for item in line.items
        if isinstance(item, Polygon)
        and item.points[1][0] == stems[1]
        and item.points[0][0] > stems[0]
        and item.points[0][0] != (stems[0] + stems[1]) / 2
    )
    assert short[1][0] - short[0][0] == pytest.approx(0.75 * (stems[1] - stems[0]))

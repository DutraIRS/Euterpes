r"""A beam a voice carries from one staff to the other with ``\change Staff``."""

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.analysis import analyse
from euterpes.core.engraving.primitives import Line, Polygon
from euterpes.core.lilypond import parse


def _piano(upper: str, lower: str = r"\clef bass s2", time: str = "2/4") -> str:
    r"""Two staves; LilyPond ignores a ``\change Staff`` before the first note or rest."""
    return rf"""\new PianoStaff <<
      \new Staff = "upper" {{ \time {time} {upper} }}
      \new Staff = "lower" {{ \time {time} {lower} }}
    >>"""


MOVING = _piano(
    r"""r16 \change Staff = "lower" \stemUp a16[ c' \change Staff = "upper" d' e' f' e' d' c']""",
    r"\clef bass s2 s16",
    "9/16",
)


def _groups(text: str) -> list[list[str]]:
    document = parse(text)
    assert not [d for d in document.diagnostics if d.severity.name != "INFO"]
    analysis = analyse(document.score)
    return [[e.notes[0].pitch.name() for e in group] for _staff, group in analysis.beams]


def test_a_beam_begun_on_one_staff_ends_on_the_other():
    assert _groups(MOVING) == [["A3", "C4", "D4", "E4", "F4", "E4", "D4", "C4"]]


def test_a_beam_across_staves_is_one_after_the_voice_had_another_number():
    """The staff the voice goes to knows it by the number it has when it goes there."""
    moved = r"""c''8[ d'' \change Staff = "lower" c' d']"""
    before = r"\voiceTwo c''4 c'' \oneVoice "
    alone = _groups(_piano(moved, time="4/4"))
    assert [group for group in _groups(_piano(before + moved, time="4/4")) if len(group) == 4] == (
        alone
    )


def test_the_stems_of_a_beam_across_staves_go_the_way_the_voice_asks():
    document = parse(MOVING)
    analysis = analyse(document.score)
    assert set(analysis.up.values()) == {True}
    layout = layout_score(document.score, LayoutOptions(width=110.0, title=False), None)
    items = [i for s in layout.systems for i in s.items]
    beams = [i for i in items if isinstance(i, Polygon)]
    upper_top = layout.systems[0].staff_tops[0]
    assert beams and all(y < upper_top + 7.0 for beam in beams for _x, y in beam.points)


def test_a_beam_across_staves_with_no_stem_asked_lies_between_them():
    lower, upper = r'\change Staff = "lower"', r'\change Staff = "upper"'
    text = _piano(f"r8 {lower} g8[ {upper} g'' {lower} g {upper} g'']", r"\clef bass s2 s8", "5/8")
    document = parse(text)
    analysis = analyse(document.score)
    ((_staff, group),) = analysis.beams
    assert [analysis.up[event.id] for event in group] == [True, False, True, False]
    layout = layout_score(document.score, LayoutOptions(width=110.0, title=False), None)
    system = layout.systems[0]
    upper_bottom, lower_top = system.staff_tops[0] + 4.0, system.staff_tops[1]
    beams = [i for i in system.items if isinstance(i, Polygon)]
    assert beams
    for beam in beams:
        assert all(upper_bottom < y < lower_top for _x, y in beam.points)
    stems = [
        i
        for i in system.items
        if isinstance(i, Line) and i.x1 == i.x2 and i.event_id in {e.id for e in group}
    ]
    assert len(stems) == 4


def _gap(text: str) -> float:
    layout = layout_score(parse(text).score, LayoutOptions(width=110.0, title=False), None)
    tops = layout.systems[0].staff_tops
    return tops[1] - tops[0]


@pytest.mark.xfail(
    strict=True,
    reason="LilyPond 2.26 sets these staves closer than plain ones; Euterpes 15.4 apart",
)
def test_a_beam_between_the_staves_leaves_them_their_usual_distance():
    """Its stems meet on purpose, and a dynamic under it steps aside rather than push."""
    lower, upper = r'\change Staff = "lower"', r'\change Staff = "upper"'
    kneed = _piano(
        f"r8 {lower} g8[ {upper} g''\\fff {lower} g {upper} g'']", r"\clef bass s2 s8", "5/8"
    )
    plain = _piano("r8 g''8 g'' g'' g''", r"\clef bass r8 g8 g g g", "5/8")
    assert _gap(kneed) == _gap(plain)


def test_notes_of_one_staff_after_a_moved_beam_are_beamed_as_before():
    moving = (
        (r"r16 \change Staff = 'lower' \stemUp a16[ c' \change Staff = 'upper' d' e' f' e' d' c']")
        .replace("'lower'", '"lower"')
        .replace("'upper'", '"upper"')
    )
    text = _piano(
        moving + r" | \time 2/4 c''16[ d'' e'' f''] g''[ f'' e'' d'']",
        r"\clef bass s2 s16 | \time 2/4 s2",
        "9/16",
    )
    groups = _groups(text)
    assert groups[0] == ["A3", "C4", "D4", "E4", "F4", "E4", "D4", "C4"]
    assert ["C5", "D5", "E5", "F5"] in groups and ["G5", "F5", "E5", "D5"] in groups


def _beam_ends(upper: str) -> tuple[float, float]:
    """Where the outer beam's centre meets the first and last stem, in spaces above the upper
    staff's middle line."""
    layout = layout_score(parse(_piano(upper)).score, LayoutOptions(width=110.0, title=False), None)
    system = layout.systems[0]
    middle = system.staff_tops[0] + 2.0
    beams = [i for i in system.items if isinstance(i, Polygon)]
    (x1, a), (x2, b), (_x, b_low), _ = beams[0].points
    slope = (b - a) / (x2 - x1)
    first = min(beam.points[0][0] for beam in beams)
    last = max(beam.points[1][0] for beam in beams)
    centre = a + (b_low - b) / 2
    return middle - (centre + slope * (first - x1)), middle - (centre + slope * (last - x1))


_LOWER, _UPPER = r'\change Staff = "lower"', r'\change Staff = "upper"'
# What LilyPond 2.26 draws for the same notes (a rest first: a \change at the very start of a
# voice does nothing there), measured from its SVG as the beam's centre in staff spaces above the
# upper staff's middle line at the first and last stem. The beam slopes with the notes of
# either staff, and the tanh damping stops it short of their ideal slope.
_MEASURED = [
    (r"a16[ c' {U} d' e' f' e' d' c']", (-0.81, 2.5)),
    (r"c'16[ e' {U} a' c'']", (-0.5, 3.5)),
    (r"a8[ c' {U} d' e']", (-2.0, 1.81)),
    (r"c,16[ c, c, {U} d'' e'' f'' e'' d'' c'']", (0.19, 9.0)),
    (r"g'16[ g' g' {U} d' e' f' e' d' c']", (-0.19, 2.19)),
]


def test_a_long_beam_across_staves_slopes_as_lilypond_slopes_it():
    for body, (left, right) in _MEASURED:
        text = rf"r8 {_LOWER} \stemUp " + body.replace("{U}", _UPPER)
        got = _beam_ends(text)
        assert abs(got[0] - left) < 0.7 and abs(got[1] - right) < 0.7, (body, got)


def test_a_beam_across_staves_with_one_low_note_keeps_the_slope_lilypond_gives_it():
    # One note far below the rest, then notes level about the same height.
    text = rf"r8 {_LOWER} \stemUp a16[ {_UPPER} d' e' f' e' d' c']"
    left, right = _beam_ends(text)
    # measured in LilyPond: (0.0, 2.19)
    assert abs(left - 0.0) < 0.3 and abs(right - 2.19) < 0.3

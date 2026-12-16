r"""A beam a voice carries from one staff to the other with ``\change Staff``."""

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.analysis import analyse
from euterpes.core.engraving.primitives import Line, Polygon
from euterpes.core.lilypond import parse


def _piano(upper: str, lower: str = r"\clef bass s2") -> str:
    return rf"""\new PianoStaff <<
      \new Staff = "upper" {{ \time 2/4 {upper} }}
      \new Staff = "lower" {{ \time 2/4 {lower} }}
    >>"""


MOVING = _piano(
    r"""\change Staff = "lower" \stemUp a16[ c' \change Staff = "upper" d' e' f' e' d' c']"""
)


def _groups(text: str) -> list[list[str]]:
    document = parse(text)
    assert not [d for d in document.diagnostics if d.severity.name != "INFO"]
    analysis = analyse(document.score)
    return [[e.notes[0].pitch.name() for e in group] for _staff, group in analysis.beams]


def test_a_beam_begun_on_one_staff_ends_on_the_other():
    assert _groups(MOVING) == [["A3", "C4", "D4", "E4", "F4", "E4", "D4", "C4"]]


def test_the_stems_of_a_beam_across_staves_go_the_way_the_voice_asks():
    document = parse(MOVING)
    analysis = analyse(document.score)
    assert set(analysis.up.values()) == {True}
    layout = layout_score(document.score, LayoutOptions(width=110.0, title=False), None)
    items = [i for s in layout.systems for i in s.items]
    beams = [i for i in items if isinstance(i, Polygon)]
    upper_top = layout.systems[0].staff_tops[0]
    assert beams and all(y < upper_top + 4.0 for beam in beams for _x, y in beam.points)


def test_a_beam_across_staves_with_no_stem_asked_lies_between_them():
    lower, upper = r'\change Staff = "lower"', r'\change Staff = "upper"'
    text = _piano(f"{lower} g8[ {upper} g'' {lower} g {upper} g'']")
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


def test_a_beam_between_the_staves_leaves_them_their_usual_distance():
    """Its stems meet on purpose, and a dynamic under it steps aside rather than push."""
    lower, upper = r'\change Staff = "lower"', r'\change Staff = "upper"'
    kneed = _piano(f"{lower} g8[ {upper} g''\\fff {lower} g {upper} g'']")
    plain = _piano("g''8 g'' g'' g''", r"\clef bass g8 g g g")
    assert _gap(kneed) == _gap(plain)


def test_notes_of_one_staff_after_a_moved_beam_are_beamed_as_before():
    moving = (
        r"""\change Staff = "lower" \stemUp a16[ c' \change Staff = "upper" d' e' f' e' d' c']"""
    )
    text = _piano(moving + r" | c''16[ d'' e'' f''] g''[ f'' e'' d'']", r"\clef bass s2 s2")
    groups = _groups(text)
    assert groups[0] == ["A3", "C4", "D4", "E4", "F4", "E4", "D4", "C4"]
    assert ["C5", "D5", "E5", "F5"] in groups and ["G5", "F5", "E5", "D5"] in groups

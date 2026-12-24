"""Ties as LilyPond sets them, in a file that places its own lines of music.

The numbers are LilyPond 2.26's own for the same notes, in staff spaces: how high the ends of each
tie are over the middle line of its staff, and whether it goes over its heads or lies beside them.
"""

import pytest

from euterpes.core.engraving import Curve, Glyph, LayoutOptions, layout_score, metrics
from euterpes.core.engraving.tie_shapes import bow
from euterpes.core.lilypond import parse

PLACE = "NonMusicalPaperColumn.line-break-system-details"
AT = rf"\once \override Score.{PLACE} = #'((Y-offset . 30))"


def _systems(music):
    text = rf"\new Staff {{ \time 4/4 {AT} {music} }}"
    return layout_score(parse(text).score, LayoutOptions(width=200)).systems


def _ties(system):
    """The ties of a line from the lowest: their points, and the middles of the outer heads."""
    middles = []
    for item in system.items:
        if isinstance(item, Glyph) and item.name.startswith("notehead"):
            box = metrics.box(item.name)
            middles.append(item.x + (box.left + box.right) / 2)
    ties = [item for item in system.items if isinstance(item, Curve)]
    return sorted(ties, key=lambda tie: -tie.start[1]), min(middles), max(middles)


def _found(music):
    """How high each tie starts, and whether it starts or ends over a head."""
    system = _systems(music)[0]
    middle = system.staff_tops[0] + 2
    ties, first, last = _ties(system)
    assert all(tie.thickness == 0.17 for tie in ties)
    return [
        (middle - tie.start[1], tie.start[0] - first < 0.4 or last - tie.end[0] < 0.4)
        for tie in ties
    ]


@pytest.mark.parametrize(
    ("music", "ties"),
    [
        (r"\voiceOne d'4~ d'", [(-2.0, False)]),
        (r"\stemDown \tieUp d'4~ d'", [(-1.75, True)]),
        (r"\voiceOne e'4~ e'", [(-1.71, False)]),
        (r"\voiceOne b'2~ b'", [(0.24, False)]),
        (r"\voiceOne c''4~ c''", [(1.23, True)]),
        (r"\voiceOne d''4~ d''", [(1.29, False)]),
        (r"\voiceOne e''2~ e''", [(2.0, False)]),
        (r"\voiceOne e''8~ e''8", [(2.5, True)]),
        (r"\voiceOne f''4~ f''", [(2.75, True)]),
        (r"\voiceOne g''2~ g''", [(3.0, False)]),
        (r"\voiceTwo b'2~ b'", [(-0.24, False)]),
        (r"\voiceTwo c''2~ c''", [(-0.22, True)]),
        (r"\voiceTwo f'2~ f'", [(-2.0, False)]),
        (r"\voiceTwo e'2~ e'", [(-2.75, True)]),
        (r"\voiceOne b'4.~ b'4.", [(1.23, True)]),
        (r"\voiceOne f''4.~ f''4.", [(3.0, True)]),
        (r"\autoBeamOff \voiceOne b'8~ b'8", [(1.23, True)]),
        (r"\autoBeamOff \voiceOne d''8~ d''8", [(2.0, True)]),
        (r"\autoBeamOff g'8~ g'8", [(-2.0, True)]),
    ],
)
def test_a_tie_goes_over_its_heads_or_beside_them(music, ties):
    """The lines of the staff decide it, and a dot or a flag that is in the way."""
    found = _found(music)
    assert [over for _y, over in found] == [over for _y, over in ties]
    assert [y for y, _over in found] == pytest.approx([y for y, _over in ties], abs=0.06)


@pytest.mark.parametrize(
    ("music", "ties"),
    [
        (r"<a' c''>4~ q4", [(-1.23, True), (1.23, True)]),
        (r"<g' b'>4~ q4", [(-1.26, False), (0.29, False)]),
        (r"\stemUp <c'' e''>4~ q4", [(-0.26, True), (2.5, True)]),
        (r"\stemDown <e' g'>4~ q4", [(-2.75, True), (-0.74, False)]),
        (r"<c' e'>4~ q4", [(-4.0, True), (-0.77, True)]),
        (r"<c' e'>1~ q4", [(-4.0, True), (-0.77, True)]),
        (r"<c' e' g'>4~ q4", [(-4.0, True), (-2.5, False), (0.23, True)]),
        (r"<b' d'' f''>4~ q4", [(-1.23, True), (1.33, False), (3.0, True)]),
        (r"<a' c'' e''>4~ q4", [(-1.23, True), (1.23, False), (2.0, False)]),
        (r"<e' c''>2.~ q4", [(-2.75, True), (1.23, True)]),
        (r"<d' b'>2.~ q4", [(-3.0, False), (0.75, True)]),
        (r"<c' e'>2.~ q4", [(-4.0, True), (-0.77, True)]),
        (r"<c' e' g'>2.~ q4", [(-4.0, True), (-2.75, False), (0.23, True)]),
        (r"<d' f' a'>2.~ q4", [(-3.0, False), (-2.23, False), (0.22, True)]),
    ],
)
def test_the_ties_of_a_chord(music, ties):
    """The outer two go over their heads together if they would be too unlike otherwise."""
    found = _found(music)
    assert [over for _y, over in found] == [over for _y, over in ties]
    assert [y for y, _over in found] == pytest.approx([y for y, _over in ties], abs=0.08)


@pytest.mark.parametrize(
    ("music", "which", "start", "end"),
    [
        (r"\voiceOne f''4~ f''", 0, 0.99, 0.2),  # past the stem
        (r"\voiceTwo e'4~ e'", 0, 0.2, 0.99),  # and short of it
        (r"\voiceOne b'4~ b'", 0, 0.99, 0.85),
        (r"\autoBeamOff \voiceOne f''8~ f''8", 0, 1.62, 0.2),  # past the flag
        (r"<c' e' g'>4~ q4", 1, 0.99, 0.85),  # the stem that runs along the chord
        (r"<c'' e'' g''>4~ q4", 1, 0.85, 0.99),
        (r"<c' e' g'>2.~ q4", 1, 1.79, 0.85),  # past the dots
        (r"<d' b'>2.~ q4", 1, 1.79, 0.2),
    ],
)
def test_a_tie_keeps_off_stems_flags_and_dots(music, which, start, end):
    """How far from the middles of its heads it starts and ends."""
    ties, first, last = _ties(_systems(music)[0])
    tie = ties[which]
    assert tie.start[0] - first == pytest.approx(start, abs=0.14)
    assert last - tie.end[0] == pytest.approx(end, abs=0.1)


def test_a_long_tie_goes_over_the_line_next_to_it():
    """From a head on a line it goes over the heads; from a space, its arc over the next line."""
    under = r"\new Voice { \voiceTwo \repeat unfold 16 { c'16 } c'1 }"
    for note, height in (("b'", 0.75), ("c''", 1.57)):
        [(tie, _over), *_] = _found(rf"<< {{ \voiceOne {note}1~ {note}1 }} {under} >>")
        assert tie == pytest.approx(height, abs=0.05)


@pytest.mark.parametrize(
    ("note", "place", "away"),
    [
        ("e''2", 3, 0.5),
        ("f''2", 4, 0.5),
        ("c''2", 1, 1.06),
        ("b'2", 0, 0.56),
        ("f''2.", 4, 1.0),
    ],
)
def test_a_tie_over_the_end_of_a_line(note, place, away):
    """Its first half stands as LilyPond's, which ties a high note beside its head there."""
    rest = "r4" if note.endswith(".") else "r2"
    system, following = _systems(rf"\voiceOne {rest} {note}~ \break {note} {rest}")[:2]
    [tie] = _ties(system)[0]
    assert system.staff_tops[0] + 2 - place / 2 - tie.start[1] == pytest.approx(away, abs=0.05)
    assert len(_ties(following)[0]) == 1


def test_the_ties_of_a_chord_over_the_end_of_a_line():
    """Its halves go over the heads together where one alone would be much longer."""
    for notes, ends in (
        ("c'' e''", (-0.57, 2.5)),
        ("g' b'", (-1.57, 0.57)),
        ("d' f'", (-3.0, -0.43)),
    ):
        system, following = _systems(rf"r2 <{notes}>2~ \break <{notes}>2 r2")[:2]
        ties = _ties(system)[0]
        found = [system.staff_tops[0] + 2 - tie.start[1] for tie in ties]
        assert found == pytest.approx(ends, abs=0.08), notes
        assert len(_ties(following)[0]) == 2


def test_how_a_tie_bows():
    """How far its middle points are from its ends, across and up."""
    [tie] = _ties(_systems(r"\voiceOne f''4~ f''")[0])[0]
    length = tie.end[0] - tie.start[0]
    assert [round(bow(at), 2) for at in (0.8, 2.6, 6.8)] == [0.25, 0.6, 0.83]
    assert tie.start[1] - tie.control1[1] == pytest.approx(bow(length))
    assert tie.control1[0] - tie.start[0] == pytest.approx(1 / (1 / 2 + 3.1 / length))

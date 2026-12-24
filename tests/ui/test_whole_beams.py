"""A beam is painted as one shape, but for the stretches that take a colour of their own."""

from PySide6.QtGui import QColor

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Line, Polygon
from euterpes.core.lilypond import parse
from euterpes.ui.score_painter import Colours, Shake, _whole_beams

INK, RED = QColor("black"), QColor("red")
SCORE = parse("{ c''8[ d''16 e''] c''8[ d''16 e''] }").score
ITEMS = layout_score(SCORE, LayoutOptions(width=200, title=False)).systems[0].items
NOTES = [event.id for event in SCORE.events()]


def _beams(**colours):
    painted = _whole_beams(ITEMS, Colours(QColor("white"), INK, **{"events": {}, **colours}))
    return [item for item in painted if isinstance(item, Polygon)]


def _stems():
    return sorted(
        item.x1
        for item in ITEMS
        if isinstance(item, Line) and item.x1 == item.x2 and item.event_id is not None
    )


def test_a_beam_of_one_colour_is_one_shape_from_stem_to_stem():
    whole = _beams()
    assert len(whole) == 4 < sum(isinstance(item, Polygon) for item in ITEMS)
    first, last = _stems()[0], _stems()[2]
    over_the_group = whole[0].points
    assert abs(over_the_group[0][0] - first) < 0.1
    assert abs(over_the_group[1][0] - last) < 0.1


def test_a_coloured_note_keeps_its_stretch():
    beams = _beams(events={NOTES[1]: RED})
    assert [item.event_id for item in beams[:3]] == NOTES[:3]


def test_a_shaken_note_keeps_its_stretch():
    beams = _beams(shakes={NOTES[1]: Shake(0.0, 0.0, 1.2, 0.1)})
    assert [item.event_id for item in beams[:3]] == NOTES[:3]


def test_nothing_else_is_lost_or_moved():
    painted = list(_whole_beams(ITEMS, Colours(QColor("white"), INK, {})))
    assert [item for item in painted if not isinstance(item, Polygon)] == [
        item for item in ITEMS if not isinstance(item, Polygon)
    ]

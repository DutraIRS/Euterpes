"""A crescendo and a decrescendo are drawn as opposite shapes (their lines meet on opposite ends)."""

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Line
from euterpes.core.lilypond import parse


def _hairpin_lines(text):
    score = parse(text).score
    layout = layout_score(score, LayoutOptions(width=90))
    first = next(e for e in score.events() if e.notes)
    lines = [
        item
        for system in layout.systems
        for item in system.items
        if isinstance(item, Line) and item.event_id == first.id and item.x1 != item.x2
    ]
    assert len(lines) == 2
    return lines


def test_a_crescendo_opens_from_a_point_and_a_decrescendo_closes_to_one():
    cresc = _hairpin_lines(r"\relative c' { c4\< d e f\! }")
    dim = _hairpin_lines(r"\relative c' { c4\> d e f\! }")
    # The crescendo's two lines share their left end; the decrescendo's share their right end.
    assert cresc[0].x1 == cresc[1].x1 and cresc[0].y1 == cresc[1].y1
    assert cresc[0].y2 != cresc[1].y2
    assert dim[0].x2 == dim[1].x2 and dim[0].y2 == dim[1].y2
    assert dim[0].y1 != dim[1].y1

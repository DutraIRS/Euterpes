"""The recorded faults of no other group (E0-5): one test for each that is the engraver's.

Each fixture is ``tests/fixtures/defects/F###.ly``; ``status-other.json`` says what was seen and
what LilyPond draws. Both faults of the engraver in this group are fixed, so these tests guard.
"""

from __future__ import annotations

from pathlib import Path

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Glyph
from euterpes.core.lilypond.document import book

DEFECTS = Path(__file__).resolve().parents[2] / "fixtures" / "defects"


def _glyph_names(fault: str) -> list[list[str]]:
    """The glyph names drawn for each score of a fault's file."""
    scores = book((DEFECTS / f"{fault}.ly").read_text(encoding="utf-8"))
    layouts = [layout_score(score, LayoutOptions(width=120.0, title=False)) for score in scores]
    return [
        [i.name for s in layout.systems for i in s.items if isinstance(i, Glyph)]
        for layout in layouts
    ]


def test_f161_each_score_shows_its_time_signature_unless_it_omits_it():
    shown = [[n for n in names if n.startswith("timeSig")] for names in _glyph_names("F161")]
    assert shown[0] == shown[1] == ["timeSig3", "timeSig4"]
    assert shown[2] == []


def test_f169_a_natural_is_not_cautioned_in_another_octave_but_is_in_the_same_one():
    drawn = book((DEFECTS / "F169.ly").read_text(encoding="utf-8"))
    layout = layout_score(drawn[0], LayoutOptions(width=120.0, title=False))
    items = list(layout.systems[0].items)
    by_event: dict[int, list[str]] = {}
    for item in items:
        if isinstance(item, Glyph) and item.event_id is not None:
            by_event.setdefault(item.event_id, []).append(item.name)
    events = sorted(by_event)
    assert "accidentalNatural" not in by_event[events[1]]
    assert "accidentalNatural" in by_event[events[3]]

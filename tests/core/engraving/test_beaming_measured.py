"""Notes with no beam written are joined as LilyPond 2.26 joins them by the metre.

The answers are its own (``tools/probes/beaming.py``): for some hundreds of short pieces, the
moments of the notes under each beam.
"""

import json
from pathlib import Path

from euterpes.core.engraving.notation import score_beams
from euterpes.core.lilypond import parse

ANSWERS = Path(__file__).parents[2] / "fixtures" / "lilypond" / "beaming.json"


def _beams(piece):
    alone = piece.lstrip().startswith(("\\new", "<<"))
    score = parse(piece if alone else f"\\new Staff {{ {piece} }}").score
    beams = sorted([event.onset for event in beam] for beam in score_beams(score))
    return [[str(onset) for onset in beam] for beam in beams]


def test_notes_are_joined_as_lilypond_joins_them():
    answers = json.loads(ANSWERS.read_text(encoding="utf-8"))
    assert len(answers) > 600
    assert not [piece for piece, beams in answers.items() if _beams(piece) != beams]

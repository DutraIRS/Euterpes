r"""Two notes become a tremolo between them, and the tremolo goes back to two notes."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import EditError
from euterpes.core.lilypond.twin_edits import span_twin


def _twin(text, first, second):
    document = parse(text)
    events = list(document.score.events())
    return span_twin(document, [events[first].id, events[second].id]).apply(text)


def test_two_quarter_notes_become_a_tremolo_in_sixteenths_and_back():
    text = r"\relative c' { c4-. e g2 }"
    written = _twin(text, 0, 1)
    assert written == r"\relative c' { \repeat tremolo 4 { c16-. e } g2 }"
    events = [e for e in parse(written).score.events() if e.notes]
    assert [e.tremolo_pair for e in events[:2]] == [1, 2]
    assert _twin(written, 0, 1) == r"\relative c' { c4-. e4 g2 }"


def test_two_eighth_notes_use_sixteenths_twice():
    written = _twin(r"\relative c' { c8 e g2. }", 0, 1)
    assert written == r"\relative c' { \repeat tremolo 2 { c16 e } g2. }"


@pytest.mark.parametrize(
    ("text", "first", "second"),
    [
        (r"\relative c' { c4 e8 g }", 0, 1),  # different lengths
        (r"\relative c' { c4 e g2 }", 0, 2),  # not next to each other
        (r"\relative c' { c4 r g2 }", 0, 1),  # a rest
    ],
)
def test_notes_that_cannot_tremble_together_are_refused(text, first, second):
    with pytest.raises(EditError):
        _twin(text, first, second)

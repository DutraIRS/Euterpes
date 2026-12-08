r"""Two notes become a tremolo between them, and the tremolo goes back to two notes."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import EditError
from euterpes.core.lilypond.twin_edits import span_twin


def _twin(text, first, second):
    document = parse(text)
    events = list(document.score.events())
    return span_twin(document, [event.id for event in events[first : second + 1]]).apply(text)


def test_a_run_becomes_a_tremolo_two_by_two_and_back():
    text = r"\relative c' { c4 e d8 f e g c1 }"
    written = _twin(text, 0, 5)
    assert written == (
        r"\relative c' { \repeat tremolo 4 { c16 e } \repeat tremolo 2 { d16 f }"
        r" \repeat tremolo 2 { e16 g } c1 }"
    )
    events = [e for e in parse(written).score.events() if e.notes]
    assert [e.tremolo_pair for e in events] == [1, 2, 1, 2, 1, 2, 0]
    assert _twin(written, 0, 5) == r"\relative c' { c4 e4 d8 f8 e8 g8 c1 }"


@pytest.mark.parametrize(
    ("text", "last"),
    [
        (r"\relative c' { c4 e g c }", 2),  # an odd run
        (r"\relative c' { c4 e8 g c4 }", 3),  # a pair of two lengths
    ],
)
def test_a_run_that_cannot_go_two_by_two_is_refused(text, last):
    with pytest.raises(EditError):
        _twin(text, 0, last)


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

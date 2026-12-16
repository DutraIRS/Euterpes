r"""A ``\new Dynamics`` line: its marks stand at the staff it is written under."""

from euterpes.core.lilypond import parse
from euterpes.core.model import Event, Score

PIANO = r"""
over = { s4-"first" s2. }
under = { s4\p\< s2 s4\! }
\new PianoStaff <<
  \new Dynamics \over
  \new Staff { c''4 c'' c'' c'' }
  \new Dynamics \under
  \new Staff { c4 c c c }
>>
"""


def _marked(score: Score, staff: int) -> list[Event]:
    events = [event for voice in score.staves[staff].voices for event in voice.events]
    return [event for event in events if event.texts or event.dynamic]


def test_a_dynamics_line_adds_no_staff_and_keeps_its_marks() -> None:
    document = parse(PIANO)
    assert not document.diagnostics
    assert len(document.score.staves) == 2
    over, under = _marked(document.score, 0)
    assert [(text.text, text.below) for text in over.texts] == [("first", False)]
    assert (under.dynamic, under.hairpin_start, under.dynamic_above) == ("p", "cresc", False)
    assert not _marked(document.score, 1)


def test_a_dynamics_line_after_the_last_staff_stands_under_it() -> None:
    source = r"<< \new Staff { c4 c c c } \new Dynamics { s1\f } >>"
    (event,) = _marked(parse(source).score, 0)
    assert event.dynamic == "f"

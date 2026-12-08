"""The trill line, the pedal line and the two-note tremolo take a first note and a last one."""

import pytest

from euterpes.core.editing.armed import ArmedTools

MELODY = r"\relative c' { c4 d e f | g1 }"


def _tap(command, first, last, text=MELODY):
    tools = ArmedTools()
    tools.open(text)
    ids = [event.id for event in tools.score.events() if event.notes]
    tools.tool(command)
    tools.press(ids[first], 0)
    waiting = tools.done()
    assert waiting.waiting and waiting.text == text, "after the first tap it waits for the last"
    tools.press(ids[last], 0)
    return tools.done()


@pytest.mark.parametrize(
    ("command", "on", "off"),
    [
        ("line trill", r"\startTrillSpan", r"\stopTrillSpan"),
        ("line pedal", r"\sustainOn", r"\sustainOff"),
    ],
)
def test_a_line_runs_from_the_first_tapped_note_to_the_last(command, on, off):
    done = _tap(command, 0, 3)
    assert done.text == rf"\relative c' {{ c4{on} d e f{off} | g1 }}"
    assert not done.waiting and done.armed == command


def test_a_tremolo_is_made_between_two_tapped_notes_next_to_each_other():
    assert _tap("twin", 0, 1).text == r"\relative c' { \repeat tremolo 4 { c16 d } e4 f | g1 }"


def test_a_tremolo_over_a_run_takes_its_notes_two_by_two():
    done = _tap("twin", 0, 3)
    assert done.text == (
        r"\relative c' { \repeat tremolo 4 { c16 d } \repeat tremolo 4 { e16 f } | g1 }"
    )


def test_a_tremolo_over_an_odd_run_says_why_not():
    done = _tap("twin", 0, 2)
    assert done.text == MELODY and "two by two" in done.message

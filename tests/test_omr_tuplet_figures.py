"""Each tuplet is written under the figure printed over its notes, or under none."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_tuplet_figures import write_tuplets
from euterpes.omr_tuplets import Figured


def _note(
    x: int,
    marks: str = "",
    times: tuple[int, int] | None = (3, 2),
    voice: int = 1,
    kind: str = "<pitch><step>C</step></pitch>",
) -> str:
    """A note seen at ``x``, that begins (``[``) or ends (``]``) one of homr's tuplets."""
    ends = "".join(f"<tuplet type='{'start' if mark == '[' else 'stop'}'/>" for mark in marks)
    told = (
        f"<time-modification><actual-notes>{times[0]}</actual-notes>"
        f"<normal-notes>{times[1]}</normal-notes></time-modification>"
        if times
        else ""
    )
    return (
        f"<note x='{x}'>{kind}<voice>{voice}</voice>{told}"
        f"{f'<notations>{ends}</notations>' if ends else ''}</note>"
    )


def _written(notes: list[str], *figured: tuple[int, list[int]]) -> list[str]:
    """What each note says of its tuplet: ``[6:4`` begins one under a figure, ``(3:2`` under none.

    ``]`` ends one. Each figure is given with where its notes stand; a note at 0 was seen nowhere.
    """
    score = ElementTree.fromstring(f"<score><measure>{''.join(notes)}</measure></score>")
    seen = [(note, (float(note.get("x", "0")), 50.2)) for note in score.iter("note")]
    write_tuplets(
        score,
        [Figured(number, frozenset((x, 50) for x in places), (0, 0)) for number, places in figured],
        lambda _score: [(note, where) for note, where in seen if where[0]],
    )
    said = []
    for note in score.iter("note"):
        told = ""
        for mark in note.findall("notations/tuplet"):
            hidden = (mark.get("show-number"), mark.get("bracket")) == ("none", "no")
            if mark.get("type") == "start":
                times = [each.text or "" for each in note.findall("time-modification/*")]
                told += ("(" if hidden else "[") + ":".join(times)
            else:
                told += "]"
        said.append(told)
    return said


def _notes(*marks: str, begin: int = 1, **more) -> list[str]:
    return [_note(10 * at, mark, **more) for at, mark in enumerate(marks, start=begin)]


THREES = ("[", "", "]")


def test_six_under_a_six_are_one_tuplet_of_six() -> None:
    six = _notes(*THREES, *THREES)
    assert _written(six, (6, [10, 20, 30, 40, 50, 60])) == ["[6:4", "", "", "", "", "]"]


def test_a_tuplet_the_page_gives_no_figure_has_none() -> None:
    six = _notes(*THREES, *THREES)
    assert _written(six, (3, [10, 20, 30])) == ["[3:2", "", "]", "(3:2", "", "]"]


def test_a_page_with_no_figure_at_all_has_its_tuplets_apart_and_none_shown() -> None:
    assert _written(_notes(*THREES, *THREES)) == ["(3:2", "", "]", "(3:2", "", "]"]


def test_a_rest_after_the_notes_of_a_figure_is_not_under_it() -> None:
    notes = [*_notes(*THREES), _note(0, "[", kind="<rest/>"), *_notes("", "]", begin=5)]
    assert _written(notes, (3, [10, 20, 30])) == ["[3:2", "", "]", "(3:2", "", "]"]


def test_what_is_left_of_a_tuplet_beside_a_figures_notes_is_one_with_none() -> None:
    six = _notes(*THREES, *THREES)
    assert _written(six, (3, [20, 30, 40])) == ["(3:2]", "[3:2", "", "]", "(3:2", "]"]


def test_a_figure_is_written_once_where_its_notes_are_written_in_two_voices() -> None:
    notes = [*_notes("[", "]"), *_notes("[", "", "", "]", begin=3, voice=2)]
    assert _written(notes, (6, [10, 20, 30, 40, 50, 60])) == ["(3:2", "]", "[6:4", "", "", "]"]


def test_a_plain_note_parts_the_tuplets_beside_it() -> None:
    notes = [*_notes("[", "]"), _note(30, times=None), *_notes("[", "", "]", begin=4)]
    assert _written(notes, (3, [10, 20, 40, 50, 60])) == ["(3:2", "]", "", "[3:2", "", "]"]


@pytest.mark.parametrize("places", [[10, 30, 40], [30, 40]], ids=["inside", "before"])
def test_a_rest_seen_nowhere_is_of_the_tuplet_it_is_among(places) -> None:
    rest = _note(0, kind="<rest/>")
    notes = [_note(10, "["), rest, _note(30), _note(40, "]")]
    inside = places[0] == 10
    told = ["[3:2", "", "", "]"] if inside else ["(3:2", "]", "[3:2", "]"]
    assert _written(notes, (3, places)) == told


def test_a_figure_over_notes_of_another_length_is_not_theirs() -> None:
    """A 5 over what is timed as a triplet: with the 5 it would not add up."""
    assert _written(_notes(*THREES), (5, [10, 20, 30])) == ["(3:2", "", "]"]


def test_seven_in_the_time_of_eight_stay_so_under_their_seven() -> None:
    seven = _notes("[", *[""] * 5, "]", times=(7, 8))
    assert _written(seven, (7, [10 * at for at in range(1, 8)]))[0] == "[7:8"


def test_a_figure_over_one_note_alone_is_not_written() -> None:
    assert _written(_notes("[]"), (3, [10])) == ["(3:2]"]


def test_the_notes_of_a_chord_are_one_and_grace_notes_none() -> None:
    chord = _note(30, "]").replace("<pitch>", "<chord/><pitch>")
    grace = _note(15, times=None).replace("<pitch>", "<grace/><pitch>")
    notes = [_note(10, "["), grace, _note(20), _note(30, "]"), chord]
    assert _written(notes, (3, [10, 20, 30])) == ["[3:2", "", "", "]", ""]

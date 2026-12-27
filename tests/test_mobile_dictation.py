"""Dictation in the Android app: a melody heard, written down on a staff of its own and marked,
as on the desktop, apart from the open piece."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from euterpes import mobile, paths
from euterpes.core.exercises.levels import TIE
from euterpes.core.importers.midi import parse_midi
from euterpes.mobile_games import DICTATION_WORDS, GAME_WORDS, _set_answer


@pytest.fixture
def made(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The app's folder in a temporary place, a piece open, and a dictation of two bars made."""
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    mobile.bootstrap(str(tmp_path))
    mobile.open_text(r"\relative c' { c4 d e f }")
    yield json.loads(mobile.dictation_new(1, 2))
    paths.set_android_home(None)


def _dictation():
    return mobile._state.dictation


def _engrave(which: str = "answer") -> dict:
    return json.loads(mobile.dictation_engrave(which, 80, 160, 4))


def _rest_spot() -> tuple[int, float, float]:
    """Where a rest of the answer engraved is, as a tap on its sheet gives it."""
    layout, sheets = _dictation().laid
    score = _dictation().answer.score
    rests = {event.id for event in score.events() if not event.notes}
    box = next(box for box, event_id, _note in layout.targets if event_id in rests)
    x, y = (box.left + box.right) / 2, (box.top + box.bottom) / 2
    page = 0
    return page, x + sheets.dx(page), y + sheets.dy(page)


def _write_a_note() -> dict:
    """Arm the crotchet and write one into a rest of the answer."""
    _engrave()
    mobile.dictation_tool("value 2")
    return json.loads(mobile.dictation_tap(*_rest_spot()))


def test_dictation_offers_the_desktops_levels_clefs_tools_and_marks(made):
    chosen = json.loads(mobile.dictation_choices())
    assert [level for level, _name in chosen["levels"]] == [1, 2, 3, 4, 5, 6]
    assert chosen["levels"][0][1] == "Level 1: steps, in C, G and F major"
    assert [name for name, _words in chosen["clefs"]] == ["treble", "bass", "alto"]
    captions = [group["caption"] for group in chosen["tools"]]
    assert captions == ["Note", "Rests", "Accidentals", "Articulations", "Dynamics"]
    note = [symbol[0] for symbol in chosen["tools"][0]["symbols"]]
    assert note[-1] == TIE.command and "value 2" in note and "dot" in note
    symbols = [symbol for group in chosen["tools"] for symbol in group["symbols"]]
    assert all(len(symbol) == 4 for symbol in symbols), "command, glyph, tip and name"
    names = {command: name for command, _glyph, _tip, name in symbols}
    assert names["value 2"] == "Quarter note" and names["dot"] == "Dot", "without their keys"
    assert len(chosen["dimensions"]) == 6
    assert sum(most for *_words, most in chosen["dimensions"]) == 100
    assert chosen["words"]["first_note"] == "Give the first note"


def test_dictations_words_are_the_desktops_already_translated(made):
    german = json.loads(paths.resource_path("locales", "de.json").read_text("utf-8"))
    words = [*DICTATION_WORDS.values(), GAME_WORDS["dictation"], TIE.tip]
    assert all(german.get(word) for word in words), "every word in every language"


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5, 6])
def test_each_level_makes_a_melody_and_an_answer_staff_apart_from_the_piece(made, level):
    piece = mobile._state.opened
    shown = json.loads(mobile.dictation_new(level, 3, "bass"))
    dictation = _dictation()
    assert mobile._state.opened is piece, "the open piece is never touched"
    assert dictation.answer.text == dictation.melody.answer_sheet(True)
    assert r"\clef bass" in dictation.tune.text and len(dictation.melody.bars) == 3
    assert shown["tempo"] == dictation.melody.tempo and " · " in shown["about"]
    assert shown["changed"] and not shown["begun"] and not shown["checked"]
    assert "sound" not in shown, "the answer staff is silent"
    assert _engrave("melody")["pages"] and _engrave()["pages"]


def test_the_answer_takes_the_melodys_line_breaks_bar_under_bar(made):
    mobile.dictation_new(3, 8)
    mobile.dictation_engrave("melody", 40, 160, 4)
    melody = _dictation().melody_lines
    assert len(melody) > 1 and sum(melody) == 8, "eight bars wrap on a narrow phone"
    mobile.dictation_engrave("answer", 40, 160, 4)
    layout, _sheets = _dictation().laid
    assert tuple(len(system.bars) for system in layout.systems) == melody
    mobile.dictation_new(3, 8)
    assert _dictation().melody_lines == (), "a new melody's lines come when it is engraved"


def test_bars_are_kept_between_one_and_eight_and_an_unknown_clef_is_the_treble(made):
    mobile.dictation_new(1, 20, "tuba", False)
    assert len(_dictation().melody.bars) == 8 and _dictation().melody.clef == "treble"
    assert _dictation().answer.text == _dictation().melody.answer_sheet(False)
    mobile.dictation_new(1, 0)
    assert len(_dictation().melody.bars) == 1


def test_a_note_is_written_on_the_answer_staff_silently(made):
    piece = mobile._state.opened
    before = _dictation().answer.text
    written = _write_a_note()
    assert written["changed"] and written["can_undo"] and written["begun"]
    assert not written["can_redo"] and written["armed"] == "value 2"
    assert "sound" not in written, "hearing is cheating"
    assert _dictation().answer.text != before and mobile._state.opened is piece


def test_a_tap_before_the_answer_is_engraved_again_does_nothing(made):
    _write_a_note()
    assert _dictation().laid is None
    tapped = json.loads(mobile.dictation_tap(0, 10.0, 10.0))
    assert not tapped["changed"]


def test_a_note_written_is_moved_a_step_and_an_octave_whatever_is_armed(made):
    def height(chosen: list[int]) -> int:
        events = {event.id: event for event in _dictation().answer.score.events()}
        return events[chosen[-1]].notes[0].pitch.diatonic

    written = _write_a_note()
    assert written["chosen"], "the note written is the one chosen"
    before = height(written["chosen"])
    moved = json.loads(mobile.dictation_command("up"))
    assert moved["changed"] and moved["armed"] == "value 2" and moved["can_undo"]
    assert "sound" not in moved, "hearing is cheating"
    assert height(moved["chosen"]) == before + 1
    lowered = json.loads(mobile.dictation_command("octave down"))
    assert height(lowered["chosen"]) == before + 1 - 7
    with pytest.raises(ValueError):
        mobile.dictation_command("delete")


def test_only_the_answer_staffs_tools_are_taken(made):
    with pytest.raises(ValueError):
        mobile.dictation_tool("clef bass")
    armed = json.loads(mobile.dictation_tool(TIE.command))
    assert armed["armed"] == TIE.command and not armed["changed"]
    stopped = json.loads(mobile.dictation_stop())
    assert stopped["armed"] is None and stopped["chosen"] == []


def test_the_answer_is_undone_redone_and_cleared(made):
    sheet = _dictation().answer.text
    _write_a_note()
    written = _dictation().answer.text
    undone = json.loads(mobile.dictation_undo())
    assert undone["changed"] and not undone["can_undo"] and undone["can_redo"]
    assert _dictation().answer.text == sheet
    assert not json.loads(mobile.dictation_undo())["changed"], "nothing more to take back"
    redone = json.loads(mobile.dictation_redo())
    assert redone["changed"] and redone["can_undo"] and not redone["can_redo"]
    assert _dictation().answer.text == written
    cleared = json.loads(mobile.dictation_clear())
    assert cleared["changed"] and not cleared["can_undo"] and not cleared["can_redo"]
    assert _dictation().answer.text == sheet
    assert cleared["armed"] == "value 2", "the tool stays in the hand"


def test_the_first_note_is_given_or_taken_only_on_a_staff_not_yet_written_on(made):
    melody = _dictation().melody
    taken = json.loads(mobile.dictation_first_note(False))
    assert taken["changed"] and _dictation().answer.text == melody.answer_sheet(False)
    mobile.dictation_first_note(True)
    _write_a_note()
    written = _dictation().answer.text
    kept = json.loads(mobile.dictation_first_note(False))
    assert not kept["changed"] and _dictation().answer.text == written
    assert not _dictation().first_given


def test_the_melody_written_right_is_perfect(made):
    dictation = _dictation()
    _set_answer(dictation, dictation.tune.text)
    checked = json.loads(mobile.dictation_check())
    assert checked["total"] == checked["maximum"] == 100 and checked["perfect"]
    assert checked["wrong"] == [] and checked["right"]
    assert [key for key, *_rest in checked["points"]] == [
        "intervals",
        "pitch",
        "rhythm",
        "articulation",
        "dynamics",
        "rests",
    ]
    assert checked["say"] == DICTATION_WORDS["perfect"]


def test_an_empty_answer_shows_the_melody_with_its_notes_wrong(made):
    mobile.dictation_new(1, 2, "treble", False)
    checked = json.loads(mobile.dictation_check())
    assert checked["total"] < checked["maximum"] and not checked["perfect"]
    assert checked["right"] == [] and checked["wrong"]
    assert checked["say"] == DICTATION_WORDS["marked"]
    assert json.loads(mobile.dictation_tool("value 2"))["checked"], "the marks stay"
    assert _engrave("melody")["pages"], "the melody is shown under the answer"
    assert not json.loads(mobile.dictation_clear())["checked"], "a new answer forgets them"


def test_the_given_first_note_counts_among_the_notes_right(made):
    checked = json.loads(mobile.dictation_check())
    first = checked["right"]
    assert len(first) == 1 and checked["wrong"]


def test_the_melody_is_heard_after_a_bar_of_count_in_and_the_answer_once_checked(made, tmp_path):
    heard = tmp_path / "dictation.mid"
    about = json.loads(mobile.dictation_midi(str(heard)))
    assert about["lead"] > 0
    sounded = parse_midi(heard.read_bytes()).notes
    assert any(note.channel != 9 for note in sounded), "the melody is heard"
    with pytest.raises(ValueError):
        mobile.dictation_midi(str(heard), "answer")
    _set_answer(_dictation(), _dictation().tune.text)
    mobile.dictation_check()
    assert json.loads(mobile.dictation_midi(str(heard), "answer"))["lead"] > 0


def test_nothing_is_done_before_a_melody_is_made(tmp_path, monkeypatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    mobile.bootstrap(str(tmp_path))
    try:
        with pytest.raises(ValueError):
            mobile.dictation_check()
        with pytest.raises(ValueError):
            mobile.dictation_engrave("melody", 80, 160, 4)
        assert not json.loads(mobile.dictation_first_note(False))["changed"]
        mobile.dictation_new(1, 1)
        with pytest.raises(ValueError):
            mobile.dictation_engrave("score", 80, 160, 4)
    finally:
        paths.set_android_home(None)


def test_leaving_the_games_leaves_the_dictation_and_its_answer(made):
    _write_a_note()
    answer = _dictation().answer
    mobile.game_new("rhythm", 1, 2, 80)
    mobile.game_leave()
    assert _dictation().answer is answer and _dictation().undo

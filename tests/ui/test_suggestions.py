"""'What to practise next' in the practice panel."""

from PySide6.QtWidgets import QLabel, QPushButton

from euterpes.core.model import GroupKind, StaffGroup
from euterpes.core.practice import Suggestion
from euterpes.ui.practice_panel import PracticePanel
from euterpes.ui.suggestions import SuggestionsCard, suggestion_text
from tests.builders import melody, score, staff

BARS = "{part}, bars {first} to {last}: {errors} of {notes} notes went wrong over {runs} runs."
LEAPS = "Leaps of a sixth or more: {errors} of {notes} notes went wrong."


def bar_suggestion():
    arguments = {"first": 9, "last": 12, "errors": 4, "notes": 5, "runs": 5}
    return Suggestion(BARS, arguments, 4.0, staff=1, first_bar=9, last_bar=12)


def kind_suggestion():
    return Suggestion(LEAPS, {"errors": 6, "notes": 10}, 2.0)


def buttons(card, text):
    return [b for b in card.findChildren(QPushButton) if b.text() == text]


def test_a_suggestion_names_its_part_and_numbers():
    text = suggestion_text(bar_suggestion(), ["Right hand", "Left hand"])
    assert text.startswith("Left hand, bars 9 to 12: 4 of 5 notes")


def test_only_three_suggestions_show_and_only_bar_ones_can_be_looped(qt):
    card = SuggestionsCard()
    card.set_suggestions(
        [bar_suggestion(), kind_suggestion(), kind_suggestion(), bar_suggestion()], ["a", "b"]
    )
    labels = [w for w in card.findChildren(QLabel) if "went wrong" in w.text()]
    assert len(labels) == 3
    assert len(buttons(card, "Loop these bars")) == 1


def test_looping_emits_the_bars_and_the_staff(qt):
    card = SuggestionsCard()
    card.set_suggestions([bar_suggestion()], ["a", "b"])
    got = []
    card.loop_requested.connect(lambda *args: got.append(args))
    buttons(card, "Loop these bars")[0].click()
    assert got == [(9, 12, 1)]


def test_an_empty_card_says_to_keep_practising_and_can_forget(qt):
    card = SuggestionsCard()
    card.set_suggestions([], [])
    assert not card._empty.isHidden()
    asked = []
    card.forget_requested.connect(lambda: asked.append(True))
    buttons(card, "Forget my history")[0].click()
    assert asked == [True]


def test_the_panel_relays_loop_requests_with_the_names_of_the_staves(qt):
    panel = PracticePanel()
    piano = score(
        staff(melody("C5:1/1")),
        staff(melody("C3:1/1"), number=1),
        groups=(StaffGroup(GroupKind.BRACE, (0, 1)),),
    )
    panel.show_suggestions([bar_suggestion()], piano)
    got = []
    panel.loop_requested.connect(lambda *args: got.append(args))
    buttons(panel.suggestions, "Loop these bars")[0].click()
    assert got == [(9, 12, 1)]
    assert any("Left hand" in w.text() for w in panel.suggestions.findChildren(QLabel))


def test_loop_these_bars_sets_the_loop_and_the_part(qt):
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTISE, MainWindow, welcome_text
    from euterpes.ui.score_view import load_music_font
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(
        Session(welcome_text()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show_page(PRACTISE)
    window._panel.loop_requested.emit(3, 4, 1)
    assert window._panel.chosen_staves() == frozenset({1})
    assert window._view.loop is not None
    window._session.set_text(window._session._saved)
    window.close()

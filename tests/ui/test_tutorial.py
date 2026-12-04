"""The adventure: chapters, progress, the offer at the first start, and what it watches."""

import pytest

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.tutorial import CHAPTER_KEYS, CHAPTERS, Tutorial
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def quest(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    yield shown.tutorial, shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _chapter(key):
    return CHAPTERS[CHAPTER_KEYS.index(key)]


def test_chapters_have_their_own_keys_in_a_fixed_order():
    assert CHAPTER_KEYS[0] == "silence" and CHAPTER_KEYS[-1] == "keep"
    assert len(set(CHAPTER_KEYS)) == len(CHAPTERS)
    assert {"stones", "chorus", "fork"} <= set(CHAPTER_KEYS)


def test_progress_round_trip(quest):
    adventure, _shown = quest
    adventure.begin()
    assert Tutorial.state() == "active"
    assert adventure.current_index() == 0
    settings.put(settings.TUTORIAL_CLUES, ["silence"])
    assert adventure.clues() == ["silence"]
    adventure.restart()
    assert adventure.clues() == []


def test_solving_a_chapter_shows_the_clue_then_advances(quest):
    adventure, _shown = quest
    adventure.begin()
    adventure._advance(0, solved=True)
    assert "silence" in adventure.clues()
    assert settings.get(settings.TUTORIAL_CHAPTER) == CHAPTER_KEYS[1]
    adventure._begin(1)
    assert adventure.chapter is CHAPTERS[1]


def test_the_last_chapter_ends_the_adventure(quest):
    adventure, _shown = quest
    adventure.begin()
    adventure._advance(len(CHAPTERS) - 1, solved=True)
    assert Tutorial.state() == "finished"


def test_declining_then_resuming_from_the_menu(quest):
    adventure, shown = quest
    adventure.offer()
    adventure.decline()
    assert Tutorial.state() == "declined"
    assert "Help" in shown._bar.message
    adventure.play_from_menu()
    adventure.begin()
    assert Tutorial.state() == "active"


def test_the_offer_appears_once(quest):
    adventure, _shown = quest
    settings.put(settings.TUTORIAL_STATE, "declined")
    adventure.start_up()
    assert not adventure.is_visible()


def test_probes_read_the_window(quest):
    _adventure, shown = quest
    assert _chapter("silence").probe(shown) is False
    shown.note_click_count = 3
    assert _chapter("eye").probe(shown) == 3
    shown.staff_edit_count = 2
    assert _chapter("stones").probe(shown) == 2
    shown.files.save_count = 1
    assert _chapter("keep").probe(shown) == 1
    assert _chapter("tempo").probe(shown) == 100
    assert _chapter("fork").probe(shown) is False
    assert _chapter("chorus").probe(shown) is False


def test_a_broken_and_mended_text_solves_the_crack(quest):
    adventure, shown = quest
    chapter = _chapter("crack")
    adventure._begin(CHAPTER_KEYS.index("crack"))
    text = shown._editor.toPlainText()
    shown._editor.setPlainText(text.replace(r"\relative", r"zz4 \relative", 1))
    shown._reread_now()
    adventure.check()
    assert adventure.chapter is chapter  # broken, not yet mended
    shown._editor.setPlainText(text)
    shown._reread_now()
    adventure.check()
    assert "crack" in adventure.clues()


def test_the_spotlight_moves_to_the_control_once_its_page_is_open(quest):
    from euterpes.ui.main_window import PRACTICE, TUNER, WRITE
    from euterpes.ui.tutorial import target

    _tutorial, window = quest
    assert target(window, "chorus") is window._nav.button_for(PRACTICE)
    window.show_page(PRACTICE)
    assert target(window, "chorus") is window._practice.start_button
    window.show_page(WRITE)
    assert target(window, "fork") is window._nav.button_for(TUNER)
    window.show_page(TUNER)
    assert target(window, "fork") is window._tuner.play_button


def test_the_zoom_chapter_opens_the_ribbon_tab_with_the_zoom_buttons(quest, qt):
    tutorial, window = quest
    ribbon = window._toolbar
    ribbon.tabs.setCurrentIndex(0)
    tutorial._begin(CHAPTER_KEYS.index("glass"))
    qt.processEvents()
    zoom = window.tool_button("zoom_in")
    assert ribbon.tabs.tabText(ribbon.tabs.currentIndex()) == "View"
    assert zoom.isVisible(), "the spotlight has a button to ring"
    from PySide6.QtTest import QTest

    QTest.qWait(150)
    assert tutorial.spotlight.rect_now is not None, "and rings it"


def test_the_card_takes_the_new_theme(quest):
    """A theme change (chosen, or the desktop's while following it) recolours the open card,
    whose own stylesheet would otherwise keep the old theme's colours."""
    from euterpes.ui import theme

    adventure, shown = quest
    adventure.offer()
    shown.set_theme("dark")
    assert theme.current().surface in adventure.card.styleSheet()
    shown.set_theme("light")
    assert theme.current().surface in adventure.card.styleSheet()
    assert theme._DARK.surface not in adventure.card.styleSheet()


def test_the_story_reads_as_justified_escaped_paragraphs() -> None:
    """H5: each line a justified paragraph, a gap between them, the text never markup."""
    from euterpes.ui.quest_card import PARAGRAPH_GAP, story_html

    shown = story_html("First <b>line</b>.\n\nSecond line.")
    assert shown.count("<p ") == 2
    assert shown.count('align="justify"') == 2
    assert "&lt;b&gt;" in shown
    assert f"margin-bottom:{PARAGRAPH_GAP}px" in shown
    assert shown.endswith('margin-bottom:0px">Second line.</p>')


def _do_the_task(shown, key):
    """What a reader does for each chapter, in the window."""
    from euterpes.ui.main_window import PRACTICE, TUNER

    text = shown._editor.toPlainText()
    actions = {
        "silence": lambda: shown._bar.play_button.click(),
        "feather": lambda: shown._editor.setPlainText(text + "\n% tuned\n"),
        "pulse": lambda: shown._bar.metronome_button.click(),
        "tempo": lambda: shown._bar.tempo_box.setValue(80),
        "glass": lambda: (
            shown.tool_button("zoom_in").click(),
            shown.display.settle(),  # a wheel's burst lands when the wheel rests
        ),
    }
    if key == "eye":
        shown.note_click_count += 1
    elif key == "stones":
        shown.staff_edit_count += 1
    elif key == "keep":
        shown.files.save_count += 1
    elif key == "crack":
        shown._editor.setPlainText(text + " zz4")
        shown._reread_now()
        shown.tutorial.check()
        shown._editor.setPlainText(text)
    elif key == "chorus":
        shown.show_page(PRACTICE)
        panel = shown._practice._panel
        panel._input.setCurrentIndex(panel._input.findData("keyboard"))
        panel.choose_staves({0})
        shown._practice.start_button.click()
    elif key == "fork":
        shown.show_page(TUNER)
        shown._tuner.play_button.click()
    else:
        actions[key]()
    shown._reread_now()


def test_every_chapter_points_at_a_control_in_sight_and_is_solved_by_doing_it(quest, qt):
    from euterpes.ui.main_window import WRITE
    from euterpes.ui.tutorial import target

    adventure, shown = quest
    adventure.begin()
    for index, key in enumerate(CHAPTER_KEYS):
        qt.processEvents()
        assert adventure.chapter is not None and adventure.chapter.key == key
        found = target(shown, key)
        assert found is not None and found.isVisible(), f"{key}: the spotlight points at nothing"
        if key == "glass":  # reached from the Tuner page: the rail leads back
            assert found is shown._nav.button_for(WRITE)
            shown.show_page(WRITE)
            qt.processEvents()
            assert target(shown, key).isVisible()
        _do_the_task(shown, key)
        qt.processEvents()
        adventure.check()
        assert key in adventure.clues(), f"{key}: doing the task did not solve it"
        if shown._player.state.name == "PLAYING":
            shown._player_stop()
        if shown._practice.running:
            shown._practice.stop()
        if index + 1 < len(CHAPTER_KEYS):
            adventure._begin(index + 1)
    assert adventure.state() == "finished"

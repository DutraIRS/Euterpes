"""The Write page's ribbon: tabs of captioned groups, as a word processor has them."""

import pytest
from PySide6.QtWidgets import QMenuBar, QToolButton

pytest.importorskip("PySide6.QtWidgets")

from euterpes import i18n, settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import PRACTICE, WRITE
from euterpes.ui.palette import GROUPS
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1280, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _captions(ribbon, index):
    return [group.caption.text() for group in ribbon.page(index).groups]


def test_the_tabs_hold_their_captioned_groups(window):
    ribbon = window._toolbar
    assert [ribbon.tabs.tabText(i) for i in range(ribbon.tabs.count())] == [
        "Write",
        "Notes",
        "Marks",
        "Score",
        "Instruments",
        "Practice",
        "View",
    ]
    assert _captions(ribbon, 0) == [
        "Mouse",
        "Bars",
        "Annotations",
        "Clipboard",
        "Words",
    ]
    assert _captions(ribbon, 1) == ["Note", "Rests", "Accidentals"]
    # Marks: everything written onto the notes to be played and read, tempo and pedal too.
    assert _captions(ribbon, 2) == [
        "Articulations",
        "Ornaments",
        "Dynamics",
        "Strings and winds",
        "Fingering",
        "Octave",
        "Expression",
        "Tempo",
        "Repeats",
        "Pedal",
    ]
    # Score: how the piece is set up.
    assert _captions(ribbon, 3) == ["Clef", "Key", "Time", "Titles"]
    assert _captions(ribbon, 4) == ["Instruments", "Transpose"]
    # Practice: the choices of a run, shown on the Practice page only.
    assert _captions(ribbon, 5) == ["Part", "Tempo", "Input", "On the score"]
    assert _captions(ribbon, 6) == ["Zoom", "Show the score", "Pages", "Text"]


def test_every_caption_of_a_tab_sits_on_one_line(window, qt):
    """However many rows of tools a group has, its caption is at the foot, level with the rest."""
    ribbon = window._toolbar
    for index in range(ribbon.tabs.count()):
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        tops = {
            g.caption.mapTo(window, g.caption.rect().topLeft()).y()
            for g in ribbon.page(index).groups
        }
        assert len(tops) == 1, ribbon.tabs.tabText(index)


def test_every_symbol_sits_in_its_group_on_its_tab(window):
    ribbon = window._toolbar
    tabs = {"write": 0, "notes": 1, "marks": 2, "score": 3}
    for group, buttons in window._palette.groups:
        tab = "write" if any(symbol.command == "scribble" for symbol in group) else group.tab
        page = ribbon.page(tabs[tab])
        assert len(buttons) == sum(symbol.command != "scribble" for symbol in group)
        for button in buttons:
            assert page.isAncestorOf(button), f"{button.symbol.command} is not on its tab"
    assert sum(
        symbol.command != "scribble" for group in GROUPS for symbol in group
    ) == len(window._palette._buttons)


def test_caesura_and_breath_are_in_their_new_groups(window, qt):
    ribbon = window._toolbar
    ribbon.tabs.setCurrentIndex(2)
    qt.processEvents()
    for command, caption in (("mark caesura", "Ornaments"), ("mark breathe", "Strings and winds")):
        group = next(group for group in ribbon.page(2).groups if group.caption.text() == caption)
        button = next(
            button for button in window._palette._buttons if button.symbol.command == command
        )
        assert group.isAncestorOf(button)
        button.click()
        assert window._staff_editor.armed == command


def _assert_mouse_and_bar_tools_fit(window):
    groups = window._toolbar.page(0).groups[:2]
    buttons = [button for group in groups for button in group.findChildren(QToolButton)]
    assert len(buttons) == 6
    assert len({(button.width(), button.height()) for button in buttons}) == 1
    assert all(button.width() >= button.sizeHint().width() for button in buttons)
    assert all(button.height() >= button.sizeHint().height() for button in buttons)


def test_mouse_and_bar_tools_have_the_same_size(window):
    _assert_mouse_and_bar_tools_fit(window)


def test_mouse_and_bar_tools_fit_in_portuguese(qt, monkeypatch):
    monkeypatch.setattr(i18n, "_catalogue", i18n._catalogue.copy())
    monkeypatch.setattr(i18n, "_language", i18n.language())
    i18n.load("pt_BR")
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1280, 800)
    shown.show()
    qt.processEvents()
    assert shown._toolbar.tabs.tabText(1) == "Notas"
    _assert_mouse_and_bar_tools_fit(shown)
    shown.close()


def test_annotation_tools_and_pen_settings_are_together_on_write(window, qt):
    group = window._toolbar.page(0).groups[2]
    assert group.caption.text() == "Annotations"
    symbols = [button for button in window._palette._buttons if group.isAncestorOf(button)]
    assert all(button.symbol.command != "scribble" for button in symbols)
    qt.processEvents()
    buttons = []
    for label in ("Freehand", "Text block", "LaTeX block", "Move annot."):
        button = next(button for button, _glyph in window.ribbon.buttons if button.text() == label)
        buttons.append(button)
        assert group.isAncestorOf(button)
        assert button.height() == symbols[0].height()
    text, emoji = symbols
    assert (text.symbol.command, text.text()) == ("text", "Text on note")
    assert (emoji.symbol.command, emoji.text()) == ("emoji", "Emoji on note")
    assert text.y() == emoji.y() and text.y() > max(button.y() for button in buttons)
    assert text.x() == buttons[1].x() and emoji.x() == buttons[0].x()
    assert buttons[1].x() < buttons[0].x() and buttons[1].y() == buttons[0].y()
    assert all(symbol.iconSize() == buttons[0].iconSize() for symbol in symbols)
    buttons.extend(symbols)
    assert len({button.width() for button in buttons}) == 1
    assert all(button.width() >= button.sizeHint().width() for button in buttons)
    assert group.isAncestorOf(window.ribbon.pen_width)
    assert group.isAncestorOf(window.ribbon.pen_opacity)
    colour = next(b for b in group.findChildren(QToolButton) if b.text() == "Pen colour")
    assert colour.x() == window.ribbon.pen_width.x() == window.ribbon.pen_opacity.x()
    assert colour.y() < window.ribbon.pen_width.y() < window.ribbon.pen_opacity.y()
    assert colour.width() == window.ribbon.pen_width.width() == window.ribbon.pen_opacity.width()
    controls = (colour, window.ribbon.pen_width, window.ribbon.pen_opacity)
    assert colour.width() == max(control.sizeHint().width() for control in controls)
    bar = window._palette.tool_buttons["bar one"]
    assert all(button.height() == bar.height() for button in (*buttons, *controls))
    needed = colour.width()
    group.setMinimumWidth(group.width() + 120)
    qt.processEvents()
    assert all(control.width() == needed for control in controls)
    assert window.ribbon.pen_width.height() == symbols[0].height()
    assert window.ribbon.pen_opacity.height() == symbols[0].height()


def test_note_text_and_emoji_buttons_still_arm_note_marks(window, monkeypatch):
    palette = window._palette
    text = next(button for button in palette.annotation_buttons if button.symbol.command == "text")
    emoji = next(
        button for button in palette.annotation_buttons if button.symbol.command == "emoji"
    )
    monkeypatch.setattr(palette, "_ask_text", lambda: "text hello")
    text.click()
    assert window._staff_editor.armed == "text hello"
    emoji.click()
    assert palette._emoji_picker is not None
    palette._emoji_picker.chosen.emit("🎵")
    assert window._staff_editor.armed == "text 🎵"


def test_note_mark_icons_remain_readable_after_refresh(window):
    palette = window._palette
    for _ in range(2):
        for button in palette.annotation_buttons:
            image = button.icon().pixmap(button.iconSize()).toImage()
            rows = [
                y
                for y in range(image.height())
                if any(image.pixelColor(x, y).alpha() for x in range(image.width()))
            ]
            assert rows and rows[-1] - rows[0] + 1 >= 10, button.symbol.command
        palette.refresh_icons()


def test_text_and_latex_blocks_have_distinct_visible_icons(window):
    tools = {button.text(): (button, glyph) for button, glyph in window.ribbon.buttons}
    for label, expected in (("Text block", "text_cursor"), ("LaTeX block", "latex")):
        button, glyph = tools[label]
        assert glyph == expected
        image = button.icon().pixmap(button.iconSize()).toImage()
        assert sum(
            image.pixelColor(x, y).alpha() > 0
            for x in range(image.width())
            for y in range(image.height())
        ) > 10


def test_latex_icon_is_legible_without_enlarging_buttons(window):
    tools = {button.text(): button for button, _glyph in window.ribbon.buttons}
    latex = tools["LaTeX block"]
    assert latex.size() == tools["Text block"].size()
    try:
        for theme in ("light", "dark"):
            window.set_theme(theme)
            image = latex.icon().pixmap(latex.iconSize()).toImage()
            pixels = [
                (x, y)
                for x in range(image.width())
                for y in range(image.height())
                if image.pixelColor(x, y).alpha() >= 128
            ]
            assert pixels
            assert max(x for x, _y in pixels) - min(x for x, _y in pixels) + 1 >= 20
            assert max(y for _x, y in pixels) - min(y for _x, y in pixels) + 1 >= 10
            assert len(pixels) >= 45
    finally:
        window.set_theme("light")


@pytest.mark.parametrize("language", ["pt_BR", "ja"])
def test_latex_icon_fits_translated_button_without_changing_its_size(qt, monkeypatch, language):
    monkeypatch.setattr(i18n, "_catalogue", i18n._catalogue.copy())
    monkeypatch.setattr(i18n, "_language", i18n.language())
    i18n.load(language)
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.show()
    qt.processEvents()
    try:
        latex = next(button for button, glyph in shown.ribbon.buttons if glyph == "latex")
        text = next(button for button, glyph in shown.ribbon.buttons if glyph == "text_cursor")
        assert latex.size() == text.size()
        assert latex.sizeHint().width() <= latex.width()
        if language == "pt_BR":
            assert latex.iconSize().width() > text.iconSize().width()
    finally:
        shown.close()


def test_export_is_in_reach_on_every_tab(window, monkeypatch):
    ribbon = window._toolbar
    export = window.tool_button("export")
    # No menu attached: a click pops it, so no chevron is drawn beside the text.
    assert export is not None and export.menu() is None
    for index in range(ribbon.tabs.count()):
        ribbon.tabs.setCurrentIndex(index)
        assert export.isVisible()
    opened = []
    monkeypatch.setattr(window._export_menu, "popup", opened.append)
    export.click()
    assert opened == [export.mapToGlobal(export.rect().bottomLeft())]


def test_practicing_puts_the_editing_tabs_away_and_writing_brings_them_back(window):
    ribbon = window._toolbar
    window.show_page(PRACTICE)
    assert [ribbon.tabs.isTabVisible(i) for i in range(7)] == [False] * 5 + [True, True]
    assert ribbon.tabs.currentIndex() == 5, "the Practice tab opens"
    window.show_page(WRITE)
    assert [ribbon.tabs.isTabVisible(i) for i in range(7)] == [True] * 5 + [False, True]
    assert ribbon.tabs.currentIndex() == 0


def test_the_ribbon_folds_away_to_its_tabs_and_remembers_it(window):
    ribbon = window._toolbar
    tall = ribbon.sizeHint().height()
    ribbon.tabs.tabBarDoubleClicked.emit(0)
    assert ribbon.collapsed
    assert ribbon.sizeHint().height() < tall
    assert settings.get(settings.RIBBON_COLLAPSED) is True
    ribbon.tabs.tabBarClicked.emit(1)
    assert not ribbon.collapsed
    assert settings.get(settings.RIBBON_COLLAPSED) is False


def test_every_large_button_is_as_wide_as_its_name(window, qt):
    window.resize(1280, 680)
    window.show()
    ribbon = window._toolbar
    for index in range(ribbon.tabs.count()):
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        for group in ribbon.page(index).groups:
            for button in group.findChildren(QToolButton, "RibbonLarge"):
                assert button.width() >= button.sizeHint().width(), button.text()


def test_the_view_tab_switches_how_the_score_is_shown(window):
    buttons = window.ribbon.show_buttons
    buttons["follow"].click()
    assert window._view.follow_mode and buttons["follow"].isChecked()
    buttons["pages"].click()
    assert window._view.page_mode and not window._view.follow_mode
    assert not window.ribbon.page_group.isHidden()
    buttons["scroll"].click()
    assert not window._view.page_mode and not window._view.follow_mode
    assert window.ribbon.page_group.isHidden()


def _history(window):
    """The ribbon's Undo and Redo buttons and the Edit menu's Undo and Redo."""
    buttons = {
        ("Undo" if glyph == "undo" else "Redo"): button
        for button, glyph in window.ribbon.buttons
        if glyph in ("undo", "redo")
    }
    # On Windows the menus stand in the window's own title bar, and menuBar() would replace it.
    bars = window.findChildren(QMenuBar)
    edit = next(a.menu() for bar in bars for a in bar.actions() if a.text() == "&Edit")
    menu = {a.text(): a for a in edit.actions() if a.text() in ("&Undo", "&Redo")}
    return buttons, menu


def test_undo_and_redo_follow_the_history(window, qt):
    buttons, menu = _history(window)

    def enabled():
        return (
            buttons["Undo"].isEnabled(),
            buttons["Redo"].isEnabled(),
            menu["&Undo"].isEnabled(),
            menu["&Redo"].isEnabled(),
        )

    assert enabled() == (False, False, False, False)
    window._editor.textCursor().insertText("% a note\n")
    qt.processEvents()
    assert enabled() == (True, False, True, False)
    buttons["Undo"].click()
    qt.processEvents()
    assert enabled() == (False, True, False, True)
    menu["&Redo"].trigger()
    qt.processEvents()
    assert enabled() == (True, False, True, False)


def test_undo_and_redo_shortcuts(window, qt):
    """Undo and Redo use the standard shortcuts for the platform."""
    from PySide6.QtGui import QKeySequence

    buttons, menu = _history(window)
    for action, key in (
        ("&Undo", QKeySequence.StandardKey.Undo),
        ("&Redo", QKeySequence.StandardKey.Redo),
    ):
        shortcut = QKeySequence(key).toString()
        assert menu[action].shortcut() == QKeySequence(key)
        assert buttons[action.removeprefix("&")].toolTip().endswith(f"{shortcut})")


def test_undo_and_redo_are_on_every_tab_and_page_with_the_ribbon(window, qt):
    """G20: Undo and Redo sit with the quick tools above the groups, whatever the tab."""
    buttons, _menu = _history(window)
    assert set(buttons) == {"Undo", "Redo"}
    ribbon = window._toolbar
    for index in range(ribbon.tabs.count()):
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        assert all(button.isVisible() for button in buttons.values()), ribbon.tabs.tabText(index)
        for group in ribbon.page(index).groups:
            assert group.caption.text() != "History"
    window.show_page(PRACTICE)
    qt.processEvents()
    assert all(button.isVisible() for button in buttons.values())
    window._editor.textCursor().insertText("% a note\n")
    qt.processEvents()
    assert buttons["Undo"].isEnabled() and not buttons["Redo"].isEnabled()
    window.show_page(WRITE)


def test_every_tab_shows_whole_after_the_practice_page(qt):
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTICE, WRITE, MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(Session(minuet()), Player(FakeClock(), RecordingSynth()), load_music_font())
    window.resize(1200, 800)
    window.show()
    window.show_page(PRACTICE)
    qt.processEvents()
    window.show_page(WRITE)
    qt.processEvents()
    tabs = window._toolbar.tabs
    assert not tabs.usesScrollButtons()
    shown = [i for i in range(tabs.count()) if tabs.isTabVisible(i)]
    assert len(shown) > 1
    assert all(tabs.rect().contains(tabs.tabRect(i)) for i in shown)
    window.close()


def test_the_pedal_group_is_no_taller_than_the_groups_beside_it(window, qt):
    """Seven pedal buttons stand in two rows, not a tall stack that deepens the ribbon."""
    ribbon = window._toolbar
    for index in range(ribbon.tabs.count()):
        groups = ribbon.page(index).groups
        if "Pedal" not in [g.caption.text() for g in groups]:
            continue
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        pedal = next(g for g in groups if g.caption.text() == "Pedal")
        others = max(g.height() for g in groups if g is not pedal)
        assert pedal.height() <= others
        return
    pytest.fail("no Pedal group on any tab")


def test_new_open_save_undo_and_redo_follow_the_tabs_apart_from_import_record_export(window, qt):
    """The file and history tools stand just after the tabs; the rest keep the far right."""
    from PySide6.QtWidgets import QToolButton

    ribbon = window._toolbar
    buttons = ribbon.findChildren(QToolButton)

    def find(prefix):
        button = next(b for b in buttons if b.toolTip().startswith(prefix))
        return button.mapTo(ribbon, button.rect().topLeft()).x(), button

    tabs_end = ribbon.tabs.mapTo(ribbon, ribbon.tabs.tabRect(ribbon.tabs.count() - 1).topRight())
    leading = [
        find(tip)[0]
        for tip in ("Start a new score", "Open a score", "Save the score", "Undo", "Redo")
    ]
    assert all(x > tabs_end.x() + 10 for x in leading), "room after the tabs"
    assert leading == sorted(leading), "in the order new, open, save, undo, redo"
    import_x, _button = find("Bring in MusicXML")
    export_x, export = find("Save as PDF")
    assert import_x > leading[-1] + 150, "import, record and export are not beside them"
    assert export_x > import_x
    assert export_x + export.width() >= ribbon.width() - 20, "and they stay at the far right"

"""A grid of symbols and emoji beside text boxes, as a word processor offers."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QLineEdit

from euterpes.ui import symbol_picker
from euterpes.ui.symbol_picker import SYMBOL_SETS, SymbolPicker, TextMarkDialog, characters


def test_every_tab_has_characters_and_no_tab_repeats_one(qt):
    names = [name for name, _chars in SYMBOL_SETS]
    assert {"Music", "Arrows", "Emoji"} <= set(names)
    for _name, chars in SYMBOL_SETS:
        found = characters(chars)
        assert found and len(found) == len(set(found)), "none twice on a tab"


def test_an_emoji_with_its_variation_selector_or_joiner_stays_one_button():
    assert characters("🎙️🔥") == ["🎙\ufe0f", "🔥"]
    assert characters("😮‍💨x") == ["😮\u200d💨", "x"]


def test_clicking_a_character_writes_it_where_the_cursor_is(qt):
    line = QLineEdit("dolce")
    button = symbol_picker.attach(line)
    line.setCursorPosition(3)
    picker = button.picker
    assert isinstance(picker, SymbolPicker)
    target = next(b for b in picker.buttons if b.text() == "♪")
    target.click()
    assert line.text() == "dol♪ce"
    picker.tabs.setCurrentIndex(len(SYMBOL_SETS) - 1)  # the emoji tab
    next(b for b in picker.buttons if b.text() == "🔥").click()
    assert "🔥" in line.text()


def test_the_picker_opens_under_its_button_and_closes_again(qt):
    line = QLineEdit()
    holder = symbol_picker.with_picker(line)
    holder.show()
    button = holder.findChildren(type(symbol_picker.attach(QLineEdit())))[0]
    button.click()
    qt.processEvents()
    assert button.picker.isVisible()
    button.picker.close()
    assert not button.picker.isVisible()


def test_the_text_above_a_note_takes_emoji_from_the_grid(qt):
    dialog = TextMarkDialog()
    dialog.line.setText("  rit.")
    assert dialog.text() == "rit."
    button = dialog.findChildren(symbol_picker.QToolButton)[0]
    next(b for b in button.picker.buttons if b.text() == "♫").click()
    assert dialog.text() == "rit.♫"


def test_the_titles_boxes_have_the_grid_too(qt):
    from euterpes.ui.titles_dialog import TitlesDialog

    dialog = TitlesDialog({"title": "Song"})
    buttons = [b for b in dialog.findChildren(symbol_picker.QToolButton) if hasattr(b, "picker")]
    assert len(buttons) == 5  # dedication, title, subtitle, composer and catalogue number

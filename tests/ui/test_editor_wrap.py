"""The editor's line-wrap option: off by default, on when asked."""

from PySide6.QtWidgets import QPlainTextEdit

from euterpes import settings
from euterpes.ui.editor import LilyPondEditor


def test_long_lines_stay_on_one_line_by_default(qt):
    editor = LilyPondEditor()
    assert editor.lineWrapMode() is QPlainTextEdit.LineWrapMode.NoWrap


def test_wrap_breaks_long_lines_at_the_windows_edge(qt):
    editor = LilyPondEditor()
    editor.set_wrap(True)
    assert editor.lineWrapMode() is QPlainTextEdit.LineWrapMode.WidgetWidth
    editor.set_wrap(False)
    assert editor.lineWrapMode() is QPlainTextEdit.LineWrapMode.NoWrap


def test_the_setting_is_remembered_between_editors(qt):
    editor = LilyPondEditor()
    editor.set_wrap(True)
    assert settings.get(settings.EDITOR_WRAP) is False  # set_wrap alone changes nothing
    settings.put(settings.EDITOR_WRAP, True)
    fresh = LilyPondEditor()
    assert fresh.lineWrapMode() is QPlainTextEdit.LineWrapMode.WidgetWidth
    settings.put(settings.EDITOR_WRAP, False)

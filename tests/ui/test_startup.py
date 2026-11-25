"""Starting up: the last piece reopened if asked, and a window with no piece at all."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import PAGES
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

SCORE = r"\header { title = \"Last\" } { c'4 d' e' f' }".replace('\\"', '"')


def _window(qt, text=""):
    shown = MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    return shown


def _close(shown):
    shown._session.set_text(shown._session._saved)  # nothing unsaved: close without asking
    shown.close()


def test_a_window_with_no_piece_shows_every_page_and_plays_nothing(qt):
    shown = _window(qt, "")
    try:
        assert not shown._document.score.staves
        for index in range(len(PAGES)):
            shown.show_page(index)
            qt.processEvents()
        shown.show_page(0)
        shown._editor.setPlainText(r"{ c'4 }")  # typing into the empty window still works
        shown._reread_now()
        assert shown._document.score.staves
    finally:
        _close(shown)


def test_the_last_file_opened_is_reopened_only_when_asked(qt, tmp_path):
    path = tmp_path / "last.ly"
    path.write_text(SCORE, encoding="utf-8")
    first = _window(qt)
    try:
        first.open_path(path)
    finally:
        _close(first)
    assert settings.get(settings.LAST_PIECE) == f"file:{path}"
    settings.put(settings.OPEN_LAST_PIECE, False)
    second = _window(qt)
    try:
        assert second.reopen_last_piece() is False
        assert second._session.path is None
        settings.put(settings.OPEN_LAST_PIECE, True)
        assert second.reopen_last_piece() is True
        assert second._session.path == path
    finally:
        _close(second)


def test_a_library_piece_is_reopened_and_a_missing_one_is_left(qt, tmp_path):
    folder = tmp_path / "piece"
    folder.mkdir()
    (folder / "piece.ly").write_text(SCORE, encoding="utf-8")
    settings.put(settings.OPEN_LAST_PIECE, True)
    settings.put(settings.LAST_PIECE, f"library:{folder}\nLast Song")
    shown = _window(qt)
    try:
        assert shown.reopen_last_piece() is True
        assert shown._session.name == "Last Song"
        settings.put(settings.LAST_PIECE, f"library:{tmp_path / 'gone'}\nGone")
        assert shown.reopen_last_piece() is False
        settings.put(settings.LAST_PIECE, f"file:{tmp_path / 'gone.ly'}")
        assert shown.reopen_last_piece() is False
    finally:
        _close(shown)


def test_the_option_is_in_options_and_off_by_default(qt):
    from euterpes.ui.settings_dialog import OptionsDialog

    settings.store().remove(settings.OPEN_LAST_PIECE)
    dialog = OptionsDialog()
    assert not dialog.open_last.isChecked()
    dialog.open_last.setChecked(True)
    assert settings.get(settings.OPEN_LAST_PIECE) is True

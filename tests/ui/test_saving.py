"""Saving and opening score files from the window: what is asked, and what is said."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QMessageBox

from euterpes import i18n
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def shown(qt):
    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show()
    qt.processEvents()
    yield window
    window._session.set_text(window._session._saved)  # nothing unsaved: close without asking
    window.close()


def test_qts_save_button_says_what_the_file_menu_says(qt):
    i18n.load("fr")
    words = i18n.save_button_translator(qt)
    qt.installTranslator(words)
    try:
        buttons = QMessageBox.StandardButton
        box = QMessageBox(QMessageBox.Icon.Question, "?", "?", buttons.Save | buttons.Cancel)
        assert sorted(button.text() for button in box.buttons()) == ["&Sauvegarder", "Cancel"]
    finally:
        qt.removeTranslator(words)
        i18n.load("en")


def test_save_asks_before_replacing_what_another_program_put_in_the_file(
    shown, tmp_path, monkeypatch
):
    path = tmp_path / "piece.ly"
    path.write_bytes(b"{ c'4 }\r\n")
    shown.files.open_path(path)
    shown._editor.setPlainText("{ d'4 }\n")
    path.write_bytes(b"{ e'4 } % theirs\r\n")  # saved by another program meanwhile
    asked = []

    def answer(button):
        def ask(_parent, _title, text, *_args):
            asked.append(text)
            return button

        monkeypatch.setattr(QMessageBox, "question", ask)

    answer(QMessageBox.StandardButton.Cancel)
    assert not shown.files.save()
    assert path.read_bytes() == b"{ e'4 } % theirs\r\n"
    assert shown._session.dirty and shown._editor.toPlainText() == "{ d'4 }\n"
    assert "piece (2).ly" in asked[0] and list(tmp_path.iterdir()) == [path]

    (tmp_path / "piece (2).ly").write_bytes(b"older")  # a name taken is left alone
    answer(QMessageBox.StandardButton.Save)
    assert shown.files.save()
    assert path.read_bytes() == b"{ d'4 }\r\n"
    assert (tmp_path / "piece (2).ly").read_bytes() == b"older"
    assert (tmp_path / "piece (3).ly").read_bytes() == b"{ e'4 } % theirs\r\n"
    assert not shown._session.dirty

    asked.clear()
    assert shown.files.save()  # what was just written is known: nothing to ask
    path.unlink()
    assert shown.files.save()  # a file that is gone has nothing to lose
    assert not asked and path.read_bytes() == b"{ d'4 }\r\n"


def test_a_file_that_cannot_be_opened_or_saved_is_explained_in_plain_words(
    shown, tmp_path, monkeypatch
):
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _parent, _title, text: said.append(text))
    latin = tmp_path / "latin.ly"
    latin.write_bytes("% Ménuet\n{ c'4 }".encode("latin-1"))
    shown.files.open_path(latin)
    assert said.pop() == "Could not open latin.ly: it is not a UTF-8 text file"
    assert not shown.files.write(tmp_path / "gone" / "two.ly")
    assert said.pop() == "Could not save two.ly: the file or its folder is no longer there"

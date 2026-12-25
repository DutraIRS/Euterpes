"""One window at a time: a second launch hands its file to the running window (M5)."""

import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QDialog, QMessageBox

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import single_instance
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.single_instance import listen, message_from_args, send_to_running
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

SCORE = "\\version \"2.26.0\"\n\\relative c'' { a4 b c d | e1 }\n"


def _name() -> str:
    """A socket of the test's own, never the running program's."""
    return f"euterpes-test-{uuid.uuid4().hex[:12]}"


_LAUNCH = (
    "import sys\n"
    "from PySide6.QtCore import QCoreApplication\n"
    "from euterpes.ui.single_instance import send_to_running\n"
    "app = QCoreApplication([])\n"
    "sys.exit(0 if send_to_running({{'open': '/a/b.ly', 'activate': True}}, {name!r}) else 1)\n"
)
"""A second launch, as its own process: on Windows a pipe written from a thread of this one
never completes, so a thread would not stand for it."""


def _wait(qt, condition, seconds=10.0):
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        qt.processEvents()
        time.sleep(0.01)
    return condition()


def test_a_launch_with_a_file_asks_to_open_it_by_its_full_path(monkeypatch, tmp_path):
    monkeypatch.delenv("XDG_ACTIVATION_TOKEN", raising=False)
    monkeypatch.chdir(tmp_path)
    assert message_from_args(["--verbose", "song.ly"]) == {
        "activate": True,
        "open": str(tmp_path / "song.ly"),
    }
    assert message_from_args([]) == {"activate": True}


def test_the_wayland_activation_token_travels_with_the_message(monkeypatch):
    monkeypatch.setenv("XDG_ACTIVATION_TOKEN", "abc123")
    assert message_from_args([])["activation_token"] == "abc123"
    monkeypatch.setenv("XDG_ACTIVATION_TOKEN", "bad\ntoken")
    assert "activation_token" not in message_from_args([])


def test_on_linux_the_socket_is_in_the_private_runtime_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(single_instance.sys, "platform", "linux")
    monkeypatch.setattr("euterpes.paths.sys.platform", "linux")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.delenv("FLATPAK_ID", raising=False)
    name = Path(single_instance.server_name())
    assert name.parent == tmp_path / "Euterpes"
    if os.name == "posix":  # Windows keeps no such mode bits
        assert name.parent.stat().st_mode & 0o077 == 0  # this user only
    monkeypatch.setenv("FLATPAK_ID", "io.github.dutrairs.euterpes")
    assert Path(single_instance.server_name()).parent == (
        tmp_path / "app" / "io.github.dutrairs.euterpes" / "Euterpes"
    )


def test_nothing_answers_when_no_window_runs(qt, tmp_path):
    assert not send_to_running({"activate": True}, _name(), wait=100)


def test_the_running_window_receives_the_message(qt, tmp_path):
    name = _name()
    received = []
    server = listen(qt, received.append, name)
    launch = subprocess.Popen(  # a second program, which quits once it has handed it over
        [sys.executable, "-c", _LAUNCH.format(name=name)],
        cwd=Path(__file__).parents[2],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )
    try:
        assert _wait(qt, lambda: launch.poll() is not None, 20.0)
        assert launch.returncode == 0, "the running window answered"
        assert received == [{"open": "/a/b.ly", "activate": True}]
    finally:
        launch.kill()
        server.close()


def test_garbage_on_the_socket_is_ignored(qt, tmp_path):
    from PySide6.QtNetwork import QLocalSocket

    name = _name()
    received = []
    server = listen(qt, received.append, name)
    try:
        for junk in (b"not json", b"[1, 2]", b"\xff\xfe"):
            socket = QLocalSocket()
            socket.connectToServer(name)
            assert socket.waitForConnected(1000)
            socket.write(junk)
            socket.waitForBytesWritten(1000)
            socket.disconnectFromServer()
        _wait(qt, lambda: False, 0.3)
        assert received == []
    finally:
        server.close()


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_the_window_opens_the_file_a_second_launch_hands_it(window, qt, tmp_path):
    score = tmp_path / "second.ly"
    score.write_text(SCORE, encoding="utf-8")
    window.showMinimized()
    qt.processEvents()
    window.handle_launch({"activate": True, "open": str(score)})
    qt.processEvents()
    assert window._session.path == score
    assert not window.isMinimized()


def test_a_launch_waits_for_the_dialog_that_is_open(window, qt, tmp_path):
    """Save As or the titles' dialog would go on to work on the score opened meanwhile."""
    score = tmp_path / "second.ly"
    score.write_text(SCORE, encoding="utf-8")
    dialog = QDialog(window)
    dialog.setModal(True)
    dialog.show()
    window.handle_launch({"activate": True, "open": str(score)})
    assert window._session.path is None
    dialog.close()
    assert _wait(qt, lambda: window._session.path == score, 5)


def test_unsaved_changes_are_asked_about_first(window, qt, tmp_path, monkeypatch):
    score = tmp_path / "second.ly"
    score.write_text(SCORE, encoding="utf-8")
    window._session.set_text(window._session.text + "\n% changed\n")
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Cancel)
    window.handle_launch({"activate": True, "open": str(score)})
    assert window._session.path != score
    window.handle_launch({"activate": True})  # coming forward alone asks nothing

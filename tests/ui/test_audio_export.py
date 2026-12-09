"""Export as WAV and MP3 in the window: rendered in the background, written where chosen."""

import threading
import wave

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QFileDialog, QMessageBox

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import export_controller
from euterpes.ui.background import wait_for_background
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.window_parts import Outside
from tests.fakes import FakeClock, RecordingSynth


class FakeEncoder:
    def __init__(self, present=True):
        self.present = present
        self.calls = []

    def available(self):
        return self.present

    def encode(self, samples, sample_rate):
        self.calls.append((len(samples), sample_rate))
        return b"fake mp3"


def make(qt, encoder):
    text = r"\relative c' { c4 d e f }"
    shown = MainWindow(
        Session(text),
        Player(FakeClock(10.0), RecordingSynth()),
        load_music_font(),
        Outside(mp3=encoder),
    )
    shown.show()
    qt.processEvents()
    return shown


def finish(qt, shown):
    assert wait_for_background()
    for _ in range(5):
        qt.processEvents()
    shown._session.set_text(shown._session._saved)
    shown.close()


def choose(monkeypatch, path):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))


def test_wav_is_rendered_in_the_background_and_written_to_the_chosen_path(
    qt, tmp_path, monkeypatch
):
    shown = make(qt, FakeEncoder())
    target = tmp_path / "piece.wav"
    choose(monkeypatch, target)
    shown.export("wav")
    assert shown._exports.rendering  # the window came back before the file was ready
    assert wait_for_background()
    qt.processEvents()
    with wave.open(str(target), "rb") as reader:
        assert reader.getframerate() == 44100 and reader.getnframes() > 44100
    assert not shown._exports.rendering
    finish(qt, shown)


def test_a_second_audio_export_says_to_wait_before_it_asks_anything(qt, tmp_path, monkeypatch):
    shown = make(qt, FakeEncoder())
    shown._exports.rendering = True  # one is under way
    monkeypatch.setattr(
        "euterpes.ui.export_controller.confirm_losses",
        lambda *_args: pytest.fail("asked about what is lost"),
    )
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *a, **k: pytest.fail("asked for a file")
    )
    shown.export("wav")
    assert "please wait" in shown._bar.message
    shown._exports.rendering = False
    finish(qt, shown)


def test_closing_during_an_audio_export_waits_for_the_file(qt, tmp_path, monkeypatch):
    shown = make(qt, FakeEncoder())
    target = tmp_path / "piece.wav"
    choose(monkeypatch, target)
    held = threading.Event()
    real = export_controller.render_score

    def slow(*args, **kwargs):
        assert held.wait(30)
        return real(*args, **kwargs)

    monkeypatch.setattr(export_controller, "render_score", slow)
    shown.export("wav")
    assert not shown.close()  # it stays, with the progress in sight
    assert shown.isVisible() and "once the audio file is written" in shown._bar.message
    held.set()
    assert wait_for_background()
    for _ in range(5):
        qt.processEvents()
    assert target.stat().st_size > 44100
    assert not shown.isVisible()  # and closes by itself


def test_mp3_goes_through_the_encoder(qt, tmp_path, monkeypatch):
    encoder = FakeEncoder()
    shown = make(qt, encoder)
    target = tmp_path / "piece.mp3"
    choose(monkeypatch, target)
    shown.export("mp3")
    assert wait_for_background()
    qt.processEvents()
    from euterpes.core import carrier

    data = target.read_bytes()
    assert data.endswith(b"fake mp3")  # the encoder's bytes, after the tag holding the score
    assert carrier.extract(data, "mp3") == shown._editor.toPlainText()
    assert encoder.calls and encoder.calls[0][1] == 44100
    finish(qt, shown)


def test_flac_is_rendered_in_the_background_with_the_copy_inside(qt, tmp_path, monkeypatch):
    from euterpes.core import carrier

    shown = make(qt, FakeEncoder())
    target = tmp_path / "piece.flac"
    choose(monkeypatch, target)
    shown.export("flac")
    assert wait_for_background()
    qt.processEvents()
    data = target.read_bytes()
    assert data.startswith(b"fLaC")
    assert carrier.extract(data, "flac") == shown._editor.toPlainText()
    assert "Export as FLAC…" in [action.text() for action in shown.files.export_menu.actions()]
    finish(qt, shown)


def test_ogg_is_rendered_in_the_background_with_the_copy_inside(qt, tmp_path, monkeypatch):
    from euterpes.adapters import ogg
    from euterpes.core import carrier

    if not ogg.available():
        pytest.skip("no Vorbis encoder here")
    shown = make(qt, FakeEncoder())
    target = tmp_path / "piece.ogg"
    choose(monkeypatch, target)
    shown.export("ogg")
    assert wait_for_background()
    qt.processEvents()
    data = target.read_bytes()
    assert data.startswith(b"OggS")
    assert carrier.extract(data, "ogg") == shown._editor.toPlainText()
    actions = [action.text() for action in shown.files.export_menu.actions()]
    assert "Export as Ogg Vorbis…" in actions
    finish(qt, shown)


def test_ogg_without_its_encoder_says_so_and_writes_nothing(qt, tmp_path, monkeypatch):
    from euterpes.adapters import ogg

    shown = make(qt, FakeEncoder())
    target = tmp_path / "piece.ogg"
    choose(monkeypatch, target)
    monkeypatch.setattr(ogg, "available", lambda: False)
    told = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: told.append(args[2]))
    shown.export("ogg")
    assert told and "soundfile" in told[0]
    assert not target.exists()
    finish(qt, shown)


def test_a_missing_encoder_is_explained_and_nothing_is_asked_or_written(qt, tmp_path, monkeypatch):
    shown = make(qt, FakeEncoder(present=False))
    told = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: told.append(a[2]))
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *a, **k: pytest.fail("asked for a file")
    )
    shown.export("mp3")
    assert told and "encoder" in told[0]
    finish(qt, shown)

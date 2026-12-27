"""Recording from the Practice page, and watching, hearing and exporting the take."""

import shutil
import wave
from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from euterpes import settings
from euterpes.core.engraving import Place
from euterpes.core.practice import Verdict
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.background import wait_for_background
from euterpes.ui.main_window import PRACTICE, MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.window_parts import Outside
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


class FakeTrack:
    sample_rate = 8000

    def __init__(self):
        self.calls = []

    def play_track(self, samples, start=0):
        self.calls.append(("play", len(samples), start))

    def stop_track(self):
        self.calls.append(("stop",))


class FakeVideo:
    def __init__(self):
        self.made = None

    def available(self):
        return True

    def encode(self, frames, size, rate, sound, out):
        pictures = [len(frame) for frame in frames]
        self.made = (pictures, size, rate, sound.is_file())
        out.write_bytes(b"video")


@pytest.fixture
def window(qt, tmp_path):
    clock = FakeClock(10.0)
    shown = MainWindow(
        Session(minuet()),
        Player(clock, RecordingSynth()),
        load_music_font(),
        Outside(takes_dir=tmp_path / "takes", track=FakeTrack(), video=FakeVideo()),
    )
    shown.clock = clock
    shown.show()
    shown.show_page(PRACTICE)
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _record(window, seconds=4.0):
    """Practice in tempo mode, playing one right note, and stop."""
    panel = window._panel
    panel.record.setChecked(True)
    panel._tempo.setChecked(True)
    controller = window._practice
    controller.start()
    player = window._player
    state = "before"
    expected = [n for n in player.notes if n.staff in panel.chosen_staves()]
    for _ in range(int(seconds / 0.05)):
        if state == "before" and player.position() >= 0.02:
            controller._practice.note(expected[0].pitch, 90)
            state = "held"
        elif state == "held" and player.position() >= expected[0].end - 0.1:
            controller._practice.note(expected[0].pitch, 0)  # let go as it ends: no length mark
            state = "done"
        player.tick()
        window.clock.advance(0.05)
        controller.tick()
    controller.stop()


def test_recording_is_off_unless_asked_for(window):
    assert not settings.get(settings.PRACTICE_RECORD)
    window._practice.start()
    window._practice.stop()
    assert window._takes.kept() == []


def test_a_recorded_run_replays_with_its_marks_and_jumps_to_each_mistake(window, qt):
    _record(window)
    replay = window.recordings_window()
    assert replay.takes.count() == 1
    take = replay.take
    assert take is not None and take.marks
    replay.seek(take.duration)
    assert Verdict.CORRECT in replay.stage.view._marks.values()
    assert Verdict.MISSED in replay.stage.view._marks.values()
    assert replay.stage.view.practice._played, "the played note shows as a shadow"
    assert replay.mistakes.count() >= 1
    item = replay.mistakes.item(replay.mistakes.count() - 1)
    replay.mistakes.itemClicked.emit(item)
    assert 0.0 <= replay.time < take.duration
    replay.seek(0.0)
    assert replay.stage.view._marks == {}
    replay.deleteLater()


def test_a_click_on_the_score_goes_to_when_the_run_was_there(window, qt):
    _record(window)
    replay = window.recordings_window()
    replay.show()
    qt.processEvents()
    view = replay.stage.view
    events = [e for e in view._score.events() if e.notes]
    second = min((e for e in events if e.onset >= Fraction(3, 4)), key=lambda e: e.onset)
    QTest.mouseClick(
        view, Qt.MouseButton.LeftButton, pos=view.event_rect(second.id).center().toPoint()
    )
    assert replay.time > 0.5
    assert float(view._cursor) == pytest.approx(float(second.onset), abs=0.01)
    view.place_clicked.emit(Place(0, 0, Fraction(1, 4), 0))
    assert float(view._cursor) == pytest.approx(0.25, abs=0.01)
    here = replay.time
    last = max(events, key=lambda e: e.onset)
    view.note_clicked.emit(last.id)
    assert replay.time == here, "the run stopped long before it"
    assert replay.status.text() == "This run did not play there"
    view.place_clicked.emit(Place(0, 0, Fraction(0), 0))
    assert replay.status.text() == ""
    replay.deleteLater()


def test_playing_renders_the_sound_and_moves_the_score(window, qt):
    _record(window)
    now = [100.0]
    replay = window.recordings_window()
    replay._clock = lambda: now[0]
    replay.play()
    wait_for_background()
    qt.processEvents()
    assert replay.playing
    assert replay._track.calls[-1][0] == "play"
    now[0] += 1.0
    replay.tick()
    assert replay.time == pytest.approx(1.0)
    replay.seek(2.0)
    assert replay._track.calls[-1][2] == 16000
    replay.pause()
    assert replay._track.calls[-1] == ("stop",)
    replay.deleteLater()


def test_closing_the_recordings_while_the_sound_is_prepared_plays_nothing(window, monkeypatch):
    _record(window)
    pending = []
    monkeypatch.setattr(
        "euterpes.ui.replay.run_in_background", lambda work, done: pending.append((work, done))
    )
    replay = window.recordings_window()
    track = replay._track
    replay.show()
    replay.play()
    replay.reject()
    work, done = pending[0]
    result = work()
    track.calls.clear()
    done(result)  # the window has closed, and may be gone altogether
    assert not replay.playing and track.calls == []
    replay.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    done(result)


def test_a_take_exports_as_wav_and_video(window, tmp_path):
    _record(window, 1.5)
    replay = window.recordings_window()
    sound = tmp_path / "run.wav"
    replay.export_audio(sound)
    with wave.open(str(sound), "rb") as reader:
        assert reader.getnframes() >= int(replay.take.duration * 44100)
    replay.export_video(tmp_path / "run.mp4")
    pictures, size, rate, had_sound = replay._video.made
    assert size == (1280, 720) and rate == 25 and had_sound
    assert pictures and set(pictures) == {1280 * 720 * 3}
    with pytest.raises(RuntimeError):
        replay.export_audio(tmp_path / "run.mp3")  # no encoder in this window
    replay.deleteLater()


@pytest.mark.parametrize("cancelled", [True, False])
def test_a_video_cancelled_or_failed_leaves_the_file_it_was_to_replace(
    window, tmp_path, monkeypatch, cancelled
):
    _record(window)
    replay = window.recordings_window()
    old = tmp_path / "run.mp4"
    old.write_bytes(b"the old video")

    def encode(frames, _size, _rate, _sound, out):
        out.write_bytes(b"half")
        list(frames)
        raise RuntimeError("ffmpeg failed")

    monkeypatch.setattr(replay._video, "encode", encode)
    monkeypatch.setattr("euterpes.ui.replay.ask_save_path", lambda *_args: old)
    monkeypatch.setattr("euterpes.ui.replay.QProgressDialog.wasCanceled", lambda _it: cancelled)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_args: None)
    replay._ask_video()
    assert old.read_bytes() == b"the old video"
    assert [file.name for file in tmp_path.glob("run*")] == ["run.mp4"], "nothing half made stays"
    replay.deleteLater()


def test_a_recording_deleted_outside_the_program_is_said_so_in_plain_words(window, monkeypatch):
    _record(window, 1.5)
    replay = window.recordings_window()
    folder = replay._folders[0]
    shutil.rmtree(folder)
    replay.select(0)
    gone = "Could not read this recording: the file or its folder is no longer there"
    assert replay.status.text() == gone
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _parent, _title, text: said.append(text))
    replay._change(replay.store.delete, folder)
    assert said == ["Could not change this recording: the file or its folder is no longer there"]
    replay.deleteLater()


def test_without_recordings_the_window_says_how_to_make_one(window):
    replay = window.recordings_window()
    assert "Record this run" in replay.status.text()
    assert not replay.play_button.isEnabled()
    replay.deleteLater()


def test_a_note_heard_ends_at_the_next_one_or_when_the_sound_falls_quiet(window):
    from euterpes.core.practice import HeardNote
    from euterpes.ui.practice_panel import MICROPHONE

    controller = window._practice
    controller._practice.start(window._panel.options(0.0))
    window._panel.input = lambda: MICROPHONE
    sent = []
    controller._practice.recorder = lambda pitch, velocity, _at: sent.append((pitch, velocity))
    controller.heard([HeardNote(10.0, 60, 0.5)])
    controller.heard([HeardNote(10.5, 62, 0.5)])
    controller.heard([], quiet=True)
    assert sent == [(60, 80), (60, 0), (62, 80), (62, 0)]
    controller._practice.stop()

"""Watching a recorded practice run again, hearing it, and exporting it.

The score runs as it did live: the cursor, the colours of each note as it was judged, the notes
you played as shadows and the effects of the notes you hit, all driven by the take's own clock,
so scrubbing shows any moment as it was. A click on the score goes to when the run was there, and
a list of the notes that went wrong jumps to each. A take exports as sound (WAV or MP3) and, when
ffmpeg is installed, as a video.
"""

from __future__ import annotations

import tempfile
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Protocol

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME, settings
from euterpes.core import take as takes
from euterpes.core.files import replacing
from euterpes.core.lilypond import parse
from euterpes.core.model import Score
from euterpes.core.ports import Mp3Encoder, VideoEncoder
from euterpes.core.practice import Judgement, Verdict
from euterpes.core.timing import Timeline
from euterpes.core.tuning import note_name
from euterpes.dsp.offline import write_wav
from euterpes.dsp.take_mix import read_wav, render_take
from euterpes.i18n import N_, _
from euterpes.services.practice import Played
from euterpes.services.takes import TAKE_FILE, TakeStore, safe_name
from euterpes.ui import names, soundfonts
from euterpes.ui.background import run_in_background
from euterpes.ui.export_checks import ask_save_path
from euterpes.ui.file_errors import plain_reason
from euterpes.ui.practice_display import PracticeDisplay, chosen_effects
from euterpes.ui.score_view import ScoreView

TICK_MS = 30
"""How often the replay moves on while it plays, in milliseconds."""

VIDEO_SIZE = (1280, 720)
VIDEO_RATE = 25
"""The size of an exported video, in pixels, and its pictures a second."""

LEAD = 1.0
"""How long before a mistake the replay jumps to, in seconds."""

VERDICTS = {
    Verdict.EARLY: N_("early"),
    Verdict.LATE: N_("late"),
    Verdict.WRONG: N_("wrong"),
    Verdict.MISSED: N_("missed"),
    Verdict.SHORT: N_("too short"),
    Verdict.LONG: N_("held too long"),
}


class TrackPlayer(Protocol):
    """Something that plays ready-made samples: the program's synthesiser."""

    sample_rate: int

    def play_track(self, samples: object, start: int = 0) -> None:
        """Play samples from an offset."""
        ...

    def stop_track(self) -> None:
        """Stop them."""
        ...


def clock_text(seconds: float) -> str:
    """Seconds as minutes and seconds, such as ``1:05``."""
    whole = max(int(seconds), 0)
    return f"{whole // 60}:{whole % 60:02d}"


class ReplayStage(QScrollArea):
    """The score of a take, showing any moment of the run."""

    def __init__(self, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)  # music reads from the left
        self.view = ScoreView(music_font)
        self.take: takes.Take | None = None
        self._timeline: Timeline | None = None
        self._score: Score | None = None
        self._now = 0.0
        self.view.practice = PracticeDisplay(clock=lambda: self._now)
        self.setWidget(self.view)
        self.setWidgetResizable(True)

    def load(self, take: takes.Take) -> None:
        """Show a take from its start."""
        score = parse(take.score).score
        timeline = Timeline(score)
        self.take, self._timeline, self._score = take, timeline, score
        self.view.practice = PracticeDisplay(clock=lambda: self._now)
        display = self.view.practice
        display.shadow = True
        display.pulse = settings.get(settings.PRACTICE_PULSE)
        display.bars = settings.get(settings.PRACTICE_BARS)
        display.effects = chosen_effects()
        self.view.set_score(score, timeline.written_seconds)
        self.show_time(0.0)

    def written(self, performance: float) -> Fraction:
        """The written position heard at a performance time."""
        assert self._timeline is not None
        return self._timeline.locate(max(performance, 0.0)).position

    def bar_of(self, performance: float) -> int | None:
        """The number of the bar heard at a performance time."""
        assert self._score is not None
        bar = self._score.bar_at(self.written(performance))
        return bar.number if bar else None

    def moment_of(self, position: Fraction) -> float | None:
        """When the run was at a written position: of several times, the one nearest to now."""
        if self.take is None or self._timeline is None:
            return None
        heard = self._timeline.occurrences(position)
        moments = [moment for time in heard for moment in takes.times_at(self.take, time)]
        return min(moments, key=lambda moment: abs(moment - self._now), default=None)

    def onset_of(self, event_id: int) -> Fraction | None:
        """The written position of an event."""
        assert self._score is not None
        return next((e.onset for e in self._score.events() if e.id == event_id), None)

    def show_time(self, now: float, since: float | None = None) -> None:
        """Show the run as it was at ``now``; with ``since``, burst the notes hit between."""
        take = self.take
        if take is None:
            return
        self._now = now
        view = self.view
        view.set_cursor(self.written(takes.position_at(take, now)))
        view.set_marks(takes.verdicts_until(take, now))
        if since is None:
            view.practice.clear_bursts()
        else:
            view.practice.hit(
                Judgement(m.verdict, m.pitch, m.position, m.event_id)
                for m in takes.marks_between(take, since, now)
            )
        view.practice.set_played(self._shadows(now), take.staves)
        view.tick_animation()
        view.update()
        rect = view.cursor_rect()
        if rect is not None:
            view.reveal(rect)

    def _shadows(self, now: float) -> list[Played]:
        take = self.take
        assert take is not None
        found = []
        for pitch, start, end in takes.keys_until(take, now):
            begin = takes.position_at(take, start)
            if begin < 0:
                continue  # pressed during the count-in: it has no place on the page
            released = None if end is None else self.written(takes.position_at(take, end))
            found.append(Played(pitch, self.written(begin), released))
        return found

    def frames(self, duration: float, step: Callable[[int, int], None]) -> Iterator[bytes]:
        """Every picture of the take for a video, as rows of RGB bytes.

        ``step(done, all)`` is called after each, and may raise to stop.
        """
        width, height = VIDEO_SIZE
        total = max(int(duration * VIDEO_RATE), 1)
        before: float | None = None
        for number in range(total):
            now = number / VIDEO_RATE
            self.show_time(now, before)
            before = now
            image = (
                self.grab()
                .toImage()
                .scaled(
                    width,
                    height,
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                .convertToFormat(QImage.Format.Format_RGB888)
            )
            yield bytes(image.constBits())[: height * image.bytesPerLine()]
            step(number + 1, total)


class _CancelledError(Exception):
    """The video export was cancelled."""


@dataclass(frozen=True, slots=True)
class ReplayOutputs:
    """What a replay is heard and exported with, each optional.

    Attributes:
        track: Plays the rendered sound of a take.
        mp3: Writes MP3 files.
        video: Writes videos.
        clock: The time a playing replay follows.
    """

    track: TrackPlayer | None = None
    mp3: Mp3Encoder | None = None
    video: VideoEncoder | None = None
    clock: Callable[[], float] = time.monotonic


class ReplayWindow(QDialog):
    """The recorded runs: choose one, watch and hear it, find its mistakes, export it."""

    def __init__(
        self,
        store: TakeStore,
        music_font: str,
        outputs: ReplayOutputs | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Practice recordings"))
        self.resize(1150, 720)
        self.store = store
        self._music_font = music_font
        outputs = outputs or ReplayOutputs()
        self._track = outputs.track
        self._mp3 = outputs.mp3
        self._video = outputs.video
        self._clock = outputs.clock
        self._folders: list[Path] = []
        self._mix: object | None = None
        self._mixing = False
        self._closed = False
        """Whether the window was closed: sound that arrives late is then not wanted."""
        self._playing = False
        self._started = 0.0
        self.time = 0.0
        """The moment of the take shown, in seconds."""
        self.takes = QListWidget()
        self.stage = ReplayStage(music_font)
        self.mistakes = QListWidget()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.play_button = QPushButton(_("Play"))
        self._time_label = QLabel("0:00 / 0:00")
        self.rename_button = QPushButton(_("Rename…"))
        self.delete_button = QPushButton(_("Delete"))
        self.audio_button = QPushButton(_("Export audio…"))
        self.video_button = QPushButton(_("Export video…"))
        self.status = QLabel()
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self.tick)
        self._build()
        self.refresh()

    def _build(self) -> None:
        row = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addWidget(QLabel(_("Recorded runs")))
        left.addWidget(self.takes, 1)
        manage = QHBoxLayout()
        manage.addWidget(self.rename_button)
        manage.addWidget(self.delete_button)
        left.addLayout(manage)
        holder = QWidget()
        holder.setLayout(left)
        holder.setFixedWidth(260)
        row.addWidget(holder)
        right = QVBoxLayout()
        right.addWidget(self.stage, 3)
        transport = QHBoxLayout()
        transport.addWidget(self.play_button)
        transport.addWidget(self.slider, 1)
        transport.addWidget(self._time_label)
        right.addLayout(transport)
        right.addWidget(QLabel(_("Notes that did not go right (click one to go there)")))
        self.mistakes.setMaximumHeight(140)
        right.addWidget(self.mistakes, 1)
        exports = QHBoxLayout()
        self.status.setProperty("role", "caption")
        exports.addWidget(self.status, 1)
        exports.addWidget(self.audio_button)
        exports.addWidget(self.video_button)
        right.addLayout(exports)
        row.addLayout(right, 1)
        self.takes.currentRowChanged.connect(self.select)
        self.play_button.clicked.connect(self.toggle)
        self.stage.view.play_pressed.connect(self.play_button.click)
        self.stage.view.note_clicked.connect(lambda event: self._go(self.stage.onset_of(event)))
        self.stage.view.place_clicked.connect(lambda place: self._go(place.position))
        self.slider.sliderMoved.connect(lambda value: self.seek(value / 1000))
        self.slider.actionTriggered.connect(self._slider_action)
        self.mistakes.itemClicked.connect(self._go_to)
        self.rename_button.clicked.connect(self.rename)
        self.delete_button.clicked.connect(self.delete)
        self.audio_button.clicked.connect(self._ask_audio)
        self.video_button.clicked.connect(self._ask_video)
        for button in (self.play_button, self.audio_button, self.video_button):
            button.setAutoDefault(False)

    # The takes ------------------------------------------------------------------------------

    @property
    def take(self) -> takes.Take | None:
        """The take chosen, or None."""
        return self.stage.take

    def refresh(self, chosen: Path | None = None) -> None:
        """List the takes kept now, and choose one: ``chosen``, or the newest."""
        self.pause()
        found = self.store.kept()
        self._folders = [take.folder for take in found]
        self.takes.blockSignals(True)
        self.takes.clear()
        for take in found:
            self.takes.addItem(f"{take.name}\n{take.created} · {clock_text(take.duration)}")
        self.takes.blockSignals(False)
        if found:
            row = self._folders.index(chosen) if chosen in self._folders else 0
            self.takes.setCurrentRow(row)
            self.select(row)
        else:
            self._empty()

    def _empty(self) -> None:
        self.stage.take = None
        self.mistakes.clear()
        self.slider.setRange(0, 0)
        self._time_label.setText("0:00 / 0:00")
        self.status.setText(
            _("No recordings yet: tick Record this run on the Practice page, then practice.")
        )
        for widget in (
            self.play_button,
            self.rename_button,
            self.delete_button,
            self.audio_button,
            self.video_button,
        ):
            widget.setEnabled(False)

    def select(self, row: int) -> None:
        """Show the take in a row of the list."""
        if not 0 <= row < len(self._folders):
            return
        self.pause()
        try:
            take = self.store.load(self._folders[row])
        except (OSError, ValueError) as error:
            reason = plain_reason(error)
            self.status.setText(_("Could not read this recording: {error}").format(error=reason))
            return
        self._mix = None
        self.stage.load(take)
        self.slider.setRange(0, round(take.duration * 1000))
        self._show_mistakes(take)
        for widget in (
            self.play_button,
            self.rename_button,
            self.delete_button,
            self.audio_button,
        ):
            widget.setEnabled(True)
        able = self._video is not None and self._video.available()
        self.video_button.setEnabled(able)
        self.video_button.setToolTip(
            _("The score as it ran, with the sound, as an MP4 file")
            if able
            else _("Install ffmpeg to export videos; audio export works without it")
        )
        self.status.setText("")
        self.seek(0.0)

    def _show_mistakes(self, take: takes.Take) -> None:
        self.mistakes.clear()
        for mark in takes.mistakes(take):
            name, octave = note_name(mark.pitch)
            bar = self.stage.bar_of(mark.position)
            text = _("{time}  {note}  {verdict}, bar {bar}").format(
                time=clock_text(mark.time),
                note=names.display(f"{name}{octave}"),
                verdict=_(VERDICTS[mark.verdict]),
                bar=bar if bar is not None else "–",
            )
            item = QListWidgetItem(text)
            when = mark.time
            if mark.verdict is Verdict.MISSED:  # judged late: go to where it was due
                when = takes.time_at(take, mark.position)
            item.setData(Qt.ItemDataRole.UserRole, when)
            self.mistakes.addItem(item)
        if not self.mistakes.count():
            self.mistakes.addItem(_("Every note went right."))

    def _go_to(self, item: QListWidgetItem) -> None:
        when = item.data(Qt.ItemDataRole.UserRole)
        if when is not None:
            self.seek(max(float(when) - LEAD, 0.0))

    def _go(self, position: Fraction | None) -> None:
        """A click on the score: go to when the run was there."""
        if self.take is None:
            return
        moment = None if position is None else self.stage.moment_of(position)
        self.status.setText(_("This run did not play there") if moment is None else "")
        if moment is not None:
            self.seek(moment)

    def rename(self) -> None:
        """Ask for a name for the take."""
        row = self.takes.currentRow()
        if self.take is None or row < 0:
            return
        name, agreed = QInputDialog.getText(
            self, _("Rename the recording"), _("Name"), text=self.take.name or self.take.title
        )
        if agreed:
            self._change(lambda folder: self.store.rename(folder, name), self._folders[row])

    def delete(self) -> None:
        """Delete the take, once agreed."""
        row = self.takes.currentRow()
        if self.take is None or row < 0:
            return
        answer = QMessageBox.question(
            self, _("Delete the recording"), _("Delete this recording from this computer?")
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._change(self.store.delete, self._folders[row])

    def _change(self, change: Callable[[Path], None], folder: Path) -> None:
        self.pause()
        try:
            change(folder)
        except (OSError, ValueError) as error:
            gone = not (folder / TAKE_FILE).is_file()  # deleted by other means
            reason = plain_reason(FileNotFoundError() if gone else error)
            QMessageBox.warning(
                self, APP_NAME, _("Could not change this recording: {error}").format(error=reason)
            )
        self.refresh(folder)

    # Playing --------------------------------------------------------------------------------

    @property
    def playing(self) -> bool:
        """Whether the replay is running."""
        return self._playing

    def toggle(self) -> None:
        """Play, or pause."""
        if self._playing:
            self.pause()
        else:
            self.play()

    def play(self) -> None:
        """Run the take from the moment shown, from the start again if at its end."""
        take = self.take
        if take is None:
            return
        self._closed = False
        if self.time >= take.duration:
            self.seek(0.0)
        if self._track is not None and self._mix is None:
            self._prepare_sound(take)
            return
        self._playing = True
        self._started = self._clock() - self.time
        self.play_button.setText(_("Pause"))
        self._sound()
        self._timer.start()

    def pause(self) -> None:
        """Stop where it is."""
        self._playing = False
        self._timer.stop()
        self.play_button.setText(_("Play"))
        if self._track is not None:
            self._track.stop_track()

    def seek(self, moment: float) -> None:
        """Show a moment of the take, and go on from there if playing."""
        take = self.take
        if take is None:
            return
        self.time = min(max(moment, 0.0), take.duration)
        self.stage.show_time(self.time)
        self._show_time()
        if self._playing:
            self._started = self._clock() - self.time
            self._sound()

    def tick(self) -> None:
        """Move the replay on to now."""
        take = self.take
        if take is None or not self._playing:
            return
        before = self.time
        self.time = min(self._clock() - self._started, take.duration)
        self.stage.show_time(self.time, before)
        self._show_time()
        if self.time >= take.duration:
            self.pause()

    def _show_time(self) -> None:
        assert self.take is not None
        self.slider.blockSignals(True)
        self.slider.setValue(round(self.time * 1000))
        self.slider.blockSignals(False)
        self._time_label.setText(f"{clock_text(self.time)} / {clock_text(self.take.duration)}")

    def _slider_action(self, action: int) -> None:
        """A click beside the handle or an arrow key moves the slider: follow it."""
        if action != QSlider.SliderAction.SliderMove.value:
            QTimer.singleShot(0, lambda: self.seek(self.slider.value() / 1000))

    def _sound(self) -> None:
        if self._track is not None and self._mix is not None:
            self._track.play_track(self._mix, round(self.time * self._track.sample_rate))

    def _renderer(self, take: takes.Take, rate: int) -> Callable[[], object]:
        """Work that renders the take's sound; safe to run on a worker thread."""
        recording = self.store.microphone(self._folders[self.takes.currentRow()])
        factory = soundfonts.render_factory()

        def render() -> object:
            heard = read_wav(recording) if recording is not None else None
            return render_take(take, rate, factory, heard)

        return render

    def _prepare_sound(self, take: takes.Take) -> None:
        """Render the sound on a worker thread, then play."""
        if self._mixing:
            return
        assert self._track is not None
        self._mixing = True
        self.status.setText(_("Preparing the sound…"))

        def done(result: object) -> None:
            self._mixing = False
            if self._closed or take is not self.take:
                return  # closed, perhaps deleted by now: nothing of it may be touched
            if isinstance(result, Exception):
                reason = plain_reason(result)
                self.status.setText(_("Could not make the sound: {error}").format(error=reason))
                return
            self.status.setText("")
            self._mix = result
            self.play()

        run_in_background(self._renderer(take, self._track.sample_rate), done)

    def done(self, result: int) -> None:
        """Close the window, silencing the replay."""
        self._closed = True
        self.pause()
        super().done(result)

    # Export ---------------------------------------------------------------------------------

    def export_audio(self, path: Path) -> None:
        """Write the take's sound as WAV, or as MP3 by the file's ending.

        Raises:
            OSError: If a file cannot be read or written.
            RuntimeError: If MP3 is asked for and no encoder is available.
        """
        assert self.take is not None
        rate = 44100
        mp3 = path.suffix.lower() == ".mp3"
        if mp3 and (self._mp3 is None or not self._mp3.available()):
            raise RuntimeError(_("Exporting MP3 needs an encoder, and none is installed here."))
        samples = self._renderer(self.take, rate)()
        if mp3:
            assert self._mp3 is not None
            path.write_bytes(self._mp3.encode(samples, rate))
        else:
            write_wav(path, samples, rate)  # type: ignore[arg-type]

    def export_video(self, path: Path, step: Callable[[int, int], None] = lambda *_: None) -> None:
        """Write the take as a video of the score with its sound.

        Raises:
            OSError: If a file cannot be read or written.
            RuntimeError: If no encoder is available or it fails.
        """
        take = self.take
        assert take is not None
        if self._video is None or not self._video.available():
            raise RuntimeError(_("Install ffmpeg to export videos."))
        stage = ReplayStage(self._music_font)
        stage.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        stage.resize(*VIDEO_SIZE)
        stage.show()
        stage.load(take)
        try:
            with tempfile.TemporaryDirectory() as folder:
                sound = Path(folder) / "sound.wav"
                self.export_audio(sound)
                self._video.encode(
                    stage.frames(take.duration, step), VIDEO_SIZE, VIDEO_RATE, sound, path
                )
        finally:
            stage.close()
            stage.deleteLater()

    def _ask_path(self, title: str, kinds: str, suffix: str) -> Path | None:
        assert self.take is not None
        named = safe_name(self.take.name or self.take.title)  # a title may hold "/" or "?"
        start = Path(settings.get(settings.LAST_FOLDER)) / f"{named}{suffix}"
        return ask_save_path(self, title, str(start), kinds, suffix)

    def _ask_audio(self) -> None:
        self.pause()
        kinds = _("WAV audio (*.wav)")
        if self._mp3 is not None and self._mp3.available():
            kinds += ";;" + _("MP3 audio (*.mp3)")
        path = self._ask_path(_("Export audio"), kinds, ".wav")
        if path is None:
            return
        self._export(path, self.export_audio)

    def _ask_video(self) -> None:
        self.pause()
        path = self._ask_path(_("Export video"), _("MP4 video (*.mp4)"), ".mp4")
        if path is None:
            return
        progress = QProgressDialog(_("Making the video…"), _("Cancel"), 0, 100, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)

        def step(done: int, total: int) -> None:
            progress.setValue(done * 99 // total)
            if progress.wasCanceled():
                raise _CancelledError

        try:
            self._export(path, lambda part: self.export_video(part, step))
        finally:
            progress.close()

    def _export(self, path: Path, write: Callable[[Path], None]) -> None:
        """Write a file, and say how it went. Cancelled or failed, one it replaces stays."""
        self.status.setText(_("Writing {name}…").format(name=path.name))
        self.status.repaint()
        try:
            with replacing(path, path.suffix) as part:
                write(part)
        except _CancelledError:
            self.status.setText(_("Export cancelled."))
        except (OSError, RuntimeError) as error:
            self.status.setText("")
            QMessageBox.warning(
                self,
                APP_NAME,
                _("Could not write {name}: {error}").format(
                    name=path.name, error=plain_reason(error)
                ),
            )
        else:
            settings.put(settings.LAST_FOLDER, str(path.parent))
            self.status.setText(_("Saved {name}").format(name=path.name))

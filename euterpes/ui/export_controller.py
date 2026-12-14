"""Exporting the open score: asking where, writing the file, and saying how it went.

Audio takes seconds to render, so it is written in the background, one export at a time.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox, QWidget

from euterpes import APP_NAME, settings
from euterpes.adapters import ogg
from euterpes.core.annotations import Annotation
from euterpes.core.engraving import Layout
from euterpes.core.exporters import write_musicxml
from euterpes.core.midifile import write_midi
from euterpes.core.model import Score
from euterpes.core.playback import PlayedNote
from euterpes.core.ports import Mp3Encoder
from euterpes.dsp.flac import encode_flac
from euterpes.dsp.offline import render_score, write_wav
from euterpes.i18n import N_, _
from euterpes.ui import papers, soundfonts
from euterpes.ui.background import run_in_background
from euterpes.ui.export_checks import ask_save_path, carry, confirm_losses
from euterpes.ui.exporting import Look, export_jpg, export_pdf, export_png, export_svg
from euterpes.ui.file_errors import plain_reason

EXPORTS = {
    "pdf": (N_("Export as PDF"), "PDF (*.pdf)", ".pdf"),
    "png": (N_("Export as a PNG picture"), "PNG (*.png)", ".png"),
    "jpg": (N_("Export as a JPEG picture"), "JPEG (*.jpg *.jpeg)", ".jpg"),
    "svg": (N_("Export as an SVG picture"), "SVG (*.svg)", ".svg"),
    "midi": (N_("Export as MIDI"), "MIDI (*.mid)", ".mid"),
    "wav": (N_("Export as WAV"), "WAV (*.wav)", ".wav"),
    "flac": (N_("Export as FLAC"), "FLAC (*.flac)", ".flac"),
    "mp3": (N_("Export as MP3"), "MP3 (*.mp3)", ".mp3"),
    "ogg": (N_("Export as Ogg Vorbis"), "Ogg Vorbis (*.ogg)", ".ogg"),
    "musicxml": (N_("Export as MusicXML"), "MusicXML (*.musicxml)", ".musicxml"),
    "ly": (N_("Save a copy as LilyPond"), "LilyPond (*.ly)", ".ly"),
}
"""Each export by key: its menu text, file filter and suffix."""

AUDIO_EXPORTS = ("wav", "flac", "mp3", "ogg")
"""The exports that render the performance, which takes seconds and runs in the background."""

SAMPLE_RATE = 44100
"""The rate audio is exported at."""

MP3_MISSING = N_(
    "Exporting MP3 needs an encoder, and none is installed here. "
    "Export as WAV instead, or reinstall Euterpes."
)


def title_gaps() -> tuple[float, float]:
    """The room under the title and above the composer chosen in Options, in staff spaces."""
    return settings.get(settings.SCORE_TITLE_GAP), settings.get(settings.SCORE_SUBTITLE_GAP)


def export_paper() -> papers.Paper | None:
    """The paper a PDF export prints on: the chosen sheet, or None for A4."""
    return papers.chosen_paper(
        settings.get(settings.SCORE_PAPER),
        settings.get(settings.SCORE_PAPER_LANDSCAPE),
        settings.get(settings.SCORE_PAPER_WIDTH),
        settings.get(settings.SCORE_PAPER_HEIGHT),
        fallback="A4",
    )


def render_audio(
    kind: str,
    score: Score,
    path: Path,
    encoder: Mp3Encoder | None,
    progress: Callable[[float], None] | None = None,
) -> None:
    """Render a score's performance with the chosen sound; write it as WAV, FLAC, MP3 or Ogg.

    The file is written only once the whole performance is ready. FLAC keeps the WAV's
    samples exactly, in about half the room, with the program's own encoder; Ogg Vorbis is
    lossy, like MP3, and free of patents.

    Raises:
        OSError: If the file cannot be written.
        RuntimeError: If MP3 or Ogg is asked for and its encoder is not available.
    """
    if kind == "mp3" and (encoder is None or not encoder.available()):
        raise RuntimeError(MP3_MISSING)
    if kind == "ogg" and not ogg.available():
        raise RuntimeError(ogg.OGG_MISSING)
    samples = render_score(score, SAMPLE_RATE, soundfonts.render_factory(), progress=progress)
    if kind == "wav":
        write_wav(path, samples, SAMPLE_RATE)
    elif kind == "flac":
        path.write_bytes(encode_flac(samples, SAMPLE_RATE))
    elif kind == "ogg":
        path.write_bytes(ogg.encode_ogg(samples, SAMPLE_RATE))
    else:
        assert encoder is not None
        path.write_bytes(encoder.encode(samples, SAMPLE_RATE))


@dataclass(frozen=True, slots=True)
class Exported:
    """What is exported, as it stands at the moment of asking.

    Attributes:
        score: The score read from the text.
        text: The text itself, kept inside each exported file.
        notes: The performance, for MIDI.
        name: What to call the file, without a suffix.
    """

    score: Score
    text: str
    notes: tuple[PlayedNote, ...]
    name: str
    annotations: tuple[Annotation, ...] = ()
    layout: Layout | None = None
    annotation_right: float | None = None


class ExportController(QObject):
    """Writes the open score out in every format the program exports."""

    share = Signal(float)
    """How much of an audio export is rendered, from 0 to 1; 1.0 when it is done."""

    def __init__(
        self,
        window: QWidget,
        current: Callable[[], Exported],
        flash: Callable[[str], None],
        music_font: str,
        mp3: Mp3Encoder | None = None,
    ) -> None:
        super().__init__(window)
        self._window = window
        self._current = current
        self._flash = flash
        self._music_font = music_font
        self._mp3 = mp3
        self.rendering = False
        """Whether an audio export is being rendered now."""
        self._then: Callable[[], object] | None = None
        """What was asked for while rendering, to be done once the file is written."""
        self._writers: dict[str, Callable[[Path, Exported], None]] = {
            "pdf": self._pdf,
            "png": lambda path, it: export_png(
                path,
                it.score,
                self._music_font,
                annotations=it.annotations,
                layout=it.layout,
                annotation_right=it.annotation_right,
            ),
            "jpg": lambda path, it: export_jpg(
                path,
                it.score,
                self._music_font,
                annotations=it.annotations,
                layout=it.layout,
                annotation_right=it.annotation_right,
            ),
            "svg": lambda path, it: export_svg(
                path,
                it.score,
                self._music_font,
                annotations=it.annotations,
                layout=it.layout,
                annotation_right=it.annotation_right,
            ),
            "midi": _midi,
            "musicxml": _musicxml,
            "wav": lambda path, it: render_audio("wav", it.score, path, self._mp3, self.share.emit),
            "flac": lambda path, it: render_audio(
                "flac", it.score, path, self._mp3, self.share.emit
            ),
            "mp3": lambda path, it: render_audio("mp3", it.score, path, self._mp3, self.share.emit),
            "ogg": lambda path, it: render_audio("ogg", it.score, path, self._mp3, self.share.emit),
        }

    def ask(self, kind: str, folder: str) -> None:
        """Ask where, starting in ``folder``, then write the export of this kind."""
        if kind in AUDIO_EXPORTS and self._still_rendering():
            return  # said before any question is asked of the user
        if kind == "mp3" and not (self._mp3 and self._mp3.available()):
            QMessageBox.information(self._window, APP_NAME, _(MP3_MISSING))
            return
        if kind == "ogg" and not ogg.available():
            QMessageBox.information(self._window, APP_NAME, _(ogg.OGG_MISSING))
            return
        current = self._current()
        if not confirm_losses(self._window, current.score, kind):
            return
        title, pattern, suffix = EXPORTS[kind]
        suggestion = str(Path(folder) / (current.name + suffix))
        path = ask_save_path(self._window, _(title), suggestion, pattern, suffix)
        if path is None:
            return
        if kind in AUDIO_EXPORTS:
            self._write_in_background(kind, path, current)
            return
        try:
            self.write(kind, path, current)
        except OSError as error:
            self._failed(path, error)
            return
        self._saved(path)

    def write(self, kind: str, path: Path, current: Exported | None = None) -> None:
        """Write one export to a path, without asking anything.

        Raises:
            OSError: If the file cannot be written.
        """
        current = current or self._current()
        writer = self._writers.get(kind)
        if writer is None:  # the text itself, which needs no copy of itself inside
            path.write_text(current.text, encoding="utf-8", newline="")
            return
        writer(path, current)
        carry(path, current.text)

    def _write_in_background(self, kind: str, path: Path, current: Exported) -> None:
        """Render the performance on a worker thread and write it to ``path`` when ready."""
        if self._still_rendering():  # one was started while the dialogs were open
            return
        self.rendering = True
        self._flash(_("Rendering {name}: this can take a few seconds…").format(name=path.name))

        def done(result: object) -> None:
            self.rendering = False
            then, self._then = self._then, None
            self.share.emit(1.0)
            if isinstance(result, Exception):
                self._failed(path, result)
                return
            self._saved(path)
            if then is not None:
                then()

        run_in_background(lambda: self.write(kind, path, current), done)

    def defer(self, then: Callable[[], object]) -> bool:
        """Keep ``then`` for when the audio file being rendered is written.

        A failed export drops it, so that the message saying so is seen.

        Returns:
            Whether it was kept: False when nothing is being rendered.
        """
        if self.rendering:
            self._then = then
        return self.rendering

    def _still_rendering(self) -> bool:
        """Whether an audio export is under way, and say so if it is."""
        if self.rendering:
            self._flash(_("Still rendering the last export: please wait."))
        return self.rendering

    def _pdf(self, path: Path, current: Exported) -> None:
        look = Look(
            settings.get(settings.SCORE_LINE_SPACE),
            settings.get(settings.SCORE_STAFF_SPACE),
            title_gaps(),
            page_scale=settings.get(settings.SCORE_PAGE_SCALE),
            repeat_instrument_names=settings.get(settings.SCORE_REPEAT_INSTRUMENT_NAMES),
        )
        # A sheet or margins the file sets (\paper) win over those of Options (ADR 3).
        score = current.score
        paper = None if score.paper_mm else export_paper()
        margin = None if score.margins_mm else settings.get(settings.SCORE_MARGIN)
        export_pdf(
            path,
            score,
            self._music_font,
            paper,
            margin,
            look,
            current.annotations,
            current.layout,
            current.annotation_right,
        )

    def _saved(self, path: Path) -> None:
        settings.put(settings.LAST_FOLDER, str(path.parent))
        self._flash(_("Saved {name}").format(name=path.name))

    def _failed(self, path: Path, error: object) -> None:
        QMessageBox.warning(
            self._window,
            APP_NAME,
            _("Could not write {name}: {error}").format(name=path.name, error=plain_reason(error)),
        )


def _midi(path: Path, current: Exported) -> None:
    with path.open("wb") as target:
        write_midi(current.notes, target, score=current.score)


def _musicxml(path: Path, current: Exported) -> None:
    path.write_text(write_musicxml(current.score), encoding="utf-8", newline="")

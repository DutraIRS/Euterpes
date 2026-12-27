"""The ports: every door between the program and the outside world.

Each port is a small ``Protocol`` with one job. ``euterpes.adapters`` holds the real
implementations (a sound card, the system clock), the tests hold fakes, and ``euterpes.app``
is the only place that chooses between them. Services depend on these protocols and on nothing
concrete, which is what lets them run in tests without hardware and on other platforms.

A port is added here together with its first user, not before.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from threading import Event
from typing import Any, Protocol

from euterpes.core.frames import PitchFrame
from euterpes.core.importers.scanned import PageLine
from euterpes.core.metronome import Click
from euterpes.core.playback import PlayedNote
from euterpes.core.reading.page import Page
from euterpes.core.render_plan import StemJob
from euterpes.core.text import MarkedError

type Samples = Any
"""A block of mono sound: a float32 numpy array of shape ``(frames,)`` with values in -1 to 1.

It is typed as ``Any`` on purpose, so that this package never imports numpy.
"""

type RenderCallback = Callable[[int], Samples]
"""Called by the sound card for the next ``frames`` samples. Runs on the audio thread."""


class Clock(Protocol):
    """A source of time."""

    def now(self) -> float:
        """Seconds since an arbitrary start. Never goes back."""
        ...


class AudioOutput(Protocol):
    """A sound card, or anything that consumes sound at a steady rate.

    Its count of delivered samples is the master clock of the program: the synthesiser, the
    metronome and the cursor all read :meth:`stream_time`, so they cannot drift apart.
    """

    sample_rate: int
    """Samples per second."""

    def start(self, render: RenderCallback) -> None:
        """Begin pulling sound from ``render``. Does nothing if already started."""
        ...

    def stop(self) -> None:
        """Stop pulling sound. Does nothing if already stopped."""
        ...

    def stream_time(self) -> float:
        """Seconds of sound delivered since :meth:`start`: frames delivered over the rate."""
        ...

    def latency(self) -> float:
        """Seconds from a sample delivered to its being heard, as the device tells; 0 if unknown.

        :meth:`stream_time` runs this far ahead of the ears: the picture (the cursor, the
        pendulum) waits as long, so that it moves with what is heard.
        """
        ...


class Synth(Protocol):
    """Something that makes sound from notes.

    Every ``at`` is a time on the clock of the :class:`AudioOutput` the synthesiser plays
    through. A time in the past means "as soon as possible".
    """

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Start a note. ``pitch`` is a MIDI number, ``velocity`` 1 to 127."""
        ...

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Release a note started with :meth:`note_on`."""
        ...

    def click(self, accent: bool, at: float) -> None:
        """Sound one metronome click, stronger when ``accent`` is true."""
        ...

    def silence(self) -> None:
        """Stop every sounding and scheduled note at once."""
        ...

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        """Play each of these channels in a General MIDI sound, from the next note on.

        Channels not named play in the synthesiser's own sound. A synthesiser with one sound
        only ignores it.
        """
        ...


class StemRenderer(Protocol):
    """Renders one stem of the score into a :class:`StemStore`.

    This is where the numpy work of rendering lives; the player only names stems and
    asks for them. ``origin`` is a performance time the stem begins at (negative for a
    count-in); ``tempo_percent`` scales the times, so the tempo is rendered, not
    time-stretched (ADR 8, item 5).
    """

    def render(
        self,
        key: str,
        notes: Sequence[PlayedNote],
        sample_rate: int,
        tempo_percent: float = 100.0,
    ) -> None:
        """Render a staff's notes to segment files, in this process."""
        ...

    def render_clicks(
        self,
        key: str,
        clicks: Sequence[Click],
        sample_rate: int,
        tempo_percent: float = 100.0,
        origin: float = 0.0,
    ) -> None:
        """Render the metronome stem's clicks to segment files, in this process."""
        ...

    def render_async(
        self,
        jobs: Sequence[StemJob],
        sample_rate: int,
        tempo_percent: float = 100.0,
        start: int = 0,
    ) -> None:
        """Render these stems in a worker process, from frame ``start`` on, then the rest.

        It takes the place of the work asked for before; the segments appear as written.
        """
        ...

    def ready(self, key: str, frame: int) -> bool:
        """Whether a stem can be heard at a frame: written there, or over before it."""
        ...

    def busy(self) -> bool:
        """Whether a worker process is still rendering."""
        ...

    def stop(self) -> None:
        """Stop rendering in the background."""
        ...

    def has(self, key: str) -> bool:
        """Whether a stem is fully on disk."""
        ...

    def frames(self, key: str) -> int:
        """The stem's full length in frames, 0 when it is not rendered."""
        ...

    def origin(self, key: str) -> int:
        """The stream frame of the stem's first sample (negative for a count-in)."""
        ...

    def forget(self, key: str) -> None:
        """Delete a stem from the store."""
        ...

    def clear(self) -> None:
        """Empty the store (*render everything again*)."""
        ...


class StemMixer(Protocol):
    """Mixes the stems on disk into the blocks the sound card asks for.

    This is where mute, solo and volume apply (ADR 8, item 5): a stem whose gain is
    zero is skipped without touching the disk, so muting is instant and renders
    nothing.
    """

    def mix(
        self, keys: Sequence[str], gains: Sequence[float], start: int, frames: int
    ) -> tuple[Samples, int]:
        """The mixed mono block, and how many of its frames a sounding stem was missing.

        Args:
            keys: The stem keys, in mixing order.
            gains: Each stem's gain, parallel to ``keys``.
            start: The stream frame the block begins at.
            frames: How many frames to serve.

        Returns:
            The float32 block of ``frames`` samples within -1 to 1, and the count of
            frames where rendering had not caught up (served as silence).
        """
        ...

    def mix_spans(
        self,
        keys: Sequence[str],
        gains: Sequence[float],
        spans: Sequence[tuple[int | None, int]],
    ) -> tuple[Samples, int]:
        """One block made of ``(start, frames)`` stretches; without a start, silence."""
        ...

    def prepare(
        self, keys: Sequence[str], gains: Sequence[float], spans: Sequence[tuple[int, int]]
    ) -> None:
        """Read ahead, off the audio thread, what these stretches will need."""
        ...

    def drop(self) -> None:
        """Let go of everything read, as when the store is emptied."""
        ...


class AudioInput(Protocol):
    """A microphone, or anything that produces sound to listen to."""

    sample_rate: int
    """Samples per second."""

    def names(self) -> list[str]:
        """The names of the microphones that can be chosen."""
        ...

    def choose(self, name: str) -> None:
        """Open this microphone from the next start on; "" or an absent one, the system's."""
        ...

    def start(self, on_block: Callable[[Samples, float], None]) -> None:
        """Begin delivering sound to ``on_block(samples, time)``, on the audio thread.

        ``time`` is the stream time of the block's first sample, in seconds.
        """
        ...

    def stop(self) -> None:
        """Stop delivering sound. Does nothing if already stopped."""
        ...


class MidiInput(Protocol):
    """A MIDI keyboard, or anything that sends notes."""

    def port_names(self) -> list[str]:
        """The names of the MIDI inputs that can be opened now."""
        ...

    def open(
        self,
        name: str,
        on_note: Callable[[int, int], None],
        on_pedal: Callable[[bool], None] | None = None,
    ) -> None:
        """Open an input; ``on_note(pitch, velocity)`` is called for each key pressed.

        A key released calls it with velocity 0, and ``on_pedal(down)`` is called as the
        sustain pedal is pressed or lifted. The callbacks run on the MIDI thread.

        Raises:
            RuntimeError: If the input cannot be opened.
        """
        ...

    def close(self) -> None:
        """Close the open input. Does nothing if none is open."""
        ...


class PitchTracker(Protocol):
    """Finds the pitch in blocks of sound."""

    def feed(self, block: Samples, time: float) -> list[PitchFrame]:
        """Take a block of mono samples starting at ``time`` and return the frames it completes."""
        ...


class Mp3Encoder(Protocol):
    """Turns a recorded performance into the bytes of an MP3 file."""

    def available(self) -> bool:
        """Whether an encoder is installed and can be used."""
        ...

    def encode(self, samples: Samples, sample_rate: int) -> bytes:
        """Encode mono samples (float32, -1 to 1) as an MP3 file.

        Raises:
            RuntimeError: If no encoder is available or encoding fails.
        """
        ...


class VideoEncoder(Protocol):
    """Turns pictures and a sound file into a video file."""

    def available(self) -> bool:
        """Whether an encoder is installed and can be used."""
        ...

    def encode(
        self, frames: Iterable[bytes], size: tuple[int, int], rate: int, sound: Path, out: Path
    ) -> None:
        """Write a video of ``frames`` (rows of RGB bytes) at ``rate`` a second with the sound.

        Raises:
            RuntimeError: If no encoder is available or encoding fails.
        """
        ...


class Engraver(Protocol):
    """An outside program that sets a score in print-quality notation (LilyPond)."""

    def available(self) -> bool:
        """Whether the program is installed and can be run."""
        ...

    def engrave(
        self, text: str, form: str, links: bool = False, folders: Sequence[Path] = ()
    ) -> tuple[bytes, ...]:
        """Set the score text as ``pdf`` (one file), or ``svg`` or ``png`` (one per page).

        With ``links`` the SVG pages carry point-and-click links into the text. ``folders`` are
        where the files the score names (pictures, includes) are looked for: its own folder.

        Raises:
            EngravingError: If the program is missing, too slow or rejects the text.
        """
        ...


class Watch:
    """How a long reading is followed from another thread, and stopped."""

    def __init__(self, progress: Callable[[float], None] | None = None) -> None:
        self.stopped = Event()
        """Set to ask the reading to give up."""
        self.unread: list[int] = []
        """The numbers of the pages nothing was read from, from 1: the engine says them here."""
        self.left_out: list[tuple[int, str]] = []
        """What the engine read a page without, because one of its readers broke down there
        (the words, the hairpins, the fingerings): the page's number, from 1, and what was left
        out and why, as the engine says it."""
        self._progress = progress

    def stop(self) -> None:
        """Ask the reading to give up."""
        self.stopped.set()

    def reached(self, share: float) -> None:
        """Say how much is read, from 0 to 1."""
        if self._progress is not None:
            self._progress(share)


class RecognitionError(MarkedError, RuntimeError):
    """Why an engine read no music from a page. The message is marked for translation."""


class OmrEngine(Protocol):
    """A program on this computer that reads printed music from a picture and writes MusicXML."""

    name: str
    """The engine's name, for messages."""

    def available(self) -> bool:
        """Whether the engine is installed and can be run."""
        ...

    def recognise(self, page: Path, out_dir: Path, watch: Watch | None = None) -> Path:
        """Read a page (a picture or a PDF) and return the MusicXML file written in ``out_dir``.

        Raises:
            RuntimeError: If the engine fails, finds no music, or was asked to stop: a
                :class:`RecognitionError` when it says why for people.
        """
        ...


class HandwritingReader(Protocol):
    """A program on this computer that reads words written by hand from pictures of them."""

    def available(self) -> bool:
        """Whether it is here and can be run."""
        ...

    def read(self, lines: Sequence[Path]) -> str:
        """The words in the pictures, each of one line of writing, joined by line breaks.

        Raises:
            RuntimeError: If it cannot be run: a :class:`RecognitionError`.
        """
        ...


class PdfPages(Protocol):
    """Draws the pages of a PDF as pictures, to show one without a PDF reader."""

    def render(self, path: Path, width: int, limit: int) -> list[tuple[int, int, bytes]]:
        """The first ``limit`` pages, each ``width`` pixels wide.

        Each page is its width, its height and its pixels: rows of RGB bytes, top row first.

        Raises:
            OSError: If the file cannot be read as a PDF.
        """
        ...


class PageSymbols(Protocol):
    """Reads the signs a PDF's pages hold as their own text and paths."""

    def pages(self, path: Path) -> list[Page]:
        """Every page of a PDF as a page of symbols.

        Raises:
            OSError: If the file cannot be read.
            RuntimeError: If it is not a PDF PDFium can open.
            ValueError: If its pages cannot be read.
        """
        ...


class PdfAttachments(Protocol):
    """Keeps a score's LilyPond text inside a PDF, as an attachment PDF readers can save."""

    def attach(self, path: Path, source: str) -> None:
        """Attach ``source`` to the PDF at ``path``, with a fingerprint of its pages.

        Raises:
            OSError: If the file cannot be read or written as a PDF.
        """
        ...

    def attached(self, path: Path) -> str | None:
        """The score attached to a PDF, or None if it has none or its pages changed since.

        Raises:
            OSError: If the file cannot be read as a PDF.
        """
        ...

    def lines(self, path: Path) -> list[PageLine]:
        """The lines of words a PDF holds as text; those below the first page's keep no head.

        Raises:
            OSError: If the file cannot be read as a PDF.
        """
        ...


class SoundFileListener(Protocol):
    """Reads a sound file and hears the pitch of its one voice, frame by frame."""

    def can_read(self, suffix: str) -> bool:
        """Whether files with this suffix (``.wav``, ``.mp3``) can be read here."""
        ...

    def listen(self, path: Path, limit: float, watch: Watch | None = None) -> list[PitchFrame]:
        """The pitch frames of the file's first ``limit`` seconds, mixed down to one channel.

        ``watch`` hears how far the listening is, and stops it: what was heard by then is
        returned.

        Raises:
            OSError: If the file cannot be read or decoded.
        """
        ...

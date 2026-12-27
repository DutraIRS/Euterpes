"""Bringing music in from other files: MusicXML, MEI, ABC, MIDI, LaTeX, scans and recordings.

Every import ends as LilyPond text, which opens as a new, unsaved score to read and edit like
any other. A file Euterpes exported carries a copy of its score (:mod:`euterpes.core.carrier`);
while the file is unchanged, that copy comes back exactly, whatever the format. Otherwise
scanned pages go through a recognition engine installed on this computer, whose files live in a
temporary folder deleted as soon as the music has been read, and recordings are listened to
and their one voice written down (:mod:`euterpes.core.transcription`).
"""

from __future__ import annotations

import logging
import shutil
import tempfile
import time
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from euterpes.core import carrier
from euterpes.core.importers import (
    lilypond_fragments,
    read_abc,
    read_mei,
    read_midi,
    read_musicxml,
    read_musicxml_book,
    write_book,
    write_score,
)
from euterpes.core.importers.beaming import own_beams
from euterpes.core.importers.scanned import (
    PageLine,
    doubtful_bars,
    prose,
    tidy,
    with_usual_repeats,
)
from euterpes.core.lilypond import parse
from euterpes.core.model import Score
from euterpes.core.ports import OmrEngine, PageSymbols, PdfAttachments, SoundFileListener, Watch
from euterpes.core.recording import MAX_SECONDS
from euterpes.core.text import N_, NP_, MarkedError
from euterpes.core.transcription import transcribe
from euterpes.services.includes import with_includes

log = logging.getLogger(__name__)

LONGEST_FILE = 50_000_000
"""Files larger than this are refused before they are read."""

REMOVE_TRIES = 50
"""How often a folder still held by a program just ended is tried again, a tenth of a second
apart."""


class FileKind(Enum):
    """The kinds of file that can be imported."""

    LILYPOND = "lilypond"
    MUSICXML = "musicxml"
    MEI = "mei"
    ABC = "abc"
    MIDI = "midi"
    TEX = "tex"
    SCAN = "scan"
    PICTURE = "picture"
    """An SVG drawing: drawn as a page first, which only the window does."""
    AUDIO = "audio"


SUFFIXES = {
    ".ly": FileKind.LILYPOND,
    ".ily": FileKind.LILYPOND,
    ".musicxml": FileKind.MUSICXML,
    ".xml": FileKind.MUSICXML,
    ".mxl": FileKind.MUSICXML,
    ".mei": FileKind.MEI,
    ".abc": FileKind.ABC,
    ".mid": FileKind.MIDI,
    ".midi": FileKind.MIDI,
    ".tex": FileKind.TEX,
    ".lytex": FileKind.TEX,
    ".latex": FileKind.TEX,
    ".pdf": FileKind.SCAN,
    ".png": FileKind.SCAN,
    ".jpg": FileKind.SCAN,
    ".jpeg": FileKind.SCAN,
    ".tif": FileKind.SCAN,
    ".tiff": FileKind.SCAN,
    ".svg": FileKind.PICTURE,
    ".wav": FileKind.AUDIO,
    ".mp3": FileKind.AUDIO,
    ".flac": FileKind.AUDIO,
    ".ogg": FileKind.AUDIO,
}

SLOW = frozenset({FileKind.SCAN, FileKind.PICTURE, FileKind.AUDIO})
"""The kinds whose reading can take a while, and is done in the background."""


class ImportFailedError(MarkedError):
    """A file that cannot be imported, with the reason: marked English, translated where shown."""


class NoEngineError(ImportFailedError):
    """A scanned page needs a recognition engine, and none is installed."""


@dataclass(frozen=True, slots=True)
class Imported:
    """Music brought in from another file.

    Attributes:
        texts: The LilyPond text of each piece found: one for most files, one per fragment for
            a LaTeX document, one for each part of a PDF that prints them one after another.
        name: A name for the new score, from the file's name.
        exact: Whether it is the copy of the score Euterpes kept inside the file, as it was
            exported, rather than what could be read from the format itself.
        doubtful: The numbers of the bars to compare with the page: something in them may have
            been misread.
        unread: The numbers of the pages, from 1, that no music was read from.
        left_out: What a page was read without, because a reader of its words or signs broke
            down there: the page's number, from 1, and what was left out and why, in the
            engine's own words.
    """

    texts: tuple[str, ...]
    name: str
    exact: bool = False
    doubtful: tuple[int, ...] = ()
    unread: tuple[int, ...] = ()
    left_out: tuple[tuple[int, str], ...] = ()

    @property
    def partly(self) -> tuple[int, ...]:
        """The numbers of the pages, from 1, that were read without one of their parts."""
        return tuple(dict.fromkeys(page for page, _what in self.left_out))


def piece_names(texts: Sequence[str]) -> list[str]:
    """What to call each piece of a file that holds several: its title and whose part it is."""
    names = []
    for text in texts:
        score = parse(text).score
        heads = (line.text for line in score.head if line.text != score.title)
        part = score.header_field("instrument") or next(heads, "")
        names.append(" – ".join(filter(None, (score.title, part))))
    return names


LOOK_AT = NP_(
    "Imported {name}. Compare bar {bars} with the page: something in it may be misread.",
    "Imported {name}. Compare bars {bars} with the page: something in them may be misread.",
)
"""What is said of an import's doubtful bars, with its name and :func:`bar_list`."""
UNREAD = NP_(
    "No music was read from page {pages} of {name}.",
    "No music was read from pages {pages} of {name}.",
)
"""What is said of the pages of an import that gave nothing, with its name and their list."""
PARTLY = NP_(
    "Page {pages} of {name} was read only in part: some of its words or signs may be missing.",
    "Pages {pages} of {name} were read only in part: some of their words or signs may be missing.",
)
"""What is said of the pages of an import that a reader broke down on, with its name and their
list."""
LONGEST_LIST = 12


def bar_list(bars: tuple[int, ...]) -> str:
    """Numbers of bars or pages as a sentence names them: a dozen, and a sign when more follow."""
    named = ", ".join(str(bar) for bar in bars[:LONGEST_LIST])
    return named + (", …" if len(bars) > LONGEST_LIST else "")


def kind_of(path: Path) -> FileKind | None:
    """What kind of import a file needs, by its suffix, or None if it cannot be imported."""
    return SUFFIXES.get(path.suffix.lower())


class Importer:
    """Reads files of every kind it knows into LilyPond text."""

    def __init__(
        self,
        engine: OmrEngine | None = None,
        pdfs: PdfAttachments | None = None,
        listener: SoundFileListener | None = None,
        symbols: PageSymbols | None = None,
    ) -> None:
        self._engine = engine
        self._pdfs = pdfs
        self._listener = listener
        self._symbols = symbols

    @property
    def engine(self) -> OmrEngine | None:
        """The recognition engine for scanned pages, installed or not."""
        return self._engine

    def read(self, path: Path, watch: Watch | None = None) -> Imported:
        """Import a file. ``watch`` follows and stops the reading of a scanned page.

        Raises:
            ImportFailedError: If the file is not one that can be imported, or holds no music.
            NoEngineError: If it is a scanned page and no recognition engine is installed.
            OSError: If the file cannot be read.
        """
        kind = kind_of(path)
        if kind is None:
            raise ImportFailedError(N_("{name} is not a file that can be imported"), name=path.name)
        if path.stat().st_size > LONGEST_FILE:
            raise ImportFailedError(N_("{name} is too large to import"), name=path.name)
        copy = self.copy_in(path)
        if copy is not None:
            return Imported((copy,), path.stem, exact=True)
        if kind is FileKind.SCAN:
            return self._scan(path, watch)
        if kind is FileKind.PICTURE:
            raise ImportFailedError(
                N_("{name} is a drawing: open it in the window to read it"), name=path.name
            )
        if kind is FileKind.AUDIO:
            return self._listen(path, watch)
        if kind is FileKind.LILYPOND:
            return Imported((_own_text(path),), path.stem, exact=True)
        return Imported(self._texts(kind, path), path.stem)

    def copy_in(self, path: Path) -> str | None:
        """The score Euterpes kept inside a file it exported, if the file is unchanged since.

        Raises:
            OSError: If the file cannot be read.
        """
        if path.suffix.lower() == ".pdf":
            return self._pdfs.attached(path) if self._pdfs is not None else None
        return carrier.extract_file(path)

    def _listen(self, path: Path, watch: Watch | None = None) -> Imported:
        if self._listener is None or not self._listener.can_read(path.suffix):
            raise ImportFailedError(
                N_("{suffix} recordings cannot be read on this computer"), suffix=path.suffix
            )
        frames = self._listener.listen(path, MAX_SECONDS, watch)
        if watch is not None and watch.stopped.is_set():
            raise ImportFailedError(N_("the listening to {name} was stopped"), name=path.name)
        try:
            score = transcribe(frames, title=path.stem)
        except ValueError as error:
            raise ImportFailedError(N_("{name}: {reason}"), name=path.name, reason=error) from error
        return Imported((write_score(score),), path.stem)

    def _texts(self, kind: FileKind, path: Path) -> tuple[str, ...]:
        try:
            if kind is FileKind.MUSICXML and _is_mei(path):
                kind = FileKind.MEI  # MEI saved with the .xml suffix
            if kind is FileKind.MUSICXML:
                return (write_score(read_musicxml(path.read_bytes())),)
            if kind is FileKind.MEI:
                return tuple(write_score(score) for score in read_mei(path.read_bytes()))
            if kind is FileKind.ABC:
                return tuple(write_score(score) for score in read_abc(_read_text(path)))
            if kind is FileKind.MIDI:
                return (write_score(read_midi(path.read_bytes())),)
        except ValueError as error:
            # The reader's own words, translated where shown if the reader marked them.
            raise ImportFailedError("{reason}", reason=error) from error
        except (ArithmeticError, RuntimeError, EOFError, zlib.error) as error:
            # Damaged, or built so oddly that a reader trips over it: unreadable all the same.
            raise ImportFailedError(N_("{name} could not be read"), name=path.name) from error
        fragments = lilypond_fragments(_read_text(path))
        if not fragments:
            raise ImportFailedError(N_("{name} holds no LilyPond music"), name=path.name)
        return tuple(_with_version(fragment) for fragment in fragments)

    def _words(self, path: Path) -> list[PageLine]:
        """The lines of words a PDF holds as text, first page first; none for a picture."""
        if self._pdfs is None or path.suffix.lower() != ".pdf":
            return []
        try:
            return self._pdfs.lines(path)
        except OSError:
            return []  # the engine has read the music: its words are a help, not a need

    def _from_signs(self, path: Path) -> Imported | None:
        """A PDF's music read from the signs the file itself holds.

        None when it holds none (a scan) or they cannot be read as music: the recognition
        engine then reads its pages.
        """
        if self._symbols is None or path.suffix.lower() != ".pdf":
            return None
        # here, so that starting does not wait for them
        from euterpes.core.reading import build
        from euterpes.core.reading.documents import documents

        texts, unsolved = [], 0
        try:
            pages = self._symbols.pages(path)
            if not any(build.holds_music(page) for page in pages):
                return None
            if any(page.pictures > 0 and not build.holds_music(page) for page in pages):
                return None
            for part in documents(pages):
                data, untimed = build.read_score(part)
                scores = read_musicxml_book(
                    data, finish=lambda _, score: own_beams(score, sure=True)
                )
                texts.append(write_book(scores))
                unsolved += len(untimed)
        except Exception:  # whatever a strange page breaks, the engine can still read its picture
            log.exception("could not read %s from its own signs", path.name)
            return None
        if unsolved:
            log.info("%s: %d bars read without their voices sorted", path.name, unsolved)
        return Imported(tuple(texts), path.stem)

    def _scan(self, path: Path, watch: Watch | None) -> Imported:
        from_signs = self._from_signs(path)
        if from_signs is not None:
            return from_signs
        engine = self._engine
        if engine is None or not engine.available():
            raise NoEngineError(N_("no recognition engine is installed"))
        watch = watch or Watch()
        folder = Path(tempfile.mkdtemp(prefix="euterpes-scan-"))
        try:
            found = engine.recognise(path, folder, watch)
            words = self._words(path)  # the page's own titles: the first score's

            def finish(number: int, score: Score) -> Score:
                return prose(with_usual_repeats(tidy(score, [] if number else words)))

            text = write_book(read_musicxml_book(found.read_bytes(), fit_bars=True, finish=finish))
        except (RuntimeError, ValueError, ArithmeticError, OSError) as error:
            raise ImportFailedError(
                N_("{engine} could not read {name}: {reason}"),
                engine=engine.name,
                name=path.name,
                reason=error,
            ) from error
        finally:
            _remove(folder)
        doubtful = doubtful_bars(parse(text).score)
        return Imported(
            (text,),
            path.stem,
            doubtful=doubtful,
            unread=tuple(watch.unread),
            left_out=tuple(watch.left_out),
        )


def _remove(folder: Path) -> None:
    """Delete an engine's folder, waiting a moment for a program just ended to let go of it."""
    for attempt in range(REMOVE_TRIES):
        try:
            shutil.rmtree(folder)
            return
        except FileNotFoundError:
            return
        except OSError as error:
            if attempt == REMOVE_TRIES - 1:
                log.warning("could not delete %s: %s", folder, error)
            else:
                time.sleep(0.1)


def _is_mei(path: Path) -> bool:
    """Whether an ``.xml`` file is MEI, by the namespace near its start."""
    with path.open("rb") as file:
        return b"music-encoding.org/ns/mei" in file.read(4096)


def _own_text(path: Path) -> str:
    """A LilyPond file's own text, with that of the files it includes.

    Raises:
        ImportFailedError: If it is not UTF-8 text, or no music can be read in it.
        OSError: If it cannot be read.
    """
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise ImportFailedError(N_("{name} is not UTF-8 text"), name=path.name) from error
    text = with_includes(text, path.parent)
    if not parse(text).score.staves:
        raise ImportFailedError(N_("{name} holds no music that can be read"), name=path.name)
    return text


def _read_text(path: Path) -> str:
    """The text of an ABC or LaTeX file, its accented letters kept.

    UTF-8, or else the Windows Western encoding that older programs wrote.
    """
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1252", errors="replace")


def _with_version(fragment: str) -> str:
    """A fragment of a LaTeX document as a LilyPond file of its own."""
    if "\\version" in fragment:
        return fragment + "\n"
    return '\\version "2.26.0"\n\n' + fragment + "\n"

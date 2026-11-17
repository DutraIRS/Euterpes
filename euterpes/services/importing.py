"""Bringing music in from other files: MusicXML, MIDI, LilyPond in LaTeX, and scanned pages.

Every import ends as LilyPond text, which opens as a new, unsaved score to read and edit like
any other. Scanned pages go through a recognition engine installed on this computer; its files
live in a temporary folder that is deleted as soon as the music has been read.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from euterpes.core.importers import lilypond_fragments, read_midi, read_musicxml, write_score
from euterpes.core.ports import OmrEngine

LONGEST_FILE = 50_000_000
"""Files larger than this are refused before they are read."""


class FileKind(Enum):
    """The kinds of file that can be imported."""

    MUSICXML = "musicxml"
    MIDI = "midi"
    TEX = "tex"
    SCAN = "scan"


SUFFIXES = {
    ".musicxml": FileKind.MUSICXML,
    ".xml": FileKind.MUSICXML,
    ".mxl": FileKind.MUSICXML,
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
}


class ImportFailedError(Exception):
    """A file that cannot be imported, with the reason."""


class NoEngineError(ImportFailedError):
    """A scanned page needs a recognition engine, and none is installed."""


@dataclass(frozen=True, slots=True)
class Imported:
    """Music brought in from another file.

    Attributes:
        texts: The LilyPond text of each piece found: one for most files, one per fragment for
            a LaTeX document.
        name: A name for the new score, from the file's name.
    """

    texts: tuple[str, ...]
    name: str


def kind_of(path: Path) -> FileKind | None:
    """What kind of import a file needs, by its suffix, or None if it cannot be imported."""
    return SUFFIXES.get(path.suffix.lower())


class Importer:
    """Reads files of every kind it knows into LilyPond text."""

    def __init__(self, engine: OmrEngine | None = None) -> None:
        self._engine = engine

    @property
    def engine(self) -> OmrEngine | None:
        """The recognition engine for scanned pages, installed or not."""
        return self._engine

    def read(self, path: Path) -> Imported:
        """Import a file.

        Raises:
            ImportFailedError: If the file is not one that can be imported, or holds no music.
            NoEngineError: If it is a scanned page and no recognition engine is installed.
            OSError: If the file cannot be read.
        """
        kind = kind_of(path)
        if kind is None:
            raise ImportFailedError(f"{path.name} is not a file that can be imported")
        if path.stat().st_size > LONGEST_FILE:
            raise ImportFailedError(f"{path.name} is too large to import")
        if kind is FileKind.SCAN:
            return self._scan(path)
        return Imported(self._texts(kind, path), path.stem)

    def _texts(self, kind: FileKind, path: Path) -> tuple[str, ...]:
        try:
            if kind is FileKind.MUSICXML:
                return (write_score(read_musicxml(path.read_bytes())),)
            if kind is FileKind.MIDI:
                return (write_score(read_midi(path.read_bytes())),)
        except ValueError as error:
            raise ImportFailedError(str(error)) from error
        fragments = lilypond_fragments(path.read_text(encoding="utf-8", errors="replace"))
        if not fragments:
            raise ImportFailedError(f"{path.name} holds no LilyPond music")
        return tuple(_with_version(fragment) for fragment in fragments)

    def _scan(self, path: Path) -> Imported:
        engine = self._engine
        if engine is None or not engine.available():
            raise NoEngineError("no recognition engine is installed")
        with tempfile.TemporaryDirectory(prefix="euterpes-scan-") as folder:
            try:
                found = engine.recognise(path, Path(folder))
                text = write_score(read_musicxml(found.read_bytes()))
            except (RuntimeError, ValueError, OSError) as error:
                raise ImportFailedError(
                    f"{engine.name} could not read {path.name}: {error}"
                ) from error
        return Imported((text,), path.stem)


def _with_version(fragment: str) -> str:
    """A fragment of a LaTeX document as a LilyPond file of its own."""
    if "\\version" in fragment:
        return fragment + "\n"
    return '\\version "2.26.0"\n\n' + fragment + "\n"

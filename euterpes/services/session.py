"""The open score: its text, the file it lives in, and what was read from it."""

from __future__ import annotations

import itertools
from dataclasses import dataclass, replace
from pathlib import Path

from euterpes.core.anchors import Place, Places, mover
from euterpes.core.annotations import Annotation, read_annotations, write_annotations
from euterpes.core.files import write_safely
from euterpes.core.lilypond import Document, parse
from euterpes.core.lilypond.document import include_from

UNTITLED = "Untitled"

_MARK = "﻿"
"""A byte order mark, which some editors put at the start of a UTF-8 file."""


@dataclass(frozen=True, slots=True)
class Marks:
    """The annotations as they stood, and where their notes were written then."""

    annotations: tuple[Annotation, ...]
    places: tuple[Place | None, ...]
    text: str


class Session:
    """One open score. Its text is the truth; the document is read from it.

    The text has Unix line endings and no byte order mark, as the editor holds it. How the file it
    came from wrote them is remembered, and saving writes them that way again.
    """

    def __init__(self, text: str = "", path: Path | None = None) -> None:
        include_from(path.parent if path is not None else None)
        self._document = parse(text)
        self._saved = text
        self._mark = ""
        self._newline = "\n"
        self._on_disk: bytes | None = None
        """What the file held when it was last read or written here."""
        self.path = path
        self.serial = 0
        """Which score is open: counted up for each one started or opened, kept by saving."""
        self.title = ""
        """What an unsaved score is called, such as the library piece it was opened from."""
        self._annotations: list[Annotation] = []
        self._places: list[Place | None] = []
        """Where the note of each annotation is written, followed through the edits."""
        self._saved_annotations: list[Annotation] = []

    @property
    def annotations(self) -> list[Annotation]:
        """What is scribbled over the score, each naming its note as this reading numbers it."""
        return list(self._annotations)

    @annotations.setter
    def annotations(self, items: list[Annotation]) -> None:
        # One left as it was keeps its place, even if its note cannot be read just now.
        known = dict(zip(self._annotations, self._places, strict=True))
        if any(item not in known for item in items):
            places = Places(self._document.score)
            self._places = [
                known[item] if item in known else places.of(item.anchor) for item in items
            ]
        else:
            self._places = [known[item] for item in items]
        self._annotations = list(items)

    def marks(self) -> Marks:
        """The annotations as they stand, for an Undo to bring back, after later edits even."""
        return Marks(tuple(self._annotations), tuple(self._places), self.text)

    def restore_marks(self, marks: Marks) -> None:
        """Bring annotations back, each to its note as the text now has it."""
        self._annotations, self._places = list(marks.annotations), list(marks.places)
        self._follow_notes(marks.text)

    def _follow_notes(self, before: str) -> None:
        """Keep each annotation with its note, wherever the edits since ``before`` have put it."""
        if not self._annotations:
            return
        moved = mover(before, self.text)
        self._places = [place and (moved(place[0]), place[1]) for place in self._places]
        places = Places(self._document.score)
        for index, place in enumerate(self._places):
            if place is not None and (number := places.number(place)) is not None:
                self._annotations[index] = replace(self._annotations[index], anchor=number)

    @property
    def document(self) -> Document:
        """What was read from the current text."""
        return self._document

    @property
    def text(self) -> str:
        """The current text."""
        return self._document.text

    @property
    def dirty(self) -> bool:
        """Whether the text differs from what was last opened or saved."""
        return self.text != self._saved or self._annotations != self._saved_annotations

    @property
    def name(self) -> str:
        """The file name, or for a score never saved its title, or "Untitled"."""
        if self.path:
            return self.path.name
        return self.title or self._document.score.title or UNTITLED

    def set_text(self, text: str) -> Document:
        """Change the text and read it again. Returns the new document."""
        if text != self.text:
            before = self.text
            self._document = parse(text)
            self._follow_notes(before)
        return self._document

    def new(self, text: str = "", title: str = "") -> Document:
        """Start a new, unsaved score: empty, or with a text it is not yet changed from."""
        text = text.removeprefix(_MARK)
        include_from(None)  # a score in no folder has nothing beside it to include
        document = parse(text)
        self.serial += 1
        self.path = None
        self.title = title
        self._mark, self._newline = "", "\n"
        self._on_disk = None
        self._saved = text
        self._document = document
        self._annotations, self._places = [], []
        self._saved_annotations = []
        return self._document

    def open(self, path: Path) -> Document:
        """Open a score file.

        Raises:
            OSError: If the file cannot be read.
            UnicodeDecodeError: If it is not UTF-8 text.
        """
        held = path.read_bytes()
        written = held.decode("utf-8")
        mark = _MARK if written.startswith(_MARK) else ""
        written = written.removeprefix(_MARK)
        text = written.replace("\r\n", "\n").replace("\r", "\n")
        annotations = read_annotations(path)
        # Read before anything changes: a failure must not leave Save aimed at this file
        # while the text is still the previous score's.
        include_from(path.parent)  # an \include names a file beside the score
        document = parse(text)
        self.serial += 1
        self.path = path
        self.title = ""
        self._mark, self._newline = mark, _newline_of(written)
        self._on_disk = held
        self._saved = text
        self._document = document
        self._annotations, self._places = [], []  # none of the score before is known here
        self.annotations = annotations
        self._saved_annotations = list(annotations)
        return self._document

    def changed_outside(self, target: Path) -> bool:
        """Whether saving to ``target`` would replace what another program put in the open file.

        A file that is gone, or that already holds what would be written, has nothing to lose.

        Raises:
            OSError: If the file is there and cannot be read.
        """
        if target != self.path or self._on_disk is None:
            return False
        try:
            held = target.read_bytes()
        except FileNotFoundError:
            return False
        return held != self._on_disk and held != self._written().encode("utf-8")

    def _written(self) -> str:
        """The text as a file holds it: with its byte order mark and line endings."""
        text = self.text
        if self._newline != "\n":
            text = text.replace("\r\n", "\n").replace("\n", self._newline)
        return self._mark + text

    def save(self, path: Path | None = None) -> Path:
        """Save the text, to ``path`` or to the file it came from. Returns where it went.

        Raises:
            ValueError: If no path is given and the score was never saved.
            OSError: If the file cannot be written.
        """
        target = path or self.path
        if target is None:
            raise ValueError("a new score needs a file name to be saved")
        written = self._written()
        write_safely(target, written)
        if target == self.path:  # known at once, should what follows fail
            self._on_disk = written.encode("utf-8")
        write_annotations(target, self._annotations)
        if self.path is None or target.parent != self.path.parent:
            include_from(target.parent)  # its includes are now looked for beside it
            self._document = parse(self.text)
        self.path = target
        self._on_disk = written.encode("utf-8")
        self._saved = self.text
        self._saved_annotations = list(self._annotations)
        return target


def spare_name(path: Path) -> Path:
    """A free name beside a file, such as "piece (2).ly", to keep a copy of it under."""
    for number in itertools.count(2):
        spare = path.with_name(f"{path.stem} ({number}){path.suffix}")
        if not spare.exists():
            break
    return spare


def keep_copy(path: Path, copy: Path) -> None:
    """Copy a file to a name that is still free.

    Raises:
        OSError: If it cannot be read or written, or the name has been taken meanwhile.
    """
    held = path.read_bytes()
    with copy.open("xb") as out:
        out.write(held)


def _newline_of(text: str) -> str:
    """The line ending most lines of a file have; the Unix one for a file of one line."""
    both = text.count("\r\n")
    counts = {"\n": text.count("\n") - both, "\r\n": both, "\r": text.count("\r") - both}
    return max(counts, key=lambda ending: counts[ending])

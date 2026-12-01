"""The open score: its text, the file it lives in, and what was read from it."""

from __future__ import annotations

from pathlib import Path

from euterpes.core.annotations import Annotation, read_annotations, write_annotations
from euterpes.core.files import write_safely
from euterpes.core.lilypond import Document, parse

UNTITLED = "Untitled"


class Session:
    """One open score. Its text is the truth; the document is read from it."""

    def __init__(self, text: str = "", path: Path | None = None) -> None:
        self._document = parse(text)
        self._saved = text
        self.path = path
        self.title = ""
        """What an unsaved score is called, such as the library piece it was opened from."""
        self.annotations: list[Annotation] = []
        self._saved_annotations: list[Annotation] = []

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
        return self.text != self._saved or self.annotations != self._saved_annotations

    @property
    def name(self) -> str:
        """The file name, or for a score never saved its title, or "Untitled"."""
        if self.path:
            return self.path.name
        return self.title or self._document.score.title or UNTITLED

    def set_text(self, text: str) -> Document:
        """Change the text and read it again. Returns the new document."""
        if text != self.text:
            self._document = parse(text)
        return self._document

    def new(self, text: str = "", title: str = "") -> Document:
        """Start a new, unsaved score: empty, or with a text it is not yet changed from."""
        self.path = None
        self.title = title
        self._saved = text
        self._document = parse(text)
        self.annotations = []
        self._saved_annotations = []
        return self._document

    def open(self, path: Path) -> Document:
        """Open a score file.

        Raises:
            OSError: If the file cannot be read.
            UnicodeDecodeError: If it is not UTF-8 text.
        """
        text = path.read_text(encoding="utf-8")
        annotations = read_annotations(path)
        self.path = path
        self.title = ""
        self._saved = text
        self._document = parse(text)
        self.annotations = annotations
        self._saved_annotations = list(annotations)
        return self._document

    def save(self, path: Path | None = None) -> Path:
        """Save the text, to ``path`` or to the file it came from. Returns where it went.

        Raises:
            ValueError: If no path is given and the score was never saved.
            OSError: If the file cannot be written.
        """
        target = path or self.path
        if target is None:
            raise ValueError("a new score needs a file name to be saved")
        write_safely(target, self.text)
        write_annotations(target, self.annotations)
        self.path = target
        self._saved = self.text
        self._saved_annotations = list(self.annotations)
        return target

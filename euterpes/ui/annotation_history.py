"""Undo and Redo for the annotations, each in its turn among the edits of the text.

The text's own history is the editor's document's. An annotation is no part of the text, so its
changes are kept here, each with how far the text's history had come when it was made: it is
taken back once the edits made after it are, and before those made before it.
"""

from __future__ import annotations

from collections import deque

from PySide6.QtGui import QTextDocument

from euterpes.services.session import Marks

LIMIT = 200
"""How many changes Undo can take back: the oldest are forgotten, so memory never grows."""


class AnnotationHistory:
    """The annotations as they stood before each change of them, for one score at a time."""

    def __init__(self, text: QTextDocument) -> None:
        self._text = text
        self._undo: deque[tuple[int, Marks]] = deque(maxlen=LIMIT)
        self._redo: deque[tuple[int, Marks]] = deque(maxlen=LIMIT)
        text.undoCommandAdded.connect(self._redo.clear)  # after an edit nothing is done again

    def clear(self) -> None:
        """Forget every change: another score is open."""
        self._undo.clear()
        self._redo.clear()

    def changed(self, before: Marks) -> None:
        """The annotations were changed; ``before`` is how they stood."""
        self._redo.clear()
        self._keep(self._undo, before)

    @property
    def can_undo(self) -> bool:
        """Whether what Undo takes back next is a change of the annotations."""
        return bool(self._undo) and self._undo[-1][0] >= self._text.availableUndoSteps()

    @property
    def can_redo(self) -> bool:
        """Whether what Redo does next is a change of the annotations."""
        return bool(self._redo) and self._redo[-1][0] <= self._text.availableUndoSteps()

    def undo(self, now: Marks) -> Marks:
        """The annotations to go back to; ``now`` is how they stand. Ask :attr:`can_undo` first."""
        self._keep(self._redo, now)
        return self._undo.pop()[1]

    def redo(self, now: Marks) -> Marks:
        """The annotations to go on to; ``now`` is how they stand. Ask :attr:`can_redo` first."""
        self._keep(self._undo, now)
        return self._redo.pop()[1]

    def _keep(self, steps: deque[tuple[int, Marks]], marks: Marks) -> None:
        steps.append((self._text.availableUndoSteps(), marks))
        # Qt joins what is typed to the step before only in a document that was modified: typing
        # that goes on after this is a step of its own, to be taken back before this is.
        self._text.setModified(False)

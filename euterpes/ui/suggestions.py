"""'What to practise next': advice drawn from the practice history, with a click to loop it."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget

from euterpes.core.practice import Suggestion
from euterpes.i18n import _

SHOWN = 3
"""The most suggestions shown at once."""


def suggestion_text(suggestion: Suggestion, parts: Sequence[str]) -> str:
    """A suggestion in the interface language, naming its staff from ``parts``."""
    staff = suggestion.staff
    part = parts[staff] if staff is not None and 0 <= staff < len(parts) else ""
    return _(suggestion.message).format(part=part, **suggestion.arguments)


class SuggestionsCard(QFrame):
    """Up to three suggestions, each with a button to loop its bars when it names some."""

    loop_requested = Signal(int, int, int)
    """Loop these bars: the printed numbers of the first and last bar, and the staff number."""
    forget_requested = Signal()
    """The player asked for the practice history to be deleted."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._column = QVBoxLayout(self)
        self._column.setContentsMargins(12, 10, 12, 10)
        heading = QLabel(_("What to practise next"))
        heading.setProperty("role", "section")
        self._column.addWidget(heading)
        self._items = QVBoxLayout()
        self._column.addLayout(self._items)
        self._empty = QLabel(_("Keep practising and suggestions will appear here."))
        self._empty.setProperty("role", "caption")
        self._empty.setWordWrap(True)
        self._column.addWidget(self._empty)
        self._forget = QPushButton(_("Forget my history"))
        self._forget.setToolTip(
            _("Delete the counts kept on this computer about where practice went wrong")
        )
        self._forget.clicked.connect(self.forget_requested)
        self._column.addWidget(self._forget)
        self._widgets: list[QWidget] = []
        self.set_suggestions([], [])

    def set_suggestions(self, suggestions: Sequence[Suggestion], parts: Sequence[str]) -> None:
        """Show the first few suggestions; ``parts`` names the staves by number."""
        for widget in self._widgets:
            widget.deleteLater()
        self._widgets = []
        shown = list(suggestions)[:SHOWN]
        self._empty.setVisible(not shown)
        for suggestion in shown:
            self._add(suggestion, parts)

    def _add(self, suggestion: Suggestion, parts: Sequence[str]) -> None:
        holder = QWidget()
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 4, 0, 4)
        label = QLabel(suggestion_text(suggestion, parts))
        label.setWordWrap(True)
        column.addWidget(label)
        first, last, staff = suggestion.first_bar, suggestion.last_bar, suggestion.staff
        if first is not None and last is not None and staff is not None:
            button = QPushButton(_("Loop these bars"))
            button.clicked.connect(
                lambda _checked=False: self.loop_requested.emit(first, last, staff)
            )
            column.addWidget(button)
        self._items.addWidget(holder)
        self._widgets.append(holder)

"""A window for errors nobody expected: what happened, with the full traceback.

Every uncaught exception is logged and shown in this window, from whatever thread it came:
a signal carries it to the interface thread. While one error window is open, further errors
are only logged, so a fault that repeats cannot bury the screen in windows.

Reporting keeps the rule that nothing leaves the computer on its own: the button copies the
report, with the user's own folders shortened to ``~``, and opens GitHub's empty issue form.
The text reaches GitHub only if the user pastes it there.
"""

from __future__ import annotations

import logging
import traceback
import urllib.parse
from pathlib import Path
from types import TracebackType

from PySide6.QtCore import QObject, Qt, QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME, ISSUES_URL, __version__
from euterpes.i18n import _

log = logging.getLogger(__name__)


def full_traceback(
    kind: type[BaseException], value: BaseException, tb: TracebackType | None
) -> str:
    """The traceback as Python prints it, chained causes included."""
    return "".join(traceback.format_exception(kind, value, tb or value.__traceback__))


def private(text: str, home: Path | None = None) -> str:
    """The text with the user's home folder written as ``~``, so no names are shared."""
    folder = str(home or Path.home())
    for spelling in (folder.replace("/", "\\"), folder.replace("\\", "/")):
        text = text.replace(spelling, "~")
    return text


def report_url(title: str) -> str:
    """GitHub's form for a new issue, with only a title filled in."""
    return f"{ISSUES_URL}/new?{urllib.parse.urlencode({'title': title})}"


class ErrorDialog(QDialog):
    """Shows an error and its full traceback, with buttons to copy and to report it."""

    def __init__(
        self,
        parent: QWidget | None,
        kind: type[BaseException],
        value: BaseException,
        tb: TracebackType | None,
    ) -> None:
        super().__init__(parent)
        self._title = f"{APP_NAME} {__version__}: {kind.__name__}"
        self._traceback = private(full_traceback(kind, value, tb))  # also safe to screenshot
        self.setWindowTitle(_("Something went wrong"))
        self.resize(720, 460)
        heading = QLabel(
            _("{name} hit an error it does not know how to handle.").format(name=APP_NAME)
        )
        heading.setProperty("role", "subtitle")
        heading.setWordWrap(True)
        advice = QLabel(
            _(
                "Your score is plain text and is not lost: save it to be safe. "
                "To help fix this, copy the report below and send it on GitHub."
            )
        )
        advice.setWordWrap(True)
        self.details = QPlainTextEdit(self._traceback)
        self.details.setReadOnly(True)
        self.details.setLayoutDirection(Qt.LayoutDirection.LeftToRight)  # a traceback
        self.details.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        copy = QPushButton(_("Copy the report"))
        copy.clicked.connect(self.copy_report)
        report = QPushButton(_("Report on GitHub…"))
        report.setToolTip(_("Copies the report and opens an empty issue form to paste it into"))
        report.clicked.connect(self._report)
        close = QPushButton(_("Close"))
        close.setDefault(True)
        close.clicked.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.addWidget(copy)
        buttons.addWidget(report)
        buttons.addStretch(1)
        buttons.addWidget(close)
        column = QVBoxLayout(self)
        column.addWidget(heading)
        column.addWidget(advice)
        column.addWidget(self.details, 1)
        column.addLayout(buttons)

    def report(self) -> str:
        """The report to paste: the version, then the traceback without personal folders."""
        return f"{APP_NAME} {__version__}\n\n```\n{self._traceback.rstrip()}\n```\n"

    def copy_report(self) -> None:
        """Put the report on the clipboard."""
        QApplication.clipboard().setText(self.report())

    def _report(self) -> None:
        self.copy_report()
        QDesktopServices.openUrl(QUrl(report_url(self._title)))


class ErrorReporter(QObject):
    """Shows uncaught errors in a window, one at a time. Install it with :meth:`install`."""

    _raised = Signal(object, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._parent = parent
        self._showing = False
        self.shown = 0
        """How many error windows were opened, for tests."""
        self._raised.connect(self._show)

    def hook(
        self, kind: type[BaseException], value: BaseException, tb: TracebackType | None
    ) -> None:
        """Log an uncaught error and show it; usable as ``sys.excepthook`` from any thread."""
        app = QApplication.instance()
        if app is not None and QThread.currentThread() is app.thread():
            log.error("Unexpected error", exc_info=(kind, value, tb))
            self._show(kind, value)
        else:
            # On a worker thread, avoid exc_info formatting: Python 3.14's traceback
            # caret code can abort the process under heavy concurrent test load.
            log.error("Unexpected error: %s: %s", kind.__name__, value)
            self._raised.emit(kind, value)  # queued: the window opens on the interface thread

    def _show(self, kind: object, value: object) -> None:
        if self._showing or not isinstance(value, BaseException):
            return
        self._showing = True
        try:
            dialog = ErrorDialog(self._parent, type(value), value, value.__traceback__)
            self.shown += 1
            dialog.exec()
            dialog.deleteLater()
        finally:
            self._showing = False

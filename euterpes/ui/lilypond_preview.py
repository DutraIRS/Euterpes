"""Show LilyPond's print-quality SVG output without blocking the editor."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal, Slot
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.ports import Engraver


class _Signals(QObject):
    """Deliver worker completion to Qt's UI thread."""

    succeeded = Signal(object)
    failed = Signal(str)
    done = Signal()


class _Task(QRunnable):
    """Run one blocking LilyPond operation outside the UI thread."""

    def __init__(self, operation: Callable[[], object]) -> None:
        super().__init__()
        self.setAutoDelete(False)
        self._operation = operation
        self.signals = _Signals()

    @Slot()
    def run(self) -> None:
        """Execute the operation and deliver its result or error."""
        try:
            self.signals.succeeded.emit(self._operation())
        except Exception as error:
            self.signals.failed.emit(str(error))
        finally:
            self.signals.done.emit()


class LilyPondPreviewDialog(QDialog):
    """Render SVG pages and offer PDF export from the current editor text."""

    def __init__(self, source: str, engraver: Engraver, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._source = source
        self._engraver = engraver
        self._pool = QThreadPool.globalInstance()
        self._tasks: list[_Task] = []
        self._pages = QTabWidget()
        self._status = QLabel("Rendering with LilyPond…")
        self._export = QPushButton("Export PDF…")
        self._export.setEnabled(False)
        self.setWindowTitle("LilyPond engraved preview")
        self.resize(900, 700)
        layout = QVBoxLayout(self)
        layout.addWidget(self._status)
        layout.addWidget(self._pages, 1)
        layout.addWidget(self._export, 0, Qt.AlignmentFlag.AlignRight)
        self._export.clicked.connect(self._choose_pdf_path)
        self._start(self._engraver.render_svg, self._show_pages)

    def _start(self, operation, complete) -> None:
        """Start a LilyPond operation and connect its completion callbacks."""
        task = _Task(lambda: operation(self._source))
        task.signals.succeeded.connect(complete)
        task.signals.failed.connect(self._show_error)
        self._queue(task)

    def _queue(self, task: _Task) -> None:
        """Keep the runnable alive until Qt reports completion."""
        self._tasks.append(task)
        task.signals.done.connect(lambda: self._tasks.remove(task) if task in self._tasks else None)
        self._pool.start(task)

    @Slot(object)
    def _show_pages(self, pages: tuple[bytes, ...]) -> None:
        """Display each returned SVG page in a scrollable tab."""
        for number, payload in enumerate(pages, start=1):
            svg = QSvgWidget()
            svg.load(payload)
            svg.setMinimumSize(640, 420)
            scroll = QScrollArea()
            scroll.setWidget(svg)
            scroll.setWidgetResizable(True)
            self._pages.addTab(scroll, f"Page {number}")
        self._status.setText(f"{len(pages)} page(s) engraved by LilyPond.")
        self._export.setEnabled(True)

    @Slot(str)
    def _show_error(self, message: str) -> None:
        """Report an engraver error without closing the editor."""
        self._status.setText("LilyPond could not engrave this source.")
        self._export.setEnabled(self._pages.count() > 0)
        QMessageBox.warning(self, "LilyPond preview", message)

    def _choose_pdf_path(self) -> None:
        """Ask for a PDF destination and render it in the worker pool."""
        path, _ = QFileDialog.getSaveFileName(
            self, "Export engraved score", "score.pdf", "PDF files (*.pdf)"
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        self._status.setText("Exporting PDF…")
        self._export.setEnabled(False)
        task = _Task(lambda: self._engraver.export_pdf(self._source, path))
        task.signals.succeeded.connect(lambda _result: self._pdf_saved(path))
        task.signals.failed.connect(self._show_error)
        self._queue(task)

    def _pdf_saved(self, path: str) -> None:
        """Confirm that the PDF was written."""
        self._status.setText(f"PDF saved to {path}")
        self._export.setEnabled(True)

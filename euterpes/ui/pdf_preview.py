"""A PDF shown as its pages, one under the other, in a scrollable column."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap, QResizeEvent
from PySide6.QtWidgets import QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget

from euterpes.core.ports import PdfPages

PAGE_LIMIT = 12
"""The most pages drawn: a preview, not a reader; the rest open with the piece's folder."""

PAGE_GAP = 8
"""Pixels between two pages."""


class PdfPreview(QScrollArea):
    """The pages of one PDF at the column's width, drawn again when it is resized."""

    def __init__(self, pages: PdfPages | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pages = pages
        self._path: Path | None = None
        self._width = 0
        self._shown = 0
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._column = QWidget()
        self._layout = QVBoxLayout(self._column)
        self._layout.setSpacing(PAGE_GAP)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self.setWidget(self._column)
        self._redraw = QTimer(self, singleShot=True, interval=150)
        self._redraw.timeout.connect(self._draw)
        self.hide()

    @property
    def page_count(self) -> int:
        """How many pages are drawn now."""
        return self._shown

    def show_pdf(self, path: Path | None) -> None:
        """Show this PDF's pages, or nothing (and hide) for None or a file that cannot be read."""
        self._path = path if self._pages is not None else None
        self._width = 0
        self._draw()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - the name Qt calls
        """Draw the pages again at the new width, once the resizing settles."""
        super().resizeEvent(event)
        if self._path is not None and abs(self._target_width() - self._width) > 4:
            self._redraw.start()

    def _target_width(self) -> int:
        return max(self.viewport().width(), 200)

    def _draw(self) -> None:
        while (item := self._layout.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.deleteLater()  # the old pages' pixels go with them: no growth per piece
        pages = self._render()
        for width, height, rgb in pages:
            image = QImage(rgb, width, height, width * 3, QImage.Format.Format_RGB888).copy()
            image.setDevicePixelRatio(self.devicePixelRatioF())
            label = QLabel()
            label.setPixmap(QPixmap.fromImage(image))
            label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self._layout.addWidget(label)
        self._layout.addStretch(1)
        self._shown = len(pages)
        self.setVisible(bool(pages))

    def _render(self) -> list[tuple[int, int, bytes]]:
        if self._path is None or self._pages is None:
            return []
        self._width = self._target_width()
        pixels = round(self._width * self.devicePixelRatioF())
        try:
            return self._pages.render(self._path, pixels, PAGE_LIMIT)
        except OSError:
            return []

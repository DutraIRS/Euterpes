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

REST_DELAY_MS = 30
"""How long after a PDF's first page the others are drawn: long enough for it to be seen."""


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
        self._rest = QTimer(self, singleShot=True, interval=REST_DELAY_MS)
        self._rest.timeout.connect(self._draw_rest)
        self.hide()

    @property
    def page_count(self) -> int:
        """How many pages are drawn now."""
        return self._shown

    def show_pdf(self, path: Path | None) -> None:
        """Show this PDF's pages, or nothing (and hide) for None or a file that cannot be read.

        The first page comes at once and the others a moment later.
        """
        self._path = path if self._pages is not None else None
        self._width = 0
        self._draw(1)
        if self._shown:
            self._rest.start()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - the name Qt calls
        """Draw the pages again at the new width, once the resizing settles."""
        super().resizeEvent(event)
        if self._path is not None and abs(self._target_width() - self._width) > 4:
            self._redraw.start()

    def _target_width(self) -> int:
        return max(self.viewport().width(), 200)

    def _draw(self, limit: int = PAGE_LIMIT) -> None:
        self._rest.stop()
        self._clear()
        self._width = self._target_width()
        self._add(self._render(limit))
        self._layout.addStretch(1)
        self.setVisible(bool(self._shown))

    def _draw_rest(self) -> None:
        """The pages after the first, at the width the first was drawn."""
        pages = self._render(PAGE_LIMIT)
        if not pages:  # it cannot be read after all
            self._clear()
            self.hide()
            return
        self._add(pages[1:])

    def _clear(self) -> None:
        while (item := self._layout.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.deleteLater()  # the old pages' pixels go with them: no growth per piece
        self._shown = 0

    def _add(self, pages: list[tuple[int, int, bytes]]) -> None:
        """Put pages under those drawn, before the space that keeps them at the top."""
        for width, height, rgb in pages:
            image = QImage(rgb, width, height, width * 3, QImage.Format.Format_RGB888).copy()
            image.setDevicePixelRatio(self.devicePixelRatioF())
            label = QLabel()
            label.setPixmap(QPixmap.fromImage(image))
            label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self._layout.insertWidget(self._shown, label)
            self._shown += 1

    def _render(self, limit: int) -> list[tuple[int, int, bytes]]:
        if self._path is None or self._pages is None:
            return []
        pixels = round(self._width * self.devicePixelRatioF())
        try:
            return self._pages.render(self._path, pixels, limit)
        except OSError:
            return []

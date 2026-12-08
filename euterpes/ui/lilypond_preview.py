"""Print preview: the pages LilyPond engraves, in a scrollable window you can zoom.

When LilyPond's SVG pages carry point-and-click links, a click on the page asks the editor to
go to the place in the text that the nearest link points at. The nearest link is found by where
each link's picture is moved to, which for a note is its head, so the click has to be near the
note rather than on it. Pages are made on a worker thread; the window never waits for LilyPond.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QMouseEvent, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.engraved import Link, nearest_link, text_links
from euterpes.core.ports import Engraver
from euterpes.i18n import _, n_
from euterpes.ui.background import run_in_background
from euterpes.ui.score_painter import image_folders

SOURCE_NAME = "score.ly"
ZOOM_STEP = 1.25
MIN_ZOOM, MAX_ZOOM = 0.2, 5.0
REACH = 0.02
"""How far from a link a click still counts, as a share of the page's width."""


class PageView(QWidget):
    """One engraved page, painted from its SVG."""

    picked = Signal(object)
    """The link that a click found, when there is one near it."""

    def __init__(self, svg: bytes, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.renderer = QSvgRenderer(svg, self)
        self.links = text_links(svg, SOURCE_NAME)
        self._zoom = 1.0
        self._apply_zoom()

    @property
    def natural_size(self) -> QSize:
        """The page at 100 %."""
        return self.renderer.defaultSize()

    def set_zoom(self, zoom: float) -> None:
        """Show the page at ``zoom`` times its natural size."""
        self._zoom = min(max(zoom, MIN_ZOOM), MAX_ZOOM)
        self._apply_zoom()

    def _apply_zoom(self) -> None:
        size = self.natural_size
        self.setFixedSize(
            max(round(size.width() * self._zoom), 1), max(round(size.height() * self._zoom), 1)
        )
        self.update()

    def paintEvent(self, _event: object) -> None:  # noqa: N802 - Qt's name
        """Paint the page on white, whatever the theme."""
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.GlobalColor.white)
        self.renderer.render(painter, QRectF(self.rect()))
        painter.end()

    def pick(self, x: float, y: float) -> Link | None:
        """Find the link near a point of the page, given in the SVG's own units."""
        box = self.renderer.viewBoxF()
        link = nearest_link(self.links, x, y, box.width() * REACH)
        if link is not None:
            self.picked.emit(link)
        return link

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Turn a click into a point of the SVG and look for a link there."""
        box = self.renderer.viewBoxF()
        if self.width() and self.height():
            point = event.position()
            self.pick(
                box.x() + point.x() / self.width() * box.width(),
                box.y() + point.y() / self.height() * box.height(),
            )


class PreviewDialog(QDialog):
    """LilyPond's pages for a score text, in one scrolling column."""

    failed = Signal(object)
    """The :class:`EngravingError`, when LilyPond could not engrave."""

    def __init__(
        self,
        text: str,
        engraver: Engraver,
        go_to: Callable[[int, int], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._go_to = go_to
        self._closed = False
        self.pages: list[PageView] = []
        self._zoom = 1.0
        self.status = QLabel(_("Engraving with LilyPond…"))
        self.column = QVBoxLayout()
        self.column.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.scroll = QScrollArea()
        self.scroll.setLayoutDirection(Qt.LayoutDirection.LeftToRight)  # music reads from the left
        self.setWindowTitle(_("Print preview with LilyPond"))
        self.resize(900, 700)
        holder = QWidget()
        holder.setLayout(self.column)
        self.scroll.setWidget(holder)
        self.scroll.setWidgetResizable(True)
        bar = QHBoxLayout()
        for label, action in (
            (_("Zoom out"), lambda: self.zoom_by(1 / ZOOM_STEP)),
            (_("Zoom in"), lambda: self.zoom_by(ZOOM_STEP)),
            (_("Fit width"), self.fit_width),
        ):
            button = QPushButton(label)
            button.clicked.connect(lambda _checked=False, action=action: action())
            bar.addWidget(button)
        bar.addStretch(1)
        bar.addWidget(self.status)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.scroll, 1)
        folders = tuple(image_folders)
        run_in_background(
            lambda: engraver.engrave(text, "svg", links=True, folders=folders), self._engraved
        )

    def closeEvent(self, event: object) -> None:  # type: ignore[override]  # noqa: N802
        """Ignore LilyPond's answer if it comes after the window is closed."""
        self._closed = True
        super().closeEvent(event)  # type: ignore[arg-type]

    def _engraved(self, result: object) -> None:
        if self._closed:
            return
        if isinstance(result, Exception):
            self.status.setText(_("LilyPond could not engrave this score."))
            self.failed.emit(result)
            return
        pages: tuple[bytes, ...] = result  # type: ignore[assignment]
        for payload in pages:
            page = PageView(payload)
            page.picked.connect(self._jump)
            self.column.addWidget(page)
            self.pages.append(page)
        self.fit_width()
        clickable = any(page.links for page in self.pages)
        note = _("Click near a note to find it in the text.") if clickable else ""
        count = n_("{count} page.", "{count} pages.", len(pages)).format(count=len(pages))
        self.status.setText(count + " " + note)

    def _jump(self, link: Link) -> None:
        self._go_to(link.line, link.column)

    def zoom_by(self, factor: float) -> None:
        """Make every page larger or smaller."""
        self._zoom = min(max(self._zoom * factor, MIN_ZOOM), MAX_ZOOM)
        for page in self.pages:
            page.set_zoom(self._zoom)

    def fit_width(self) -> None:
        """Make the pages as wide as the window."""
        if not self.pages:
            return
        available = max(self.scroll.viewport().width() - 30, 100)
        width = max(page.natural_size.width() for page in self.pages) or 1
        self._zoom = min(max(available / width, MIN_ZOOM), MAX_ZOOM)
        for page in self.pages:
            page.set_zoom(self._zoom)

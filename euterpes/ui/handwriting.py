"""Turning freehand writing into a text annotation: picture it, have it read, check the words."""

from __future__ import annotations

import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QInputDialog, QWidget

from euterpes.core.annotations import Annotation, tightened, written_lines
from euterpes.i18n import _, explained
from euterpes.ui.background import run_in_background

if TYPE_CHECKING:
    from euterpes.core.ports import HandwritingReader
    from euterpes.services.session import Session
    from euterpes.ui.score_annotations import ScoreAnnotations

_LINE_PIXELS = 64
"""How tall a line of writing is pictured for the reader."""
_MARGIN = 16
"""The white round it, in pixels."""
_LONGEST = 2400
"""The widest picture made of a line."""


def picture(strokes: Sequence[Annotation]) -> QImage:
    """One line of writing, black on white, as the reader reads print."""
    strokes = tightened(strokes)
    points = [point for stroke in strokes for point in stroke.points]
    left, top = min(x for x, _y in points), min(y for _x, y in points)
    width = max(x for x, _y in points) - left
    height = max(y for _x, y in points) - top
    scale = min(_LINE_PIXELS / max(height, 1.0), (_LONGEST - 2 * _MARGIN) / max(width, 1.0))
    image = QImage(
        round(width * scale) + 2 * _MARGIN,
        round(height * scale) + 2 * _MARGIN,
        QImage.Format.Format_RGB888,
    )
    image.fill(QColor("white"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    for stroke in strokes:
        pen = QPen(QColor("black"), max(stroke.width * scale, 3.0))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        place = [
            QPointF((x - left) * scale + _MARGIN, (y - top) * scale + _MARGIN)
            for x, y in stroke.points
        ]
        path = QPainterPath(place[0])
        for point in place[1:] or place:  # a lone point is a dot
            path.lineTo(point)
        painter.drawPath(path)
    painter.end()
    return image


class Handwriting:
    """What *To text* does in the window."""

    def __init__(
        self,
        window: QWidget,
        view: ScoreAnnotations,
        session: Session,
        reader: HandwritingReader | None,
        say: Callable[[str], None],
    ) -> None:
        self._window = window
        self._view = view
        self._session = session
        self._reader = reader
        self._say = say
        view.handwriting_requested.connect(self.to_text)

    def to_text(self, strokes: list[Annotation]) -> None:
        """Read the writing in ``strokes`` and offer its words to put in their place."""
        if not strokes:
            self._say(_("Write something with the pen first"))
            return
        reader = self._reader
        if reader is None or not reader.available():
            self._say(_("The handwriting reader is not installed"))
            return
        folder = tempfile.TemporaryDirectory(prefix="euterpes-ink-")
        lines = []
        for number, line in enumerate(written_lines(strokes)):
            lines.append(Path(folder.name) / f"line{number}.png")
            picture(line).save(str(lines[-1]))
        serial = self._session.serial
        self._say(_("Reading the handwriting…"))

        def done(result: object) -> None:
            folder.cleanup()
            if self._session.serial != serial:  # another score was opened meanwhile
                return
            if isinstance(result, Exception):
                self._say(explained(result))
            elif not result:
                self._say(_("No words could be read there"))
            else:
                self._confirm(strokes, str(result))

        run_in_background(lambda: reader.read(lines), done)

    def _confirm(self, strokes: list[Annotation], read: str) -> None:
        """Show what was read, to correct; the strokes stay unless it is accepted."""
        text, accepted = QInputDialog.getMultiLineText(
            self._window, _("Turn into text"), _("Check what was read, and correct it:"), read
        )
        if accepted and text.strip():
            self._view.replace_with_text(strokes, text)

"""Annotation state, hit testing and interaction for a score view."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from euterpes.core.annotations import (
    Annotation,
    anchored,
    height_on_page,
    positioned,
    written_together,
)
from euterpes.core.engraving import Layout
from euterpes.ui import annotation_painter, score_panes, theme
from euterpes.ui.score_panes import Pane

WORDS_CLEARANCE = 2.0
"""How far above the first staff's top line imported words end, in staff spaces."""

WORDS_GAP = 0.5
"""The room between two imported text blocks, in staff spaces."""


class ScoreAnnotations(QWidget):
    """Own the annotations layered over a score view."""

    annotations_changed = Signal(list)
    annotation_text_requested = Signal(object)
    annotation_mode_changed = Signal(object)
    handwriting_requested = Signal(list)
    """The strokes of the writing clicked with *To text*, where they show."""

    _layout: Layout | None
    _panes: tuple[Pane, ...]
    _zoom: float

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._annotations: list[Annotation] = []
        self._annotation_mode: str | None = None
        self._annotation_points: list[tuple[float, float]] = []
        self._annotation_pane = 0
        self._annotation_drag: tuple[int, tuple[float, float], Annotation] | None = None
        self._annotation_selected: int | None = None
        self._pen_colour = "#202020"
        self._pen_width = 0.2
        self._pen_opacity = 1.0

    def set_annotations(self, annotations: list[Annotation]) -> None:
        """Show the session's annotations over the score."""
        self._annotations = list(annotations)
        self._annotation_selected = None
        self.update()

    def set_annotation_mode(self, mode: str | None) -> None:
        """Arm freehand, text, selection or reading mode, or disarm annotations."""
        if mode not in (None, "ink", "text", "latex", "select", "read"):
            raise ValueError(f"unknown annotation mode: {mode!r}")
        self._annotation_mode = mode
        self._annotation_points = []
        self._annotation_drag = None
        self._annotation_selected = None
        self.update()
        self.annotation_mode_changed.emit(mode)

    def set_annotation_pen(self, colour: str, width: float, opacity: float) -> None:
        """Set the colour, staff-space width and opacity for new freehand strokes."""
        self._pen_colour, self._pen_width, self._pen_opacity = colour, width, opacity

    def add_text_annotation(
        self,
        point: tuple[float, float],
        text: str,
        pane: int = 0,
        kind: str = "text",
        image: str = "",
    ) -> None:
        """Add a text annotation after its words have been entered."""
        if not text.strip():
            return
        number = max((item.number for item in self._annotations), default=-1) + 1
        item = self._tied(Annotation(number, kind, (point,), text, pane, image))
        self._annotations.append(item)
        self._annotation_selected = number
        self.annotations_changed.emit(list(self._annotations))
        self.update()

    def add_words_above_music(self, words: Sequence[str]) -> None:
        """Set sentences found on an imported page as text blocks over the first line of music.

        They stand as the page had them, from the left of the line, the first on top and the
        last just clear of the highest note; each is an ordinary text annotation, moved,
        edited or deleted like one the user wrote.
        """
        layout = self._layout
        system = next((s for s in layout.systems if s.staff_tops), None) if layout else None
        if system is None or not words:
            return
        right = self.annotation_right()
        bottom = min(system.top, system.staff_tops[0] - WORDS_CLEARANCE)
        for text in reversed(words):
            probe = Annotation(0, "text", ((system.left, 0.0),), text)
            bottom -= annotation_painter.text_height(probe, right)
            self.add_text_annotation((system.left, bottom), text)
            bottom -= WORDS_GAP
        self._annotation_selected = None
        self.update()

    def edit_text_annotation(self, number: int, text: str, image: str = "") -> None:
        """Replace or remove a selected text annotation."""
        if not text.strip():
            self._annotations = [item for item in self._annotations if item.number != number]
        else:
            self._annotations = [
                replace(item, text=text, image=image) if item.number == number else item
                for item in self._annotations
            ]
        self.annotations_changed.emit(list(self._annotations))
        self.update()

    def replace_with_text(self, strokes: Sequence[Annotation], text: str) -> None:
        """Put words where freehand strokes were: one change, so one Undo brings them back."""
        numbers = {item.number for item in strokes}
        points = [point for item in strokes for point in item.points]
        corner = (min(x for x, _y in points), min(y for _x, y in points))
        self._annotations = [item for item in self._annotations if item.number not in numbers]
        self.add_text_annotation(corner, text, strokes[0].pane)

    def _ask_to_read(self, number: int) -> None:
        """Ask for the writing that holds stroke ``number`` to be read."""
        shown = [self._as_shown(item) for item in self._annotations if item.points]
        strokes = written_together(shown, number)
        if strokes:
            self.handwriting_requested.emit(strokes)

    def _paint_annotations(self, painter: QPainter, pane_number: int) -> None:
        """Paint annotations in the same pane transform as the music."""
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for item in self._annotations:
            if not item.points:
                continue
            assert self._layout is not None
            item = positioned(item, self._layout)
            if self._annotation_pane_for(item) != pane_number:
                continue
            selected = item.number == self._annotation_selected
            colour = QColor(theme.score_theme().accent if selected else theme.score_theme().ink)
            annotation_painter.paint(
                painter, item, self._zoom, colour, selected=selected, right=self.annotation_right()
            )
        if (
            self._annotation_mode == "ink"
            and self._annotation_points
            and pane_number == self._annotation_pane
        ):
            preview = Annotation(
                -1,
                "ink",
                tuple(self._annotation_points),
                colour=self._pen_colour,
                width=self._pen_width,
                opacity=self._pen_opacity,
            )
            annotation_painter.paint(painter, preview, self._zoom, QColor(self._pen_colour))
        painter.restore()

    def _annotation_at(self, point: QPointF) -> int | None:
        """Find the annotation nearest a view point."""
        pane = score_panes.pane_at(self._panes, point)
        if pane is None or self._to_layout(point) is None:
            return None
        pane_number = self._panes.index(pane)
        x, y = pane.to_layout(point, self._zoom)  # a mark may be anywhere on its sheet
        for item in reversed(self._annotations):
            assert self._layout is not None
            item = positioned(item, self._layout)
            if self._annotation_pane_for(item) != pane_number:
                continue
            where = QPointF(x * self._zoom, y * self._zoom)
            if annotation_painter.contains(item, where, self._zoom, self.annotation_right()):
                return item.number
        return None

    def annotation_right(self) -> float | None:
        """The page's right edge in layout coordinates, for wrapping text annotations."""
        if self._panes and (sheet := self._panes[0].sheet) is not None:
            return (sheet.right() - self._panes[0].dx) / self._zoom
        return self._layout.width if self._layout is not None else None

    def _annotation_pane_for(self, item: Annotation) -> int:
        """The pane a mark is drawn in: its note's sheet, or else the sheet it was made on."""
        if len(self._panes) <= 1:
            return 0
        if self._layout is None or item.anchor not in self._layout.boxes:
            return min(max(item.pane, 0), len(self._panes) - 1)
        y = height_on_page(item, self._layout)
        return min(
            range(len(self._panes)),
            key=lambda index: max(self._panes[index].top - y, y - self._panes[index].bottom, 0),
        )

    def _tied(self, item: Annotation) -> Annotation:
        """Tie a mark to the nearest note of the sheet it is on, so that it follows it."""
        if self._layout is None:
            return item
        if len(self._panes) <= 1:
            return anchored(item, self._layout)
        pane = self._panes[item.pane]
        return anchored(item, self._layout, (pane.top, pane.bottom))

    def _as_shown(self, item: Annotation) -> Annotation:
        """A mark where it shows now: its points moved with its note, and the sheet it is on."""
        if self._layout is None:
            return item
        return replace(positioned(item, self._layout), pane=self._annotation_pane_for(item))

    def _annotation_place(self, point: QPointF) -> tuple[tuple[float, float], int] | None:
        """Return the layout coordinates and pane under a view point."""
        pane = score_panes.pane_at(self._panes, point)
        if pane is None or self._to_layout(point) is None:
            return None
        if pane.sheet is not None and not pane.sheet.contains(point):
            return None
        return pane.to_layout(point, self._zoom), self._panes.index(pane)

    def _press_annotation(self, point: QPointF) -> bool:
        """Handle a press while an annotation tool is active."""
        if self._annotation_mode is None:
            return False
        place = self._annotation_place(point)
        if place is None:
            return True
        where, pane = place
        if self._annotation_mode == "ink":
            self._annotation_points = [where]
            self._annotation_pane = pane
        elif self._annotation_mode in ("text", "latex"):
            self.annotation_text_requested.emit((where, pane, self._annotation_mode))
        elif self._annotation_mode == "read":
            number = self._annotation_at(point)
            if number is not None:
                self._ask_to_read(number)
        else:
            number = self._annotation_at(point)
            self._annotation_selected = number
            item = next((item for item in self._annotations if item.number == number), None)
            self._annotation_drag = (
                (number, where, self._as_shown(item)) if item is not None else None
            )
            self.update()
        return True

    def _annotation_double_clicked(self, point: QPointF) -> bool:
        """Ask to edit text or LaTeX under a double-click."""
        if self._annotation_mode != "select":
            return False
        number = self._annotation_at(point)
        item = next((item for item in self._annotations if item.number == number), None)
        if item is None or item.kind not in ("text", "latex"):
            return False
        place = self._annotation_place(point)
        if place is not None:
            self.annotation_text_requested.emit(
                (place[0], place[1], item.kind, item.number, item.text)
            )
        return True

    def _move_annotation(self, point: QPointF, buttons: Qt.MouseButton) -> bool:
        """Continue a freehand stroke or move the selected annotation."""
        if self._annotation_mode == "ink" and self._annotation_points:
            place = self._annotation_place(point)
            if place is not None and place[1] == self._annotation_pane:
                self._annotation_points.append(place[0])
                self.update()
            return True
        if self._annotation_drag is not None and buttons & Qt.MouseButton.LeftButton:
            place = self._annotation_place(point)
            if place is not None:
                number, start, original = self._annotation_drag
                dx, dy = place[0][0] - start[0], place[0][1] - start[1]
                moved = replace(  # on the sheet under the pointer; tied to a note when let go
                    original,
                    points=tuple((x + dx, y + dy) for x, y in original.points),
                    pane=place[1],
                    anchor=None,
                    origin=(0.0, 0.0),
                )
                self._annotations = [
                    moved if item.number == number else item for item in self._annotations
                ]
                self.update()
            return True
        return False

    def _release_annotation(self) -> bool:
        """Commit a stroke or a moved annotation when the mouse is released."""
        if self._annotation_mode == "ink" and self._annotation_points:
            number = max((item.number for item in self._annotations), default=-1) + 1
            item = Annotation(
                number,
                "ink",
                tuple(self._annotation_points),
                pane=self._annotation_pane,
                colour=self._pen_colour,
                width=self._pen_width,
                opacity=self._pen_opacity,
            )
            self._annotations.append(self._tied(item))
            self.annotations_changed.emit(list(self._annotations))
            self._annotation_points = []
            self.update()
            return True
        if self._annotation_drag is not None:
            number = self._annotation_drag[0]
            if self._layout is not None:
                self._annotations = [
                    self._tied(self._as_shown(item)) if item.number == number else item
                    for item in self._annotations
                ]
            self.annotations_changed.emit(list(self._annotations))
            self._annotation_drag = None
            return True
        return False

    def _delete_selected_annotation(self) -> bool:
        """Delete the selected annotation and report whether there was one."""
        if self._annotation_mode != "select" or self._annotation_selected is None:
            return False
        self._annotations = [
            item for item in self._annotations if item.number != self._annotation_selected
        ]
        self._annotation_selected = None
        self.annotations_changed.emit(list(self._annotations))
        self.update()
        return True

    def _to_layout(self, point: QPointF) -> tuple[float, float] | None:
        """Convert a view point to layout coordinates."""
        raise NotImplementedError

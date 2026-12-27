"""Annotation tools and their rendered exports."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QColorDialog, QInputDialog, QStyle, QStyleOptionSpinBox, QToolButton

from euterpes import settings
from euterpes.core.annotations import Annotation, positioned
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.annotation_latex import render_latex
from euterpes.ui.annotation_painter import bounds, contains, paint
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

BOOK = (
    "\\new PianoStaff <<\n"
    "  \\new Staff \\relative c'' { " + "c4 d e f | g f e d | " * 80 + "}\n"
    "  \\new Staff \\fixed c { \\clef bass " + "c2 g | e2 g | " * 80 + "}\n"
    ">>\n"
)
"""A piano piece long enough for more than two sheets of A4."""


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown.close()


def _button(window, label):
    return next(button for button, _glyph in window.ribbon.buttons if button.text() == label)


def test_pen_arrows_step_by_a_tenth_and_ten_percent(window, qt):
    window._toolbar.tabs.setCurrentIndex(0)
    qt.processEvents()
    width, opacity = window.ribbon.pen_width, window.ribbon.pen_opacity
    window.arm_annotation("ink")
    assert width.value() == pytest.approx(0.2)
    assert width.decimals() == 1
    assert window._view._pen_width == pytest.approx(0.2)
    width.setValue(0.5)
    opacity.setValue(50)
    for control, expected in ((width, 0.6), (opacity, 60)):
        option = QStyleOptionSpinBox()
        control.initStyleOption(option)
        up = control.style().subControlRect(
            QStyle.ComplexControl.CC_SpinBox, option, QStyle.SubControl.SC_SpinBoxUp, control
        )
        QTest.mouseClick(control, Qt.MouseButton.LeftButton, pos=up.center())
        assert control.value() == pytest.approx(expected)
        down = control.style().subControlRect(
            QStyle.ComplexControl.CC_SpinBox, option, QStyle.SubControl.SC_SpinBoxDown, control
        )
        QTest.mouseClick(control, Qt.MouseButton.LeftButton, pos=down.center())
        assert control.value() == pytest.approx(expected - (0.1 if control is width else 10))


@pytest.mark.parametrize(("chosen", "border"), [("#ffffff", "#000000"), ("#000000", "#ffffff")])
def test_pen_colour_swatch_has_a_contrasting_border(window, qt, monkeypatch, chosen, border):
    monkeypatch.setattr(QColorDialog, "getColor", lambda *_args: QColor(chosen))
    group = next(g for g in window._toolbar.page(0).groups if g.caption.text() == "Annotations")
    colour = next(b for b in group.findChildren(QToolButton) if b.text() == "Pen colour")
    window.arm_annotation("ink")
    QTest.mouseClick(colour, Qt.MouseButton.LeftButton)
    image = colour.icon().pixmap(colour.iconSize()).toImage()
    assert image.pixelColor(0, 8) == QColor(border)
    assert image.pixelColor(8, 8) == QColor(chosen)


def test_scribble_does_not_fill_the_area_inside_a_stroke(qt):
    image = QImage(220, 220, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    painter = QPainter(image)
    painter.setBrush(QColor("black"))
    paint(
        painter,
        Annotation(0, "ink", ((2, 2), (18, 2), (18, 18), (2, 18), (2, 2))),
        10,
        QColor("black"),
    )
    painter.end()
    assert image.pixelColor(100, 100) == QColor("white")
    assert image.pixelColor(100, 20).value() < 100


def test_freehand_button_arms_the_working_annotation_tool(window, qt, monkeypatch, tmp_path):
    window._toolbar.tabs.setCurrentIndex(0)
    qt.processEvents()
    monkeypatch.setattr(QColorDialog, "getColor", lambda *_args: QColor("#e02040"))
    group = next(g for g in window._toolbar.page(0).groups if g.caption.text() == "Annotations")
    colour = next(b for b in group.findChildren(QToolButton) if b.text() == "Pen colour")
    button = _button(window, "Freehand")
    assert button.isEnabled()
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    QTest.mouseClick(colour, Qt.MouseButton.LeftButton)
    window.ribbon.pen_width.setValue(0.8)
    window.ribbon.pen_opacity.setValue(40)
    assert window._view._annotation_mode == "ink"
    assert button.isChecked()
    QTest.mousePress(window._view, Qt.MouseButton.LeftButton, pos=QPoint(150, 100))
    QTest.mouseMove(window._view, QPoint(190, 110))
    QTest.mouseRelease(window._view, Qt.MouseButton.LeftButton, pos=QPoint(190, 110))
    item = window._session.annotations[0]
    assert (item.kind, item.colour, item.width, item.opacity) == ("ink", "#e02040", 0.8, 0.4)
    score = tmp_path / "score.ly"
    window._session.save(score)
    loaded = Session()
    loaded.open(score)
    assert loaded.annotations == [item]
    QTest.mouseClick(window._view, Qt.MouseButton.RightButton, pos=QPoint(150, 100))
    assert not button.isChecked()


def test_pen_controls_are_shown_only_for_freehand(window, qt):
    group = next(g for g in window._toolbar.page(0).groups if g.caption.text() == "Annotations")
    colour = next(b for b in group.findChildren(QToolButton) if b.text() == "Pen colour")
    controls = (colour, window.ribbon.pen_width, window.ribbon.pen_opacity)
    assert not any(control.isVisible() for control in controls)
    for mode in ("ink", "text", "ink", "latex", "ink", "select", "ink", "ink"):
        window.arm_annotation(mode)
        qt.processEvents()
        shown = window._view._annotation_mode == "ink"
        assert all(control.isVisible() == shown for control in controls)


def test_pen_colour_width_and_opacity_are_rendered(qt):
    image = QImage(220, 220, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    painter = QPainter(image)
    item = Annotation(0, "ink", ((2, 10), (18, 10)), colour="#ff0000", width=1.0, opacity=0.5)
    paint(painter, item, 10, QColor("black"))
    painter.end()
    centre = image.pixelColor(100, 100)
    assert centre.red() == 255 and 120 <= centre.green() <= 135
    assert image.pixelColor(100, 96).green() < 150
    assert image.pixelColor(100, 92) == QColor("white")


def test_a_pen_click_makes_a_selectable_dot(window):
    view = window._view
    window.arm_annotation("ink")
    point = QPoint(200, 150)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=point)
    assert len(window._session.annotations[0].points) == 1
    window.arm_annotation("select")
    assert view._annotation_at(point) == 0


def test_double_clicking_annotation_outside_sheet_does_not_reach_score(window, monkeypatch):
    view = window._view
    view.set_annotations([Annotation(0, "text", ((1, 1),), "Words")])
    view.set_annotation_mode("select")
    monkeypatch.setattr(view, "_annotation_at", lambda _point: 0)
    monkeypatch.setattr(view, "_annotation_place", lambda _point: None)

    assert view._annotation_double_clicked(QPointF(1, 1))


def test_scribble_and_multiline_text_can_be_placed_moved_and_deleted(window, qt, monkeypatch):
    view = window._view
    window._toolbar.tabs.setCurrentIndex(0)
    qt.processEvents()
    QTest.mouseClick(_button(window, "Freehand"), Qt.MouseButton.LeftButton)
    start = QPoint(150, 100)
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(view, start + QPoint(40, 10))
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=start + QPoint(40, 10))
    assert len(window._session.annotations) == 1
    assert window._session.annotations[0].kind == "ink"

    monkeypatch.setattr(QInputDialog, "getMultiLineText", lambda *_args: ("first\nsecond", True))
    QTest.mouseClick(_button(window, "Text block"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=QPoint(240, 100))
    assert window._session.annotations[1].text == "first\nsecond"
    assert window._session.dirty

    QTest.mouseClick(_button(window, "Move annot."), Qt.MouseButton.LeftButton)
    original = window._session.annotations[0].points[0]
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(170, 105))
    QTest.mouseMove(view, QPoint(190, 125))
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=QPoint(190, 125))
    assert window._session.annotations[0].points[0][0] > original[0]
    QTest.keyClick(view, Qt.Key.Key_Delete)
    assert [item.kind for item in window._session.annotations] == ["text"]
    QTest.mouseClick(view, Qt.MouseButton.RightButton, pos=QPoint(100, 100))
    assert view._annotation_mode is None


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="pdflatex not installed")
def test_latex_block_renders_and_is_saved(window, monkeypatch, tmp_path):
    text = r"Hello \textbf{bold} and $x^2$"
    monkeypatch.setattr(QInputDialog, "getMultiLineText", lambda *_args: (text, True))
    window.arm_annotation("latex")
    QTest.mouseClick(window._view, Qt.MouseButton.LeftButton, pos=QPoint(200, 100))
    item = window._session.annotations[0]
    assert item.kind == "latex" and item.text == text and item.image
    path = tmp_path / "score.ly"
    window._session.save(path)
    loaded = Session()
    loaded.open(path)
    assert loaded.annotations == [item]
    original_which = shutil.which
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    window.files.exports.write("svg", tmp_path / "latex.svg")
    assert "<image" in (tmp_path / "latex.svg").read_text(encoding="utf-8")
    monkeypatch.setattr(shutil, "which", original_which)
    with pytest.raises(ValueError, match="LaTeX could not render"):
        render_latex(r"\unknowncommand")
    window.arm_annotation("ink")
    QTest.mousePress(window._view, Qt.MouseButton.LeftButton, pos=QPoint(200, 160))
    QTest.mouseMove(window._view, QPoint(240, 150))
    QTest.mouseMove(window._view, QPoint(280, 160))
    QTest.mouseRelease(window._view, Qt.MouseButton.LeftButton, pos=QPoint(280, 160))
    monkeypatch.setattr(QInputDialog, "getMultiLineText", lambda *_args: ("Practice slowly", True))
    window.arm_annotation("text")
    QTest.mouseClick(window._view, Qt.MouseButton.LeftButton, pos=QPoint(200, 200))
    window.files.exports.write("png", tmp_path / "annotation-demo.png")
    assert len(window._session.annotations) == 3


def test_visual_exports_include_annotations(window, qt, tmp_path):
    view = window._view
    view.set_annotations(
        [
            Annotation(0, "ink", ((10, 4), (20, 4)), colour="#ff0000", width=0.6, opacity=0.5),
            Annotation(1, "text", ((10, 6),), "annotated"),
        ]
    )
    window._session.annotations = list(view._annotations)
    qt.processEvents()
    current = window.files.exported()
    for kind in ("png", "jpg", "svg", "pdf"):
        path = tmp_path / f"annotated.{kind}"
        plain = tmp_path / f"plain.{kind}"
        window.files.exports.write(kind, path, current)
        window.files.exports.write(kind, plain, replace(current, annotations=()))
        assert path.stat().st_size > 0
        if kind in ("png", "jpg"):
            annotated = QImage(str(path)).convertToFormat(QImage.Format.Format_RGB32)
            unannotated = QImage(str(plain)).convertToFormat(QImage.Format.Format_RGB32)
            assert annotated.size() == unannotated.size()
            assert bytes(annotated.bits()) != bytes(unannotated.bits())
        if kind == "pdf":
            with pdfium.PdfDocument(path) as annotated, pdfium.PdfDocument(plain) as unannotated:
                first = annotated[0].render(scale=0.5).to_numpy().copy()
                second = unannotated[0].render(scale=0.5).to_numpy().copy()
                assert np.count_nonzero(first != second) > 50
                assert np.count_nonzero(first.max(axis=2) - first.min(axis=2) > 40) > 10
    svg = (tmp_path / "annotated.svg").read_text(encoding="utf-8")
    assert "annotated" in svg
    image = QImage(str(tmp_path / "annotated.png"))
    assert not image.isNull()
    pixels = [image.pixelColor(x, 80).green() for x in range(220, 380)]
    assert np.mean(pixels) < 200
    colour = image.pixelColor(300, 80)
    assert colour.red() >= 250 and 120 <= colour.green() <= 135


def test_text_wraps_long_words_and_preserves_blank_lines_at_any_zoom(qt):
    item = Annotation(0, "text", ((2, 3),), "longword" * 8 + "\n\nlast line")
    one_line = replace(item, text="last line")
    small = bounds(item, 10, 12)
    large = bounds(item, 20, 12)
    assert small.right() <= 120
    assert small.height() > bounds(one_line, 10, 12).height() * 3
    assert large.width() == pytest.approx(small.width() * 2)
    assert large.height() == pytest.approx(small.height() * 2)
    without_blank = bounds(replace(item, text=item.text.replace("\n\n", "\n")), 10, 12)
    assert small.height() - without_blank.height() == pytest.approx(
        bounds(one_line, 10, 12).height()
    )
    assert contains(item, QPointF(25, small.bottom() - 3), 10, 12)
    moved = replace(item, points=((6, 3),))
    assert bounds(moved, 10, 12).height() > small.height()


def test_a_text_is_laid_out_once_for_each_wrap_and_again_when_it_changes(qt):
    from euterpes.ui import annotation_painter

    annotation_painter._laid_out.cache_clear()
    item = Annotation(0, "text", ((2, 3),), "a few words to wrap")
    for zoom in (8, 10, 20):  # painting and pointing at it, at any zoom
        bounds(item, zoom, 12)
        contains(item, QPointF(25, 35), zoom, 12)
    assert annotation_painter._laid_out.cache_info().misses == 1
    taller = bounds(replace(item, text=item.text + "\nand more"), 10, 12)
    assert taller.height() > bounds(item, 10, 12).height()  # a new text is laid out afresh
    assert annotation_painter._laid_out.cache_info().misses == 2


def test_text_near_page_edge_does_not_paint_past_it(qt):
    item = Annotation(0, "text", ((9.9, 1),), "wide")
    image = QImage(140, 200, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    painter = QPainter(image)
    paint(painter, item, 10, QColor("black"), right=10)
    painter.end()
    assert bounds(item, 10, 10).right() <= 100
    assert all(
        image.pixelColor(x, y) == QColor("white")
        for x in range(100, 140)
        for y in range(image.height())
    )
    assert not contains(replace(item, points=((10, 1),)), QPointF(100, 10), 10, 10)


def test_wrapped_text_exports_stay_within_the_page_edge(window, qt, tmp_path, monkeypatch):
    view = window._view
    right = view.annotation_right()
    assert right is not None
    item = Annotation(0, "text", ((right - 12, 4),), "Wrapping words " * 12)
    view.set_annotations([item])
    window._session.annotations = [item]
    current = window.files.exported()
    assert current.annotation_right == pytest.approx(right)
    for kind in ("png", "jpg", "svg", "pdf"):
        path = tmp_path / f"wrapped.{kind}"
        plain = tmp_path / f"plain.{kind}"
        window.files.exports.write(kind, path, current)
        with monkeypatch.context() as patch:
            patch.setattr("euterpes.ui.annotation_painter.paint", lambda *_args, **_kwargs: None)
            window.files.exports.write(kind, plain, current)
        assert path.stat().st_size > 0
        if kind in ("png", "jpg"):
            assert current.layout is not None
            assert QImage(str(path)).width() <= round(max(current.layout.width, right) * 20) + 1
        elif kind == "svg":
            assert (tmp_path / "wrapped.svg").read_text(encoding="utf-8").count("Wrapping") >= 2
        else:
            with pdfium.PdfDocument(path) as document, pdfium.PdfDocument(plain) as baseline:
                rendered = document[0].render(scale=0.5).to_numpy().copy()
                unannotated = baseline[0].render(scale=0.5).to_numpy().copy()
                assert np.count_nonzero(rendered != unannotated) > 50


def test_annotation_follows_its_anchor_when_the_layout_changes(window, qt):
    view = window._view
    view.add_text_annotation((15, 15), "here")
    item = window._session.annotations[0]
    assert item.anchor is not None
    old_box = view.layout.boxes[item.anchor]
    old = positioned(item, view.layout).points[0]
    window.resize(800, 700)
    qt.processEvents()
    new_box = view.layout.boxes[item.anchor]
    new = positioned(item, view.layout).points[0]
    assert new[0] - old[0] == pytest.approx(
        (new_box.left + new_box.right - old_box.left - old_box.right) / 2
    )
    assert new[1] - old[1] == pytest.approx(
        (new_box.top + new_box.bottom - old_box.top - old_box.bottom) / 2
    )


def test_missing_latex_is_reported(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    monkeypatch.setattr("euterpes.ui.latex_compiler.own_tectonic", lambda: Path("/nonexistent/t"))
    with pytest.raises(ValueError, match="LaTeX program"):
        render_latex("text")


def test_a_scribble_leaves_view_for_edit_and_undo_and_redo_take_it(window, qt):
    from euterpes.core.selection import ScoreState

    assert window.score_state is ScoreState.READ
    window.arm_annotation("ink")
    assert window.score_state is ScoreState.EDIT
    assert window._view._annotation_mode == "ink"
    QTest.mousePress(window._view, Qt.MouseButton.LeftButton, pos=QPoint(150, 100))
    QTest.mouseMove(window._view, QPoint(190, 110))
    QTest.mouseRelease(window._view, Qt.MouseButton.LeftButton, pos=QPoint(190, 110))
    assert len(window._session.annotations) == 1
    window._editor.undo()
    assert window._session.annotations == []
    window._editor.redo()
    assert len(window._session.annotations) == 1


@pytest.fixture
def sheets(qt, request):
    """A long piece on sheets of A4, one or two to a row as asked."""
    settings.put(settings.SCORE_PAPER, "A4")
    settings.put(settings.SCORE_PAGE_MODE, True)
    settings.put(settings.TEXT_PANEL, False)
    shown = MainWindow(Session(BOOK), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1300, 800)
    shown.show()
    shown._view.set_zoom(5.0)
    shown._view.set_pages_together(getattr(request, "param", 1))
    qt.processEvents()
    assert len(shown._view._panes) >= 2
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _foot(view, number):
    """A point in the blank at the foot of a sheet."""
    sheet = view._panes[number].sheet
    return QPoint(round(sheet.center().x()), round(sheet.bottom() - 12))


def _click(view, place):
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=place)
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=place)


@pytest.mark.parametrize("sheets", [1, 2], indirect=True)
@pytest.mark.parametrize("mode", ["ink", "text"])
def test_a_mark_in_the_blank_of_a_sheet_stays_on_that_sheet(sheets, monkeypatch, mode):
    """The foot of a sheet is room to write in: its marks must not show on the next one."""
    view = sheets._view
    monkeypatch.setattr(QInputDialog, "getMultiLineText", lambda *_args: ("here", True))
    sheets.arm_annotation(mode)
    for number in (0, 1):
        sheet = view._panes[number].sheet
        for place in (
            _foot(view, number),
            QPoint(round(sheet.center().x()), round(sheet.top() + 4)),
        ):
            before = len(sheets._session.annotations)
            _click(view, place)
            assert len(sheets._session.annotations) == before + 1, (number, place)
            item = positioned(sheets._session.annotations[-1], view.layout)
            assert view._annotation_pane_for(item) == number, (number, place)
            assert view._annotation_at(QPointF(place) + QPointF(1, 1)) == item.number


def test_a_mark_dragged_to_another_sheet_shows_where_it_is_dropped(sheets):
    view = sheets._view
    sheets.arm_annotation("ink")
    _click(view, _foot(view, 0))
    sheets.arm_annotation("select")
    target = _foot(view, 1)
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=_foot(view, 0))
    QTest.mouseMove(view, target)
    assert view._annotation_at(QPointF(target)) == 0  # shown there while it is dragged
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=target)
    assert view._annotation_at(QPointF(target)) == 0
    assert view._annotation_at(QPointF(_foot(view, 0))) is None


def test_the_pdf_has_a_mark_on_the_page_it_was_made_on(sheets, tmp_path):
    view = sheets._view
    sheets.ribbon.pen_width.setValue(2.0)
    sheets.arm_annotation("ink")
    _click(view, _foot(view, 0))
    current = sheets.files.exported()
    marked, plain = tmp_path / "marked.pdf", tmp_path / "plain.pdf"
    sheets.files.exports.write("pdf", marked, current)
    sheets.files.exports.write("pdf", plain, replace(current, annotations=()))
    with pdfium.PdfDocument(marked) as one, pdfium.PdfDocument(plain) as other:
        changed = [
            bool(
                np.any(
                    one[page].render(scale=0.5).to_numpy()
                    != other[page].render(scale=0.5).to_numpy()
                )
            )
            for page in range(len(one))
        ]
    assert changed == [True] + [False] * (len(changed) - 1)


def test_a_note_value_clicked_in_the_foot_of_a_sheet_writes_nothing_on_the_next(sheets):
    view = sheets._view
    sheets._staff_editor.tool("value 2")
    before = sheets._editor.toPlainText()
    _click(view, _foot(view, 0))
    assert sheets._editor.toPlainText() == before


def _scribble(window, top):
    window.arm_annotation("ink")
    if window._view._annotation_mode != "ink":  # pressing the armed tool again put it away
        window.arm_annotation("ink")
    QTest.mousePress(window._view, Qt.MouseButton.LeftButton, pos=QPoint(150, top))
    QTest.mouseMove(window._view, QPoint(190, top + 10))
    QTest.mouseRelease(window._view, Qt.MouseButton.LeftButton, pos=QPoint(190, top + 10))


def test_undo_never_brings_back_the_scribbles_of_another_unsaved_score(window, qt):
    _scribble(window, 100)
    _scribble(window, 140)
    assert len(window._session.annotations) == 2
    window.files.new_file()  # another score with no file, as the one before had none
    qt.processEvents()
    _scribble(window, 100)
    assert len(window._session.annotations) == 1
    window._editor.undo()
    window._editor.undo()
    assert window._session.annotations == []


def _state(window) -> tuple[str, int]:
    typed = window._editor.toPlainText().partition("\\version")[0]
    return typed, len(window._session.annotations)


def _type(window, letters: str) -> None:
    cursor = window._editor.textCursor()
    cursor.setPosition(len(_state(window)[0]))
    window._editor.setTextCursor(cursor)
    for letter in letters:
        window._editor.insertPlainText(letter)
    window._reread_now()


def test_undo_takes_scribbles_and_edits_of_the_text_back_in_the_order_they_were_made(window, qt):
    offered = []
    window._editor.undoAvailable.connect(lambda on: offered.append(on))
    _type(window, "%")
    _scribble(window, 100)
    _type(window, "AB")  # typed where the last typing ended, which Qt would join to it
    _scribble(window, 140)
    made = [("", 0), ("%", 0), ("%", 1), ("%AB", 1), ("%AB", 2)]
    back, told = [_state(window)], []
    while offered[-1]:
        window.undo()
        told.append(window._bar.message)
        window._reread_now()
        back.append(_state(window))
    assert back == made[::-1]
    assert told == ["Undone: Annotations", "Undone: Typing"] * 2
    again = []
    for _step in made[1:]:
        window.redo()
        window._reread_now()
        again.append(_state(window))
    assert again == made[1:]


def test_a_new_edit_leaves_nothing_to_do_again(window, qt):
    _type(window, "%")
    _scribble(window, 100)
    window.undo()
    _type(window, "A")
    window.redo()
    assert _state(window) == ("%A", 0)


def test_the_keys_in_the_text_take_back_a_scribble_that_came_last(window, qt):
    _type(window, "%")
    _scribble(window, 100)
    control = Qt.KeyboardModifier.ControlModifier
    QTest.keyClick(window._editor, Qt.Key.Key_Z, control)
    assert _state(window) == ("%", 0)
    QTest.keyClick(window._editor, Qt.Key.Key_Y, control)
    assert _state(window) == ("%", 1)

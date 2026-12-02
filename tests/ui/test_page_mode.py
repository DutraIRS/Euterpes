"""Page mode: the score on sheets of paper stacked down the view, as a word processor shows them.

The sheets are real paper (A4 holds 120 by 170 staff spaces of the printed 1.75 mm staff at
any zoom) or fit the window. Every gesture lands where the note is drawn, on every sheet, and
playback turns the pages.
"""

from __future__ import annotations

from fractions import Fraction
from itertools import pairwise

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.papers import by_key
from euterpes.ui.score_view import SHEET_GAP, load_music_font
from tests.fakes import FakeClock, RecordingSynth

LONG = (
    '\\version "2.26.0"\n\\score {\n  \\new PianoStaff <<\n'
    "    \\new Staff \\relative c'' { \\time 4/4 " + "c4 d e f | g f e d | " * 12 + "}\n"
    "    \\new Staff \\fixed c { \\clef bass \\time 4/4 " + "c2 g | e2 g | " * 12 + "}\n"
    "  >>\n}\n"
)


def _window(qt, paper: str = "fit", size: tuple[int, int] = (1000, 700)):
    from euterpes.ui.main_window import MainWindow

    settings.put(settings.SCORE_PAPER, paper)
    settings.put(settings.SCORE_PAGE_MODE, True)
    settings.put(settings.TEXT_PANEL, False)
    clock = FakeClock(10.0)
    shown = MainWindow(Session(LONG), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(*size)
    shown.show()
    qt.processEvents()
    return shown, clock


@pytest.fixture
def paged(qt):
    shown, clock = _window(qt)
    yield shown, clock
    shown._session.set_text(shown._session._saved)
    shown.close()


def _is_cursor(colour) -> bool:
    return colour.red() - colour.green() > 50 and colour.red() - colour.blue() > 50


def _events_of(view, system, staff_row: int):
    """The events drawn on one staff of one line, as (id, rect in the view)."""
    tops = system.staff_tops
    found = []
    for event_id, box in view.layout.boxes.items():
        middle = (box.top + box.bottom) / 2
        if not system.top <= middle <= system.bottom:
            continue
        row = min(range(len(tops)), key=lambda i: abs(tops[i] + 2 - middle))
        if row == staff_row:
            found.append((event_id, view.event_rect(event_id)))
    return found


def test_a_sheet_of_real_paper_holds_its_printed_measure_at_any_zoom():
    width, height = by_key("A4").staff_spaces()
    assert width == pytest.approx(210 / 1.75, abs=0.2)
    assert height == pytest.approx(297 / 1.75, abs=0.2)


def test_lines_are_laid_out_on_the_chosen_sheet_whatever_the_zoom(qt):
    shown, _clock = _window(qt, "A4")
    try:
        view = shown._view
        assert view.page_size == pytest.approx(by_key("A4").staff_spaces())
        line = view.page_size[0] - 2 * view.sheet_margin()
        assert view.layout.options_width == pytest.approx(line)
        shown.display.zoom(1.3)
        qt.processEvents()
        assert view.page_size == pytest.approx(by_key("A4").staff_spaces())
        assert view.layout.options_width == pytest.approx(line)
        sheet = view._panes[0].sheet
        assert sheet.width() == pytest.approx(view.page_size[0] * view.zoom)
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_the_sheets_stack_without_overlap_and_the_view_ends_with_the_last(paged):
    shown, _clock = paged
    view = shown._view
    sheets = [pane.sheet for pane in view._panes]
    assert len(sheets) == view.page_count > 1
    for upper, lower in pairwise(sheets):
        assert upper.bottom() < lower.top()
    assert view.minimumHeight() == pytest.approx(sheets[-1].bottom() + SHEET_GAP, abs=2)


def test_every_line_sits_inside_its_own_sheet(paged):
    shown, _clock = paged
    view = shown._view
    for pane in view._panes:
        for system in pane.systems:
            assert pane.sheet.top() <= view.view_point(0, system.top).y()
            assert view.view_point(0, system.bottom).y() <= pane.sheet.bottom()


def test_playback_turns_the_pages_and_keeps_the_cursor_in_sight(paged, qt):
    shown, clock = paged
    view = shown._view
    bar = shown._scroll.verticalScrollBar()
    shown._player_toggle()
    seen = set()
    for _ in range(600):
        clock.advance(0.25)
        shown._tick()
        qt.processEvents()
        rect = view.cursor_rect()
        if rect is None:
            break
        height = shown._scroll.viewport().height()
        assert bar.value() - 1 <= rect.top() and rect.bottom() <= bar.value() + height + 1
        seen.add(view.page)
    shown._player_stop()
    assert seen == set(range(view.page_count)), "playback never reached every page"


def test_the_cursor_is_drawn_on_a_later_page(paged):
    shown, _clock = paged
    view = shown._view
    system = view._pages[1][0]
    view.set_cursor(system.start + Fraction(1, 4))
    view.reveal(view.cursor_rect())
    rect = view.cursor_rect()
    image = view.grab().toImage()
    x = round(rect.center().x())
    red = [
        y for y in range(int(rect.top()), int(rect.bottom())) if _is_cursor(image.pixelColor(x, y))
    ]
    assert len(red) > rect.height() / 2, "the cursor is not drawn where it is"


def test_a_click_on_a_note_of_a_later_page_selects_that_note(paged):
    shown, _clock = paged
    view = shown._view
    event_id, _rect = _events_of(view, view._pages[1][0], 0)[2]
    view.reveal(view.event_rect(event_id))
    clicked = []
    view.note_clicked.connect(clicked.append)
    QTest.mouseClick(
        view,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        view.event_rect(event_id).center().toPoint(),
    )
    assert clicked == [event_id]


def test_annotation_on_later_page_stays_visible_and_exports_on_that_page(paged, tmp_path):
    import numpy as np
    import pypdfium2 as pdfium

    shown, _clock = paged
    view = shown._view
    from euterpes.ui.export_controller import export_paper
    from euterpes.ui.exporting import STAFF_SPACE_MM
    from euterpes.ui.score_painter import page_breaks

    paper = export_paper()
    width_mm, height_mm = paper.size_mm()
    margin = settings.get(settings.SCORE_MARGIN)
    width = (width_mm - 2 * margin) / STAFF_SPACE_MM
    zoom_factor = min(1.0, width / view.layout.width)
    height = (height_mm - 2 * margin) / STAFF_SPACE_MM / zoom_factor - 4
    system = page_breaks(view.layout, height)[1][0]
    pane = next(pane for pane in view._panes if pane.holds(system.index))
    x, y = system.left + 10, system.staff_tops[0] - 2
    point = QPoint(round(x * view.zoom + pane.dx), round(y * view.zoom + pane.dy))
    view.reveal(view.event_rect(_events_of(view, system, 0)[0][0]))
    shown.arm_annotation("ink")
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=point)
    QTest.mouseMove(view, point + QPoint(40, 0))
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=point + QPoint(40, 0))
    assert len(shown._session.annotations) == 1
    shown.arm_annotation("select")
    assert view._annotation_at(point + QPoint(20, 0)) == 0

    current = shown.files.exported()
    from dataclasses import replace

    marked, plain = tmp_path / "marked.pdf", tmp_path / "plain.pdf"
    shown.files.exports.write("pdf", marked, current)
    shown.files.exports.write("pdf", plain, replace(current, annotations=()))
    with pdfium.PdfDocument(marked) as a, pdfium.PdfDocument(plain) as b:
        assert len(a) > 1
        differences = [
            np.count_nonzero(a[i].render(scale=0.5).to_numpy() != b[i].render(scale=0.5).to_numpy())
            for i in range(len(a))
        ]
    assert differences[0] < 50, differences
    assert any(value > 50 for value in differences[1:]), differences


def test_a_trembling_click_on_a_lower_note_of_a_later_page_changes_nothing(paged):
    shown, _clock = paged
    view = shown._view
    before = shown._session.text
    event_id, rect = _events_of(view, view._pages[1][0], 1)[0]
    view.reveal(rect)
    rect = view.event_rect(event_id)
    crossed = []
    view.staff_dragged.connect(lambda *args: crossed.append(args))
    centre = rect.center().toPoint()
    QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centre)
    QTest.mouseMove(view, centre + QPoint(1, 0))
    QTest.mouseRelease(
        view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centre + QPoint(1, 0)
    )
    assert crossed == []
    assert shown._session.text == before


def test_a_rectangle_on_a_later_page_selects_what_it_covers(paged):
    shown, _clock = paged
    view = shown._view
    top_staff = _events_of(view, view._pages[1][0], 0)[:4]
    wanted = sorted(event_id for event_id, _rect in top_staff)
    view.reveal(top_staff[0][1])
    rects = [view.event_rect(event_id) for event_id in wanted]
    reach = int(view.zoom)  # past the reach of a click on a note
    start = QPoint(
        int(min(r.left() for r in rects)) - reach, int(min(r.top() for r in rects)) - reach
    )
    end = QPoint(
        int(max(r.right() for r in rects)) + reach, int(max(r.bottom() for r in rects)) + reach
    )
    chosen = []
    view.rectangle_selected.connect(lambda ids, _extend: chosen.extend(ids))
    QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    QTest.mouseMove(view, end)
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    assert sorted(chosen) == wanted


def test_a_click_on_the_bare_staff_of_a_later_page_finds_that_page(paged):
    shown, _clock = paged
    view = shown._view
    system = view._pages[1][0]
    stop = system.stops[1]
    point = view.view_point(stop.x + 0.6, system.staff_tops[0] - 2.5)
    view.reveal(view.event_rect(_events_of(view, system, 0)[0][0]))
    point = view.view_point(stop.x + 0.6, system.staff_tops[0] - 2.5)
    places = []
    view.place_clicked.connect(places.append)
    QTest.mouseClick(
        view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point.toPoint()
    )
    assert places and places[0].system == system.index
    assert places[0].position == stop.position


def test_turning_pages_moves_the_view_and_the_label_at_once(paged):
    shown, _clock = paged
    view = shown._view
    count = view.page_count
    view.turn_page(1)
    assert view.page == 1
    assert shown.ribbon.page_label.text() == f"Page 2 of {count}"
    view.setFocus()
    QTest.keyClick(view, Qt.Key.Key_PageDown)
    assert view.page == 2
    view.turn_page(-10)
    assert view.page == 0
    assert shown.ribbon.page_label.text() == f"Page 1 of {count}"


def test_the_arrow_keys_turn_pages_when_no_note_is_selected(paged):
    shown, _clock = paged
    view = shown._view
    count = view.page_count
    assert count > 2
    shown._staff_editor._choose([])
    view.setFocus()
    QTest.keyClick(view, Qt.Key.Key_Right)
    assert view.page == 1
    QTest.keyClick(view, Qt.Key.Key_Down)
    assert view.page == 2
    QTest.keyClick(view, Qt.Key.Key_Left)
    QTest.keyClick(view, Qt.Key.Key_Up)
    assert view.page == 0
    QTest.keyClick(view, Qt.Key.Key_End)
    assert view.page == count - 1
    QTest.keyClick(view, Qt.Key.Key_Home)
    assert view.page == 0
    assert shown.ribbon.page_label.text() == f"Page 1 of {count}"


def test_the_arrow_keys_still_edit_a_selected_note_and_do_not_turn_the_page(paged):
    shown, _clock = paged
    shown.toggle_edit_state()  # the arrow keys edit in Edit state (ED1)
    view = shown._view
    first = next(iter(shown._document.score.events()))
    shown._staff_editor._choose([first.id])
    view.setFocus()
    QTest.keyClick(view, Qt.Key.Key_Down)  # lowers the note, as before
    assert view.page == 0
    after = next(iter(shown._document.score.events()))
    assert after.notes[0].pitch != first.notes[0].pitch


def test_turning_page_mode_off_shows_every_line_in_one_scroll(paged):
    shown, _clock = paged
    view = shown._view
    shown.set_page_mode(False)
    assert view.page_count == 1
    assert len(view._panes) == 1
    assert view._panes[0].systems == view.layout.systems


def test_pages_that_fit_the_window_follow_its_height(qt):
    shown, _clock = _window(qt, "fit", (1000, 800))
    try:
        view = shown._view
        room = shown._scroll.maximumViewportSize().height()
        assert view._panes[0].sheet.height() == pytest.approx(room - 2 * SHEET_GAP, abs=2)
        shown.resize(1000, 1000)
        qt.processEvents()
        room = shown._scroll.maximumViewportSize().height()
        assert view._panes[0].sheet.height() == pytest.approx(room - 2 * SHEET_GAP, abs=2)
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_a_line_taller_than_the_window_stretches_its_sheet(qt):
    shown, _clock = _window(qt, "fit", (1000, 560))
    try:
        view = shown._view
        for pane in view._panes:
            for system in pane.systems:
                assert pane.sheet.top() <= view.view_point(0, system.top).y()
                assert view.view_point(0, system.bottom).y() <= pane.sheet.bottom()
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_the_margins_and_the_room_between_lines_follow_the_options(qt):
    shown, _clock = _window(qt, "A4")
    try:
        view = shown._view
        assert view.sheet_margin() == pytest.approx(20.0 / 1.75)  # 20 mm unless chosen
        settings.put(settings.SCORE_MARGIN, 30.0)
        settings.put(settings.SCORE_LINE_SPACE, 12.0)
        shown.display.spacing_changed()
        assert view.sheet_margin() == pytest.approx(30.0 / 1.75)
        assert view.layout.options_width == pytest.approx(view.page_size[0] - 2 * 30.0 / 1.75)
        systems = view.layout.systems
        assert systems[1].top - systems[0].bottom == pytest.approx(12.0, abs=0.01)
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_a_pdf_keeps_the_margin_and_the_room_between_lines_chosen(qt, tmp_path):
    from euterpes.core.lilypond import parse
    from euterpes.ui.exporting import Look, export_pdf

    score = parse(LONG).score
    font = load_music_font()
    roomy = export_pdf(tmp_path / "a.pdf", score, font, "A5", 40.0, Look(line_space=14.0))
    tight = export_pdf(tmp_path / "b.pdf", score, font, "A5", 8.0, Look(line_space=4.0))
    assert roomy > tight


def test_alt_and_an_arrow_turn_the_page_even_with_a_note_selected(paged):
    shown, _clock = paged
    view = shown._view
    first = next(iter(shown._document.score.events()))
    shown._staff_editor._choose([first.id])
    view.setFocus()
    QTest.keyClick(view, Qt.Key.Key_Right, Qt.KeyboardModifier.AltModifier)
    assert view.page == 1
    QTest.keyClick(view, Qt.Key.Key_Left, Qt.KeyboardModifier.AltModifier)
    assert view.page == 0
    assert next(iter(shown._document.score.events())).notes[0].pitch == first.notes[0].pitch


def test_the_scroll_area_hands_its_keyboard_focus_to_the_sheets(paged):
    shown, _clock = paged
    assert shown._scroll.focusProxy() is shown._view


def test_the_page_label_keeps_its_width_from_page_one_to_the_last(paged, qt):
    shown, _clock = paged
    label = shown.ribbon.page_label
    widths = set()
    for page in range(shown._view.page_count):
        shown._view.turn_page(page - shown._view.page)
        qt.processEvents()
        widths.add(label.width())
    assert len(widths) == 1
    wide = label.fontMetrics().horizontalAdvance("Page 888 of 888")
    assert label.minimumWidth() >= wide  # three digits each side are always reserved


def test_two_pages_stand_side_by_side_and_turn_together(paged, qt):
    shown, _clock = paged
    shown.display.toggle_page_layout(settings.SCORE_TWO_PAGES)
    qt.processEvents()
    view = shown._view
    first, second, third = (pane.sheet for pane in view._panes[:3])
    assert view.pages_together == 2
    assert first.top() == second.top() and first.right() < second.left()
    assert third.top() > first.bottom()  # the next pair is below
    view.turn_page(1)
    assert view.page == 2  # a pair at a time
    view.turn_page(-1)
    assert view.page == 0
    assert shown.ribbon.layout_buttons[settings.SCORE_TWO_PAGES].isChecked()
    shown.display.toggle_page_layout(settings.SCORE_TWO_PAGES)
    assert view.pages_together == 1


def test_horizontal_turns_the_paper_to_landscape(qt):
    shown, _clock = _window(qt, paper="A4")
    try:
        sheet = shown._view._panes[0].sheet
        assert sheet.height() > sheet.width()
        shown.display.toggle_page_layout(settings.SCORE_PAPER_LANDSCAPE)
        qt.processEvents()
        sheet = shown._view._panes[0].sheet
        assert sheet.width() > sheet.height()
        assert shown.ribbon.layout_buttons[settings.SCORE_PAPER_LANDSCAPE].isChecked()
    finally:
        settings.put(settings.SCORE_PAPER_LANDSCAPE, False)
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_the_page_layout_is_remembered(paged):
    shown, _clock = paged
    shown.display.toggle_page_layout(settings.SCORE_TWO_PAGES)
    assert settings.get(settings.SCORE_TWO_PAGES)
    shown.display.toggle_page_layout(settings.SCORE_TWO_PAGES)
    assert not settings.get(settings.SCORE_TWO_PAGES)


def test_the_wait_cursor_shows_while_the_sound_is_prepared(paged):
    from PySide6.QtWidgets import QApplication

    shown, _clock = paged
    shown._show_waiting(True)
    assert QApplication.overrideCursor().shape() == Qt.CursorShape.WaitCursor
    shown._show_waiting(False)
    assert QApplication.overrideCursor() is None

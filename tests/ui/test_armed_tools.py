"""One armed tool at a time (ADR 9 §3): the mouse tools, the note values and the symbols."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from euterpes.core.selection import ScoreState
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import score_geometry
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import LIBRARY, PRACTICE, WRITE
from euterpes.ui.palette import BAR_AND_MOVE
from euterpes.ui.ribbon import RibbonPage
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1300, 700)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


class _PaintCounter(QObject):
    """Counts how often the widget it watches is painted."""

    def __init__(self, widget) -> None:
        super().__init__()
        self.count = 0
        widget.installEventFilter(self)

    def eventFilter(self, _watched, event):
        self.count += event.type() is QEvent.Type.Paint
        return False


def _symbol(window, command):
    return next(b for b in window._palette._buttons if b.symbol.command == command)


def _pressed(window):
    """Every palette button pressed in, symbols and values alike."""
    return [b.symbol.command for b in window._palette._buttons if b.isChecked()]


def _tools_in_force(window):
    return [tool for tool, button in window._palette.tool_buttons.items() if button.isChecked()]


def _press(window, qt, command):
    """Click a palette button on the ribbon tab that holds it, or a mouse tool on any."""
    button = window._palette.tool_buttons.get(command) or _symbol(window, command)
    ribbon = window._toolbar
    page = button
    while page is not None and not isinstance(page, RibbonPage):
        page = page.parentWidget()
    if page is not ribbon.pinned:
        tabs = range(ribbon.tabs.count())
        ribbon.tabs.setCurrentIndex(next(i for i in tabs if ribbon.page(i) is page))
    qt.processEvents()
    assert button.isVisible(), command
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    qt.processEvents()


def test_the_five_mouse_tools_are_mutually_exclusive(window, qt):
    """View, Edit, Move and the two Bar tools: one is pressed, the last that was clicked."""
    assert _tools_in_force(window) == ["view"], "a piece opens in Read"
    for tool, in_force in (
        ("edit", "edit"),
        ("move", "move"),
        ("bar one", "bar one"),
        ("bar all", "bar all"),
        ("edit", "edit"),
        ("edit", "edit"),  # the one in force, again: it stays in force
        ("bar one", "bar one"),
        ("view", "view"),
        ("move", "move"),  # an arming click in Read passes into Edit and arms (L1 amended)
        ("bar all", "bar all"),
        ("view", "view"),
        ("edit", "edit"),
    ):
        _press(window, qt, tool)
        assert _tools_in_force(window) == [in_force], tool
        assert _pressed(window) == [], tool


@pytest.mark.parametrize("command", ["sharp", "value 2", "move", "bar one", "lyrics"])
def test_leaving_the_write_page_puts_the_armed_tool_down(window, command):
    editor = window._staff_editor
    editor.tool(command)
    window.show_page(WRITE)  # showing the page already shown leaves nothing
    assert editor.armed == command
    window.show_page(LIBRARY)
    assert editor.armed is None
    window.show_page(WRITE)
    assert editor.armed is None
    assert _pressed(window) == []
    assert _tools_in_force(window) == ["edit"]


@pytest.mark.parametrize("mode", ["ink", "text", "latex", "select"])
def test_leaving_the_write_page_puts_the_annotation_tool_down(window, mode):
    window.arm_annotation(mode)
    assert window._view._annotation_mode == mode
    window.show_page(PRACTICE)
    assert window._view._annotation_mode is None


def test_an_arming_click_in_view_passes_into_edit_and_arms(window, qt):
    """Read changes nothing, but a tool clicked in it passes into Edit and arms there (L1)."""
    editor = window._staff_editor
    assert editor.state is ScoreState.READ
    _press(window, qt, "sharp")
    assert editor.state is ScoreState.EDIT
    assert editor.armed == "sharp"
    assert _pressed(window) == ["sharp"]
    assert _tools_in_force(window) == ["edit"]
    _press(window, qt, "bar one")
    assert editor.state is ScoreState.EDIT
    assert editor.armed == "bar one"
    assert _pressed(window) == []  # a Bar mode in force: no symbol pressed
    _press(window, qt, "view")
    assert editor.state is ScoreState.READ
    assert editor.armed is None


def test_the_armed_tool_is_carried_at_the_pointer(window, qt):
    """The armed tool's icon rides at the pointer over the score, and goes when it is freed."""
    view = window._view
    assert view.pointer_miniature is not None
    assert view.pointer_miniature(1.0) is None, "nothing is armed at the start"
    _press(window, qt, "sharp")
    carried = view.pointer_miniature(2.0)
    assert carried is not None and carried.devicePixelRatio() == 2.0
    QTest.mouseMove(view, QPoint(300, 200))
    qt.processEvents()
    assert view._pointer_at == QPointF(300, 200)
    _press(window, qt, "move")
    assert view.pointer_miniature(1.0) is None, (
        "the hand changes the cursor, no icon rides below it"
    )
    _press(window, qt, "bar one")
    assert view.pointer_miniature(1.0) is None, "the Bar tools carry a hand cursor, no icon"
    view.leaveEvent(QEvent(QEvent.Type.Leave))
    assert view._pointer_at is None


def test_the_carried_icon_redraws_only_where_it_was_and_is(window, qt, monkeypatch):
    """Moving the mouse with a tool armed draws again around the icon, not the whole score."""
    view = window._view
    _press(window, qt, "sharp")
    view._follow_pointer(QPointF(300, 200))
    asked = []
    monkeypatch.setattr(view, "update", lambda *area: asked.append(area))
    view._follow_pointer(QPointF(320, 210))
    assert len(asked) == 2 and all(len(area) == 1 for area in asked), "two areas, never all"
    was, now = (area[0] for area in asked)
    assert was.contains(QPoint(300, 200)) and now.contains(QPoint(320, 210))
    assert max(was.width(), now.width()) < view.width() / 2
    asked.clear()
    view.leaveEvent(QEvent(QEvent.Type.Leave))
    assert len(asked) == 1 and asked[0][0].contains(QPoint(320, 210))


def test_an_armed_note_above_or_below_the_staff_shows_its_ledger_lines(window, qt):
    """Where the armed note would need ledger lines, they ride at the pointer as ghosts."""
    view = window._view
    _press(window, qt, "edit")
    _press(window, qt, "value 2")
    pane = view._panes[0]
    system = next(s for s in pane.systems if s.staff_tops)
    top, zoom = system.staff_tops[0], view._zoom
    x = system.stops[1].x * zoom + pane.dx

    def at(step: int) -> list[float]:
        """The ghost lines' heights, in staff positions, for a pointer at this position."""
        y = (top + 2 - step / 2) * zoom + pane.dy
        found = score_geometry.ghost_ledgers(view._panes, QPointF(x, y), zoom)
        assert all(left < x < right for left, right, _y in found)
        return [round((top + 2 - (line_y - pane.dy) / zoom) * 2) for _l, _r, line_y in found]

    assert at(0) == [] and at(4) == [] and at(-5) == [], "inside the staff: none"
    assert at(6) == [6], "a space above the staff: one line, through the note"
    assert at(7) == [6], "above that line: the same line, under the note"
    assert at(10) == [6, 8, 10]
    assert at(-8) == [-6, -8]
    assert at(30) == [], "far from the staff the pointer is not writing on it"
    assert view.writes_on_rests(), "the lines are drawn while a note value writes"


def test_the_hand_and_the_bar_tools_are_a_hand_cursor(window, qt):
    """Move arms a grabby hand over the whole score; a Bar tool points with a hand."""
    view = window._view
    point = QPointF(400.0, 250.0)
    assert view.hover_shape(point) is None
    _press(window, qt, "move")
    assert view.hover_shape(point) is Qt.CursorShape.OpenHandCursor
    _press(window, qt, "bar one")
    assert view.hover_shape(point) is Qt.CursorShape.PointingHandCursor
    _press(window, qt, "bar all")
    assert view.hover_shape(point) is Qt.CursorShape.PointingHandCursor
    _press(window, qt, "view")
    assert view.hover_shape(point) is None


def test_a_right_click_stops_the_armed_tool(window, qt):
    """A right-click on the score disarms, as ADR 9 §3 says, and never changes the score."""
    editor = window._staff_editor
    _press(window, qt, "mark staccato")
    assert editor.armed == "mark staccato"
    before = window._document.text
    QTest.mouseClick(window._view, Qt.MouseButton.RightButton, pos=QPoint(300, 200))
    assert editor.armed is None
    assert window._document.text == before


def test_a_value_an_accidental_and_a_mark_each_replace_the_one_before(window, qt):
    """A click leaves one palette button pressed in: the last, never the one before it."""
    _press(window, qt, "edit")
    for command, expected in (
        ("value 1", "value 1"),
        ("sharp", "sharp"),
        ("flat", "flat"),
        ("mark staccato", "mark staccato"),
        ("mark accent", "mark accent"),
        ("value 2", "value 2"),
        ("value 3", "value 3"),
        ("move", "move"),
        ("bar all", "bar all"),
        ("bar all", None),  # the armed tool again lets it go
        ("sharp", "sharp"),
        ("sharp", None),  # ... and the accidental too
        ("flat", "flat"),
    ):
        _press(window, qt, command)
        armed = window._staff_editor.armed
        assert armed == expected, command
        is_symbol = armed is not None and armed not in BAR_AND_MOVE
        assert _pressed(window) == ([armed] if is_symbol else []), command
        is_mark = is_symbol and not armed.startswith("value ")
        assert window._palette.armed() == (armed if is_mark else None), command
    assert window._palette.value is None


def test_a_tool_pressed_while_practicing_leaves_the_armed_one_pressed(window, qt):
    """Refused while practicing, the click's button comes back out; the armed tool stays."""
    editor = window._staff_editor
    _press(window, qt, "edit")
    _press(window, qt, "value 2")
    editor.locked = True
    _press(window, qt, "value 4")
    assert _pressed(window) == ["value 2"]
    assert window._palette.value == 2
    _press(window, qt, "sharp")
    assert _pressed(window) == ["value 2"]
    _press(window, qt, "move")
    assert _tools_in_force(window) == ["edit"]
    editor.locked = False


def test_a_button_that_stopped_being_armed_is_drawn_again(window, qt):
    """A disarmed button is drawn again at once: it went on looking pressed in."""
    _press(window, qt, "edit")
    sharp = _symbol(window, "sharp")
    _press(window, qt, "sharp")
    painted = _PaintCounter(sharp)
    qt.processEvents()
    assert sharp.isChecked()
    painted.count = 0
    _press(window, qt, "flat")
    assert not sharp.isChecked()
    assert painted.count > 0

    value = _symbol(window, "value 1")
    _press(window, qt, "value 1")
    painted = _PaintCounter(value)
    qt.processEvents()
    assert value.isChecked()
    painted.count = 0
    _press(window, qt, "move")
    assert not value.isChecked()
    window._toolbar.tabs.setCurrentIndex(1)
    qt.processEvents()
    assert painted.count > 0

"""The Write page's ribbon: tabs of captioned groups, as a word processor has them."""

from itertools import pairwise

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QMouseEvent, QPainter, QPixmap
from PySide6.QtWidgets import QAbstractButton, QMenuBar, QToolButton

pytest.importorskip("PySide6.QtWidgets")

from euterpes import i18n, settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import icons
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import PRACTICE, WRITE
from euterpes.ui.palette import GROUPS
from euterpes.ui.ribbon import ICON_LABEL_GAP, set_spaced_icon
from euterpes.ui.score_view import load_music_font
from euterpes.ui.window_ribbon import _DraggableToolButton
from tests.builders import minuet, score, staff
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1280, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _captions(ribbon, index):
    return [group.caption.text() for group in ribbon.page(index).groups]


def test_the_tabs_hold_their_captioned_groups(window):
    ribbon = window._toolbar
    assert [ribbon.tabs.tabText(i) for i in range(ribbon.tabs.count())] == [
        "Write",
        "Notes",
        "Marks",
        "Score",
        "Instruments",
        "Practice",
        "Rhythm",
        "Sight-reading",
        "Dictation",
        "View",
    ]
    # View, Edit and Move stand before the groups of every tab that edits.
    assert [group.caption.text() for group in ribbon.pinned.groups] == ["Mouse"]
    assert _captions(ribbon, 0) == ["Bars", "Annotations", "Clipboard", "Words"]
    assert _captions(ribbon, 1) == ["Note", "Rests", "Accidentals"]
    # Marks: everything written onto the notes to be played and read, tempo and pedal too.
    assert _captions(ribbon, 2) == [
        "Articulations",
        "Ornaments",
        "Dynamics",
        "Strings and winds",
        "Fingering",
        "Octave",
        "Expression",
        "Tempo",
        "Repeats",
        "Pedal",
    ]
    # Score: how the piece is set up.
    assert _captions(ribbon, 3) == ["Clef", "Key", "Time", "Titles"]
    assert _captions(ribbon, 4) == ["Instruments", "Transpose"]
    # Practice: the choices of a run, shown on the Practice page only.
    assert _captions(ribbon, 5) == [
        "Play",
        "Part",
        "Tempo",
        "On-screen and computer keys",  # under Setup, which opens the two after it
        "Input",
        "On the score",
    ]
    # The exercises, each a tab of the Practice page.
    assert _captions(ribbon, 6) == ["Level", "Tempo", "Music", "Play"]
    assert _captions(ribbon, 7) == ["Level", "Tempo", "Music", "Play"]  # the clef under Level
    assert _captions(ribbon, 8) == [
        "Level",
        "Melody",
        "Note",
        "Rests",
        "Accidentals",
        "Articulations",
        "Dynamics",
        "Answer",
    ]
    assert _captions(ribbon, 9) == ["Zoom", "Show the score", "Pages", "Text"]


def test_a_tab_s_hint_counts_the_padding_the_theme_paints(window, qt):
    """The stylesheet pads each tab, and Qt's own hint never counts it: without the
    extra width the bar asks for less than its tabs paint and the last name is cut,
    in a window with room to spare as much as in a narrow one."""
    from euterpes.ui.theme import RIBBON_TAB_PAD_X

    window.resize(1800, 800)
    qt.processEvents()
    bar = window._toolbar.tabs
    for index in range(bar.count()):
        if not bar.isTabVisible(index):
            continue
        text = bar.tabText(index)
        painted_least = bar.fontMetrics().horizontalAdvance(text) + 2 * RIBBON_TAB_PAD_X
        assert bar.tabRect(index).width() >= painted_least, text
    assert bar.width() >= bar.sizeHint().width()


def test_choosing_a_tab_moves_nothing(window, qt):
    """A chosen tab is painted heavier; every tab reserves that width, so choosing one
    neither grows the bar nor pushes the tools beside it, and no arrow appears."""
    from euterpes.ui.theme import RIBBON_TAB_PAD_X, TAB_CHOSEN_WEIGHT

    window.resize(1024, 700)
    qt.processEvents()
    ribbon = window._toolbar
    bar = ribbon.tabs
    first = ribbon._leading.itemAt(0).widget()
    widths, places = set(), set()
    for index in range(bar.count()):
        if not bar.isTabVisible(index):
            continue
        heavier = QFontMetrics(_weighted(bar, TAB_CHOSEN_WEIGHT)).horizontalAdvance(
            bar.tabText(index)
        )
        bar.setCurrentIndex(index)
        qt.processEvents()
        assert bar.tabRect(index).width() >= heavier + 2 * RIBBON_TAB_PAD_X, bar.tabText(index)
        widths.add(bar.sizeHint().width())
        places.add(first.geometry().x())
    assert len(widths) == 1, widths
    assert len(places) == 1, places
    assert not any(b.isVisible() for b in bar.findChildren(QToolButton)), "a chevron"


def _weighted(bar, weight: int) -> QFont:
    font = QFont(bar.font())
    font.setWeight(QFont.Weight(weight))
    return font


def test_every_caption_of_a_tab_sits_on_one_line(window, qt):
    """However many rows of tools a group has, its caption is at the foot, level with the rest."""
    ribbon = window._toolbar
    next(button for button, glyph in window.ribbon.buttons if glyph == "settings").click()
    for index in range(ribbon.tabs.count()):
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        tops = {
            g.caption.mapTo(window, g.caption.rect().topLeft()).y()
            for g in ribbon.page(index).groups
        }
        assert len(tops) == 1, ribbon.tabs.tabText(index)


def test_every_symbol_sits_in_its_group_on_its_tab(window):
    ribbon = window._toolbar
    tabs = {"write": 0, "notes": 1, "marks": 2, "score": 3}
    for group, buttons in window._palette.groups:
        tab = "write" if any(symbol.command == "scribble" for symbol in group) else group.tab
        page = ribbon.page(tabs[tab])
        assert len(buttons) == sum(symbol.command != "scribble" for symbol in group)
        for button in buttons:
            assert page.isAncestorOf(button), f"{button.symbol.command} is not on its tab"
    assert sum(symbol.command != "scribble" for group in GROUPS for symbol in group) == len(
        window._palette._buttons
    )


def test_caesura_and_breath_are_in_their_new_groups(window, qt):
    ribbon = window._toolbar
    ribbon.tabs.setCurrentIndex(2)
    qt.processEvents()
    for command, caption in (("mark caesura", "Ornaments"), ("mark breathe", "Strings and winds")):
        group = next(group for group in ribbon.page(2).groups if group.caption.text() == caption)
        button = next(
            button for button in window._palette._buttons if button.symbol.command == command
        )
        assert group.isAncestorOf(button)
        button.click()
        assert window._staff_editor.armed == command


def _assert_mouse_and_bar_tools_fit(window):
    groups = (*window._toolbar.pinned.groups, window._toolbar.page(0).groups[0])
    buttons = [button for group in groups for button in group.findChildren(QToolButton)]
    assert len(buttons) == 6
    assert len({(button.width(), button.height()) for button in buttons}) == 1
    assert all(button.width() >= button.sizeHint().width() for button in buttons)
    assert all(button.height() >= button.sizeHint().height() for button in buttons)


def test_the_mouse_tools_stand_on_every_editing_tab(window, qt):
    """The tool in force is seen and changed from any tab, and stays in its place between them."""
    ribbon = window._toolbar
    tools = window._palette.tool_buttons
    mouse = [tools[tool_id] for tool_id in ("view", "edit", "move")]
    places = set()
    for index in [i for i in range(ribbon.tabs.count()) if ribbon.tabs.isTabVisible(i)]:
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        assert all(tool.isVisible() for tool in mouse), ribbon.tabs.tabText(index)
        assert tools["bar all"].isVisible() is (index == 0), "the bars' tools are the Write tab's"
        places.add(tuple(tool.mapTo(window, QPoint()).toTuple() for tool in mouse))
        captions = [g.caption for g in (*ribbon.pinned.groups, *ribbon.page(index).groups)]
        assert len({c.mapTo(window, c.rect().bottomLeft()).y() for c in captions}) == 1
    assert len(places) == 1, places
    tools["edit"].click()
    assert tools["edit"].isChecked()
    tools["bar all"].click()
    assert window._staff_editor.armed == "bar all" and tools["bar all"].isChecked()
    tools["bar all"].click()
    assert window._staff_editor.armed is None and tools["edit"].isChecked()
    ribbon.set_collapsed(True)
    assert not ribbon.pinned.isVisible()
    ribbon.set_collapsed(False)
    assert ribbon.pinned.isVisible()
    window.show_page(PRACTICE)
    ribbon.tabs.setCurrentIndex(9)
    assert not ribbon.pinned.isVisible(), "nothing is edited while practicing"


@pytest.fixture
def themed(qt):
    """The program's own style on the application, whose scroll bars are thinner than Qt's."""
    from euterpes.ui.theme import apply_theme

    sheet, colours, font = qt.styleSheet(), qt.palette(), qt.font()
    apply_theme(qt, "light")
    yield
    qt.setStyleSheet(sheet)
    qt.setPalette(colours)
    qt.setFont(font)


def test_a_tab_that_scrolls_keeps_its_captions_on_the_line_of_the_pinned_ones(themed, window, qt):
    """The room kept for the scroll bar is the bar's own height, with none left over."""
    ribbon = window._toolbar
    window.resize(720, 800)
    ribbon.tabs.setCurrentIndex(2)
    qt.processEvents()
    assert ribbon._scroll.horizontalScrollBar().isVisible()
    own, pinned = ribbon.page(2).groups[0].caption, ribbon.pinned.groups[0].caption
    feet = [mark.mapTo(window, mark.rect().bottomLeft()).y() for mark in (own, pinned)]
    assert feet[0] == feet[1]


def test_the_commands_of_the_selection_are_on_every_editing_tab_and_grey_without_one(window, qt):
    """ADR 9 §3: a group above the ribbon, greyed while no note is selected."""
    ribbon = window._toolbar
    window.resize(1500, 800)
    qt.processEvents()
    cut, copy, paste, duplicate, delete, transpose = tools = ribbon._yielding.findChildren(
        QToolButton
    )
    for index in [i for i in range(ribbon.tabs.count()) if ribbon.tabs.isTabVisible(i)]:
        ribbon.tabs.setCurrentIndex(index)
        assert all(tool.isVisible() for tool in tools)
    assert not any(tool.isEnabled() for tool in tools)
    staff_editor = window._staff_editor
    staff_editor.command("toggle edit")
    first = next(e for e in window._document.score.events() if e.notes)
    staff_editor._choose([first.id])
    assert [tool.isEnabled() for tool in tools] == [True, True, False, True, True, True]
    before = len([e for e in window._document.score.events() if e.notes])
    copy.click()
    assert paste.isEnabled(), "there is something to paste now"
    paste.click()
    delete.click()
    assert len([e for e in window._document.score.events() if e.notes]) in (before - 1, before)
    staff_editor.command("cancel")
    assert not any(tool.isEnabled() for tool in (cut, copy, paste, duplicate, delete, transpose))
    window.show_page(PRACTICE)
    assert not any(tool.isVisible() for tool in tools)
    window.show_page(WRITE)
    assert all(tool.isVisible() for tool in tools)


def test_a_narrow_window_gives_up_the_corner_s_words_then_the_selection_s_tools(window, qt):
    ribbon = window._toolbar
    export = window.tool_button("export")
    seen = []
    for width in range(1600, 700, -50):
        window.resize(width, 700)
        qt.processEvents()
        worded = export.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        seen.append((worded, ribbon._yielding.isVisible()))
        if ribbon._yielding.isVisible():
            assert not any(b.isVisible() for b in ribbon.tabs.findChildren(QToolButton)), width
    assert list(dict.fromkeys(seen)) == [(True, True), (False, True), (False, False)]


def test_mouse_and_bar_tools_have_the_same_size(window):
    _assert_mouse_and_bar_tools_fit(window)


def test_mouse_and_bar_tools_fit_in_portuguese(qt, monkeypatch):
    monkeypatch.setattr(i18n, "_catalogue", i18n._catalogue.copy())
    monkeypatch.setattr(i18n, "_language", i18n.language())
    i18n.load("pt_BR")
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1280, 800)
    shown.show()
    qt.processEvents()
    assert shown._toolbar.tabs.tabText(1) == "Notas"
    _assert_mouse_and_bar_tools_fit(shown)
    shown.close()


def test_annotation_tools_and_pen_settings_are_together_on_write(window, qt):
    group = window._toolbar.page(0).groups[1]
    assert group.caption.text() == "Annotations"
    symbols = [button for button in window._palette._buttons if group.isAncestorOf(button)]
    assert all(button.symbol.command != "scribble" for button in symbols)
    qt.processEvents()
    # The pen's colour, width and opacity stand only while the freehand pen is armed.
    assert not window.ribbon.pen_width.isVisible()
    assert not window.ribbon.pen_opacity.isVisible()
    window._parts.view.annotation_mode_changed.emit("ink")
    qt.processEvents()
    assert window.ribbon.pen_width.isVisible()
    window._parts.view.annotation_mode_changed.emit(None)
    qt.processEvents()
    assert not window.ribbon.pen_width.isVisible()
    window._parts.view.annotation_mode_changed.emit("ink")
    qt.processEvents()
    buttons = []
    for label in ("Freehand", "Text block", "LaTeX block", "Move annot."):
        button = next(button for button, _glyph in window.ribbon.buttons if button.text() == label)
        buttons.append(button)
        assert group.isAncestorOf(button)
        assert button.height() == symbols[0].height()
    to_text = next(b for b, _glyph in window.ribbon.buttons if b.text() == "Ink to text")
    assert group.isAncestorOf(to_text) and to_text.isVisible()  # with the pen's settings
    text, emoji = symbols
    assert (text.symbol.command, text.text()) == ("text", "Text on note")
    assert (emoji.symbol.command, emoji.text()) == ("emoji", "Emoji on note")
    assert text.y() == emoji.y() and text.y() > max(button.y() for button in buttons)
    assert text.x() == buttons[1].x() and emoji.x() == buttons[0].x()
    assert buttons[1].x() < buttons[0].x() and buttons[1].y() == buttons[0].y()
    assert all(symbol.iconSize() == buttons[0].iconSize() for symbol in symbols)
    buttons.extend(symbols)
    assert len({button.width() for button in buttons}) == 1
    assert all(button.width() >= button.sizeHint().width() for button in buttons)
    assert group.isAncestorOf(window.ribbon.pen_width)
    assert group.isAncestorOf(window.ribbon.pen_opacity)
    colour = next(b for b in group.findChildren(QToolButton) if b.text() == "Pen colour")
    assert colour.x() == to_text.x()  # two by two, the button under the colour
    assert window.ribbon.pen_width.x() == window.ribbon.pen_opacity.x() > colour.x()
    assert colour.y() == window.ribbon.pen_width.y() < to_text.y() == window.ribbon.pen_opacity.y()
    controls = (colour, window.ribbon.pen_width, window.ribbon.pen_opacity, to_text)
    assert len({control.width() for control in controls}) == 1
    assert colour.width() >= max(control.sizeHint().width() for control in controls)
    bar = window._palette.tool_buttons["bar one"]
    assert all(button.height() == bar.height() for button in (*buttons, *controls))
    needed = colour.width()
    group.setMinimumWidth(group.width() + 120)
    qt.processEvents()
    assert all(control.width() == needed for control in controls)
    assert window.ribbon.pen_width.height() == symbols[0].height()
    assert window.ribbon.pen_opacity.height() == symbols[0].height()


def test_note_text_and_emoji_buttons_still_arm_note_marks(window, monkeypatch):
    palette = window._palette
    text = next(button for button in palette.annotation_buttons if button.symbol.command == "text")
    emoji = next(
        button for button in palette.annotation_buttons if button.symbol.command == "emoji"
    )
    monkeypatch.setattr(palette, "_ask_text", lambda: "text hello")
    text.click()
    assert window._staff_editor.armed == "text hello"
    emoji.click()
    assert palette._emoji_picker is not None
    palette._emoji_picker.chosen.emit("🎵")
    assert window._staff_editor.armed == "text 🎵"


def test_note_mark_icons_remain_readable_after_refresh(window):
    palette = window._palette
    for _ in range(2):
        for button in palette.annotation_buttons:
            image = button.icon().pixmap(button.iconSize()).toImage()
            rows = [
                y
                for y in range(image.height())
                if any(image.pixelColor(x, y).alpha() for x in range(image.width()))
            ]
            assert rows and rows[-1] - rows[0] + 1 >= 10, button.symbol.command
        palette.refresh_icons()


def test_text_and_latex_blocks_have_distinct_visible_icons(window):
    tools = {button.text(): (button, glyph) for button, glyph in window.ribbon.buttons}
    for label, expected in (("Text block", "text_cursor"), ("LaTeX block", "latex")):
        button, glyph = tools[label]
        assert glyph == expected
        image = button.icon().pixmap(button.iconSize()).toImage()
        assert (
            sum(
                image.pixelColor(x, y).alpha() > 0
                for x in range(image.width())
                for y in range(image.height())
            )
            > 10
        )


def test_latex_icon_is_legible_without_enlarging_buttons(window):
    tools = {button.text(): button for button, _glyph in window.ribbon.buttons}
    latex = tools["LaTeX block"]
    assert latex.size() == tools["Text block"].size()
    try:
        for theme in ("light", "dark"):
            window.set_theme(theme)
            image = latex.icon().pixmap(latex.iconSize()).toImage()
            pixels = [
                (x, y)
                for x in range(image.width())
                for y in range(image.height())
                if image.pixelColor(x, y).alpha() >= 128
            ]
            assert pixels
            assert max(x for x, _y in pixels) - min(x for x, _y in pixels) + 1 >= 20
            assert max(y for _x, y in pixels) - min(y for _x, y in pixels) + 1 >= 10
            assert len(pixels) >= 45
    finally:
        window.set_theme("light")


@pytest.mark.parametrize("language", ["pt_BR", "ja"])
def test_latex_icon_fits_translated_button_without_changing_its_size(qt, monkeypatch, language):
    monkeypatch.setattr(i18n, "_catalogue", i18n._catalogue.copy())
    monkeypatch.setattr(i18n, "_language", i18n.language())
    i18n.load(language)
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.show()
    qt.processEvents()
    try:
        latex = next(button for button, glyph in shown.ribbon.buttons if glyph == "latex")
        text = next(button for button, glyph in shown.ribbon.buttons if glyph == "text_cursor")
        assert latex.size() == text.size()
        assert latex.sizeHint().width() <= latex.width()
        if language == "pt_BR":
            assert latex.iconSize().width() > text.iconSize().width()
    finally:
        shown.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize(("tab", "label"), [(0, "Edit"), (9, "Smaller"), (9, "Pages")])
def test_horizontal_ribbon_tools_have_extra_icon_label_gap(window, qt, tab, label, theme):
    window.set_theme(theme)
    window._toolbar.tabs.setCurrentIndex(tab)
    button = next(b for b in window._toolbar.findChildren(QToolButton) if b.text() == label)
    reference = QToolButton(button.parentWidget())
    icon = QPixmap(18, 18)
    icon.fill(QColor("red"))
    for tool in (button, reference):
        tool.setText("MMMM")
        tool.setIconSize(QSize(18 + (ICON_LABEL_GAP if tool is button else 0), 18))
        set_spaced_icon(tool, QIcon(icon))
        tool.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        tool.setFixedSize(160, 30)
        tool.setStyleSheet("QToolButton { color: black; background: white; border: 0; }")
        tool.show()
    qt.processEvents()

    def gap(tool):
        image = tool.grab().toImage()
        red = [
            x
            for x in range(image.width())
            for y in range(image.height())
            if (colour := image.pixelColor(x, y)).red() > 200
            and colour.green() < 80
            and colour.blue() < 80
        ]
        assert red
        dark = [
            x
            for x in range(max(red) + 1, image.width())
            for y in range(image.height())
            if (colour := image.pixelColor(x, y)).red() < 100
            and colour.green() < 100
            and colour.blue() < 100
        ]
        assert dark
        return min(dark) - max(red) - 1

    assert gap(button) - gap(reference) == pytest.approx(5 * button.devicePixelRatioF(), abs=1)
    reference.deleteLater()


@pytest.mark.parametrize("ratio", [1.0, 1.25, 1.5, 2.0])
def test_spaced_icons_preserve_original_pixels_at_every_scale(qt, ratio):
    source = icons.icon("zoom_in")
    button = QToolButton()
    button.setProperty("ribbonIconSpaced", True)
    button.setIconSize(QSize(22 + ICON_LABEL_GAP, 22))
    set_spaced_icon(button, source)
    original = QPixmap(round(22 * ratio), round(22 * ratio))
    original.setDevicePixelRatio(ratio)
    original.fill(Qt.GlobalColor.transparent)
    painter = QPainter(original)
    source.paint(painter, QRect(0, 0, 22, 22))
    painter.end()
    expected = original.toImage()
    actual = button.icon().pixmap(button.iconSize(), ratio).toImage()
    assert all(
        expected.pixel(x, y) == actual.pixel(x, y)
        for x in range(expected.width())
        for y in range(expected.height())
    )
    assert all(
        actual.pixelColor(x, y).alpha() == 0
        for x in range(expected.width(), actual.width())
        for y in range(actual.height())
    )


def test_spaced_icon_puts_gap_before_icon_in_right_to_left_layout(qt):
    button = QToolButton()
    button.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    button.setProperty("ribbonIconSpaced", True)
    button.setIconSize(QSize(18 + ICON_LABEL_GAP, 18))
    icon = QPixmap(18, 18)
    icon.fill(QColor("red"))
    set_spaced_icon(button, QIcon(icon))
    image = button.icon().pixmap(button.iconSize()).toImage()
    gap = round(ICON_LABEL_GAP * image.devicePixelRatioF())
    assert all(image.pixelColor(x, 9).alpha() == 0 for x in range(gap))
    assert image.pixelColor(gap, 9) == QColor("red")


@pytest.mark.parametrize(
    "direction", [Qt.LayoutDirection.LeftToRight, Qt.LayoutDirection.RightToLeft]
)
def test_drag_ghost_excludes_label_gap(qt, monkeypatch, direction):
    class Drag:
        def __init__(self, _button):
            pass

        def setMimeData(self, _data):
            pass

        def setPixmap(self, pixmap):
            captured.append(pixmap)

        def setHotSpot(self, _point):
            pass

        def exec(self, _action):
            pass

    captured = []
    monkeypatch.setattr("euterpes.ui.window_ribbon.QDrag", Drag)
    button = _DraggableToolButton("test")
    button.setLayoutDirection(direction)
    button.setProperty("ribbonIconSpaced", True)
    button.setIconSize(QSize(18 + ICON_LABEL_GAP, 18))
    icon = QPixmap(18, 18)
    icon.fill(QColor("red"))
    set_spaced_icon(button, QIcon(icon))
    button._pressed_at = QPoint(0, 0)
    event = QMouseEvent(
        QEvent.Type.MouseMove,
        QPointF(100, 0),
        QPointF(100, 0),
        Qt.MouseButton.NoButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    button.mouseMoveEvent(event)
    assert len(captured) == 1
    image = captured[0].toImage()
    ratio = image.devicePixelRatioF()
    assert image.width() == round((18 + ICON_LABEL_GAP) * ratio) - round(ICON_LABEL_GAP * ratio)
    assert all(image.pixelColor(x, 9) == QColor("red") for x in range(image.width()))


def test_icon_gap_survives_theme_and_palette_refresh(window):
    window.set_theme("dark")
    window._palette.refresh_icons()
    window.arm_annotation("ink")
    window.ribbon.pen_width.setValue(0.3)
    buttons = [
        window._palette.tool_buttons["edit"],
        window._palette.annotation_buttons[0],
        window.ribbon.pen_colour_button,
        window.ribbon.show_buttons["pages"],
    ]
    for button in buttons:
        image = button.icon().pixmap(button.iconSize()).toImage()
        assert any(
            image.pixelColor(x, y).alpha()
            for x in range(image.width() - ICON_LABEL_GAP)
            for y in range(image.height())
        )
        assert all(
            not image.pixelColor(x, y).alpha()
            for x in range(image.width() - ICON_LABEL_GAP, image.width())
            for y in range(image.height())
        )
    paste = next(button for button, glyph in window.ribbon.buttons if glyph == "paste")
    assert not paste.property("ribbonIconSpaced")


def test_export_is_in_reach_on_every_tab(window, monkeypatch):
    ribbon = window._toolbar
    export = window.tool_button("export")
    # No menu attached: a click pops it, so no chevron is drawn beside the text.
    assert export is not None and export.menu() is None
    for index in range(ribbon.tabs.count()):
        ribbon.tabs.setCurrentIndex(index)
        assert export.isVisible()
    opened = []
    monkeypatch.setattr(window._export_menu, "popup", opened.append)
    export.click()
    assert opened == [export.mapToGlobal(export.rect().bottomLeft())]


def test_practicing_puts_the_editing_tabs_away_and_writing_brings_them_back(window):
    ribbon = window._toolbar
    window.show_page(PRACTICE)
    assert [ribbon.tabs.isTabVisible(i) for i in range(10)] == [False] * 5 + [True] * 5
    assert ribbon.tabs.currentIndex() == 5, "the Practice tab opens"
    window.show_page(WRITE)
    assert [ribbon.tabs.isTabVisible(i) for i in range(10)] == [True] * 5 + [False] * 4 + [True]
    assert ribbon.tabs.currentIndex() == 0


def test_practice_controls_have_space_between_rows_and_fit_the_ribbon(window, qt):
    window._panel.set_score(score(staff(), staff(), staff()))
    window.show_page(PRACTICE)
    next(button for button, glyph in window.ribbon.buttons if glyph == "settings").click()
    qt.processEvents()
    panel = window._panel
    columns = (
        (panel._start, panel._restart),
        panel._boxes,
        (panel._wait, panel._tempo),
        (panel._hear, panel._octave),
        (panel._shadow, panel._pulse, panel._bars),
    )
    for column in columns:
        for upper, lower in pairwise(column):
            bottom = upper.mapTo(window, upper.rect().bottomLeft()).y()
            top = lower.mapTo(window, lower.rect().topLeft()).y()
            assert top - bottom - 1 >= 5
    bottom = panel._calibrate.mapTo(window, panel._calibrate.rect().bottomLeft()).y()
    top = panel._hear.mapTo(window, panel._hear.rect().topLeft()).y()
    assert top - bottom - 1 >= 5
    for group in window._toolbar.page(5).groups:
        caption_top = group.caption.mapTo(window, group.caption.rect().topLeft()).y()
        for button in group.findChildren(QAbstractButton):
            assert button.mapTo(window, button.rect().bottomLeft()).y() < caption_top


def test_the_ribbon_folds_away_to_its_tabs_and_remembers_it(window):
    ribbon = window._toolbar
    tall = ribbon.sizeHint().height()
    ribbon.tabs.tabBarDoubleClicked.emit(0)
    assert ribbon.collapsed
    assert ribbon.sizeHint().height() < tall
    assert settings.get(settings.RIBBON_COLLAPSED) is True
    ribbon.tabs.tabBarClicked.emit(1)
    assert not ribbon.collapsed
    assert settings.get(settings.RIBBON_COLLAPSED) is False


def test_every_large_button_is_as_wide_as_its_name(window, qt):
    window.resize(1280, 680)
    window.show()
    ribbon = window._toolbar
    for index in range(ribbon.tabs.count()):
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        for group in ribbon.page(index).groups:
            for button in group.findChildren(QToolButton, "RibbonLarge"):
                assert button.width() >= button.sizeHint().width(), button.text()


def test_the_view_tab_switches_how_the_score_is_shown(window):
    buttons = window.ribbon.show_buttons
    buttons["follow"].click()
    assert window._view.follow_mode and buttons["follow"].isChecked()
    buttons["pages"].click()
    assert window._view.page_mode and not window._view.follow_mode
    assert not window.ribbon.page_group.isHidden()
    buttons["scroll"].click()
    assert not window._view.page_mode and not window._view.follow_mode
    assert window.ribbon.page_group.isHidden()


def _history(window):
    """The ribbon's Undo and Redo buttons and the Edit menu's Undo and Redo."""
    buttons = {
        ("Undo" if glyph == "undo" else "Redo"): button
        for button, glyph in window.ribbon.buttons
        if glyph in ("undo", "redo")
    }
    # On Windows the menus stand in the window's own title bar, and menuBar() would replace it.
    bars = window.findChildren(QMenuBar)
    edit = next(a.menu() for bar in bars for a in bar.actions() if a.text() == "&Edit")
    menu = {a.text(): a for a in edit.actions() if a.text() in ("&Undo", "&Redo")}
    return buttons, menu


def test_undo_and_redo_follow_the_history(window, qt):
    buttons, menu = _history(window)

    def enabled():
        return (
            buttons["Undo"].isEnabled(),
            buttons["Redo"].isEnabled(),
            menu["&Undo"].isEnabled(),
            menu["&Redo"].isEnabled(),
        )

    assert enabled() == (False, False, False, False)
    window._editor.textCursor().insertText("% a note\n")
    qt.processEvents()
    assert enabled() == (True, False, True, False)
    buttons["Undo"].click()
    qt.processEvents()
    assert enabled() == (False, True, False, True)
    menu["&Redo"].trigger()
    qt.processEvents()
    assert enabled() == (True, False, True, False)


def test_undo_and_redo_shortcuts(window, qt):
    """Undo and Redo use the standard shortcuts for the platform."""
    from PySide6.QtGui import QKeySequence

    buttons, menu = _history(window)
    for action, key in (
        ("&Undo", QKeySequence.StandardKey.Undo),
        ("&Redo", QKeySequence.StandardKey.Redo),
    ):
        shortcut = QKeySequence(key).toString()
        assert menu[action].shortcut() == QKeySequence(key)
        assert buttons[action.removeprefix("&")].toolTip().endswith(f"{shortcut})")


def test_undo_and_redo_are_on_every_tab_and_page_with_the_ribbon(window, qt):
    """G20: Undo and Redo sit with the quick tools above the groups, whatever the tab."""
    buttons, _menu = _history(window)
    assert set(buttons) == {"Undo", "Redo"}
    ribbon = window._toolbar
    for index in range(ribbon.tabs.count()):
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        assert all(button.isVisible() for button in buttons.values()), ribbon.tabs.tabText(index)
        for group in ribbon.page(index).groups:
            assert group.caption.text() != "History"
    window.show_page(PRACTICE)
    qt.processEvents()
    assert all(button.isVisible() for button in buttons.values())
    window._editor.textCursor().insertText("% a note\n")
    qt.processEvents()
    assert not buttons["Undo"].isEnabled(), "the dictation shows, and its answer is not begun"
    window.show_page(WRITE)
    assert buttons["Undo"].isEnabled() and not buttons["Redo"].isEnabled()


def test_every_tab_shows_whole_after_the_practice_page(qt):
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTICE, WRITE, MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(Session(minuet()), Player(FakeClock(), RecordingSynth()), load_music_font())
    window.resize(1200, 800)
    window.show()
    window.show_page(PRACTICE)
    qt.processEvents()
    window.show_page(WRITE)
    qt.processEvents()
    tabs = window._toolbar.tabs
    shown = [i for i in range(tabs.count()) if tabs.isTabVisible(i)]
    assert len(shown) > 1
    assert all(tabs.rect().contains(tabs.tabRect(i)) for i in shown)
    window.close()


def test_going_between_pages_never_scrolls_the_tabs_under_arrows(window, qt):
    """The corner tools keep or give up their names for the tabs shown now, not for those of
    the page left: kept for the Practice page's few tabs, they pushed the Write page's under
    arrows, in a window with room for all of them once the names were given up.

    Only a row with that room is checked: Linux's wider font fills a 900 px window's, and the
    arrows are then how the tabs are reached."""
    ribbon = window._toolbar
    bar = ribbon.tabs
    for width in range(900, 1400, 50):
        window.resize(width, 700)
        qt.processEvents()
        for page in (WRITE, PRACTICE, WRITE, PRACTICE):
            window.show_page(page)
            qt.processEvents()
            for index in [i for i in range(bar.count()) if bar.isTabVisible(i)]:
                bar.setCurrentIndex(index)
                qt.processEvents()
                narrowest = ribbon.minimumSizeHint().width()  # corner tools as icons
                needed = narrowest - bar.minimumSizeHint().width() + bar.sizeHint().width()
                assert width < 1100 or ribbon.width() >= needed, (width, ribbon.width(), needed)
                if ribbon.width() >= needed:
                    arrows = [b for b in bar.findChildren(QToolButton) if b.isVisible()]
                    said = (width, page, bar.tabText(index), ribbon.width(), needed)
                    assert not arrows, said
    window.show_page(WRITE)


def test_the_pedal_group_is_no_taller_than_the_groups_beside_it(window, qt):
    """Seven pedal buttons stand in two rows, not a tall stack that deepens the ribbon."""
    ribbon = window._toolbar
    for index in range(ribbon.tabs.count()):
        groups = ribbon.page(index).groups
        if "Pedal" not in [g.caption.text() for g in groups]:
            continue
        ribbon.tabs.setCurrentIndex(index)
        qt.processEvents()
        pedal = next(g for g in groups if g.caption.text() == "Pedal")
        others = max(g.height() for g in groups if g is not pedal)
        assert pedal.height() <= others
        return
    pytest.fail("no Pedal group on any tab")


def test_new_open_save_undo_and_redo_stand_before_the_tabs_apart_from_import_record_export(
    window, qt
):
    """The file and history tools stand at the far left, before the tabs; the rest the right."""
    from PySide6.QtWidgets import QToolButton

    ribbon = window._toolbar
    buttons = ribbon.findChildren(QToolButton)

    def find(prefix):
        button = next(b for b in buttons if b.toolTip().startswith(prefix))
        return button.mapTo(ribbon, button.rect().topLeft()).x(), button

    tabs_start = ribbon.tabs.mapTo(ribbon, ribbon.tabs.rect().topLeft()).x()
    leading = [
        find(tip)[0]
        for tip in ("Start a new score", "Open a score", "Save the score", "Undo", "Redo")
    ]
    assert leading[0] < 20, "the quick tools begin at the window's left edge"
    assert all(x < tabs_start - 10 for x in leading), "room before the tabs"
    assert leading == sorted(leading), "in the order new, open, save, undo, redo"
    squares = [b for b in buttons if b.toolTip().startswith(("Start a new", "Open a score"))]
    assert all(b.toolButtonStyle() is Qt.ToolButtonStyle.ToolButtonIconOnly for b in squares)
    assert all(b.sizeHint().width() <= 40 for b in squares), "square icons, as the marks tools"
    import_x, _button = find("Bring in MusicXML")
    export_x, export = find("Save as PDF")
    assert import_x > tabs_start + ribbon.tabs.width(), "import, record and export stand apart"
    assert export_x > import_x
    assert export_x + export.width() >= ribbon.width() - 20, "and they stay at the far right"

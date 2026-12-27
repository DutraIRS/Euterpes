"""View ▸ Fit the width: the lines of a page fill the view, its margins out of sight."""

import pytest
from PySide6.QtCore import QPointF
from PySide6.QtGui import QAction

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import score_panes
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

LONG = (
    '\\version "2.26.0"\n\\score {\n  \\new PianoStaff <<\n'
    "    \\new Staff \\relative c'' { \\time 4/4 " + "c4 d e f | g f e d | " * 60 + "}\n"
    "    \\new Staff \\fixed c { \\clef bass \\time 4/4 " + "c2 g | e2 g | " * 60 + "}\n"
    "  >>\n}\n"
)


@pytest.fixture
def opened(qt):
    shown = []

    def window(pages: bool = True, paper: str = "A4", together: bool = False) -> MainWindow:
        settings.put(settings.SCORE_PAPER, paper)
        settings.put(settings.SCORE_PAGE_MODE, pages)
        settings.put(settings.SCORE_TWO_PAGES, together)
        settings.put(settings.TEXT_PANEL, False)
        main = MainWindow(
            Session(LONG), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
        )
        main.resize(1000, 700)
        main.show()
        qt.processEvents()
        shown.append(main)
        return main

    yield window
    for main in shown:
        main.close()


def _ends_in_sight(window) -> tuple[float, float]:
    """Where the lines on the sheets in the middle start and end, in pixels of the viewport."""
    view = window._view
    here = score_panes.pane_at(view._panes, QPointF(view._sight().center()))
    row = [pane for pane in view._panes if pane.sheet.top() == here.sheet.top()]
    z = view.zoom
    left = min(pane.dx + system.left * z for pane in row for system in pane.systems)
    right = max(pane.dx + system.right * z for pane in row for system in pane.systems)
    moved = window._scroll.horizontalScrollBar().value()
    return left - moved, right - moved


@pytest.mark.parametrize("together", [False, True], ids=["one page", "a spread"])
def test_the_lines_fill_the_width_and_the_margins_are_out_of_sight(opened, qt, together):
    window = opened(together=together)
    window._scroll.verticalScrollBar().setValue(900)
    first = window._view.layout.systems[0]
    assert window.display.fit_lines()
    qt.processEvents()
    left, right = _ends_in_sight(window)
    width = window._scroll.viewport().width()
    names = first.left * window._view.zoom  # the brace and the names stand left of the staves
    assert 0 <= left <= names + 0.05 * width
    assert 0.95 * width <= right <= width
    assert settings.get(settings.SCORE_ZOOM) == window._view.zoom
    assert not window.display.fitting, "it is a zoom chosen by hand"


def test_the_place_in_the_music_is_kept(opened, qt):
    window = opened()
    bar = window._scroll.verticalScrollBar()
    bar.setValue(bar.maximum() // 2)
    view = window._view
    middle = QPointF(view._sight().center())
    note = min(
        view.layout.boxes,
        key=lambda event: (view.event_rect(event).center() - middle).manhattanLength(),
    )
    window.display.fit_lines()
    qt.processEvents()
    assert view._sight().contains(view.event_rect(note).center().toPoint())


@pytest.mark.parametrize(
    ("pages", "paper"), [(False, "A4"), (True, "fit")], ids=["scroll", "sheets of the window"]
)
def test_lines_that_fill_the_width_are_left_and_it_is_said(opened, monkeypatch, pages, paper):
    window = opened(pages=pages, paper=paper)
    said = []
    monkeypatch.setattr(window._bar, "flash", lambda text, *_: said.append(text))
    zoom = window._view.zoom
    actions = window.findChildren(QAction)
    next(action for action in actions if action.shortcut().toString() == "Ctrl+0").trigger()
    assert window._view.zoom == zoom
    assert said == ["The lines already fill the width"]

"""Words under the music on the opening score: the link opens, a click on words writes nothing."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from euterpes import settings
from euterpes.core.engraving import Text
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

WIKIPEDIA = "https://en.wikipedia.org/wiki/Seikilos_epitaph"


@pytest.fixture
def opening(qt):
    from euterpes.ui.main_window import MainWindow, welcome_text

    settings.put(settings.SCORE_PAGE_MODE, True)
    shown = MainWindow(
        Session(welcome_text()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1500, 1500)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _on_screen(view, item):
    """Where a line of words sits in the view's own pixels: the middle of its first letters."""
    pane = view._panes[0]
    z = view.zoom
    return QPoint(round(item.x * z + pane.dx + 4 * z), round((item.y - 0.6) * z + pane.dy))


def _words(view):
    return [i for i in view._layout.systems[-1].items if isinstance(i, Text) and i.event_id is None]


def test_a_click_on_the_wikipedia_link_opens_it(opening, monkeypatch):
    opened = []
    monkeypatch.setattr(
        "euterpes.ui.score_view.QDesktopServices.openUrl", lambda url: opened.append(url)
    )
    view = opening._view
    link = next(i for i in _words(view) if i.url)
    assert link.url == WIKIPEDIA
    # The link is centred: click its middle.
    pane, z = view._panes[0], view.zoom
    middle = QPoint(round(link.x * z + pane.dx), round((link.y - 0.6) * z + pane.dy))
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, middle)
    assert [url.toString() for url in opened] == [WIKIPEDIA]


def test_a_click_on_the_words_writes_no_note(opening):
    view = opening._view
    before = opening._session.text
    paragraph = next(i for i in _words(view) if i.text.startswith("The epitaph"))
    QTest.mouseClick(
        view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, _on_screen(view, paragraph)
    )
    assert opening._session.text == before


def test_the_link_is_a_link_in_the_pdf(opening, tmp_path):
    from euterpes.ui.exporting import export_pdf

    out = tmp_path / "seikilos.pdf"
    export_pdf(out, opening._session.document.score, load_music_font())
    pdf = out.read_bytes()
    assert b"/Subtype /Link" in pdf
    assert f"/URI ({WIKIPEDIA})".encode() in pdf


def test_the_pointer_is_a_hand_over_the_link(opening, qt):
    view = opening._view
    link = next(i for i in _words(view) if i.url)
    pane, z = view._panes[0], view.zoom
    over = QPoint(round(link.x * z + pane.dx), round((link.y - 0.6) * z + pane.dy))
    _hover(view, over)
    assert view.cursor().shape() == Qt.CursorShape.PointingHandCursor
    _hover(view, QPoint(5, 5))
    assert view.cursor().shape() == Qt.CursorShape.ArrowCursor


def _hover(view, point):
    """The mouse moves to a point with no button held (QTest's move does not reach it offscreen)."""
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication

    event = QMouseEvent(
        QEvent.Type.MouseMove,
        QPointF(point),
        QPointF(view.mapToGlobal(point)),
        Qt.MouseButton.NoButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(view, event)

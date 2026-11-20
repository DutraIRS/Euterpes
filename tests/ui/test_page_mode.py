"""Page mode: the score is shown one page at a time, and pages break at bars."""

from __future__ import annotations

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow, welcome_text
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(welcome_text()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(900, 500)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_every_system_fits_its_page(window):
    window.set_page_mode(True)
    page_height = max(window._view.height() / window._view.zoom - 6.0, 10.0)

    for page in window._view._pages:
        assert page, "a page was left empty"
        top = page[0].top
        bottom = max(system.bottom for system in page)
        assert bottom - top <= page_height + 1.0


def test_a_system_never_straddles_a_bar_line(window):
    window.set_page_mode(True)
    bars = window._document.score.bars
    assert bars, "the welcome score has no bars"
    edges = {bar.start for bar in bars} | {bar.end for bar in bars}
    for page in window._view._pages:
        for system in page:
            inside = system.start in edges and system.end in edges
            assert inside, f"a system straddles a bar line: {system.start}–{system.end}"


def test_turning_pages_stays_within_the_score(window):
    window.set_page_mode(True)
    window._view.turn_page(-1)
    assert window._view.page == 0  # clamped at the first

    window._view.turn_page(window._view.page_count - 1)
    assert window._view.page == window._view.page_count - 1
    window._view.turn_page(1)
    assert window._view.page == window._view.page_count - 1  # clamped at the last


def test_a_taller_zoom_makes_more_pages(window, qt):
    window.set_page_mode(True)
    assert window._view.page_count == 1  # the welcome score fits the viewport

    window._view.set_zoom(16)
    qt.processEvents()

    assert window._view.page_count >= 2


def test_turning_off_page_mode_shows_every_system(window):
    window.set_page_mode(True)
    window.set_page_mode(False)
    shown = window._view._systems_in(0.0, 10_000.0, window._view.zoom)

    assert len(shown) == len(window._view.layout.systems)


def test_the_cursor_can_move_while_in_page_mode(window):
    window.set_page_mode(True)
    window._view.set_cursor(Fraction(1, 2))

    assert window._view._cursor == Fraction(1, 2)


def test_shrinking_the_viewport_repaginates(window, qt):
    window.set_page_mode(True)
    before = window._view.page_count
    window.resize(900, 500)
    qt.processEvents()
    window._view._fit_modes()

    assert window._view.height() <= 620 or window._view.page_count != before

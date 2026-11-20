"""Page mode: the score is shown one page at a time, and pages break at bars.

The pages are fixed paper, the size a PDF preview would print: they do not change
when the window does, unless no size was chosen, and the practice marks reach every page.
"""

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
    before = window._view.page_count

    window._view.set_zoom(16)
    qt.processEvents()

    assert window._view.page_count > before


def test_turning_off_page_mode_shows_every_system(window):
    window.set_page_mode(True)
    window.set_page_mode(False)
    shown = window._view._systems_in(0.0, 10_000.0, window._view.zoom)

    assert len(shown) == len(window._view.layout.systems)


def test_the_cursor_can_move_while_in_page_mode(window):
    window.set_page_mode(True)
    window._view.set_cursor(Fraction(1, 2))

    assert window._view._cursor == Fraction(1, 2)


def test_a_chosen_page_size_survives_window_resizes(window, qt):
    window.set_page_mode(True)
    window._view.set_page_size(120.0, 60.0)
    qt.processEvents()
    first = window._view.page_count
    first_height = window._view.height()

    window.resize(760, 420)
    qt.processEvents()
    window._view._fit_modes()
    qt.processEvents()

    assert window._view.page_count == first, "the paper changed with the window"
    assert window._view.height() == first_height, "the stack of pages changed with the window"


def test_a_chosen_page_width_lays_the_systems_out_on_the_paper(window, qt):
    window.set_page_mode(True)
    window._view.set_page_size(60.0, 60.0)
    qt.processEvents()
    layout = window._view.layout

    assert layout.options_width == pytest.approx(60.0 - 2 * window._view.PAGE_MARGIN_SPACES)
    assert all(system.right <= 60.0 for system in layout.systems)


def test_a_page_size_of_zero_follows_the_window_again(window, qt):
    window.set_page_mode(True)
    window._view.set_page_size(120.0, 60.0)
    qt.processEvents()

    window._view.set_page_size(0.0, 0.0)
    qt.processEvents()
    window.resize(680, 380)
    qt.processEvents()
    window._view._fit_modes()

    view = window._view
    viewport_height = view.parentWidget().height() if view.parentWidget() else 0
    expected = max(viewport_height / view.zoom - 6.0, 10.0)
    assert view._paper()[0] == pytest.approx(expected), "paper height ignored the viewport"


def test_a_click_maps_through_the_page_shift(window, qt):
    """A click where page two's music is drawn reads the position of that music."""
    from PySide6.QtCore import QPointF

    window.set_page_mode(True)
    view = window._view
    view.set_page_size(120.0, 40.0)
    qt.processEvents()
    assert view.page_count >= 2, "the test needs more than one page"
    view.turn_page(1)
    qt.processEvents()

    system = view._pages[1][0]
    z = view.zoom
    shift = view._paint_shift(z)
    local = QPointF(system.left * z + 5.0, (system.top + 2.0) * z - shift)
    _x, y = view._point(_FakeEvent(local))

    assert y == pytest.approx(system.top + 2.0, abs=0.5)


def test_the_first_page_keeps_its_title(window, qt):
    """The regression: page one shifted by the first system's top, throwing the title away.

    The title is painted in the ink colour above the first staff, so dark pixels between
    the top of the sheet and the first system's staff lines prove it is on the page.
    """
    from PySide6.QtGui import QImage

    window.set_page_mode(True)
    view = window._view
    view.turn_page(0)
    qt.processEvents()

    image = QImage(view.width(), view.height(), QImage.Format_ARGB32)
    image.fill(0xFFFFFFFF)
    view.render(image)

    z = view.zoom
    shift = view._paint_shift(z)
    assert shift == 0.0, "the first page must not be shifted: the header lives at its top"
    first = view._pages[0][0]
    staff_top = (first.systems_top if hasattr(first, "systems_top") else first.top) * z
    dark = 0
    for y in range(2, max(int(staff_top * 0.8), 6)):
        for x in range(0, image.width(), 2):
            colour = image.pixelColor(x, y)
            if colour.alpha() > 60 and colour.lightnessF() < 0.45:
                dark += 1
    assert dark > 10, "no title was painted on the first page's header band"


class _FakeEvent:
    """Enough of a mouse event for ``_point``: a position."""

    def __init__(self, position) -> None:
        self._position = position

    def position(self):
        return self._position


def test_the_duration_bars_reach_every_page(window, qt):
    """The regression: from page two on, the culling window hid every bar and effect.

    The bars are drawn in the accent colour, so a coloured pixel (anything saturated,
    against the near-black ink and the cream paper) inside page two's band proves one
    was painted there.
    """
    from PySide6.QtGui import QImage

    window.set_page_mode(True)
    window._view.set_page_size(120.0, 44.0)
    view = window._view
    view.practice.shadow = False
    view.practice.pulse = False
    view.practice.bars = True
    view.practice.effects = set()
    qt.processEvents()
    assert view.page_count >= 2, "the test needs more than one page"

    image = QImage(view.width(), view.height(), QImage.Format_ARGB32)
    image.fill(0xFFFFFFFF)
    view.render(image)

    z = view.zoom
    shift = view._paint_shift(z)
    band_top = int(view._pages[1][0].top * z - shift)
    band_bottom = int(view._pages[1][-1].bottom * z - shift)
    saturated = 0
    for y in range(max(band_top, 0), min(band_bottom, image.height() - 1), 3):
        for x in range(0, image.width(), 3):
            colour = image.pixelColor(x, y)
            if colour.alpha() > 60 and colour.saturationF() > 0.12:
                saturated += 1
    assert saturated > 10, "no duration bar was painted on the second page"


def test_shrinking_the_viewport_repaginates(qt):
    """A shorter viewport must break the score into more pages.

    The test drives a bare scroll area: the full window's stack takes its minimum from
    every page (tuner, metronome, keyboard), so the window itself cannot shrink far
    enough to exercise the reflow.
    """
    from PySide6.QtWidgets import QScrollArea

    from euterpes.services.session import Session
    from euterpes.ui.score_view import ScoreView, load_music_font

    view = ScoreView(load_music_font())
    view.set_score(Session(welcome_text()).document.score, lambda beat: 0.0)
    scroll = QScrollArea()
    scroll.setWidget(view)
    scroll.setWidgetResizable(True)
    scroll.resize(900, 700)
    scroll.show()
    qt.processEvents()

    view.set_page_mode(True)
    view.set_page_size(0.0, 0.0)
    qt.processEvents()
    before = view.page_count

    scroll.resize(900, 400)
    qt.processEvents()
    view._fit_modes()
    qt.processEvents()

    assert view.page_count > before, "a shorter viewport must break the score earlier"
    scroll.close()

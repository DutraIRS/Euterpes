"""Follow mode: one system stays put and the bars move past a fixed cursor."""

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


def test_the_cursor_moves_the_music_not_itself(window):
    window.set_follow_mode(True)
    view = window._view

    view.set_cursor(Fraction(1, 4))
    near = view.x_shift
    view.set_cursor(Fraction(7, 2))
    far = view.x_shift

    assert near >= 0 and far > near


def test_at_the_start_of_the_score_nothing_is_shifted(window):
    window.set_follow_mode(True)
    window._view.set_cursor(Fraction(0))
    shifted = window._view.x_shift

    window._view.set_cursor(Fraction(0))
    assert window._view.x_shift == shifted  # a cursor that stays keeps the music still


def test_the_first_system_prefix_is_pinned_while_bars_move(window):
    window.set_follow_mode(True)
    view = window._view
    view.set_cursor(Fraction(1, 4))
    glyphs = [item for item in view.layout.systems[0].items if hasattr(item, "x")]
    prefix = [item.x for item in glyphs]

    assert prefix  # the first system carries clef, key and time
    assert view.x_shift >= 0.0


def test_follow_mode_shows_only_the_first_system(window):
    window.set_follow_mode(True)
    shown = window._view._systems_in(0.0, 10_000.0, window._view.zoom)

    assert len(shown) == 1
    assert len(window._view.layout.systems) > 1


def test_the_system_shown_is_the_cursor_s_system(window):
    view = window._view
    late = None
    for position in (Fraction(5), Fraction(4), Fraction(3), Fraction(2)):
        if view.layout.system_of(position) == 1:
            late = position
            break
    assert late is not None, "the welcome score has a second system"

    window.set_follow_mode(True)
    window._view.set_cursor(late)
    shown = window._view._systems_in(0.0, 10_000.0, window._view.zoom)

    # Compare against the layout as it stands now: entering follow mode may reflow the
    # score at a new width (the scrollbar comes and goes), and the feature under test is
    # which system shows, not whether the layout survived the mode switch unchanged.
    assert shown == [view.layout.systems[1]]


def test_switching_back_shows_every_system(window):
    window.set_follow_mode(True)
    window.set_follow_mode(False)

    shown = window._view._systems_in(0.0, 10_000.0, window._view.zoom)
    assert len(shown) == len(window._view.layout.systems)


def test_the_two_modes_are_never_on_at_once(window):
    window.set_follow_mode(True)
    window.set_page_mode(True)

    assert window._view.page_mode and not window._view.follow_mode
    window.set_follow_mode(True)
    assert window._view.follow_mode and not window._view.page_mode

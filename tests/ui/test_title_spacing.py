"""The room under the title and above the composer follows the setting chosen in Options."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import settings
from euterpes.core.engraving import Text
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

TITLED = r"""\header { title = "Song" subtitle = "Old" composer = "Me" }
{ c'4 d' e' f' }"""


def _y(window, words):
    return next(i.y for i in window._view._layout.header if isinstance(i, Text) and i.text == words)


def test_the_options_move_the_subtitle_and_the_composer(qt):
    from euterpes.ui.main_window import MainWindow

    shown = MainWindow(
        Session(TITLED), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    try:
        before = _y(shown, "Old"), _y(shown, "Me")
        settings.put(settings.SCORE_TITLE_GAP, settings.get(settings.SCORE_TITLE_GAP) + 2.0)
        shown.display.spacing_changed()
        assert _y(shown, "Old") == pytest.approx(before[0] + 2.0)
        settings.put(settings.SCORE_SUBTITLE_GAP, settings.get(settings.SCORE_SUBTITLE_GAP) + 1.0)
        shown.display.spacing_changed()
        assert _y(shown, "Me") == pytest.approx(before[1] + 3.0)
    finally:
        settings.put(settings.SCORE_TITLE_GAP, 1.2)
        settings.put(settings.SCORE_SUBTITLE_GAP, 0.6)
        shown._session.set_text(shown._session._saved)
        shown.close()

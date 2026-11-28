"""Opening the Practice page finds its piano out."""

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import PRACTICE, MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


def test_the_practice_page_always_raises_its_piano(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.show()
    qt.processEvents()
    try:
        shown.show_piano(False)
        shown.show_page(PRACTICE)
        qt.processEvents()
        assert shown._keyboard.isVisible()
    finally:
        shown.close()

"""Screenshot every page of the real MainWindow, offscreen, at a small window size.

Renders the live widgets the way the running app draws them: not a probe of internal
numbers, but the pixels Iago would see. Written to build/shots for visual inspection.
"""

from __future__ import annotations

import os
import sys
import tempfile

# Draw offscreen, with the system's fonts (without them every letter is an empty box), and
# keep the user's own preferences and data out of it: a throwaway settings file and folder.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault(
    "QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")
)
os.environ["EUTERPES_SETTINGS_FILE"] = os.path.join(tempfile.mkdtemp(), "settings.ini")
os.environ["LOCALAPPDATA"] = os.path.join(
    os.path.dirname(os.environ["EUTERPES_SETTINGS_FILE"]), "l"
)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QPoint
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow, welcome_text
from euterpes.ui.nav_rail import COMPOSITION, LIBRARY, METRONOME, TUNER, WRITE
from euterpes.ui.score_view import load_music_font
from euterpes.ui.theme import apply_theme
from tests.fakes import FakeClock, RecordingSynth

OUT = os.path.join("build", "shots")


def grab(widget, name):
    """Render ``widget`` into build/shots/``name``, the pixels it would show on screen."""
    image = QImage(widget.width(), widget.height(), QImage.Format_ARGB32)
    image.fill(0xFFFFFFFF)
    painter = QPainter(image)
    widget.render(painter, QPoint(0, 0))
    painter.end()
    path = os.path.join(OUT, name)
    image.save(path)
    print("saved", path, image.width(), "x", image.height(), flush=True)


def main() -> None:
    """Render every page of a real MainWindow, offscreen, to build/shots/."""
    os.makedirs(OUT, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    apply_theme(app, os.environ.get("EUTERPES_SHOTS_THEME", "light"))  # as the program starts
    window = MainWindow(
        Session(welcome_text()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.resize(1000, 620)
    window.show()
    app.processEvents()
    grab(window, "window_write_page.png")
    for page, name in (
        (TUNER, "window_tuner_page.png"),
        (METRONOME, "window_metronome_page.png"),
        (LIBRARY, "window_library_page.png"),
        (COMPOSITION, "window_composition_page.png"),
    ):
        window.show_page(page)
        app.processEvents()
        grab(window, name)
    window.show_page(WRITE)
    window.resize(1000, 900)
    app.processEvents()
    grab(window, "window_tall.png")
    window._session.set_text(window._session._saved)
    window.close()


if __name__ == "__main__":
    main()

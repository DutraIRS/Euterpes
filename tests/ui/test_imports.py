"""Bringing music in: a file read at once is handed over as LilyPond text."""

from pathlib import Path

from euterpes.services.importing import Imported, Importer
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.imports import Imports
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_a_musicxml_file_is_opened_as_a_new_score(qt):
    imports = Imports(None, Importer())
    opened = []
    imports.opened.connect(lambda text, name: opened.append((text, name)))
    imports.read(FIXTURES / "musicxml" / "minuet.musicxml")
    assert len(opened) == 1
    text, name = opened[0]
    assert r"\score" in text
    assert name


def test_sentences_above_scanned_music_open_as_text_blocks_over_it(qt):
    """An instruction printed over the music is set above it as text blocks, not as a title."""
    window = MainWindow(
        Session(r"{ c'1 }"), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.resize(1200, 800)
    window.show()
    qt.processEvents()
    try:
        words = ("Play this with feeling, not as a machine would, and mind the rhythm.", "Lento.")
        window._parts.imports._done(Imported((r"{ d'4 e' f' g' }",), "scan", words=words), False)
        qt.processEvents()
        blocks = [item for item in window._session.annotations if item.kind == "text"]
        assert [item.text for item in blocks] == list(reversed(words))
        system = next(s for s in window._view._layout.systems if s.staff_tops)
        first, second = sorted(blocks, key=lambda item: item.points[0][1])
        assert first.text == words[0], "the first sentence stands on top"
        assert second.points[0][1] < system.staff_tops[0], "both stand above the staff"
        assert all(item.points[0][0] == system.left for item in blocks)
    finally:
        window._session.set_text(window._session._saved)
        window.close()


def test_a_file_for_the_library_goes_to_the_library(qt):
    imports = Imports(None, Importer())
    wanted = []
    imports.for_library.connect(lambda text, name, _pictures: wanted.append(name))
    imports.read(FIXTURES / "musicxml" / "minuet.musicxml", to_library=True)
    assert len(wanted) == 1

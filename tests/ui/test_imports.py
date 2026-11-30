"""Bringing music in: a file read at once is handed over as LilyPond text."""

from pathlib import Path

from euterpes.services.importing import Importer
from euterpes.ui.imports import Imports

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


def test_a_file_for_the_library_goes_to_the_library(qt):
    imports = Imports(None, Importer())
    wanted = []
    imports.for_library.connect(lambda text, name, _pictures: wanted.append(name))
    imports.read(FIXTURES / "musicxml" / "minuet.musicxml", to_library=True)
    assert len(wanted) == 1

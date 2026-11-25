"""Sharps, flats and note names coloured on the staff, in colours Options can change."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtGui import QColor

from euterpes import settings
from euterpes.core.lilypond import parse
from euterpes.ui.score_view import ScoreView, load_music_font

TEXT = "\\fixed c' { c4 cis bes e }"


@pytest.fixture
def view(qt):
    settings.put(settings.SCORE_PAGE_MODE, False)
    shown = ScoreView(load_music_font())
    score = parse(TEXT).score
    shown.set_score(score, lambda position: float(position) * 4)
    shown.resize(900, 300)
    shown.show()
    qt.processEvents()
    return shown, score


def _has_colour(view, colour: str, tolerance: int = 40) -> bool:
    want = QColor(colour)
    image = view.grab().toImage()
    return any(
        abs(pixel.red() - want.red()) < tolerance
        and abs(pixel.green() - want.green()) < tolerance
        and abs(pixel.blue() - want.blue()) < tolerance
        for y in range(0, image.height(), 2)
        for x in range(0, image.width(), 2)
        for pixel in [QColor(image.pixel(x, y))]
    )


def test_nothing_is_coloured_by_default(view):
    shown, _score = view
    assert shown.colours().notes == {}
    assert not _has_colour(shown, settings.NOTE_COLOUR_DEFAULTS["sharp"])


def test_sharps_and_flats_are_painted_in_their_colours(view):
    shown, _score = view
    shown.set_reading_aids(True, False)
    notes = shown.colours().notes
    assert len(notes) == 2  # the C sharp and the B flat
    assert _has_colour(shown, settings.NOTE_COLOUR_DEFAULTS["sharp"])
    assert _has_colour(shown, settings.NOTE_COLOUR_DEFAULTS["flat"])


def test_a_note_colour_of_ones_own_replaces_the_default(view):
    shown, _score = view
    settings.put(settings.NOTES_COLOUR + "name:E", "#00aa00")
    shown.set_reading_aids(False, True)
    assert _has_colour(shown, "#00aa00")


def test_a_selected_note_keeps_the_selection_colour_over_its_own(view):
    shown, score = view
    first = next(iter(score.events()))
    shown.set_reading_aids(False, True)
    shown.select([first.id])
    colours = shown.colours()
    assert first.id in colours.events  # the painter lets this win over colours.notes
    assert (first.id, 0) in colours.notes

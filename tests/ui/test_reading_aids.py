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


def test_the_whole_note_takes_the_colour_stem_and_all(view):
    shown, score = view
    shown.set_reading_aids(True, False)
    events = list(score.events())
    assert set(shown.colours().note_events) == {events[1].id, events[2].id}  # cis and bes


def test_stems_flags_dots_and_beam_segments_are_note_parts():
    from euterpes.core.engraving import Glyph, Line, Polygon, layout_score
    from euterpes.core.engraving.options import LayoutOptions
    from euterpes.ui.score_painter import _note_part

    beamed = layout_score(parse("\\fixed c' { cis8 e cis4 }").score, LayoutOptions(width=90))
    items = [item for system in beamed.systems for item in system.items]
    owned = [i for i in items if isinstance(i, (Line, Polygon, Glyph)) and i.event_id is not None]
    stems = [i for i in owned if isinstance(i, Line)]
    beams = [i for i in owned if isinstance(i, Polygon)]
    lone = layout_score(parse("\\fixed c' { cis8 r8 r4 }").score, LayoutOptions(width=90))
    flags = [
        i
        for system in lone.systems
        for i in system.items
        if isinstance(i, Glyph) and i.name.startswith("flag")
    ]
    assert stems and beams and flags
    assert all(_note_part(i) for i in (*stems, *beams, *flags))
    assert not _note_part(next(i for i in lone.systems[0].items if isinstance(i, Glyph)))


def test_a_beam_is_split_into_one_segment_per_note():
    from euterpes.core.engraving import Polygon, layout_score
    from euterpes.core.engraving.options import LayoutOptions

    score = parse("\\fixed c' { cis16 e gis a }").score
    events = list(score.events())
    items = [
        item
        for system in layout_score(score, LayoutOptions(width=90)).systems
        for item in system.items
    ]
    segments = {}
    for beam in (i for i in items if isinstance(i, Polygon) and i.event_id is not None):
        xs = [x for x, _y in beam.points]
        segments.setdefault(beam.event_id, []).append((min(xs), max(xs)))
    # Sixteenth notes: two beam levels, a segment of each level over every note, and the
    # segments of one level tile the beam from the first stem to the last without gaps.
    assert set(segments) == {event.id for event in events}
    for spans in segments.values():
        assert len(spans) == 2
    levels = [sorted(level) for level in zip(*(sorted(s) for s in segments.values()), strict=True)]
    for level in levels:
        assert level == sorted(level)
        for index in range(1, len(level)):
            assert level[index][0] == level[index - 1][1]

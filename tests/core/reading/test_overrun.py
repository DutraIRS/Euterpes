"""Bars of old music, whose bar lines stand between the staves and let notes ring on over them."""

from fractions import Fraction

import pytest

from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.model import EventKind
from euterpes.core.reading.build import read_score
from euterpes.core.reading.page import Box, Glyph, Page, Stroke

SPACE = 1.75
TOPS = (40.0, 60.0)


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _sign(name, x, y, width=2.3, size=20.0):
    return Glyph(name, Box(x, y - 0.9, x + width, y + 0.9), x, y, size, "Emmentaler-20")


def _note(staff, x, position, value=2):
    """A note ``position`` half spaces over the middle line, 1 a half and 2 a quarter note."""
    y = TOPS[staff] + 2 * SPACE - position * SPACE / 2
    head = _sign(f"noteheads.s{min(value, 2)}", x, y)
    stem = [] if value == 0 else [_line(x + 2.3, y - 6.0, x + 2.3, y)]
    return [head], stem


def _page(notes, lines, more=()):
    """Two staves with treble clefs and 4/4, and bar lines that stand between them only."""
    strokes = [_line(20, top + n * SPACE, 180, top + n * SPACE) for top in TOPS for n in range(5)]
    strokes += [_line(20, TOPS[0], 20, TOPS[1] + 4 * SPACE)]
    strokes += [_line(x, TOPS[0] + 4 * SPACE, x, TOPS[1], 0.3) for x in lines]
    glyphs = list(more)
    for top in TOPS:
        glyphs.append(_sign("clefs.G", 22, top + 3 * SPACE, 4.0))
        glyphs.append(_sign("four", 28, top + 2 * SPACE, 2.0))
        glyphs.append(_sign("four", 28, top + 4 * SPACE, 2.0))
    for heads, stems in notes:
        glyphs += heads
        strokes += stems
    return Page(0, 210, 297, tuple(glyphs), (), tuple(strokes))


def _voices(page):
    score = read_musicxml(read_score([page])[0])
    return score, [
        [
            (float(e.onset), e.duration.length, e.notes[0].pitch.midi)
            for voice in staff.voices
            for e in voice.events
            if e.kind is EventKind.NOTE
        ]
        for staff in score.staves
    ]


HALF, QUARTER = Fraction(1, 2), Fraction(1, 4)


def _two_bars():
    upper = [_note(0, 40, 0, 1), _note(0, 80, 1, 1), _note(0, 120, 0, 1), _note(0, 150, 1, 1)]
    lower = [_note(1, 40, 0), _note(1, 60, 1, 1), _note(1, 95, 0, 1)]
    lower += [_note(1, 125, 1), _note(1, 150, 0, 1)]
    return upper + lower


def test_a_note_rings_on_over_a_bar_line_that_leaves_the_staff_open():
    score, (upper, lower) = _voices(_page(_two_bars(), [110, 180]))
    assert [length for _, length, _ in upper] == [HALF] * 4
    assert [(at, length) for at, length, _ in lower] == [
        (0.0, QUARTER),
        (0.25, HALF),
        (0.75, HALF),
        (1.25, QUARTER),
        (1.5, HALF),
    ]
    assert not any(note.tie for event in score.events() for note in event.notes)
    assert "b4 c'2 b c'4 b2" in write_score(score)


def test_the_metre_tells_a_bar_line_that_every_staff_rings_over():
    upper = [_note(0, 40, 0), _note(0, 60, 1, 1), _note(0, 95, 0, 1)]
    upper += [_note(0, 125, 1), _note(0, 150, 0, 1)]
    _, (above, below) = _voices(_page(upper + _two_bars()[4:], [180]))
    assert [at for at, _, _ in above] == [at for at, _, _ in below] == [0.0, 0.25, 0.75, 1.25, 1.5]


@pytest.mark.parametrize(("value", "midi"), [("sharp", 72), ("flat", 70)])
def test_a_small_accidental_over_a_note_is_for_that_note_alone(value, midi):
    sign = _sign(f"accidentals.{value}", 80.4, 35, 1.2, 16.0)
    notes = [_note(0, 40, 0, 1), _note(0, 80, 0, 1), _note(0, 120, 0, 1), _note(0, 150, 0, 1)]
    _, (upper, _) = _voices(_page(notes + _two_bars()[4:], [110, 180], [sign]))
    assert [pitch for _, _, pitch in upper][:2] == [71, midi]


def test_in_an_open_bar_a_sharp_holds_while_its_note_is_repeated_and_no_longer():
    """Old music with its bar lines between the staves: over the line too, but not past a note."""
    places = ((40, 0), (80, 0), (120, 0), (140, 1), (160, 0))
    notes = [_note(0, x, at, 1 if x < 120 else 2) for x, at in places[:4]]
    notes.append(_note(0, 160, 0, 1))
    sign = _sign("accidentals.sharp", 77.5, TOPS[0] + 2 * SPACE, 1.8)
    _, (upper, _) = _voices(_page(notes + _two_bars()[4:], [110, 180], [sign]))
    assert [pitch for _, _, pitch in upper] == [71, 72, 72, 72, 71]

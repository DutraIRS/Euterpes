"""How a file says its bar numbers are set, from ``measure-numbering`` to ``\\override``."""

from fractions import Fraction

import pytest

from euterpes.core.importers import partwise
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import BarNumberLook
from euterpes.core.pitch import Pitch

SPACE = 1.75
PLAIN = 2.2 * SPACE * 72 / 25.4
"""LilyPond's size of plain words beside such staves, in points."""


def _read(numbers, sheet=True):
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
    bars = [partwise.Bar({"1": [note]}, time=(4, 4, ""), width=60.0) for _ in range(2)]
    bars[0].place = partwise.LinePlace(0.0, 60.0, None, ())
    part = partwise.Part(name="", staves=1, bars=bars)
    paper = partwise.Sheet(210.0, 297.0, SPACE, (10.0, 10.0, 20.0, 20.0)) if sheet else None
    return read_musicxml(partwise.to_musicxml([part], {}, paper, partwise.Dress(numbers=numbers)))


@pytest.mark.parametrize(
    ("numbers", "look"),
    [
        (
            partwise.BarNumbers(True, PLAIN * 2 ** (-2 / 6), over=1.1),  # as LilyPond's own
            BarNumberLook(),
        ),
        (
            partwise.BarNumbers(True, PLAIN, italic=True, side="left", over=2.45),
            BarNumberLook(0.0, italic=True, side=-1.0, padding=2.4),
        ),
        (
            partwise.BarNumbers(True, PLAIN * 2 ** (1.4 / 6), bold=True, side="center", over=0.55),
            BarNumberLook(1.4, bold=True, side=0.0, padding=0.5),
        ),
    ],
)
def test_numbers_look_as_the_page_prints_them(numbers, look):
    score = _read(numbers)
    assert (score.bar_numbers, score.bar_number_look) == (True, look)


def test_a_page_without_numbers_has_none():
    assert not _read(partwise.BarNumbers(False)).bar_numbers
    assert not _read(partwise.BarNumbers(False), sheet=False).bar_numbers


def test_a_file_that_does_not_say_keeps_the_usual_ones():
    score = _read(None)
    assert (score.bar_numbers, score.bar_number_look) == (True, BarNumberLook())


def test_numbers_of_no_known_size_keep_lilyponds():
    look = _read(partwise.BarNumbers(True, 9.0, italic=True, over=1.0), sheet=False).bar_number_look
    assert look == BarNumberLook(italic=True)


def test_a_page_of_a_scan_that_shows_numbers_speaks_for_all():
    note = "<note><rest/><duration>4</duration></note>"
    said = "<print><measure-numbering{}>{}</measure-numbering></print>"
    italic = " font-style='italic'"

    def read(*pages):
        measures = "".join(
            f"<measure number='{number}'>{page}{note}</measure>"
            for number, page in enumerate(pages, 1)
        )
        return read_musicxml(
            f"<score-partwise><part-list/><part id='P1'>{measures}</part></score-partwise>".encode()
        )

    score = read(said.format("", "none"), said.format(italic, "system"))
    assert score.bar_numbers and score.bar_number_look.italic
    assert not read(said.format("", "none"), said.format("", "none")).bar_numbers


def test_the_number_printed_over_a_line_is_that_of_its_bar():
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
    bars = [partwise.Bar({"1": [note]}, time=(4, 4, ""), number=n) for n in (0, 0, 20, 0)]
    score = read_musicxml(partwise.to_musicxml([partwise.Part(bars=bars)], {}))
    assert [bar.number for bar in score.bars] == [1, 2, 20, 21]
    text = write_score(score)
    assert text.count("\\set Score.currentBarNumber = #20 ") == 1
    assert [bar.number for bar in parse(text).score.bars] == [1, 2, 20, 21]

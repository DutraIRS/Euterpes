"""Where the dynamics of a scanned page stand, measured from their letters' ink."""

from xml.etree import ElementTree

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes.core.engraving.dynamic_lines import DYNAMIC_LINE  # noqa: E402
from euterpes.core.importers.mark_places import dynamic_spot  # noqa: E402
from euterpes.omr_mark_heights import dynamic_place  # noqa: E402
from euterpes.omr_words import Line, Staff  # noqa: E402

SPACE = 20.0
STAFF = Staff(100, 200, 1000, 280)
INKS = {"f": (1.9, 0.7), "p": (1.2, 0.6), "m": (1.2, 0.0)}
"""How far a letter's ink goes over the line it stands on, and under it, in staff spaces."""


def _page(name, left, base):
    """A page with a dynamic on it, its letters blocks as tall as theirs, a space wide."""
    page = numpy.full((600, 1100), 255, numpy.uint8)
    for number, letter in enumerate(name):
        over, under = INKS[letter]
        x = round(left + number * 1.2 * SPACE)
        page[round(base - over * SPACE) : round(base + under * SPACE), x : x + 20] = 0
    return page


def _read(name, left, base):
    """The dynamic as it is read: a box looser than its ink."""
    return Line(name, left - 6, base - 45, left + 24 * len(name) + 6, base + 22)


def _spot(page, line, note):
    place = dynamic_place(page, line, note, STAFF, SPACE)
    assert place is not None
    return dynamic_spot(ElementTree.Element("dynamics", place), line.text)


@pytest.mark.parametrize("name", ["f", "p", "mf", "pp"])
def test_the_height_is_that_of_the_line_the_letters_stand_on(name):
    """Seven spaces under the staff's top line: five under its middle, less half an m's height."""
    spot = _spot(_page(name, 500, 340), _read(name, 500, 340), 510)
    assert dict(spot.places)[DYNAMIC_LINE] == pytest.approx((-4.38,), abs=0.12)


def test_a_dynamic_aside_of_its_note_is_told_so():
    page, line = _page("f", 500, 340), _read("f", 500, 340)
    beside, at = _spot(page, line, 470.0), _spot(page, line, 512.0)
    assert beside.shift[0] - at.shift[0] == pytest.approx(42 / SPACE, abs=0.35)


@pytest.mark.parametrize(
    ("top", "bottom", "left", "right"),
    [
        (280, 500, 526, 529),  # a stem that passes it
        (356, 360, 508, 512),  # a speck under it
        (300, 302, 100, 1000),  # a line over it
        (318, 334, 534, 546),  # the next letter
        (278, 292, 504, 516),  # a head over it
    ],
)
def test_other_ink_beside_the_letters_is_not_theirs(top, bottom, left, right):
    page, line = _page("p", 500, 340), _read("p", 500, 340)
    alone = dynamic_place(page, line, 510, STAFF, SPACE)
    page[top:bottom, left:right] = 0
    assert dynamic_place(page, line, 510, STAFF, SPACE) == alone


def test_a_dynamic_with_no_ink_says_nothing():
    page, line = numpy.full((600, 1100), 255, numpy.uint8), _read("p", 500, 340)
    assert dynamic_place(page, line, 510, STAFF, SPACE) is None
    assert dynamic_place(page[:10], line, 510, STAFF, SPACE) is None

r"""The note of a metronome mark, read from the page (``omr_tempo.py``)."""

from fractions import Fraction
from types import SimpleNamespace

import pytest

from euterpes.core.importers.tempo_text import metronome_words
from euterpes.omr_tempo import drawn_in, outside_marks, spelled_marks, without_notes_of
from euterpes.omr_words import Line

cv2 = pytest.importorskip("cv2")
numpy = pytest.importorskip("numpy")


def _page(hollow=False, flags=0, dot=False):
    """A note and an ``=`` as they are printed, at a staff space of 20 pixels."""
    page = numpy.full((120, 300), 255, numpy.uint8)
    cv2.ellipse(page, (52, 80), (13, 9), -20, 0, 360, 0, 3 if hollow else -1)
    cv2.line(page, (64, 77), (64, 20), 0, 3)  # the stem
    for flag in range(flags):
        cv2.line(page, (66, 21 + 14 * flag), (78, 36 + 14 * flag), 0, 6)
    if dot:
        cv2.circle(page, (86 if flags else 72, 80), 4, 0, -1)
    for top in (58, 70):
        cv2.rectangle(page, (96, top), (119, top + 3), 0, -1)
    return page


def _line(text="J = 120"):
    return Line(text, 40.0, 40.0, 180.0, 92.0, 0.99)


@pytest.mark.parametrize(
    ("drawn", "beat"),
    [
        ({}, Fraction(1, 4)),
        ({"hollow": True}, Fraction(1, 2)),
        ({"flags": 1}, Fraction(1, 8)),
        ({"flags": 2}, Fraction(1, 16)),
        ({"dot": True}, Fraction(3, 8)),
        ({"hollow": True, "dot": True}, Fraction(3, 4)),
        ({"flags": 1, "dot": True}, Fraction(3, 16)),
    ],
)
def test_a_mark_is_spelled_with_the_note_drawn_in_it(drawn, beat):
    (mark,) = spelled_marks(_page(**drawn), [_line()])
    read = metronome_words(mark.text)
    assert (read.beat, read.per_minute) == (beat, 120)


@pytest.mark.parametrize(
    ("said", "words"),
    [("= 120", ""), ("Allegro (d= 120)", "Allegro"), ("( = 120)", "")],
)
def test_what_the_reader_made_of_the_note_is_replaced_and_the_words_stay(said, words):
    (mark,) = spelled_marks(_page(), [_line(said)])
    assert metronome_words(mark.text).words == words


def test_a_line_with_no_note_before_its_equals_sign_is_no_mark():
    page = _page()
    page[:, :90] = 255  # the note rubbed out
    assert spelled_marks(page, [_line()]) == []
    assert spelled_marks(_page(), [_line("x = y"), _line("dolce")]) == []


def test_the_staff_close_under_a_mark_is_not_its_equals_sign():
    page = _page(hollow=True)
    for y in (102, 114):
        cv2.line(page, (0, y), (299, y), 0, 2)
    (mark,) = spelled_marks(page, [_line("= 120")])
    assert metronome_words(mark.text).beat == Fraction(1, 2)


def test_the_box_of_a_marks_note_is_that_of_its_ink():
    page = numpy.full((420, 700), 255, numpy.uint8)
    page[200:320, 300:600] = _page(hollow=True)
    line = Line("= 120", 340.0, 240.0, 480.0, 292.0, 0.99)
    (box,) = drawn_in(page, spelled_marks(page, [line]))
    assert box == pytest.approx((338, 218, 366, 292), abs=2)
    assert drawn_in(numpy.full_like(page, 255), [_line()]) == []


def test_the_note_of_a_mark_is_no_note_of_the_chord_under_it():
    """A mark close over the staff is read as one more note of the first chord."""
    page = _page(hollow=True)
    drawn = drawn_in(page, spelled_marks(page, [_line("= 120")]))
    marks_head, own_head = (39.0, 71.0, 65.0, 89.0), (39.0, 131.0, 65.0, 149.0)

    def symbol(rhythm, place=None):
        return SimpleNamespace(rhythm=rhythm, image_coordinates=place)

    voice = [symbol("clef_G2", (10.0, 140.0)), symbol("note_2", (52.0, 80.0)), symbol("chord")]
    voice += [symbol("note_2", (52.0, 140.0)), symbol("note_4", (52.5, 80.0))]
    left = without_notes_of(voice, [marks_head, own_head], drawn)
    # one seen at no head is not taken off: where it is on the page is not sure
    assert left == [voice[0], voice[3], voice[4]]


def test_a_digit_of_a_marks_number_is_outside_no_mark():
    mark = _line()
    inside = Line("2", 140.0, 60.0, 150.0, 80.0, 0.99)
    under = Line("2", 140.0, 160.0, 150.0, 180.0, 0.99)
    assert outside_marks([inside, under], [mark]) == [under]

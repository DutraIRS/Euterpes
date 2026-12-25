"""Octave signs: found with their dashed line, written into the recogniser's score."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_ottava import Shift, find_shifts, without_shifts_read, write_shifts
from euterpes.omr_words import Line, Staff

SPACE = 20
STAVES = [[Staff(50, 100, 750, 180), Staff(50, 300, 750, 380)]]


def _sign(text: str, left: float, top: float) -> Line:
    return Line(text, left, top, left + 50, top + 30, 0.9)


def _page(dashes: int):
    numpy = pytest.importorskip("numpy")
    page = numpy.full((500, 800), 255, numpy.uint8)
    for dash in range(dashes):
        left = 160 + 30 * dash
        page[52:55, left : left + 14] = 0
    return page


def test_a_sign_reaches_as_far_as_its_dashed_line() -> None:
    pytest.importorskip("cv2")
    (shift,) = find_shifts(_page(8), [_sign("8va", 100, 50)], STAVES, SPACE)
    assert (shift.line, shift.staff, shift.octaves) == (0, 0, 1)
    assert shift.right == pytest.approx(160 + 30 * 7 + 14)


@pytest.mark.parametrize(("text", "signs"), [("8va-1", 1), ("8va--]", 1), ("8va1", 0), ("8-1", 1)])
def test_the_hook_at_the_end_of_its_dashes_is_read_as_a_stroke(text: str, signs: int) -> None:
    pytest.importorskip("cv2")
    assert len(find_shifts(_page(8), [_sign(text, 100, 50)], STAVES, SPACE)) == signs


def test_a_bare_figure_without_a_line_is_no_sign() -> None:
    pytest.importorskip("cv2")
    assert find_shifts(_page(1), [_sign("8", 100, 50)], STAVES, SPACE) == []
    assert find_shifts(_page(8), [_sign("18", 100, 50)], STAVES, SPACE) == []


def test_the_notes_under_a_sign_sound_an_octave_higher() -> None:
    measure = "<measure>" + "<note><pitch><step>C</step><octave>5</octave></pitch></note>" * 3
    score = ElementTree.fromstring(
        f"<score-partwise><part>{measure}</measure></part></score-partwise>"
    )
    places = {id(note): (100.0 * at, 120.0) for at, note in enumerate(score.iter("note"), 1)}
    write_shifts(
        score,
        [Shift(0, 0, 90, 210, 1)],
        [[STAVES[0][0]]],
        lambda bar: [(note, places[id(note)]) for note in bar.findall("note")],
        lambda _y: 0,
    )
    assert [octave.text for octave in score.iter("octave")] == ["6", "6", "5"]
    assert [child.tag for child in score.find("part/measure")] == [
        "direction",
        "note",
        "note",
        "direction",
        "note",
    ]
    assert [shift.get("type") for shift in score.iter("octave-shift")] == ["down", "stop"]


def test_a_sign_homr_read_is_left_to_the_page_which_shows_where_it_ends() -> None:
    """homr says where a sign begins and often not where it ends: the line's other notes go
    up an octave with it. Without its signs the notes are written where they stand."""
    generator = pytest.importorskip("homr.music_xml_generator")
    vocabulary = pytest.importorskip("homr.transformer.vocabulary")
    read = ["clef_G2", "timeSignature/4", "octaveShift_8va", *["note_4", "note_4", "barline"] * 2]
    voice = [vocabulary.EncodedSymbol(each, "C5", "_", "_", position="upper") for each in read]
    as_read = generator.generate_xml(generator.XmlGeneratorArguments(), [voice], "")
    assert [octave.text for octave in as_read.iter("octave")] == ["6"] * 4
    left = without_shifts_read(voice)
    assert [each.rhythm for each in left] == [each for each in read if "octaveShift" not in each]
    as_printed = generator.generate_xml(generator.XmlGeneratorArguments(), [left], "")
    assert [octave.text for octave in as_printed.iter("octave")] == ["5"] * 4
    assert as_printed.find(".//octave-shift") is None


def _dotted(row: int = 60, hook: int = 0, worn: bool = False, word: bool = False, dots: int = 30):
    """An 8 that a row of dots begins at: ``hook`` the way it turns at its end, 1 for down."""
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((500, 800), 255, numpy.uint8)
    for middle, high in ((row - 8, 8), (row + 8, 9)):
        cv2.ellipse(page, (120, middle), (9, high), 0, 0, 360, 0, 4)
    if worn:
        cv2.ellipse(page, (120, row - 8), (8, 7), 0, 0, 360, 0, -1)
    if word:  # the letter before it, in the same word
        cv2.rectangle(page, (88, row - 12), (102, row + 12), 0, 3)
    for dot in range(dots):
        page[row - 2 : row + 2, 140 + 12 * dot : 145 + 12 * dot] = 0
    for dot in range(1, 4):
        if hook:
            at = row + hook * 8 * dot
            page[at - 2 : at + 2, 140 + 12 * (dots - 1) : 145 + 12 * (dots - 1)] = 0
    return page


@pytest.mark.parametrize("worn", [False, True])
def test_an_8_that_a_row_of_dots_begins_at_is_a_sign_though_no_word_reader_read_it(worn) -> None:
    (shift,) = find_shifts(_dotted(worn=worn), [], STAVES, SPACE)
    assert (shift.line, shift.staff, shift.octaves) == (0, 0, 1)
    assert (shift.left, shift.right) == pytest.approx((109, 145 + 12 * 29), abs=3)


def test_a_sign_the_word_reader_read_too_is_one() -> None:
    assert len(find_shifts(_dotted(), [_sign("8", 100, 45)], STAVES, SPACE)) == 1


def _dots(page, places) -> None:
    for x, y in places:
        page[y - 2 : y + 2, x : x + 5] = 0


READ = [_sign("8", 80, 45)]


@pytest.mark.parametrize("signs", [[], READ], ids=["not read", "read"])
def test_a_line_that_rises_and_falls_with_its_notes_is_followed_to_its_end(signs) -> None:
    page = _dotted(dots=0)
    row = [(140 + 12 * n, 70 - min(n, 15) + max(n - 25, 0)) for n in range(40)]
    _dots(page, row)
    (shift,) = find_shifts(page, signs, STAVES, SPACE)
    assert shift.right == row[-1][0] + 5


@pytest.mark.parametrize(
    ("covered", "after", "hook", "end"),
    [
        (5, 10, 0, 29),  # a beam over five of its dots
        (5, 3, 0, 15),  # three specks after it: too few to go on
        (5, 10, 1, 15),  # ended in its hook, and another line after it
        (9, 10, 0, 15),  # too long a stretch
    ],
)
def test_a_line_goes_on_after_what_covers_a_few_of_its_dots(covered, after, hook, end) -> None:
    page = _dotted(dots=15, hook=hook)
    _dots(page, [(140 + 12 * n, 60) for n in range(14 + covered, 14 + covered + after)])
    for signs in ([], READ):
        (shift,) = find_shifts(page, signs, STAVES, SPACE)
        assert shift.right == pytest.approx(145 + 12 * (end - 1), abs=1)


def test_a_rising_line_goes_on_rising_after_what_covers_it() -> None:
    page = _dotted(dots=0)
    _dots(page, [(140 + 12 * n, 70 - 2 * n) for n in range(25) if not 9 < n < 15])
    (shift,) = find_shifts(page, [], STAVES, SPACE)
    assert shift.right == 145 + 12 * 24


def test_specks_here_and_there_after_a_figure_are_no_line() -> None:
    page = _dotted(dots=0)
    for n in range(8):
        for x in (140 + 28 * n, 148 + 28 * n):
            page[58:62, x : x + 4] = 0
    assert find_shifts(page, READ, STAVES, SPACE) == []


def test_a_line_goes_on_only_on_its_way_and_with_its_dots_as_far_apart() -> None:
    for step, off in ((12, 12), (24, 0)):
        page = _dotted(dots=15)
        _dots(page, [(140 + 12 * 18 + step * n, 60 + off) for n in range(10)])
        (shift,) = find_shifts(page, [], STAVES, SPACE)
        assert shift.right == pytest.approx(145 + 12 * 14, abs=1)


@pytest.mark.parametrize(
    "drawn",
    [{"dots": 6}, {"worn": True, "word": True}],
    ids=["a few dots", "the last letter of a word"],
)
def test_a_figure_or_letter_before_some_dots_is_no_sign(drawn) -> None:
    assert find_shifts(_dotted(**drawn), [], STAVES, SPACE) == []


@pytest.mark.parametrize(
    ("hook", "staff", "octaves"),
    [(1, 1, 1), (-1, 0, -1), (0, 1, 1)],
    ids=["down", "up", "none"],
)
def test_the_hook_of_a_line_between_two_staves_points_at_its_notes(hook, staff, octaves) -> None:
    """The line stands nearer the upper staff, as over high notes of the lower one."""
    (shift,) = find_shifts(_dotted(row=220, hook=hook), [], STAVES, SPACE)
    assert (shift.line, shift.staff, shift.octaves) == (0, staff, octaves)

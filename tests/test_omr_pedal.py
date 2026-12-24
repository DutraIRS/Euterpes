"""The sustain pedal of a scanned page: picked from what the reader of words read, then written."""

import io
import math
from types import SimpleNamespace
from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.omr_pedal import (
    find_stars,
    is_pedal,
    large_as_ped,
    pedal_signs,
    place_pedal,
    write_pedal,
)
from euterpes.omr_words import Line, Staff
from tests.test_omr_wedges import _measure

STAVES = [Staff(100, 100, 1400, 140), Staff(100, 400, 1400, 440)]
"""Two lines of music, one staff each."""


def sign(text, left, top=160, width=50, score=0.8):
    return Line(text, left, top, left + width, top + 30, score)


SPACE = 20


def drawn(petals, across=30, *, skip=(), size=0.42):
    """A page with one star: ``petals`` round dots on spokes from its middle, but those to skip."""
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.zeros((800, 800), numpy.uint8)  # drawn large, and made small as a scan is
    far = 400 * (1 - size * 2 * math.pi / petals / 2)
    for at in range(petals):
        if at in skip:
            continue
        turn = 2 * math.pi * at / petals
        x, y = round(400 + far * math.cos(turn)), round(400 + far * math.sin(turn))
        cv2.line(page, (400, 400), (x, y), 255, 60)
        cv2.circle(page, (x, y), round(400 - far), 255, -1)
    return _shrunk(page, across)


def blot():
    """A round blot whose edge is a little wavy."""
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    turns = numpy.linspace(0, 2 * math.pi, 400)
    far = 400 * (0.95 + 0.05 * numpy.cos(8 * turns))
    edge = numpy.stack([400 + far * numpy.cos(turns), 400 + far * numpy.sin(turns)], 1)
    page = numpy.zeros((800, 800), numpy.uint8)
    cv2.fillPoly(page, [edge.round().astype("int32")], 255)
    return _shrunk(page, 30)


def _shrunk(page, across):
    cv2 = pytest.importorskip("cv2")
    small = cv2.resize(page, (across, across), interpolation=cv2.INTER_AREA)
    return cv2.copyMakeBorder(small, 50, 50, 50, 50, cv2.BORDER_CONSTANT, value=0)


@pytest.mark.parametrize("petals", [6, 8, 10])
def test_a_star_is_told_by_its_petals_however_many(petals):
    (star,) = find_stars((drawn(petals) > 127).astype("uint8") * 255, SPACE)
    assert star.text == "*"
    assert (star.left, star.top, star.right, star.bottom) == pytest.approx((50, 50, 80, 80), abs=2)


def test_a_star_in_a_small_scan_is_one_too():
    page = (drawn(8, across=17) > 127).astype("uint8") * 255
    assert len(find_stars(page, SPACE / 2)) == 1


def test_ink_with_no_petals_or_with_one_gone_and_a_star_of_another_size_are_no_stars():
    cv2 = pytest.importorskip("cv2")
    others = [
        drawn(4),  # a double sharp
        drawn(5),  # an asterisk, which sends to a footnote
        drawn(16),
        drawn(8, skip=(3, 4)),
        drawn(8, across=18),
        drawn(8, across=60),
        blot(),
        cv2.circle(drawn(8) * 0, (65, 65), 14, 255, -1),  # a dot
        cv2.circle(drawn(8) * 0, (65, 65), 14, 255, 3),  # a ring
        cv2.putText(drawn(8) * 0, "8", (50, 80), cv2.FONT_HERSHEY_DUPLEX, 1.3, 255, 3),
    ]
    found = [find_stars((page > 127).astype("uint8") * 255, SPACE) for page in others]
    assert found == [[]] * len(others)


def _ped_against(left, tall=None):
    """A star that a *Ped.* touches, over one of its petals, and as tall a thing as ``tall``."""
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    page = numpy.zeros((140, 220), numpy.uint8)
    page[50:82, 50:82] = drawn(8, across=32)[50:82, 50:82]
    cv2.circle(page, (80, 60), 5, 255, -1)
    letters = [(80, 58), (88, 45), (96, 82), (108, 55), (120, 82), (138, 45)]
    cv2.polylines(page, [numpy.array(letters, "int32")], False, 255, 5)
    if tall:
        page[44 : 44 + tall, 104 : 104 + tall] = drawn(8, across=tall)[
            50 : 50 + tall, 50 : 50 + tall
        ]
    page = page if left else page[:, ::-1]
    return (page > 127).astype("uint8") * 255


@pytest.mark.parametrize("left", [True, False])
def test_a_star_that_touches_the_ped_beside_it_is_told_from_it(left):
    star, ped = find_stars(_ped_against(left), SPACE)
    assert (star.text, ped.text) == ("*", "Ped.")
    begun, ended = (50, 82) if left else (138, 170)
    assert (star.left, star.top, star.right, star.bottom) == pytest.approx(
        (begun, 50, ended, 82), abs=3
    )
    assert ped.left >= star.right - 1 if left else ped.right <= star.left + 1
    assert is_pedal(ped)


def test_nothing_as_tall_as_the_ped_is_the_star_that_touches_it():
    star, _ped = find_stars(_ped_against(True, tall=42), SPACE)
    assert star.left == pytest.approx(50, abs=3)


def test_a_star_that_stands_higher_than_what_it_touches_is_none():
    """As the *m* of an *mf* does, whose *f* goes on down."""
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    page = _ped_against(True)
    assert len(find_stars(page, SPACE)) == 2
    cv2.polylines(page, [numpy.array([(120, 82), (112, 92)], "int32")], False, 255, 5)
    assert find_stars(page, SPACE) == []


def test_the_ped_told_from_its_star_is_there_once_where_it_was_read_with_it():
    read = sign("Ped.", 200, width=90)
    cut = [sign("*", 200, width=30, score=1.0), sign("Ped.", 232, width=58, score=1.0)]
    assert pedal_signs([read], cut, STAVES) == cut


def test_only_ink_as_large_as_a_ped_is_given_to_the_reader():
    numpy = pytest.importorskip("numpy")
    page = numpy.zeros((400, 900), numpy.uint8)
    sizes = [(64, 40), (40, 40), (100, 40), (64, 24), (64, 64)]
    for at, (width, height) in enumerate(sizes):
        page[100 : 100 + height, 50 + 150 * at : 50 + 150 * at + width] = 255
    assert large_as_ped(page, SPACE) == [(50, 100, 114, 140)]


def test_the_page_is_searched_for_the_peds_the_reader_passed_by():
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 900), 255, numpy.uint8)
    for left, width in ((50, 64), (250, 64), (450, 80)):
        page[100:140, left : left + width] = 0
    given = []

    def reader(image, **_how):
        given.append(image.shape[1])
        text = "Ped." if image.shape[1] < 75 else "dolce"
        return SimpleNamespace(txts=(text,), scores=(0.9,))

    known = [Line("Ped.", 50, 100, 114, 140, 0.9)]
    pedals = omr_worker._pedals(reader, page, known, SPACE)
    assert [(line.text, line.left) for line in pedals] == [("Ped.", 250)]
    assert len(given) == 2, "what was read as Ped. is not read again"


def test_a_page_of_homrs_has_its_peds_and_stars_in_the_pixels_of_the_picture_it_was_given(tmp_path):
    """The star is seen on that picture alone: homr's page, half its size, has only a blot."""
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    page = numpy.full((400, 900, 3), 255, numpy.uint8)
    page[260:300, 200:264] = 0
    printed = numpy.full((800, 1800), 255, numpy.uint8)
    printed[480:640, 850:1010] = numpy.minimum(printed[480:640, 850:1010], 255 - drawn(8, 60))
    page[265:295, 450:480] = 0
    picture = str(tmp_path / "page.png")
    cv2.imwrite(picture, printed)
    lines = [100.0, 120.0, 140.0, 160.0, 180.0]
    grid = [SimpleNamespace(x=x, y=lines) for x in (50.0, 850.0)]
    system = SimpleNamespace(staffs=[SimpleNamespace(min_x=50.0, max_x=850.0, grid=grid)])

    def reader(_image, use_det, **_how):
        if use_det:
            return SimpleNamespace(boxes=None, txts=None, scores=None)
        return SimpleNamespace(txts=("Sed.",), scores=(0.9,))

    def to_input(point):
        return 2 * point[0], 2 * point[1]

    signs, _staves = omr_worker._page_words(reader, page, [system], to_input, False, picture)[1]
    assert [line.text for line in signs] == ["Sed.", "*"]
    assert [line.left for line in signs] == pytest.approx([400, 900], abs=4)


def test_a_star_counts_only_where_a_ped_is_on_its_page_or_on_the_one_before(monkeypatch):
    ped, star = Line("Ped.", 50, 100, 114, 140, 0.9), Line("*", 200, 100, 230, 130, 1.0)
    pages, state, found = [[star], [ped], [star], [star]], {"page": 0}, {}
    monkeypatch.setattr(omr_worker, "_words", object())
    monkeypatch.setattr(
        omr_worker, "_page_words", lambda *_: (None, (pages[state["page"]], []), *[None] * 6)
    )
    read = omr_worker._between_staves(state, found, [""] * 4, io.StringIO())
    for page in range(4):
        state["page"], found[page] = page, omr_worker.PageFound()
        read(SimpleNamespace(original_image=None), [], {})
    assert [found[page].pedals[0] for page in range(4)] == [[], [ped], [star], []]


def test_the_pedal_signs_as_the_reader_reads_them_and_the_stars_level_with_them():
    lines = [
        sign("Sed.", 200),
        sign("崇", 400, width=25, score=0.55),
        sign("Eed.", 600),
        sign("*", 800, top=220, width=25),  # not level with a Ped.: no star
        sign("3", 700, width=20),  # a fingering
        sign("Ped.", 900, score=0.3),  # the reader doubts it
        sign("Ped.", 900, top=900),  # far from every staff
        sign("dolce", 1000),
    ]
    stars = [sign("*", 1100, top=280, width=25), sign("*", 1200, top=900, width=25)]
    found = [(line.text, line.left) for line in pedal_signs(lines, stars, STAVES)]
    assert found == [("Sed.", 200), ("Eed.", 600), ("崇", 400), ("*", 1100)]


def test_the_pedal_goes_down_at_its_sign_comes_up_at_the_star_and_changes_at_a_sign_while_down():
    notes = [(210, 120), (420, 120), (610, 120), (1300, 120), (300, 420)]
    signs = [
        sign("Ped.", 600),
        sign("*", 410, width=20),
        sign("Ped.", 195),
        sign("Ped.", 1290),
        sign("*", 280, top=460, width=20),  # on the next line: the pedal held over the line's end
        sign("*", 1350, top=460, width=20),  # while the pedal is up: a misreading
    ]
    assert place_pedal(signs, STAVES, notes) == [
        (0, "start"),
        (1, "stop"),
        (2, "start"),
        (3, "change"),
        (4, "stop"),
    ]


def test_where_a_ped_begins_at_its_note_and_where_it_stands_in_the_middle_under_it():
    notes = [(200, 120), (270, 120), (500, 120), (570, 120), (900, 120)]
    begun = [sign("Ped.", left, width=100) for left in (195, 495, 895)]
    begun.append(sign("*", 530, width=80))  # in the middle under its note, wherever Ped. is
    assert [note for note, _step in place_pedal(begun, STAVES, notes)] == [0, 2, 3, 4]
    middle = [sign("Ped.", left, width=60) for left in (235, 538, 868)]
    assert [note for note, _step in place_pedal(middle, STAVES, notes)] == [1, 3, 4]


def test_where_the_signs_stand_under_the_left_edges_of_their_heads():
    """The notes are close, so that the middle of a sign is as near to the note before."""
    space = (STAVES[0].bottom - STAVES[0].top) / 4
    notes = [(100 + 1.3 * space * at, 120.0) for at in range(40)]
    left = [
        (name, notes[at][0] - 0.7 * space) for name, at in (("Ped.", 4), ("*", 7), ("Ped.", 12))
    ]
    signs = [sign(name, middle - 25, width=50) for name, middle in left]
    assert place_pedal(signs, STAVES, notes) == [(4, "start"), (7, "stop"), (12, "start")]


def test_a_sign_is_of_the_staff_over_it_though_the_next_is_nearer():
    notes = [(210, 120), (212, 420)]
    assert place_pedal([sign("Ped.", 195, top=330)], STAVES, notes) == [(0, "start")]


def test_the_first_star_of_a_page_lets_up_the_pedal_of_the_page_before():
    notes = [(210, 120), (420, 120), (610, 120)]
    signs = [sign("*", left, width=20) for left in (200, 600)] + [sign("Ped.", 405)]
    steps = [(0, "stop"), (1, "start"), (2, "stop")]
    assert place_pedal(signs, STAVES, notes) == steps


def test_a_sign_far_under_the_staff_is_of_the_low_note_over_it():
    notes = [(150, 120), (210, 215), (300, 120)]
    assert place_pedal([sign("Ped.", 195, top=240)], STAVES, notes) == [(1, "start")]


def test_the_pedal_is_written_below_its_notes_and_the_importer_takes_it():
    score = _measure(("C", "", False), ("D", "", False), ("E", "", False), ("F", "", False))
    notes = score.findall("part/measure/note")
    write_pedal([(notes[0], "start"), (notes[1], "change"), (notes[2], "stop")], score)
    assert {each.get("placement") for each in score.iter("direction")} == {"below"}
    events = list(read_musicxml(ElementTree.tostring(score)).events())
    assert [event.pedal for event in events] == [("down",), ("up", "down"), ("up",), ()]
    write_pedal([(notes[3], "start")], score)
    assert len(list(score.iter("pedal"))) == 3, "a score with pedal marks is left as it is"

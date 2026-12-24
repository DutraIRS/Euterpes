"""Fermatas: told by the arch and the dot in it, and written at the notes they are of."""

from xml.etree import ElementTree

import pytest

from euterpes.omr_fermatas import Fermata, find_fermatas, write_fermatas, write_over_bar_lines
from euterpes.omr_words import Staff

SPACE = 20
STAVES = [Staff(0, 100, 600, 180), Staff(0, 400, 600, 480)]


@pytest.fixture
def clear():
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    return numpy.zeros((400, 600), numpy.uint8)


def _arch(clear, x, y, wide=52, tall=28, way=1):
    """An arch about (x, y), open to below, or to above where ``way`` is -1."""
    import cv2

    middle = (x, y + way * (tall // 2 - 2))
    turn = (180, 360) if way == 1 else (0, 180)
    cv2.ellipse(clear, middle, (wide // 2 - 2, tall - 4), 0, *turn, 255, 4)


def _dot(clear, x, y, across=8):
    import cv2

    cv2.circle(clear, (x, y), across // 2, 255, -1)


def test_an_arch_with_a_dot_in_it_is_one_whichever_way_it_is_open(clear):
    _arch(clear, 100, 100)
    _dot(clear, 100, 108)
    _arch(clear, 300, 100, way=-1)
    _dot(clear, 300, 92)
    found = sorted(find_fermatas(clear, SPACE), key=lambda sign: sign.x)
    assert [(round(sign.x, -1), round(sign.y, -1), sign.under) for sign in found] == [
        (100, 100, False),
        (300, 100, True),
    ]


def test_an_arch_alone_is_none(clear):
    _arch(clear, 100, 100)
    assert find_fermatas(clear, SPACE) == []


@pytest.mark.parametrize("dot", [(122, 108), (100, 130), (100, 60)])
def test_nor_is_one_whose_dot_is_elsewhere(clear, dot):
    """That of the note at the end of a short slur, or of one over or under it."""
    _arch(clear, 100, 100, wide=64)
    _dot(clear, *dot)
    assert find_fermatas(clear, SPACE) == []


@pytest.mark.parametrize("size", [(28, 28), (80, 28), (52, 12), (52, 50)])
def test_nor_is_a_curve_of_another_size(clear, size):
    _arch(clear, 100, 100, *size)
    _dot(clear, 100, 102, 4 if size[1] == 12 else 8)
    assert find_fermatas(clear, SPACE) == []


def test_a_fermata_with_a_large_dot_is_one(clear):
    _arch(clear, 100, 100)
    _dot(clear, 100, 108, 15)
    assert len(find_fermatas(clear, SPACE)) == 1


@pytest.mark.parametrize("way", [1, -1])
def test_nor_is_a_piece_of_a_slur_with_a_dot_under_it(clear, way):
    """It goes up or down all along, and is not bent."""
    import cv2

    cv2.line(clear, (76, 100 + 12 * way), (124, 100 - 12 * way), 255, 3)
    _dot(clear, 100 + 4 * way, 109)
    assert find_fermatas(clear, SPACE) == []


@pytest.mark.parametrize("across", [2, 20])
def test_nor_is_one_round_a_speck_or_a_head(clear, across):
    _arch(clear, 100, 100, wide=60, tall=40)
    _dot(clear, 100, 110, across)
    assert find_fermatas(clear, SPACE) == []


def _score(*chords):
    """Chords at these places of their notes, one element a note."""
    return [[(ElementTree.Element("note"), where) for where in chord] for chord in chords]


def _held(chords):
    return [
        sum(len(note.findall("notations/fermata")) for note, _where in chord) for chord in chords
    ]


def test_a_fermata_goes_to_the_nearest_note_on_the_side_it_is_open_to():
    chords = _score([(100, 60)], [(100, 200)], [(100, 260)])
    write_fermatas(chords, [Fermata(104, 100)], STAVES, SPACE)
    assert _held(chords) == [0, 1, 0]
    assert chords[1][0][0].find("notations/fermata").get("type") == "upright"
    write_fermatas(chords, [Fermata(104, 230, under=True)], STAVES, SPACE)
    assert _held(chords) == [0, 1, 0]
    assert chords[1][0][0].find("notations/fermata").get("type") == "inverted"
    write_fermatas(chords, [Fermata(104, 230)], STAVES, SPACE)
    assert _held(chords) == [0, 0, 1]


def test_a_chord_has_it_once_and_keeps_what_else_it_has():
    chords = _score([(100, 200), (100, 180)])
    for note, _where in chords[0]:
        notations = ElementTree.SubElement(note, "notations")
        ElementTree.SubElement(notations, "fermata")
        ElementTree.SubElement(notations, "slur")
    write_fermatas(chords, [Fermata(100, 100)], STAVES, SPACE)
    assert _held(chords) == [1]
    assert len(chords[0][0][0].findall("notations/slur")) == 1


def test_what_the_model_wrote_goes_where_none_is_printed():
    """It takes a turn for one, or a trill."""
    chords = _score([(100, 200)], [(300, 200)])
    for ((note, _where),) in chords:
        ElementTree.SubElement(ElementTree.SubElement(note, "notations"), "fermata")
    write_fermatas(chords, [Fermata(300, 120)], STAVES, SPACE)
    assert _held(chords) == [0, 1]


@pytest.mark.parametrize("sign", [Fermata(130, 100), Fermata(100, -60)])
def test_a_fermata_over_a_bar_line_or_far_from_every_note_is_no_notes(sign):
    chords = _score([(100, 200)])
    write_fermatas(chords, [sign], STAVES, SPACE)
    assert _held(chords) == [0]


def test_a_fermata_is_of_no_note_of_the_line_beyond_its_own():
    """A high note there may be nearer than a low one here, but another staff is between."""
    chords = _score([(100, 310)], [(400, 270)])
    write_fermatas(chords, [Fermata(100, 80), Fermata(400, 500, under=True)], STAVES, SPACE)
    assert _held(chords) == [0, 0]
    write_fermatas(chords, [Fermata(100, 200)], STAVES, SPACE)
    assert _held(chords) == [1, 0]


def _over_bar_lines(*signs):
    """The fermatas written over the bar lines of two measures on each of two staves.

    A measure has two notes, 100 and 200 from its left; the bar line between is at 300.
    """
    score, chords = ElementTree.Element("score"), []
    for y in (140, 440):
        for left in (0, 300):
            measure = ElementTree.SubElement(score, "measure")
            for x in (left + 100, left + 200):
                chords.append([(ElementTree.SubElement(measure, "note"), (x, y))])
    alone = write_fermatas(chords, signs, STAVES, SPACE)
    write_over_bar_lines(score, chords, alone, STAVES)
    return [
        [held.get("type") for held in measure.findall("barline[@location='right']/fermata")]
        for measure in score.iter("measure")
    ]


def test_a_fermata_between_two_measures_is_over_the_bar_line():
    """Where a piece of a study ends."""
    assert _over_bar_lines(Fermata(300, 60)) == [["upright"], [], [], []]
    assert _over_bar_lines(Fermata(300, 370)) == [[], [], ["upright"], []]
    assert _over_bar_lines(Fermata(300, 200, under=True)) == [["inverted"], [], [], []]
    assert _over_bar_lines(Fermata(560, 60)) == [[], ["upright"], [], []]  # the last bar line


@pytest.mark.parametrize("sign", [Fermata(150, 60), Fermata(30, 60), Fermata(300, 700)])
def test_one_amid_a_measure_before_the_first_note_or_over_no_staff_is_over_none(sign):
    assert _over_bar_lines(sign) == [[], [], [], []]


def test_a_fermata_over_a_bar_line_stands_after_how_the_line_is_drawn():
    """As MusicXML has them in order."""
    score = ElementTree.fromstring(
        "<score><measure><note/><barline location='right'><bar-style>light-light</bar-style>"
        "<repeat direction='backward'/></barline></measure></score>"
    )
    chords = [[(score.find("measure/note"), (100, 140))]]
    write_over_bar_lines(score, chords, [Fermata(300, 60)], STAVES)
    (line,) = score.iter("barline")
    assert [child.tag for child in line] == ["bar-style", "fermata", "repeat"]

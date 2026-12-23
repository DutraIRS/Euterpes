"""Fermatas: told by the arch and the dot in it, and written at the notes they are of."""

from xml.etree import ElementTree

import pytest

from euterpes.omr_fermatas import Fermata, find_fermatas, write_fermatas

SPACE = 20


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


@pytest.mark.parametrize("across", [2, 16])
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
    write_fermatas(chords, [Fermata(104, 100)], SPACE)
    assert _held(chords) == [0, 1, 0]
    write_fermatas(chords, [Fermata(104, 230, under=True)], SPACE)
    assert _held(chords) == [0, 1, 0]
    write_fermatas(chords, [Fermata(104, 230)], SPACE)
    assert _held(chords) == [0, 0, 1]


def test_a_chord_has_it_once_and_keeps_what_else_it_has():
    chords = _score([(100, 200), (100, 180)])
    for note, _where in chords[0]:
        notations = ElementTree.SubElement(note, "notations")
        ElementTree.SubElement(notations, "fermata")
        ElementTree.SubElement(notations, "slur")
    write_fermatas(chords, [Fermata(100, 100)], SPACE)
    assert _held(chords) == [1]
    assert len(chords[0][0][0].findall("notations/slur")) == 1


def test_what_the_model_wrote_goes_where_none_is_printed():
    """It takes a turn for one, or a trill."""
    chords = _score([(100, 200)], [(300, 200)])
    for ((note, _where),) in chords:
        ElementTree.SubElement(ElementTree.SubElement(note, "notations"), "fermata")
    write_fermatas(chords, [Fermata(300, 120)], SPACE)
    assert _held(chords) == [0, 1]


@pytest.mark.parametrize("sign", [Fermata(130, 100), Fermata(100, -60)])
def test_a_fermata_over_a_bar_line_or_far_from_every_note_is_no_notes(sign):
    chords = _score([(100, 200)])
    write_fermatas(chords, [sign], SPACE)
    assert _held(chords) == [0]

"""Turns, mordents and pralls: told by their shapes, written in the place of the model's guess."""

import io
import xml.etree.ElementTree as ElementTree
from itertools import pairwise

import pytest

from euterpes import omr_worker
from euterpes.omr_ornaments import Ornament, find_ornaments, write_ornaments

SPACE = 20


def _page(numpy):
    page = numpy.full((300, 700), 255, numpy.uint8)
    for line in range(150, 231, SPACE):
        page[line : line + 3, 20:680] = 0
    return page


def _zigzag(cv2, page, x: int, y: int, through: bool = False) -> None:
    """Five strokes, up and down by turns, about (x, y)."""
    bends = [(x - 20 + 8 * at, y + (5 if at % 2 == 0 else -5)) for at in range(6)]
    for (left, up), (right, down) in pairwise(bends):
        for thick in range(-4, 5):
            cv2.line(page, (left, up + thick), (right, down + thick), 0, 1)
    if through:
        cv2.line(page, (x, y - 14), (x, y + 14), 0, 2)


def _turn(cv2, page, x: int, y: int, side: int = 1) -> None:
    """An S lying on its side about (x, y), or with ``side`` -1 the inverted one."""
    for way, begin in ((-1, 90), (1, 270)):  # the two curls, each the other turned half round
        begin = begin if side == 1 else -begin - 230
        cv2.ellipse(page, (x + way * 12, y), (8, 8), 0, begin, begin + 230, 0, 5)
    cv2.line(page, (x - 7, y - side * 7), (x + 7, y + side * 7), 0, 7)


def _bold_m(cv2, page, x: int, y: int) -> None:
    for leg in (-12, 0, 12):
        cv2.rectangle(page, (x + leg - 3, y - 10), (x + leg + 3, y + 10), 0, -1)
    cv2.rectangle(page, (x - 12, y - 10), (x + 12, y - 6), 0, -1)


def _whole_note(cv2, page, x: int, y: int) -> None:
    cv2.ellipse(page, (x, y), (19, 10), 0, 0, 360, 0, -1)
    cv2.ellipse(page, (x, y), (9, 6), 60, 0, 360, 255, -1)


def _found(page):
    return [(sign.name, round(sign.x, -1), round(sign.y, -1)) for sign in _by_place(page)]


def _by_place(page):
    return sorted(find_ornaments(page, SPACE), key=lambda sign: sign.x)


@pytest.fixture
def cv2():
    return pytest.importorskip("cv2")


@pytest.fixture
def numpy():
    return pytest.importorskip("numpy")


def test_each_sign_is_told_by_its_shape(cv2, numpy) -> None:
    page = _page(numpy)
    _zigzag(cv2, page, 100, 100)
    _zigzag(cv2, page, 200, 100, through=True)
    _turn(cv2, page, 300, 100)
    _turn(cv2, page, 400, 100, side=-1)
    assert _found(page) == [
        ("inverted-mordent", 100, 100),
        ("mordent", 200, 100),
        ("turn", 300, 100),
        ("inverted-turn", 400, 100),
    ]


def test_a_sign_a_slur_ends_in_is_parted_from_it(cv2, numpy) -> None:
    page = _page(numpy)
    _zigzag(cv2, page, 200, 100)
    cv2.ellipse(page, (140, 110), (45, 18), 0, 180, 350, 0, 2)
    assert _found(page) == [("inverted-mordent", 200, 100)]


def test_a_sign_on_a_staff_line_is_found(cv2, numpy) -> None:
    page = _page(numpy)
    _zigzag(cv2, page, 200, 151)
    assert _found(page) == [("inverted-mordent", 200, 150)]


def test_letters_and_whole_notes_are_no_signs(cv2, numpy) -> None:
    page = _page(numpy)
    _bold_m(cv2, page, 100, 100)
    _whole_note(cv2, page, 200, 100)
    _whole_note(cv2, page, 300, 191)  # on a line
    cv2.putText(page, "w W S Z 8 2", (380, 110), cv2.FONT_HERSHEY_TRIPLEX, 0.9, 0, 2)
    assert _found(page) == []


_NO_SIGNS = {  # as they stood on pages, each a shape that but one of the conditions keeps out
    "a letter N": (
        12.6,
        """
        #####..........######
        ######.........######
        ...####..........##..
        ...#####.........##..
        ...#####.........##..
        ...#.####........##..
        ...#..####.......##..
        ...#...####......##..
        ...#....###......##..
        ...#....####.....##..
        ...#.....####....##..
        ...#......####...##..
        ...#.......###...##..
        ...#.......####..##..
        ...#........####.##..
        ...#.........######..
        ...#..........#####..
        ...#..........#####..
        ...#...........####..
        #######.........###..
        #######..........##..
        """,
    ),
    "a letter w": (
        11.1,
        """
        ###...###...##
        ###...###...##
        ###...###...##
        .##...###...#.
        .##...###..##.
        ..##.#.###.#..
        ..####..##.#..
        ..####..####..
        ...##....##...
        ...##....##...
        """,
    ),
    "a letter m": (
        11.1,
        """
        ....##...##...
        #######.####..
        .##...##...##.
        .##...##...##.
        .##...##...##.
        .##...##...##.
        .##...##...##.
        .##...##...##.
        ####.####.####
        """,
    ),
    "a piece of a slur": (
        9.7,
        """
        #...........
        ####........
        #######.....
        ...#######..
        ......######
        .........###
        .........###
        """,
    ),
    "a whole note on a line": (
        18.7,
        """
        ........##...........####........
        ........##...........####........
        ........#################........
        ......#######...###########......
        ....#######........##########....
        ...########.........##########...
        ..########...........##########..
        .#########............##########.
        .#########............##########.
        ##########.............##########
        ##########.............##########
        ##########.............##########
        .##########............#########.
        .##########............#########.
        ..##########...........########..
        ...##########.........########...
        ....##########........#######....
        ......##########....#######......
        ........#################........
        ...........##########............
        """,
    ),
    "a piece of a thick slur": (
        9.7,
        """
        ..............#
        .........######
        ......#########
        ..########.....
        ######.........
        ##.............
        """,
    ),
    "a wide letter m": (
        14.0,
        """
        ####.####..#####..
        ..####.#####..###.
        ..###...###....##.
        ..##....###....##.
        ..##....###....##.
        ..##....###....##.
        ..##....###....##.
        ..##....###....##.
        ..##....###....##.
        .#####.#####.#####
        """,
    ),
}

_ASKEW = """
        ...........#.........
        ..........###........
        ....##....###.##.....
        ...####...#######....
        ...#####..#######....
        ..#######.########...
        .########.#########..
        .########.#########..
        #####################
        ##..#########.#######
        .....########..######
        ......#######...####.
        .......######...###..
        .......##.###....##..
        ..........##.........
        ...........#.........
"""


def _pasted(numpy, rows: str):
    """A page with nothing but a shape drawn in rows of dots and hashes."""
    shape = numpy.array([[mark == "#" for mark in row] for row in rows.split()])
    page = numpy.full((shape.shape[0] + 60, shape.shape[1] + 60), 255, numpy.uint8)
    page[30:-30, 30:-30][shape] = 0
    return page


@pytest.mark.parametrize(("space", "rows"), _NO_SIGNS.values(), ids=list(_NO_SIGNS))
def test_what_only_looks_like_a_sign_is_none(cv2, numpy, space, rows) -> None:
    assert find_ornaments(_pasted(numpy, rows), space) == []


def test_a_sign_printed_a_little_askew_is_found(cv2, numpy) -> None:
    """A mordent of a small picture: its box is not quite about its middle."""
    assert [sign.name for sign in find_ornaments(_pasted(numpy, _ASKEW), 11.8)] == ["mordent"]


def test_a_shape_of_another_size_is_no_sign(cv2, numpy) -> None:
    page = _page(numpy)
    _zigzag(cv2, page, 200, 100)
    assert [find_ornaments(page, space) for space in (8, 40)] == [[], []]


def _note(step: str, marks: str = "", chord: bool = False) -> str:
    return (
        f"<note>{'<chord/>' if chord else ''}<pitch><step>{step}</step><octave>4</octave></pitch>"
        f"<duration>1</duration>{f'<notations>{marks}</notations>' if marks else ''}</note>"
    )


def _written(notes: list[str], places: list[tuple[float, float]], signs: list[Ornament]):
    score = ElementTree.fromstring(
        f'<score><part><measure number="1">{"".join(notes)}</measure></part></score>'
    )
    every = list(score.iter("note"))
    write_ornaments(score, signs, SPACE, lambda _: list(zip(every, places, strict=False)))
    return [
        [mark.tag for mark in note.findall("notations/ornaments/*")]
        + [f"articulation {mark.tag}" for mark in note.findall("notations/articulations/*")]
        for note in every
    ]


TRILL = "<ornaments><trill-mark/></ornaments>"


def test_a_sign_takes_the_place_of_what_the_model_named() -> None:
    notes = [_note("C", TRILL), _note("D", TRILL), _note("E")]
    places = [(100.0, 190.0), (200.0, 190.0), (300.0, 190.0)]
    signs = [Ornament("inverted-mordent", 102, 120), Ornament("turn", 298, 120)]
    assert _written(notes, places, signs) == [["inverted-mordent"], ["trill-mark"], ["turn"]]


def test_a_chord_has_its_sign_once_whichever_note_the_model_gave_one() -> None:
    notes = [_note("C", TRILL), _note("G", chord=True)]
    places = [(100.0, 220.0), (100.0, 180.0)]
    assert _written(notes, places, [Ornament("mordent", 100, 120)]) == [["mordent"], []]


def test_a_sign_between_two_staves_is_the_lower_notes_unless_it_is_far() -> None:
    notes, sign = [_note("C"), _note("D")], [Ornament("turn", 100, 200)]
    assert _written(notes, [(100.0, 160.0), (100.0, 280.0)], sign) == [[], ["turn"]]
    assert _written(notes, [(100.0, 175.0), (100.0, 390.0)], sign) == [["turn"], []]
    assert _written(notes, [(140.0, 260.0), (100.0, 420.0)], sign) == [[], []]  # beside, too far


def test_a_sign_is_never_a_grace_notes() -> None:
    notes = [_note("C").replace("<note>", "<note><grace/>"), _note("D")]
    assert _written(notes, [(98.0, 190.0), (115.0, 190.0)], [Ornament("turn", 100, 120)]) == [
        [],
        ["turn"],
    ]


def test_what_the_model_named_alone_is_written_as_musicxml_has_it() -> None:
    notes = [
        _note("C", "<ornaments><inverted-turn/></ornaments>"),
        _note("D", "<articulations><staccato/><mordent/></articulations>"),
    ]
    assert _written(notes, [], []) == [["turn"], ["mordent", "articulation staccato"]]


def _page_written(tmp_path, notes: str, found: omr_worker.PageFound) -> str:
    written = tmp_path / "page.musicxml"
    written.write_text(
        f"<score-partwise><part id='P1'><measure>{notes}</measure></part></score-partwise>",
        encoding="utf-8",
    )
    omr_worker._write_found(found, written, io.StringIO())
    return written.read_text(encoding="utf-8")


def test_a_pages_picture_is_looked_at_and_its_signs_are_written(cv2, numpy, tmp_path) -> None:
    page, picture = _page(numpy), tmp_path / "page.png"
    _zigzag(cv2, page, 200, 100)
    cv2.imwrite(str(picture), page)
    found = omr_worker.PageFound(lines=[[omr_worker.Staff(20, 150, 680, 230)]], space=SPACE)
    omr_worker._read_the_picture(str(picture), found, io.StringIO())
    found.beams = None  # only what this is about
    note = _note("C", TRILL).replace("<note>", "<note><!--imgpos: 201, 190-->")
    written = _page_written(tmp_path, note, found)
    assert "inverted-mordent" in written and "trill-mark" not in written


def test_a_page_with_no_picture_has_its_turns_named_right(tmp_path) -> None:
    turned = _note("C", "<ornaments><inverted-turn/></ornaments>")
    assert "<turn" in _page_written(tmp_path, turned, omr_worker.PageFound())


def test_a_sign_is_said_to_stand_over_its_note_or_under_it():
    score = ElementTree.fromstring(
        f'<score><part><measure number="1">{_note("C")}{_note("D")}</measure></part></score>'
    )
    notes = list(score.iter("note"))
    signs = [Ornament("turn", 100, 60), Ornament("turn", 200, 140)]
    seen = list(zip(notes, [(100.0, 100.0), (200.0, 100.0)], strict=True))
    write_ornaments(score, signs, SPACE, lambda _: seen)
    assert [mark.get("placement") for mark in score.iter("turn")] == ["above", "below"]

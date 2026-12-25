"""A page's worn accidentals, told by its whole ones: one plate was struck with the same punches."""

from __future__ import annotations

import cv2
import numpy
import pytest

from euterpes.omr_accidentals import PLAIN, Accidental, find_accidentals, signs_at, without_lines
from euterpes.omr_heads import columns_of
from euterpes.omr_punches import punches_of
from euterpes.paths import resource_path

image = pytest.importorskip("PIL.Image")
drawing = pytest.importorskip("PIL.ImageDraw")
fonts = pytest.importorskip("PIL.ImageFont")

SPACE = 20
Y = 151
"""The space of the staff that all the notes here stand in."""
GLYPHS = {"#": "\ue262", "b": "\ue260", "N": "\ue261", "bb": "\ue260\ue260"}


def _page():
    """A blank page with one staff."""
    ink = numpy.zeros((300, 1100), numpy.uint8)
    for line in range(100, 181, SPACE):
        ink[line : line + 3, 20:1080] = 255
    return ink


def _signs(ink, kind: str, *places: int, y: int = Y) -> None:
    """The same sign of the music font with its left end at each of some places."""
    font = fonts.truetype(str(resource_path("fonts", "Bravura.otf")), 4 * SPACE)
    picture = image.new("L", (ink.shape[1], ink.shape[0]), 0)
    for x in places:
        drawing.Draw(picture).text((x, y), GLYPHS[kind], font=font, fill=255, anchor="ls")
    ink[numpy.array(picture) > 127] = 255


def _head(ink, x: int, y: int = Y) -> tuple[int, int, int, int]:
    cv2.ellipse(ink, (x, y), (12, 9), -20, 0, 360, 255, -1)
    return (x - 12, y - 10, x + 13, y + 11)


def _told(ink, *heads, of_music=lambda _box: True, letters=()) -> list[str | None]:
    """What the page has before each of some heads."""
    clear = without_lines(ink, SPACE)
    signs = find_accidentals(clear, SPACE, of_music)
    found = signs_at(columns_of(heads, SPACE), signs, clear, SPACE, letters, of_music)
    return [found[head] for head in heads]


def _broken(ink, kind: str, x: int) -> None:
    """A sign with a piece of an upright worn away."""
    _signs(ink, kind, x)
    at, top, tall = {"N": (0, -14, 8), "#": (3, -10, 14), "b": (0, -18, 8)}[kind]
    ink[Y + top : Y + top + tall, x + at : x + at + 5] = 0


def _sign_at(ink, x: int) -> Accidental:
    """The sign on a page whose left end is about there."""
    found = find_accidentals(without_lines(ink, SPACE), SPACE)
    (sign,) = [sign for sign in found if abs(sign.box[0] - x) <= 12]
    return sign


@pytest.mark.parametrize("kind", ["N", "#", "b"])
def test_a_broken_sign_is_what_the_page_has_like_it(kind):
    """With three like one another there. By its own strokes it is another, or none."""
    ink = _page()
    _broken(ink, kind, 100)
    head = _head(ink, 140)
    assert _told(ink, head) != [kind]
    _signs(ink, kind, 400, 500)
    assert _told(ink, head) != [kind], "of two it is not known how much signs here are alike"
    _signs(ink, kind, 600)
    assert _told(ink, head) == [kind]


@pytest.mark.parametrize(
    ("kind", "blot", "at"),
    [("N", 255, (9, -22, 5, 8)), ("#", 0, (12, -6, 8, 8)), ("b", 255, (12, -26, 4, 20))],
)
def test_a_sign_that_its_strokes_do_not_tell_is_of_the_kind_it_looks_like(kind, blot, at):
    """There is a blot at it, or a piece of one stroke is off, and it is still in one piece."""
    right, down, wide, tall = at
    ink = _page()
    _signs(ink, kind, 100)
    ink[Y + down : Y + down + tall, 100 + right : 100 + right + wide] = blot
    assert _sign_at(ink, 100).kind is None
    _signs(ink, kind, 400, 500, 600)
    sign = _sign_at(ink, 100)
    assert (sign.kind, sign.y) == (kind, pytest.approx(Y, abs=2))


def test_a_broken_sign_among_signs_of_another_kind_is_not_one_of_them():
    ink = _page()
    _broken(ink, "N", 100)
    _signs(ink, "#", 400, 500, 600)
    assert _sign_at(ink, 100).kind != "#"
    assert _told(ink, _head(ink, 140))[0] != "#"


def test_letters_do_not_show_what_a_pages_flats_look_like():
    """Those of a text over the staff have an upright and a bowl too."""
    ink = _page()
    _broken(ink, "b", 100)
    _signs(ink, "b", 400, 500, 600, y=60)
    head = _head(ink, 140)
    assert _told(ink, head) == ["b"]
    assert _told(ink, head, of_music=lambda box: box[1] > 80) != ["b"]


def _shape(kind: str, wide: int = 0):
    """The ink of a sign, by itself; blotted ``wide`` columns farther right."""
    ink = numpy.zeros((300, 200), numpy.uint8)
    _signs(ink, kind, 80)
    ys, xs = ink.nonzero()
    shape = ink[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1] > 0
    return numpy.pad(shape, ((0, 0), (0, wide)), constant_values=True)


def test_blots_taken_for_a_kind_do_not_make_its_signs_less_alike():
    flat = _shape("b")
    blots = [flat ^ True, numpy.ones_like(flat), numpy.eye(30, dtype=bool)]
    own, usual = punches_of({"b": [flat, flat, flat, *blots]}).kinds["b"]
    assert usual == pytest.approx(1.0) and (own == flat).all()
    assert not punches_of({"b": [flat, flat, *blots]}).kinds


def test_a_shape_that_is_like_two_kinds_is_not_told():
    flat, sharp = _shape("b"), _shape("#")
    assert punches_of({"b": [flat] * 3, "#": [sharp] * 3}).kind_of(sharp) == "#"
    assert punches_of({"b": [flat] * 3, "#": [flat] * 3}).kind_of(flat) is None


def test_a_sign_told_by_laying_anothers_shape_over_it_shows_nothing_new():
    """It has that very shape: a page's signs would seem to be all alike."""
    ink = _page()
    _broken(ink, "b", 100)
    head = _head(ink, 140)
    clear, flat = without_lines(ink, SPACE), _shape("b")

    def told(is_laid: bool) -> str | None:
        signs = [Accidental((x, 0, x + 9, 9), "b", 5.0, flat, is_laid) for x in (400, 500, 600)]
        return signs_at([[head]], signs, clear, SPACE)[head]

    assert told(is_laid=False) == "b"
    assert told(is_laid=True) is None


def test_two_flats_that_touch_are_a_double_flat():
    ink = _page()
    _signs(ink, "bb", 100)
    ink[Y - 26 : Y - 20, 121:133] = 255  # a blot between them
    head = _head(ink, 152)
    assert _told(ink, head) != ["bb"]
    _signs(ink, "b", 400, 500, 600)
    assert _told(ink, head) == ["bb"]


def test_a_flat_whose_bowl_was_taken_for_a_head_is_seen_all_the_same():
    ink = _page()
    _signs(ink, "b", 100, 400, 500, 600)
    bowl = (103, Y - 12, 118, Y + 12)
    assert _told(ink, _head(ink, 140), letters=[bowl]) == ["b"]


def test_ink_a_little_like_a_sign_leaves_a_head_open_and_bare_paper_does_not():
    ink = _page()
    _signs(ink, "N", 400, 500, 600)
    plain = _head(ink, 800)
    head = _head(ink, 140)
    assert _told(ink, head, plain) == [PLAIN, PLAIN]
    _signs(ink, "N", 100)
    ink[Y - 32 : Y - 12, 96:112] = 0  # its upper half
    assert _told(ink, head, plain) == [None, PLAIN]


def test_nothing_was_seen_but_the_ink_is_a_little_like_a_sign():
    """Then what the recogniser read there is as good as what the page says."""
    natural = _shape("N")
    punches = punches_of({"N": [natural] * 3})
    paper = numpy.zeros((180, 90), bool)
    rows, columns = natural.shape
    top = 90 - rows // 2
    paper[top : top + rows, 60 : 60 + columns] = natural
    assert punches.before(paper, PLAIN, SPACE) == "N"
    paper[top : top + 14, 60 : 60 + columns] = False
    assert punches.before(paper, PLAIN, SPACE) is None
    paper[top : top + 40, 60 : 60 + columns] = False
    assert punches.before(paper, PLAIN, SPACE) == PLAIN

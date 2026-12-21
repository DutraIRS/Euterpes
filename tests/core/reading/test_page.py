"""The page of symbols: boxes, strokes and the JSON they are kept in."""

import pytest

from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word, from_json, to_json


def test_a_box_knows_its_size_and_its_middle():
    box = Box(1, 2, 4, 8)
    assert (box.width, box.height, box.middle_x, box.middle_y) == (3, 6, 2.5, 5)


def test_a_box_holds_its_edges():
    box = Box(1, 2, 4, 8)
    assert box.holds(1, 2) and box.holds(4, 8)
    assert not box.holds(4.01, 5)


def test_boxes_that_share_only_an_edge_do_not_overlap():
    assert not Box(0, 0, 1, 1).overlaps(Box(1, 0, 2, 1))
    assert Box(0, 0, 1, 1).overlaps(Box(0.9, 0.9, 2, 2))


def test_a_box_grows_on_every_side():
    assert Box(1, 2, 4, 8).grown(0.5) == Box(0.5, 1.5, 4.5, 8.5)


def test_a_box_around_points():
    assert Box.around([(3, 1), (1, 5), (2, 2)]) == Box(1, 1, 3, 5)
    with pytest.raises(ValueError):
        Box.around([])


def test_strokes_know_their_shape():
    assert Stroke("ML", ((0, 0), (5, 0))).shape == "line"
    closed = Stroke("MLLLL", ((0, 0), (1, 0), (1, 4), (0, 4), (0, 0)))
    assert closed.shape == "polygon"
    assert closed.corners == ((0, 0), (1, 0), (1, 4), (0, 4))
    filled = Stroke("MLLL", ((0, 0), (1, 0), (1, 4), (0, 4)), filled=True)
    assert filled.shape == "polygon" and len(filled.corners) == 4
    assert Stroke("MLL", ((0, 0), (5, 1), (0, 2))).shape == "other"
    assert Stroke("MCCCLCCC", tuple((float(i), 0.0) for i in range(8))).shape == "curve"
    assert Stroke("MLML", ((0, 0), (1, 0), (0, 1), (1, 1))).shape == "other"


def test_a_stroke_needs_a_code_for_each_point():
    with pytest.raises(ValueError):
        Stroke("ML", ((0, 0),))
    with pytest.raises(ValueError):
        Stroke("LL", ((0, 0), (1, 1)))


def test_a_strokes_box_includes_the_pen():
    box = Stroke("ML", ((10, 5), (20, 5)), width=0.2).box
    assert (box.left, box.top, box.right, box.bottom) == pytest.approx((9.9, 4.9, 20.1, 5.1))


def _page() -> Page:
    glyphs = (
        Glyph("noteheads.s2", Box(1, 2, 3, 4), 1.5, 3.0, 20.0, "Emmentaler-20"),
        Glyph("", Box(5, 2, 7, 4), 5.0, 3.0, 20.0, "Emmentaler-20", 0.5),
    )
    words = (Word("Méthode", Box(10, 1, 30, 5), 12.0, "CenturySchL-Bold", True, True),)
    strokes = (
        Stroke("ML", ((0, 0), (5, 0)), 0.2),
        Stroke("MLLL", ((0, 0), (1, 0), (1, 4), (0, 4)), 0.0, True),
        Stroke("MCCCLCCC", tuple((float(i), 1.0) for i in range(8)), 0.0, True, True),
    )
    return Page(0, 210.0, 297.0, glyphs, words, strokes, 1)


def test_a_page_comes_back_from_its_json_unchanged():
    page = _page()
    assert from_json(to_json(page)) == page


def test_the_json_is_the_same_for_the_same_page():
    assert to_json(_page()) == to_json(_page())
    assert "Méthode" in to_json(_page())


def test_numbers_are_kept_to_a_thousandth():
    page = Page(0, 1.0, 1.0, (Glyph("a", Box(0, 0, 1, 1), 1.23456, 0.0, 1.0, "f"),))
    assert from_json(to_json(page)).glyphs[0].x == 1.235


def test_text_that_is_no_page_is_refused():
    for text in ("{}", "[1]", "nonsense"):
        with pytest.raises(ValueError):
            from_json(text)

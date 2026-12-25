"""Tests of the page quality measures (run with pytest)."""

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.canvas import ink_box
from euterpes.core.engraving.primitives import Curve, Glyph, Text
from euterpes.core.lilypond import parse
from tools.fidelity import page_quality as pq


def test_classes_follow_the_glyph_names():
    names = ["noteheadBlack", "accidentalSharp", "dynamicMF", "gClef", "timeSig4"]
    assert [pq.class_of(Glyph(0, 0, n)) for n in names] == [
        "head",
        "accidental",
        "dynamic",
        "clef",
        "time",
    ]
    assert pq.class_of(Glyph(0, 0, "augmentationDot")) is None
    assert pq.class_of(Text(0, 0, "dolce", 1.0)) == "text"
    assert pq.class_of(Text(0, 0, " ", 1.0)) is None


def test_a_dynamic_on_a_note_head_collides():
    head = Glyph(10, 5, "noteheadBlack", event_id=1)
    assert pq.collide(head, Glyph(10, 5, "dynamicMF", event_id=2))


def test_things_of_one_event_do_not_collide():
    head = Glyph(10, 5, "noteheadBlack", event_id=1)
    assert not pq.collide(head, Glyph(10, 5, "dynamicMF", event_id=1))


def test_heads_and_their_accidentals_are_exempt():
    head = Glyph(10, 5, "noteheadBlack", event_id=1)
    assert not pq.collide(head, Glyph(10, 5, "accidentalSharp", event_id=2))


def test_things_apart_do_not_collide():
    assert not pq.collide(Glyph(10, 5, "noteheadBlack"), Glyph(30, 5, "dynamicMF"))


def test_boxes_that_only_touch_do_not_collide():
    first = Text(0, 0, "abc", 1.0)
    edge = ink_box(first)[1]
    assert not pq.collide(first, Text(edge, 0, "abc", 1.0))
    assert pq.collide(first, Text(edge - 1.0, 0, "abc", 1.0))


def test_a_curve_through_a_box_collides_but_not_at_its_ends():
    curve = Curve((0, 0), (5, 0), (15, 0), (20, 0), 0.2)
    assert pq.collide(curve, Glyph(10, 0.5, "dynamicMF"))
    assert not pq.collide(curve, Glyph(-3, 0.5, "dynamicMF"))


def test_a_real_score_is_measured():
    layout = layout_score(parse("{ c'4 d' e' f' | g'1 }").score, LayoutOptions(width=100))
    found = pq.quality(layout)
    assert found.lines == 1
    assert found.off_paper == 0
    assert found.last_line_fill is None
    assert found.collisions == {}


def test_a_file_that_cannot_be_laid_out_is_reported_and_the_rest_goes_on(tmp_path, capsys):
    good = tmp_path / "good.ly"
    good.write_text("{ c'4 d' e' f' }", encoding="utf-8")
    assert pq.main([tmp_path / "missing.ly", good], 100.0, None) == 1
    out = capsys.readouterr().out
    assert "missing.ly: could not be laid out" in out
    assert "good.ly" in out

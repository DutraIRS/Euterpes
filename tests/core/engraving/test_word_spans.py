"""Words and their dashed continuations stay together when clearing slurs."""

from pathlib import Path

import pytest

from euterpes.core.engraving import Curve, LayoutOptions, Line, layout_score
from euterpes.core.engraving.canvas import Drawn, text_width
from euterpes.core.engraving.layout import _clear_words
from euterpes.core.engraving.primitives import Polygon, Text
from euterpes.core.lilypond import parse
from euterpes.paths import resource_path


@pytest.mark.parametrize(
    ("words", "staff_top", "curve_y", "expected_shift"),
    [
        ("8va", 3, 0.4, -0.5),
        ("15ma", 3, 0.4, -0.5),
        ("8vb", -8, -1.2, 0.5),
        ("15mb", -8, -1.2, 0.5),
    ],
)
def test_clearance_moves_only_the_label_and_its_attached_line(
    words, staff_top, curve_y, expected_shift
):
    label = Text(0, 0, words, 1.6, event_id=7)
    dash = Line(4, -0.4, 4.8, -0.4, 0.1, event_id=7)
    hook = Line(5, -0.4, 5, 0.4, 0.1, event_id=7)
    unrelated = Line(6, 4, 6, 5, 0.1, event_id=7)
    curve = Curve((0, curve_y), (0.4, curve_y), (0.8, curve_y), (1.2, curve_y), 0.1)
    line = Drawn(
        items=[label, dash, hook, unrelated, curve],
        staff_tops=[staff_top],
        word_lines={0: (1, 2)},
    )

    _clear_words([line])

    assert line.items[0] == label.moved(0, expected_shift)
    assert line.items[1] == dash.moved(0, expected_shift)
    assert line.items[2] == hook.moved(0, expected_shift)
    assert line.items[3] == unrelated
    assert line.items[4] == curve


def test_clearance_does_not_move_a_line_into_other_ink():
    label = Text(0, 0, "8va", 1.6, event_id=7)
    dash = Line(4, -0.4, 4.8, -0.4, 0.1, event_id=7)
    hook = Line(5, -0.4, 5, 0.4, 0.1, event_id=7)
    blocker = Polygon(((3.5, -10), (5.5, -10), (5.5, 10), (3.5, 10)))
    curve = Curve((0, 0.4), (0.4, 0.4), (0.8, 0.4), (1.2, 0.4), 0.1)
    line = Drawn(items=[label, dash, hook, blocker, curve], staff_tops=[3], word_lines={0: (1, 2)})

    _clear_words([line])

    assert line.items[:3] == [label, dash, hook]


@pytest.mark.parametrize("name", ["chopin-nocturne-op-9-no-2", "debussy-clair-de-lune"])
def test_octave_sign_dashes_follow_their_label_in_real_scores(name):
    source = Path(resource_path("library_seed")) / name / f"{name}.ly"
    score = parse(source.read_text(encoding="utf-8")).score
    layout = layout_score(score, LayoutOptions(width=90))
    signs = 0
    for system in layout.systems:
        for index, item in enumerate(system.items):
            if not isinstance(item, Text) or item.text not in {"8va", "8vb", "15ma", "15mb"}:
                continue
            signs += 1
            following = []
            for other in system.items[index + 1 :]:
                if not isinstance(other, Line) or other.event_id != item.event_id:
                    break
                following.append(other)
            assert len(following) >= 2
            for dash in following[:-1]:
                assert dash.y1 == pytest.approx(item.y - 0.4)
                assert dash.y2 == pytest.approx(item.y - 0.4)
            hook = following[-1]
            assert hook.x1 == hook.x2
            assert hook.y1 == pytest.approx(item.y - 0.4)
    assert signs


def _hairpin_drawn(asked):
    r"""The words of a crescendo set as words, and how many dashes follow them."""
    words = r"\set crescendoText = \markup { \italic molto } \set crescendoSpanner = #'text "
    page = layout_score(parse("{ " + asked + words + r"c'1\< d'1 e'1\! }").score, LayoutOptions())
    items = [item for system in page.systems for item in system.items]
    dashes = [i for i in items if isinstance(i, Line) and i.event_id == 0 and i.y1 == i.y2]
    return [i.text for i in items if isinstance(i, Text)], len(dashes)


def test_a_hairpin_is_drawn_with_the_words_the_file_gives_it():
    texts, dashes = _hairpin_drawn("")
    assert "molto" in texts and dashes > 3


def test_a_hairpin_of_words_alone_is_drawn_without_dashes():
    texts, dashes = _hairpin_drawn(r"\override DynamicTextSpanner.style = #'none ")
    assert "molto" in texts and dashes <= 1


def test_a_hairpin_of_words_alone_stands_clear_of_the_notes():
    """It goes as low as it must, rather than back up among them."""
    name = "rachmaninoff-prelude-op-3-no-2"
    path = Path(resource_path("library_seed")) / name / f"{name}.ly"
    page = layout_score(parse(path.read_text(encoding="utf-8")).score, LayoutOptions(width=90))
    found = 0
    for system in page.systems:
        stems = [i for i in system.items if isinstance(i, Line) and i.x1 == i.x2]
        for words in system.items:
            if isinstance(words, Text) and words.text in ("cresc.", "dim."):
                found += 1
                right = words.x + text_width(words.text)
                beside = [stem for stem in stems if words.x < stem.x1 < right]
                ends = [sorted((stem.y1, stem.y2)) for stem in beside]
                assert not [end for end in ends if end[0] < words.y and end[1] > words.y - 1]
    assert found >= 9

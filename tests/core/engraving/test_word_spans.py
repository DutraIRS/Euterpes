"""Words and their dashed continuations stay together when clearing slurs."""

from pathlib import Path

import pytest

from euterpes.core.engraving import Curve, LayoutOptions, Line, layout_score
from euterpes.core.engraving.canvas import Drawn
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

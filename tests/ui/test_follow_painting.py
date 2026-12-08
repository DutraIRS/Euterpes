"""Follow mode paints only what shows, and the picture is the same as painting everything."""

from fractions import Fraction

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline
from euterpes.paths import resource_path
from euterpes.ui.score_painter import ScorePainter
from euterpes.ui.score_view import ScoreView, load_music_font

SEEDS = resource_path("library_seed")


def _view(qt, text, zoom):
    score = parse(text).score
    view = ScoreView(load_music_font())
    view.resize(700, 420)
    view.set_score(score, Timeline(score).written_seconds)
    view.set_follow_mode(True)
    view.set_zoom(zoom)
    view.resize(700, 420)
    view.show()
    qt.processEvents()
    return view, score


@pytest.mark.parametrize(
    ("piece", "zoom"),
    [
        ("chopin-nocturne-op-9-no-2", 8.0),
        ("beethoven-piano-sonata-no-1-i-allegro", 6.0),
        ("debussy-clair-de-lune", 12.0),
        ("petzold-minuet-in-g", 3.0),
    ],
)
def test_painting_the_part_that_shows_gives_the_same_picture(qt, monkeypatch, piece, zoom):
    text = next((SEEDS / piece).glob("*.ly")).read_text(encoding="utf-8")
    view, score = _view(qt, text, zoom)
    end = score.bars[-1].end
    count = [0]  # never empty: an error raised inside a paint event takes Qt down with it
    one = ScorePainter.primitive

    def counted(self, painter, item, z, colours):
        count[0] += 1
        one(self, painter, item, z, colours)

    def everything(self, layout, system, across):
        return system.items

    monkeypatch.setattr(ScorePainter, "primitive", counted)
    in_part = ScorePainter._between
    totals = {"part": 0, "whole": 0}

    def picture(name, between):
        monkeypatch.setattr(ScorePainter, "_between", between)
        count[0] = 0
        image = view.grab().toImage()
        totals[name] += count[0]
        return image

    for step in range(25):
        view.set_cursor(end * Fraction(step, 25))
        qt.processEvents()
        part = picture("part", in_part)
        assert part == picture("whole", everything), f"{piece} at step {step}"
    assert 0 < totals["part"] <= totals["whole"]
    if piece != "petzold-minuet-in-g":
        assert totals["part"] < totals["whole"] / 3  # and much less was painted
    view.close()


def test_a_long_slur_and_long_words_show_from_either_end(qt):
    words = "a very long direction that runs on and on past its own note " * 2
    slurred = r"{ c'4( d' e' f' g'1 " + "c'4 d' e' f' | " * 40 + r"c'1) "
    text = slurred + rf"| c'1^\markup {{ {words}}} | " + "c'1 | " * 20 + "}"
    view, _score = _view(qt, text, 8.0)
    layout = view.layout
    assert layout is not None
    painter = ScorePainter(load_music_font())
    system = layout.systems[0]
    from euterpes.core.engraving import Curve, Text

    for item in system.items:
        if isinstance(item, Curve):
            middle = (item.start[0] + item.end[0]) / 2
            assert item in painter._between(layout, system, (middle, middle + 1))
        if isinstance(item, Text) and "long direction" in item.text:
            far = item.x + len(item.text) * item.size * 0.5
            assert item in painter._between(layout, system, (far, far + 1))
    view.close()

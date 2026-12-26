"""Playback redraws only around the cursor, and nothing that changes is left out."""

from fractions import Fraction
from itertools import pairwise

import pytest
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QImage, QRegion

from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline
from euterpes.paths import resource_path
from euterpes.ui.score_view import ScoreView, load_music_font

SEEDS = resource_path("library_seed")


def _view(qt, piece, zoom, pages):
    text = next((SEEDS / piece).glob("*.ly")).read_text(encoding="utf-8")
    score = parse(text).score
    view = ScoreView(load_music_font())
    view.resize(700, 900)
    view.set_score(score, Timeline(score).written_seconds)
    view.set_page_mode(pages)
    view.set_zoom(zoom)
    view.resize(700, 900)
    view.show()
    qt.processEvents()
    return view, score


def _picture(view):
    return view.grab().toImage().convertToFormat(QImage.Format.Format_RGB32)


def _changed_outside(first, second, region):
    """The first pixel outside ``region`` that differs between two pictures, or None."""
    for y in range(first.height()):
        if first.constScanLine(y) == second.constScanLine(y):
            continue
        for x in range(first.width()):
            if first.pixel(x, y) != second.pixel(x, y) and not region.contains(QPoint(x, y)):
                return x, y
    return None


@pytest.mark.parametrize(
    ("piece", "zoom", "pages", "style", "pulse", "bars"),
    [
        ("petzold-minuet-in-g", 8.0, False, "bar", False, False),
        ("petzold-minuet-in-g", 4.0, True, "bounce", True, False),
        ("chopin-nocturne-op-9-no-2", 7.0, True, "bounce_emoji", True, False),
        ("chopin-nocturne-op-9-no-2", 12.0, False, "dot", True, False),
        ("debussy-clair-de-lune", 3.0, False, "emoji", False, False),
        # The bars of the notes' lengths stand still while the cursor passes over them.
        ("petzold-minuet-in-g", 8.0, False, "bar", False, True),
        ("chopin-nocturne-op-9-no-2", 7.0, True, "dot", True, True),
    ],
)
def test_all_that_changes_with_the_cursor_is_redrawn(qt, piece, zoom, pages, style, pulse, bars):
    view, score = _view(qt, piece, zoom, pages)
    view.set_cursor_style(style, "🎵", 140)
    view.practice.pulse, view.practice.calm = pulse, False
    view.practice.bars = bars
    view.practice.effects = frozenset({"head"})
    end = score.bars[min(8, len(score.bars) - 1)].end
    steps = [end * Fraction(step, 41) for step in range(41)]
    shown = None
    for before, after in pairwise(steps):
        view.set_cursor(before)
        first = shown if shown is not None else _picture(view)
        region = QRegion()
        for area in view._cursor_areas(before) + view._cursor_areas(after):
            region += area
        view.set_cursor(after)
        shown = _picture(view)
        assert _changed_outside(first, shown, region) is None, f"from {before} to {after}"
    view.close()


@pytest.mark.parametrize(
    ("pages", "bars"), [(False, False), (True, False), (False, True), (True, True)]
)
def test_a_strip_painted_alone_looks_like_the_whole_picture(qt, pages, bars):
    view, score = _view(qt, "chopin-nocturne-op-9-no-2", 8.0, pages)
    view.set_cursor_style("bar")
    view.practice.bars = bars
    for step in range(12):
        position = score.bars[6].end * Fraction(step, 12)
        view.set_cursor(position)
        whole = _picture(view)
        for area in view._cursor_areas(position):
            area = area.intersected(QRect(0, 0, view.width(), view.height()))
            # Painted where it stands, as the window paints it: drawn into a picture of its own,
            # Qt rounds the place of a note head or a word otherwise and sets it a pixel aside.
            window = QImage(view.size(), QImage.Format.Format_RGB32)
            view.render(window, area.topLeft(), QRegion(area))
            strip, part = window.copy(area), whole.copy(area)
            worst = max(
                abs(((strip.pixel(x, y) >> shift) & 255) - ((part.pixel(x, y) >> shift) & 255))
                for y in range(area.height())
                for x in range(area.width())
                for shift in (0, 8, 16)
            )
            # Qt smooths an edge a shade differently when the drawing is clipped.
            assert worst <= 8, f"at {position}: {worst}"
    view.close()


def test_playback_asks_for_strips_and_follow_for_everything(qt, monkeypatch):
    view, score = _view(qt, "petzold-minuet-in-g", 8.0, False)
    asked = []
    monkeypatch.setattr(view, "update", lambda *area: asked.append(area))
    view.set_cursor(Fraction(1, 4))
    view.set_cursor(Fraction(1, 2))
    assert asked and all(len(area) == 1 and area[0].width() < view.width() / 4 for area in asked)
    asked.clear()
    view.practice.bars = True  # the bars of the notes' lengths do not move with the cursor
    view.set_cursor(Fraction(5, 8))
    assert asked and all(len(area) == 1 and area[0].width() < view.width() / 4 for area in asked)
    view.practice.bars = False
    asked.clear()
    view.practice.shadow = True  # played notes are drawn up to the cursor
    view.set_cursor(Fraction(3, 4))
    assert asked == [()]
    view.practice.shadow = False
    view.set_follow_mode(True)
    asked.clear()
    view.set_cursor(score.bars[3].start)
    assert () in asked
    view.close()

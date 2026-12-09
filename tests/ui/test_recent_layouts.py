"""A layout made a moment ago is not engraved again, and never shown stale."""

from fractions import Fraction

from euterpes.core.engraving import LayoutOptions, Spacing, layout_score
from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline
from euterpes.paths import resource_path
from euterpes.ui import recent_layouts
from euterpes.ui.recent_layouts import KEPT, RecentLayouts
from euterpes.ui.score_view import ScoreView, load_music_font

SCORE = parse("{ " + "c'4 d' e' f' | " * 12 + "}").score
OTHER = parse("{ g'1 }").score


def _counted(monkeypatch):
    made = []

    def count(score, options, seconds_at):
        made.append(options.width)
        return layout_score(score, options, seconds_at)

    monkeypatch.setattr(recent_layouts, "layout_score", count)
    return made


def test_a_width_gone_back_to_is_not_engraved_again(monkeypatch):
    made = _counted(monkeypatch)
    recent, seconds = RecentLayouts(), Timeline(SCORE).written_seconds
    wide = recent.lay_out(SCORE, LayoutOptions(width=90), seconds)
    narrow = recent.lay_out(SCORE, LayoutOptions(width=40), seconds)
    assert recent.lay_out(SCORE, LayoutOptions(width=90), seconds) is wide
    assert recent.lay_out(SCORE, LayoutOptions(width=40), seconds) is narrow
    assert made == [90, 40]
    assert wide == layout_score(SCORE, LayoutOptions(width=90), seconds)


def test_only_a_few_are_kept_and_the_longest_unused_goes_first(monkeypatch):
    made = _counted(monkeypatch)
    recent, seconds = RecentLayouts(), Timeline(SCORE).written_seconds
    widths = [40 + 5 * step for step in range(KEPT)]
    for width in widths:
        recent.lay_out(SCORE, LayoutOptions(width=width), seconds)
    recent.lay_out(SCORE, LayoutOptions(width=widths[0]), seconds)  # used again
    recent.lay_out(SCORE, LayoutOptions(width=120), seconds)  # drops the second
    made.clear()
    recent.lay_out(SCORE, LayoutOptions(width=widths[0]), seconds)
    recent.lay_out(SCORE, LayoutOptions(width=widths[1]), seconds)
    assert made == [widths[1]]


def test_another_score_and_another_timing_are_engraved(monkeypatch):
    made = _counted(monkeypatch)
    recent, seconds = RecentLayouts(), Timeline(SCORE).written_seconds
    options = LayoutOptions(width=90)
    recent.lay_out(SCORE, options, seconds)
    recent.lay_out(OTHER, options, Timeline(OTHER).written_seconds)
    recent.lay_out(SCORE, options, seconds)
    assert len(made) == 3
    constant = LayoutOptions(width=90, spacing=Spacing.CONSTANT_SPEED)
    recent.lay_out(SCORE, constant, seconds)
    recent.lay_out(SCORE, constant, seconds)
    assert len(made) == 4

    def slower(position: Fraction) -> float:
        return 2 * seconds(position)

    assert recent.lay_out(SCORE, constant, slower) == layout_score(SCORE, constant, slower)
    assert len(made) == 5


def test_a_score_with_a_picture_is_engraved_every_time(monkeypatch):
    made = _counted(monkeypatch)
    seed = resource_path("library_seed", "seikilos-epitaph")  # its composer line has a picture
    score = parse(next(seed.glob("*.ly")).read_text(encoding="utf-8")).score
    recent, seconds = RecentLayouts(), Timeline(score).written_seconds
    recent.lay_out(score, LayoutOptions(width=90), seconds)
    recent.lay_out(score, LayoutOptions(width=90), seconds)
    assert len(made) == 2


def test_zooming_fixed_paper_engraves_once(qt, monkeypatch):
    view = ScoreView(load_music_font())
    view.resize(700, 900)
    view.set_score(SCORE, Timeline(SCORE).written_seconds)
    view.set_page_mode(True)
    view.set_page_size(210.0, 297.0)
    view.show()
    qt.processEvents()
    laid = view.layout
    made = _counted(monkeypatch)
    for zoom in (6.0, 9.0, 12.0, 7.0):
        view.set_zoom(zoom)
    qt.processEvents()
    assert made == [] and view.layout is laid
    view.close()

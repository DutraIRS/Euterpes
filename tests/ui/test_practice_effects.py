"""The compoundable effects, as in a rhythm game: a note you hit bursts.

Halo, glow, sparks, stars and hearts burst from a note played right, green when in time and
amber when early or late; a wrong or missed note does not burst. The bookkeeping lives in
:mod:`euterpes.ui.practice_display` and is tested without a window; here every effect is also
painted, must survive (a wrong ``setBrush`` argument once crashed the whole page), leave marks
big enough to see, and reach past the lines of a sheet without being cut off.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint
from PySide6.QtGui import QColor, QImage

from euterpes.core.lilypond import parse
from euterpes.core.practice import Judgement, Verdict
from euterpes.ui.practice_display import BURST_SECONDS, PracticeDisplay

SCORE = parse(r"\relative c' { c4 d e f | g1 }").score

EFFECTS = {"halo", "glow", "sparks", "stars", "hearts", "fireworks"}
PARTICLES = {"sparks", "stars", "hearts", "fireworks"}
"""The effects that shine in every colour; the halo and glow take the verdict's."""


class Clock:
    def __init__(self) -> None:
        self.time = 100.0

    def __call__(self) -> float:
        return self.time


def _hit(event_id: int, verdict: Verdict = Verdict.CORRECT) -> Judgement:
    return Judgement(verdict, 60, 0.0, event_id)


@pytest.fixture
def view(qt):
    from euterpes.ui.score_view import ScoreView, load_music_font

    widget = ScoreView(load_music_font())
    widget.resize(400, 300)
    widget.show()
    qt.processEvents()
    yield widget
    widget.close()


def _burst(
    view, effects: set[str], verdict: Verdict = Verdict.CORRECT, moment: float = 0.3
) -> QImage:
    """Hit the first note and paint the view a moment into its burst."""
    clock = Clock()
    view.practice = PracticeDisplay(clock)
    view.practice.set_score(SCORE, lambda position: float(position))
    view.set_score(SCORE, lambda position: float(position))
    view.practice.effects = effects
    first = min(view.layout.boxes)
    view.practice.hit([_hit(first, verdict)])
    clock.time += BURST_SECONDS * moment
    image = QImage(view.size(), QImage.Format.Format_ARGB32)
    image.fill(QColor("white"))
    view.render(image, QPoint(0, 0))
    return image


def _coloured(image: QImage, colour: QColor | None = None) -> int:
    """Samples of a colour, or of any bright colour at all when none is given."""
    count = 0
    for x in range(0, image.width(), 2):
        for y in range(0, image.height(), 2):
            pixel = image.pixelColor(x, y)
            near = colour is None or abs(pixel.hue() - colour.hue()) < 12
            if near and pixel.saturation() > 60:
                count += 1
    return count


def _hues(image: QImage) -> set[int]:
    """The hues of the bright samples, in steps of 30 degrees."""
    return {
        image.pixelColor(x, y).hue() // 30
        for x in range(0, image.width(), 2)
        for y in range(0, image.height(), 2)
        if image.pixelColor(x, y).saturation() > 60
    }


@pytest.mark.parametrize("effect", sorted(EFFECTS))
def test_every_effect_bursts_from_a_note_hit_and_is_big_enough_to_see(qt, view, effect):
    from euterpes.ui import theme

    moment = 0.1 if effect == "glow" else 0.3  # the glow is brightest as the note is hit
    image = _burst(view, {effect}, moment=moment)
    colour = None if effect in PARTICLES else QColor(theme.score_theme().success)
    marks = _coloured(image, colour)
    assert marks > 15, f"the {effect} effect drew almost nothing ({marks} samples)"


@pytest.mark.parametrize("effect", sorted(PARTICLES))
def test_the_particles_shine_in_many_colours(qt, view, effect):
    assert len(_hues(_burst(view, {effect}))) >= 3


def test_fireworks_rise_then_fall_below_the_note(qt, view):
    still = _burst(view, {"fireworks"}, moment=5.0)  # over: what is bright without them

    def lowest_and_highest(image: QImage) -> tuple[int, int]:
        rows = [
            y
            for y in range(image.height())
            for x in range(0, image.width(), 3)
            if image.pixelColor(x, y).saturation() > 60
            and image.pixelColor(x, y) != still.pixelColor(x, y)
        ]
        return min(rows), max(rows)

    early_top, _bottom = lowest_and_highest(_burst(view, {"fireworks"}, moment=0.5))
    late_top, late_bottom = lowest_and_highest(_burst(view, {"fireworks"}, moment=1.35))
    box = view.layout.boxes[min(view.layout.boxes)]
    note_y = view.view_point(0, (box.top + box.bottom) / 2).y()
    assert early_top < note_y - 20, "they shoot up"
    assert late_bottom > note_y + 10, "then fall past the note"
    assert late_top > early_top, "on the way down"


def test_fireworks_keep_the_burst_alive_longer():
    clock = Clock()
    display = PracticeDisplay(clock)
    display.effects = {"fireworks"}
    display.hit([_hit(3)])
    clock.time += BURST_SECONDS * 1.5
    assert display.bursts()
    display.effects = {"sparks"}
    assert not display.bursts()


def test_all_the_effects_burst_together_without_error(qt, view):
    """Compoundable: every effect at once paints, and none of them stops the others."""
    _burst(view, EFFECTS | {"head", "shake"})


def test_a_note_early_or_late_bursts_amber_and_a_wrong_one_not_at_all(qt, view):
    from euterpes.ui import theme

    amber = _burst(view, {"sparks", "halo"}, Verdict.LATE)
    assert _coloured(amber, QColor(theme.score_theme().warning)) > 15
    wrong = _burst(view, {"sparks", "halo"}, Verdict.WRONG)
    assert _coloured(wrong, QColor(theme.score_theme().success)) == 0
    assert not view.practice.bursting


def test_a_burst_lasts_its_time_and_then_is_gone():
    clock = Clock()
    display = PracticeDisplay(clock)
    display.effects = {"sparks"}
    display.hit([_hit(3), _hit(4, Verdict.EARLY), _hit(5, Verdict.MISSED)])
    assert [(event, verdict) for event, _progress, verdict in display.bursts()] == [
        (3, Verdict.CORRECT),
        (4, Verdict.EARLY),
    ]
    clock.time += BURST_SECONDS / 2
    assert [round(progress, 2) for _e, progress, _r in display.bursts()] == [0.5, 0.5]
    clock.time += BURST_SECONDS
    assert display.bursts() == []
    assert not display.bursting


def test_nothing_bursts_without_an_effect_chosen():
    display = PracticeDisplay(Clock())
    display.effects = {"head"}  # the head's pulse is not a burst
    display.hit([_hit(3)])
    assert not display.bursting


def test_a_burst_flies_past_the_lines_of_its_sheet(qt):
    """In page mode a note on the top line bursts above it, onto the paper, uncut."""
    from euterpes import settings
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.fakes import FakeClock, RecordingSynth

    settings.put(settings.SCORE_PAGE_MODE, True)
    settings.put(settings.TEXT_PANEL, False)
    text = "\\version \"2.24.0\"\n\\relative c''' { c4 d e f | g1 }\n"
    window = MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    try:
        window.resize(900, 700)
        window.show()
        qt.processEvents()
        view = window._view
        clock = Clock()
        view.practice = PracticeDisplay(clock)
        view.practice.effects = {"hearts"}
        first = min(view.layout.boxes)
        view.practice.hit([_hit(first)])
        clock.time += BURST_SECONDS * 0.6
        top_line = view.view_point(0, view.layout.systems[0].top).y()
        image = view.grab().toImage()
        from euterpes.ui import theme

        assert theme.score_theme()
        above = [
            y
            for y in range(0, int(top_line))
            for x in range(0, image.width(), 3)
            if image.pixelColor(x, y).saturation() > 60
        ]
        assert above, "the hearts were cut off at the top of the lines"
    finally:
        window._session.set_text(window._session._saved)
        window.close()


def test_the_effects_turn_off_with_the_practice_page(qt):
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTICE, WRITE, MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show_page(PRACTICE)
    window._panel._pulse.setChecked(True)
    window._view.practice.effects = {"sparks"}
    assert window._view.practice.active
    window.show_page(WRITE)
    assert not window._view.practice.effects
    window._session.set_text(window._session._saved)
    window.close()


def test_a_single_effect_kept_from_an_earlier_start_is_still_one_effect(qt):
    """An INI file holds a list of one as plain text, which the next start reads as a string."""
    import os
    from pathlib import Path

    from euterpes import settings
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTICE, MainWindow
    from euterpes.ui.replay import ReplayStage
    from euterpes.ui.score_view import load_music_font
    from euterpes.ui.settings_dialog import OptionsDialog
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    stored = Path(os.environ[settings.SETTINGS_FILE_VARIABLE])
    stored.write_text("[practice]\neffects=sparks\n", encoding="utf-8")
    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show_page(PRACTICE)
    assert window._view.practice.effects == {"sparks"}

    stage = ReplayStage(load_music_font())
    stage.load(_take(minuet()))
    assert stage.view.practice.effects == {"sparks"}

    dialog = OptionsDialog()
    assert dialog._effect_boxes["sparks"].isChecked()
    dialog._effect_boxes["stars"].setChecked(True)
    assert settings.get_list(settings.PRACTICE_EFFECTS) == ["sparks", "stars"]
    window.close()


def test_effects_never_chosen_are_the_usual_ones(qt):
    from euterpes.ui.practice_display import chosen_effects

    assert chosen_effects() == {"head"}


def _take(text: str):
    from euterpes.core.take import Take

    return Take(
        title="t",
        created="2026-01-01 10:00:00",
        score=text,
        staves=(0,),
        mode="wait",
        duration=5.0,
        track=((0.0, 0.0), (5.0, 5.0)),
        sounds=(),
        keys=(),
        marks=(),
        microphone=None,
    )


def test_painting_with_an_unknown_effect_is_quiet():
    """An effect the view does not draw is simply not drawn; it must not raise."""
    display = PracticeDisplay()
    display.set_score(SCORE, lambda position: float(position))
    display.effects = {"confetti"}
    assert display.scales(Fraction(1, 16), frozenset()) == {}


def test_an_effect_switched_in_options_applies_on_apply_on_the_practice_page(qt):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from euterpes import settings
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTICE, MainWindow
    from euterpes.ui.score_view import load_music_font
    from euterpes.ui.settings_dialog import OptionsDialog
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    settings.put(settings.PRACTICE_EFFECTS, [])
    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show_page(PRACTICE)
    seen = []

    def switch():
        dialog = next(w for w in QApplication.topLevelWidgets() if isinstance(w, OptionsDialog))
        dialog._effect_boxes["stars"].setChecked(True)
        dialog.apply_button.click()
        seen.append(set(window._view.practice.effects))
        dialog.accept()

    QTimer.singleShot(0, switch)
    window.show_options()
    assert seen == [{"stars"}]
    window.close()

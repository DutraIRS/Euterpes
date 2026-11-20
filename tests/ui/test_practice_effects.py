"""The compoundable effects: halo, glow, sparks, stars and hearts on the pulsing note.

The effects are painted by the score view; the maths the tests can reach without a window —
the timing of the pulse — lives in :mod:`euterpes.ui.practice_display`. Here every effect is
painted into a picture, and the painting must survive (a wrong ``setBrush`` argument once
crashed the whole page) and leave marks.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint
from PySide6.QtGui import QImage

from euterpes.core.lilypond import parse
from euterpes.ui.practice_display import PracticeDisplay

SCORE = parse(r"\relative c' { c4 d e f | g1 }").score

EFFECTS = {"halo", "glow", "sparks", "stars", "hearts"}


@pytest.fixture
def view(qt):
    from euterpes.ui.score_view import ScoreView, load_music_font

    widget = ScoreView(load_music_font())
    widget.resize(400, 300)
    widget.show()
    qt.processEvents()
    yield widget
    widget.close()


def _paint(view) -> QImage:
    """Paint the view as it stands into a picture."""
    image = QImage(view.size(), QImage.Format.Format_ARGB32)
    view.practice.set_score(SCORE, lambda position: float(position))
    view.practice.pulse = True
    view.set_cursor(Fraction(1, 16))  # inside the first crotchet's pulse
    view.render(image, QPoint(0, 0))
    return image


@pytest.mark.parametrize("effect", sorted(EFFECTS))
def test_every_effect_paints_without_error_and_leaves_marks(qt, view, effect):
    """Each effect on its own paints over the laid-out score."""
    view.practice.effects = {effect}
    image = _paint(view)
    drawn = sum(
        image.pixelColor(x, y).alpha() > 0 for x in range(0, 400, 4) for y in range(0, 300, 4)
    )
    assert drawn > 0, f"the {effect} effect drew nothing"


def test_all_the_effects_paint_together_without_error(qt, view):
    """Compoundable: every effect at once paints, and none of them stops the others."""
    view.practice.effects = EFFECTS | {"head"}
    _paint(view)


def test_the_effects_turn_off_with_the_practise_page(qt):
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTISE, WRITE, MainWindow, welcome_text
    from euterpes.ui.score_view import load_music_font
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(
        Session(welcome_text()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show_page(PRACTISE)
    window._panel._pulse.setChecked(True)
    window._view.practice.effects = {"sparks"}
    assert window._view.practice.active
    window.show_page(WRITE)
    assert not window._view.practice.effects
    window._session.set_text(window._session._saved)
    window.close()


def test_pulse_events_carry_the_progress_for_the_effects():
    """The effects need a progress (0 to 1); the pulse supplies it for the note at the cursor."""
    display = PracticeDisplay()
    display.set_score(SCORE, lambda position: float(position) * 2)
    display.pulse = True
    assert display.pulse_events(None) == []
    assert display.pulse_events(Fraction(1, 16))  # an event with a progress within the pulse
    assert display.pulse_events(Fraction(1, 4) + Fraction(1, 2)) == []  # long after


def test_painting_with_an_unknown_effect_is_quiet():
    """An effect the view does not draw is simply not drawn; it must not raise."""
    display = PracticeDisplay()
    display.set_score(SCORE, lambda position: float(position))
    display.effects = {"confetti"}
    assert display.scales(Fraction(1, 16), frozenset()) == {}

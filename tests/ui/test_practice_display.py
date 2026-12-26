"""The practice view: a shadow of what you played, a pulse on the current note, duration bars."""

from fractions import Fraction

import pytest

from euterpes import settings
from euterpes.core.engraving import Glyph
from euterpes.core.lilypond import parse
from euterpes.services.practice import Played
from euterpes.ui.practice_display import (
    BREATH_GROWTH,
    PULSE_GROWTH,
    PULSE_SECONDS,
    PracticeDisplay,
    breath_scale,
    nearest_staff,
    pulse_scale,
    spell_midi,
)
from euterpes.ui.score_painter import grown

SCORE = parse(r"\relative c' { c4 d e f | g1 }").score


def test_a_head_swells_once_and_comes_back():
    assert pulse_scale(0.0) == 1.0
    assert pulse_scale(PULSE_SECONDS / 2) == pytest.approx(1.0 + PULSE_GROWTH)
    assert pulse_scale(PULSE_SECONDS) == 1.0
    assert pulse_scale(-0.1) == 1.0
    assert 0.0 < pulse_scale(PULSE_SECONDS / 4) - 1.0 < PULSE_GROWTH


def test_the_awaited_chord_breathes_between_its_size_and_a_little_more():
    assert breath_scale(0.0) == pytest.approx(1.0)
    assert breath_scale(0.45) == pytest.approx(1.0 + BREATH_GROWTH)


def test_the_note_at_the_cursor_pulses_only_when_the_switch_is_on():
    display = PracticeDisplay(clock=lambda: 0.0)
    display.set_score(SCORE, lambda position: float(position) * 2)  # two seconds a whole note
    second = next(e for e in SCORE.events() if e.onset == Fraction(1, 4))
    cursor = Fraction(1, 4) + Fraction(1, 16)  # a quarter of a second in: near the top
    assert display.scales(cursor, frozenset()) == {}
    display.pulse = True
    display.effects = {"head"}
    scales = display.scales(cursor, frozenset())
    assert set(scales) == {second.id} and scales[second.id] > 1.2
    assert display.scales(Fraction(1, 4) + Fraction(1, 2), frozenset()) == {}  # long after


def test_the_awaited_chord_breathes_while_it_waits():
    display = PracticeDisplay(clock=lambda: 0.45)
    display.set_score(SCORE, lambda position: float(position))
    display.pulse = True
    first = next(iter(SCORE.events()))
    assert display.scales(None, frozenset({first.id}))[first.id] == pytest.approx(1.25)


def test_played_pitches_are_placed_on_the_nearest_staff():
    text = r"<< \new Staff { c''1 } \new Staff { \clef bass c1 } >>"
    staves = parse(text).score.staves
    assert nearest_staff(79, staves, Fraction(0)).number == 0  # G5 sits on the treble staff
    assert nearest_staff(43, staves, Fraction(0)).number == 1  # G2 on the bass staff
    assert (spell_midi(61).step, spell_midi(61).alter) == (0, 1)  # C sharp


def test_a_grown_head_swells_about_its_centre():
    head = Glyph(10.0, 5.0, "noteheadBlack", 1.0, 1, 0)
    bigger = grown(head, 1.5)
    assert bigger.scale == 1.5 and bigger.x < head.x and bigger.y == head.y


def test_the_switches_are_remembered_and_apply_only_on_the_practice_page(qt):
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTICE, WRITE, MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show_page(WRITE)
    assert not window._view.practice.active
    window.show_page(PRACTICE)
    assert (window._view.practice.shadow, window._view.practice.pulse) == (True, True)
    assert window._view.practice.bars is False
    window._panel._bars.setChecked(True)
    assert window._view.practice.bars
    assert settings.get(settings.PRACTICE_BARS) is True
    window._panel._shadow.setChecked(False)
    assert not window._view.practice.shadow
    window.show_page(WRITE)
    assert not window._view.practice.active
    window._session.set_text(window._session._saved)
    window.close()


def test_painting_every_part_over_a_laid_out_score_draws_without_error(qt):
    from PySide6.QtGui import QImage, QPainter

    from euterpes.core.engraving import LayoutOptions, layout_score

    layout = layout_score(SCORE, LayoutOptions(width=40, title=False))
    display = PracticeDisplay()
    display.set_score(SCORE, lambda position: float(position))
    display.shadow = display.bars = True
    display.set_played([Played(60, Fraction(0)), Played(72, Fraction(1, 4))], {0})
    image = QImage(600, 300, QImage.Format.Format_ARGB32)
    painter = QPainter(image)
    display.paint(painter, layout, 9.0, {}, (0, 300))
    painter.end()
    drawn = sum(
        image.pixelColor(x, y).alpha() > 0 for x in range(0, 600, 2) for y in range(0, 300, 2)
    )
    assert drawn > 20  # the shadow heads and the bars left marks


def _shadow_pixels(display, layout, zoom=9.0):
    """How many samples of a painting carry the shadow's colour."""
    from PySide6.QtGui import QColor, QImage, QPainter

    from euterpes.ui import theme

    image = QImage(700, 300, QImage.Format.Format_ARGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    display.paint(painter, layout, zoom, {}, (0, 300))
    painter.end()
    ink = QColor(theme.score_theme().q("shadow"))
    return sum(
        1
        for x in range(0, 700, 2)
        for y in range(0, 300, 2)
        if abs(image.pixelColor(x, y).hue() - ink.hue()) < 15
        and image.pixelColor(x, y).saturation() > 50
    )


def test_a_note_played_right_still_shows_its_shadow_around_the_written_head(qt):
    """The ghost of a right note lands on the written head; its ring shows around it."""
    from euterpes.core.engraving import LayoutOptions, layout_score

    layout = layout_score(SCORE, LayoutOptions(width=40, title=False))
    display = PracticeDisplay()
    display.set_score(SCORE, lambda position: float(position))
    display.shadow = True
    first = next(e for e in SCORE.events() if e.notes)
    display.set_played([Played(first.notes[0].pitch.midi, first.onset)], {0})
    assert _shadow_pixels(display, layout) > 10


def test_a_held_note_shows_a_bar_as_long_as_it_was_held(qt):
    from euterpes.core.engraving import LayoutOptions, layout_score

    layout = layout_score(SCORE, LayoutOptions(width=40, title=False))
    display = PracticeDisplay()
    display.set_score(SCORE, lambda position: float(position))
    display.shadow = True
    display.set_played([Played(60, Fraction(0))], {0})
    short = _shadow_pixels(display, layout)
    display.set_played([Played(60, Fraction(0), Fraction(3, 4))], {0})
    assert _shadow_pixels(display, layout) > short + 10


def _window_with_a_run(qt):
    from euterpes.core.practice import Verdict
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import PRACTICE, MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show_page(PRACTICE)
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.set_marks({first.id: Verdict.WRONG})
    window._view.practice.set_played([Played(60, Fraction(0), Fraction(1, 4))], {0})
    return window


def test_a_run_s_colours_and_shadows_stay_on_the_practice_page(qt):
    from euterpes.ui.main_window import WRITE

    window = _window_with_a_run(qt)
    window.show_page(WRITE)
    assert window._view._marks == {}
    assert window._view.practice._played == ()
    window.close()


def test_a_run_s_colours_and_shadows_do_not_follow_into_the_next_piece(qt):
    window = _window_with_a_run(qt)
    window.files.show_text(r"\relative c' { e4 f g a | b1 }")  # as a piece opens from the library
    assert window._view._marks == {}
    assert window._view.practice._played == ()
    window._session.set_text(window._session._saved)
    window.close()


def test_a_key_still_held_charges_its_bar_up_to_where_the_music_is(qt):
    from PySide6.QtGui import QColor, QImage, QPainter

    from euterpes.core.engraving import LayoutOptions, layout_score

    layout = layout_score(SCORE, LayoutOptions(width=40, title=False))
    display = PracticeDisplay()
    display.set_score(SCORE, lambda position: float(position))
    display.shadow = True
    display.set_played([Played(60, Fraction(0))], {0})
    assert display.holding

    def pixels(cursor):
        image = QImage(700, 300, QImage.Format.Format_ARGB32)
        image.fill(QColor("white"))
        painter = QPainter(image)
        display.paint(painter, layout, 9.0, {}, (0, 300), cursor)
        painter.end()
        return sum(
            image.pixelColor(x, y) != QColor("white")
            for x in range(0, 700, 2)
            for y in range(0, 300, 2)
        )

    assert pixels(Fraction(1, 4)) < pixels(Fraction(1, 2)) < pixels(Fraction(3, 4))


def _with_bars(width):
    """A display with the bars on, and the score laid out for it at a width."""
    from euterpes.core.engraving import LayoutOptions, layout_score

    display = PracticeDisplay()
    display.set_score(SCORE, lambda position: float(position))
    display.bars = True
    return display, layout_score(SCORE, LayoutOptions(width=width, title=False))


def test_the_bars_of_a_layout_are_found_once_however_often_it_is_painted(qt, monkeypatch):
    from PySide6.QtGui import QImage, QPainter

    from euterpes.ui import practice_display

    asked = []
    find = practice_display.bar_end

    def counted(layout, event):
        asked.append(event.id)
        return find(layout, event)

    monkeypatch.setattr(practice_display, "bar_end", counted)
    display, layout = _with_bars(40)
    image = QImage(600, 300, QImage.Format.Format_ARGB32)

    def paint(onto):
        painter = QPainter(image)
        display.paint(painter, onto, 9.0, {}, (0, 300))
        painter.end()

    paint(layout)
    assert len(asked) == 5  # the end of each of the five notes
    paint(layout)
    paint(layout)
    assert len(asked) == 5  # painted again, not found again
    _display, wider = _with_bars(60)
    paint(wider)
    assert len(asked) == 10  # another layout has its own
    display.set_score(SCORE, lambda position: float(position))
    paint(wider)
    assert len(asked) == 15  # and so has another reading of the score
    display.bars = False
    paint(wider)
    assert display._bars_kept is None  # nothing is kept of bars that do not show


def test_only_the_bars_that_show_from_left_to_right_are_painted(qt):
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor, QImage, QPainter

    display, layout = _with_bars(60)
    zoom = 9.0
    heads = sorted(box.left for box, _event, note in layout.targets if note is not None)
    across = (heads[1] - 0.5, heads[2] + 0.5)  # from the second note to the third
    drawn = []

    class Counting(QPainter):
        def drawRoundedRect(self, *shape):  # Qt's name
            drawn.append(shape)
            super().drawRoundedRect(*shape)

    def picture(part):
        image = QImage(700, 300, QImage.Format.Format_ARGB32)
        image.fill(QColor("white"))
        painter = Counting(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipRect(QRectF(across[0] * zoom, 0, (across[1] - across[0]) * zoom, 300))
        display.paint(painter, layout, zoom, {}, (0, 300), None, part)
        painter.end()
        count = len(drawn)
        drawn.clear()
        return image, count

    whole, every = picture(None)
    part, some = picture(across)
    assert every == 5
    assert some == 3  # the bars of the first three notes reach into what shows
    assert part == whole  # and what shows looks the same

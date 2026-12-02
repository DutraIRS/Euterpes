"""Dragging notes: every moving note seen where it would land; a piano note crosses hands.

A treble note pulled down goes onto the bass staff of its piano once the bass staff shows the
pitch with fewer ledger lines (from B3), instead of piling up ledger lines without end; no
staff takes a note past five ledger lines; staves of different instruments never trade notes.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest

from euterpes.core.editing.writing import LEDGER_REACH
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

PIANO = (
    "\\new PianoStaff << \\new Staff \\relative c'' { c4 d e f } \\new Staff { \\clef bass r1 } >>"
)
TWO_INSTRUMENTS = "<< \\new Staff \\relative c'' { c4 d e f } \\new Staff { \\clef bass r1 } >>"


def _window(qt, text):
    from euterpes.ui.main_window import MainWindow

    shown = MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    shown.toggle_edit_state()  # these drags change the score: Edit state, not Read
    shown._staff_editor.tool("move")  # only the armed hand starts a drag of a note
    return shown


def _close(shown):
    shown._session.set_text(shown._session._saved)
    shown.close()


def _first_note(shown):
    return next(e for e in shown._document.score.events() if e.notes)


def _press_and_pull(qt, shown, steps: int):
    """Press the first note's head and pull the mouse down by some staff steps, as a hand would."""
    view = shown._view
    head = view.event_rect(_first_note(shown).id).center().toPoint()
    QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, head)
    step = view.zoom / 2
    for n in range(1, steps + 1):
        QTest.mouseMove(view, head + QPoint(0, round(n * step)))
        qt.processEvents()
    return head + QPoint(0, round(steps * step))


def test_a_treble_note_pulled_down_stays_while_both_staves_show_it_alike(qt):
    shown = _window(qt, PIANO)
    try:
        view = shown._view
        end = _press_and_pull(qt, shown, 7)  # C5 down to C4: one ledger line on either staff
        assert view._drag.cross is None
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
        qt.processEvents()
        assert _first_note(shown).notes[0].pitch.name() == "C4"
    finally:
        _close(shown)


def test_a_treble_note_pulled_down_lands_on_the_bass_staff_at_its_pitch(qt):
    shown = _window(qt, PIANO)
    try:
        view = shown._view
        end = _press_and_pull(qt, shown, 8)  # C5 down to B3: the bass staff shows it plainly
        assert view._drag.cross == 1
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
        qt.processEvents()
        score = shown._document.score
        lower = [e for v in score.staves[1].voices for e in v.events if e.notes]
        assert [e.notes[0].pitch.name() for e in lower] == ["B3"]
        upper = [e for v in score.staves[0].voices for e in v.events]
        assert upper[0].notes == ()  # a rest is left behind
    finally:
        _close(shown)


def test_a_note_goes_no_further_than_five_ledger_lines(qt):
    shown = _window(qt, TWO_INSTRUMENTS)
    try:
        view = shown._view
        end = _press_and_pull(qt, shown, 30)
        assert view._drag.cross is None, "staves of two instruments do not trade notes"
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
        qt.processEvents()
        pitch = _first_note(shown).notes[0].pitch
        middle_of_treble = 6 + 7 * 4  # B4
        assert middle_of_treble - pitch.diatonic == LEDGER_REACH  # five ledger lines down
    finally:
        _close(shown)


def test_every_selected_note_is_seen_while_dragged(qt):
    """Three notes selected and dragged: three ghost heads, each where its note would land."""
    shown = _window(qt, TWO_INSTRUMENTS)
    try:
        view = shown._view
        ids = [e.id for e in shown._document.score.events() if e.notes][:3]
        shown._staff_editor._choose(ids)
        qt.processEvents()
        head = view.event_rect(ids[0]).center().toPoint()
        QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, head)
        for n in range(1, 7):
            QTest.mouseMove(view, head + QPoint(0, round(n * view.zoom / 2)))
            qt.processEvents()
        image = view.grab().toImage()
        accent = QColor(__import__("euterpes.ui.theme", fromlist=["x"]).score_theme().accent)
        seen = 0
        for event_id in ids:
            rect = view.event_rect(event_id)
            x0, x1 = int(rect.left()), int(rect.right())
            y = int(rect.center().y() + 3 * view.zoom)  # six steps lower
            found = any(
                abs(image.pixelColor(x, yy).hue() - accent.hue()) < 15
                and image.pixelColor(x, yy).saturation() > 40
                for x in range(x0, x1)
                for yy in range(y - 4, y + 5)
            )
            seen += found
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        assert seen == 3
    finally:
        _close(shown)

"""The Instruments window and the Score tab's Instruments group: every control driven (K1)."""

from __future__ import annotations

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt

from euterpes.core.lilypond import parse
from euterpes.core.model import Clef
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    from euterpes.ui.main_window import MainWindow

    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    shown.instruments_dialog()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _choose(box, text):
    index = box.findText(text)
    assert index >= 0, text
    box.setCurrentIndex(index)


def test_adding_a_staff_writes_a_named_transposing_staff_and_lists_it(window):
    page = window._instruments
    staves = len(window._document.score.staves)
    _choose(page._add_instrument, "Clarinet in B flat")
    page._add_button.click()
    window._reread_now()
    score = window._document.score
    assert len(score.staves) == staves + 1
    added = score.staves[-1]
    assert added.instrument == "Clarinet in B flat"
    assert added.sounding == -2  # written a tone above where it sounds
    assert page._staff.count() == staves + 1  # the page lists it
    window._editor.undo()
    window._reread_now()
    assert len(window._document.score.staves) == staves


def test_checking_a_range_lists_the_notes_outside_it_and_a_result_shows_the_note(window):
    from euterpes.ui.main_window import WRITE

    page = window._instruments
    page._staff.setCurrentIndex(0)  # the right hand
    _choose(page._check_instrument, "Tuba")  # choosing checks the range at once
    assert page._results.count() > 0  # a tuba cannot reach the melody
    first = page._results.item(0)
    page._results.itemClicked.emit(first)
    assert window._stack.currentIndex() == WRITE  # the score stays in view
    assert window._instruments.isVisible()  # and the window stays open beside it
    cursor = window._editor.textCursor()
    assert cursor.hasSelection()  # the note is selected in the text and on the staff
    chosen = window._document.event_at(window._editor.offset(cursor.selectionStart()))
    assert chosen is not None and chosen.id == first.data(Qt.ItemDataRole.UserRole)


def test_checking_an_instrument_that_fits_says_so(window):
    page = window._instruments
    page._staff.setCurrentIndex(0)
    _choose(page._check_instrument, "Violin")
    assert page._results.count() == 0
    assert "fits" in page._status.text()


def _staff_menus(window):
    from PySide6.QtWidgets import QMenu

    menu = QMenu()
    window.staves.fill_assign_menu(menu)
    return menu, [action.menu() for action in menu.actions()]


def test_the_ribbon_changes_a_staffs_instrument_from_a_menu(window):
    _menu, staves = _staff_menus(window)
    assert len(staves) == len(window._document.score.staves) == 2
    lower = {action.text(): action for action in staves[1].actions()}
    lower["Viola"].trigger()
    window._reread_now()
    changed = window._document.score.staves[1]
    assert (changed.instrument, changed.program) == ("Viola", 41)
    assert changed.clef_at(Fraction(0)) is Clef.ALTO
    assert window._player.notes and {n.program for n in window._player.notes} == {None, 41}
    _menu, staves = _staff_menus(window)  # filled afresh, it marks what each staff has
    assert [a.text() for a in staves[1].actions() if a.isChecked()] == ["Viola"]


def test_a_score_of_one_staff_lists_the_instruments_at_once(window):
    from PySide6.QtWidgets import QMenu

    window._editor.setPlainText("{ c'1 }")
    window._reread_now()
    menu = QMenu()
    window.staves.fill_assign_menu(menu)
    actions = {action.text(): action for action in menu.actions()}
    actions["Flute"].trigger()
    window._reread_now()
    assert window._document.score.staves[0].instrument == "Flute"
    assert "\\new Staff" in window._editor.toPlainText()


def test_extracting_a_part_saves_that_staff_alone_with_its_marks(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    target = tmp_path / "right-hand.ly"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_args, **_kwargs: (str(target), ""))
    page = window._instruments
    page._staff.setCurrentIndex(0)
    page._extract_button.click()
    part = parse(target.read_text(encoding="utf-8"))
    assert part.diagnostics == ()
    assert len(part.score.staves) == 1
    written = [e for e in window._document.score.staves[0].voices[0].events if e.notes]
    extracted = [e for e in part.score.staves[0].voices[0].events if e.notes]
    assert [n.pitch for e in extracted for n in e.notes] == [
        n.pitch for e in written for n in e.notes
    ]
    assert "mf" in target.read_text(encoding="utf-8")  # the marks come along


def test_the_score_tab_adds_an_instrument_and_extracts_a_part(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMenu

    menu = QMenu()
    window.staves.fill_add_menu(menu)
    names = [action.text() for action in menu.actions()]
    assert "Flute" in names
    staves = len(window._document.score.staves)
    menu.actions()[names.index("Flute")].trigger()
    window._reread_now()
    assert window._document.score.staves[-1].instrument == "Flute"
    assert len(window._document.score.staves) == staves + 1
    target = tmp_path / "flute.ly"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_args, **_kwargs: (str(target), ""))
    window.staves.fill_part_menu(menu)
    assert len(menu.actions()) == staves + 1
    menu.actions()[-1].trigger()
    assert len(parse(target.read_text(encoding="utf-8")).score.staves) == 1


def test_removing_renaming_and_moving_a_staff_rewrites_the_text(window, monkeypatch):
    from PySide6.QtWidgets import QInputDialog

    page = window._instruments
    staves = len(window._document.score.staves)
    page._staff.setCurrentIndex(0)
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Right hand", True))
    page._rename_button.click()
    window._reread_now()
    assert window._document.score.staves[0].instrument == "Right hand"

    page._down_button.click()  # the renamed staff, still chosen, moves under the next one
    window._reread_now()
    assert window._document.score.staves[1].instrument == "Right hand"

    page._remove_button.click()
    window._reread_now()
    assert len(window._document.score.staves) == staves - 1
    assert "Right hand" not in window._editor.toPlainText()
    window._editor.undo()
    window._reread_now()
    assert len(window._document.score.staves) == staves


def test_the_instruments_group_is_on_the_score_tab(window):
    from PySide6.QtWidgets import QToolButton

    texts = {button.text() for button in window._toolbar.findChildren(QToolButton)}
    assert {"Add instrument", "Change instrument", "Instruments…", "Extract part"} <= texts

"""The Composition page in the window: every control driven, and each result read back (K1)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt

from euterpes.core.lilypond import parse
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    from euterpes.ui.main_window import COMPOSITION, MainWindow

    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    shown.show_page(COMPOSITION)
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _choose(box, text):
    index = box.findText(text)
    assert index >= 0, text
    box.setCurrentIndex(index)


def test_adding_a_staff_writes_a_named_transposing_staff_and_lists_it(window):
    page = window._composition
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

    page = window._composition
    page._staff.setCurrentIndex(0)  # the right hand
    _choose(page._check_instrument, "Tuba")
    page._check_button.click()
    assert page._results.count() > 0  # a tuba cannot reach the melody
    first = page._results.item(0)
    page._results.itemClicked.emit(first)
    assert window._stack.currentIndex() == WRITE
    cursor = window._editor.textCursor()
    assert cursor.hasSelection()  # the note is selected in the text and on the staff
    chosen = window._document.event_at(window._editor.offset(cursor.selectionStart()))
    assert chosen is not None and chosen.id == first.data(Qt.ItemDataRole.UserRole)


def test_checking_an_instrument_that_fits_says_so(window):
    page = window._composition
    page._staff.setCurrentIndex(0)
    _choose(page._check_instrument, "Violin")
    page._check_button.click()
    assert page._results.count() == 0
    assert "fits" in page._status.text()


def test_extracting_a_part_saves_that_staff_alone_with_its_marks(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    target = tmp_path / "right-hand.ly"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_args, **_kwargs: (str(target), ""))
    page = window._composition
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

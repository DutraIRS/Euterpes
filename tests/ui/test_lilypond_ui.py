"""LilyPond in the window, against a fake program: menu entries, export, errors and preview."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QFileDialog, QMessageBox

from euterpes import settings
from euterpes.adapters.lilypond import LilyPondAdapter
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.background import wait_for_background
from euterpes.ui.lilypond_options import LilyPondOptions
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.window_parts import Outside
from tests.fake_lilypond import make_fake_lilypond, runs
from tests.fakes import FakeClock, RecordingSynth

TEXT = "\\relative c' { c4 d e f }\n"


@pytest.fixture(autouse=True)
def _no_real_lilypond(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    for name in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        monkeypatch.setenv(name, str(tmp_path / "nowhere"))
    monkeypatch.delenv("EUTERPES_LILYPOND_PATH", raising=False)


def make(qt, engraver, text=TEXT):
    shown = MainWindow(
        Session(text),
        Player(FakeClock(10.0), RecordingSynth()),
        load_music_font(),
        Outside(engraver=engraver),
    )
    shown.show()
    qt.processEvents()
    return shown


def finish(qt, shown):
    assert wait_for_background()
    for _ in range(5):
        qt.processEvents()
    shown._session.set_text(shown._session._saved)
    shown.close()


def settle(qt):
    assert wait_for_background()
    for _ in range(5):
        qt.processEvents()


def entries(shown):
    shown._export_menu.aboutToShow.emit()
    return {a.text(): a for a in shown._export_menu.actions() if "with LilyPond" in a.text()}


def fake_engraver(tmp_path, monkeypatch):
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    return LilyPondAdapter(str(program)), log


def test_the_entries_are_hidden_without_lilypond(qt):
    shown = make(qt, None)
    found = entries(shown)
    assert len(found) == 4 and not any(a.isVisible() for a in found.values())
    finish(qt, shown)


def test_the_entries_are_hidden_when_lilypond_is_not_found_and_appear_when_it_is(
    qt, tmp_path, monkeypatch
):
    adapter = LilyPondAdapter()
    shown = make(qt, adapter)
    assert not any(a.isVisible() for a in entries(shown).values())
    program, _ = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    adapter.configure(str(program))
    found = entries(shown)
    assert all(a.isVisible() for a in found.values())
    assert "Export as PDF with LilyPond…" in found
    assert "Print preview with LilyPond…" in found
    finish(qt, shown)


def test_a_pdf_is_engraved_in_the_background_and_written_to_the_chosen_path(
    qt, tmp_path, monkeypatch
):
    engraver, log = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver)
    target = tmp_path / "out" / "piece.pdf"
    target.parent.mkdir()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    shown._lilypond.export("pdf")
    settle(qt)
    assert target.read_bytes().startswith(b"%PDF")
    assert [p.name for p in target.parent.iterdir()] == ["piece.pdf"]
    assert len(runs(log)) == 1
    finish(qt, shown)


def test_the_worker_writes_the_file_so_quitting_meanwhile_cannot_lose_it(qt, tmp_path, monkeypatch):
    """Quitting waits only so long, then the event loop ends and hears no more of the worker."""
    from euterpes.core import carrier

    engraver, _ = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver)
    target = tmp_path / "piece.svg"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    shown._lilypond.export("svg")
    assert wait_for_background()  # no events are handled: nothing reaches the window
    assert carrier.extract_file(target) == TEXT
    finish(qt, shown)


def test_a_file_that_cannot_be_written_is_reported(qt, tmp_path, monkeypatch):
    engraver, _ = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver)
    target = tmp_path / "taken.pdf"
    target.mkdir()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: said.append(args[2]))
    shown._lilypond.export("pdf")
    settle(qt)
    assert len(said) == 1 and said[0].startswith("Could not write taken.pdf")
    finish(qt, shown)


def test_a_cancelled_dialog_runs_nothing(qt, tmp_path, monkeypatch):
    engraver, log = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: ("", ""))
    shown._lilypond.export("pdf")
    settle(qt)
    assert runs(log) == []
    finish(qt, shown)


def test_several_png_pages_are_written_beside_the_chosen_name(qt, tmp_path, monkeypatch):
    engraver, _ = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver, TEXT + "PAGES3\n")
    target = tmp_path / "piece.png"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    shown._lilypond.export("png")
    settle(qt)
    assert sorted(p.name for p in tmp_path.glob("piece*.png")) == [
        "piece-1.png",
        "piece-2.png",
        "piece-3.png",
    ]
    finish(qt, shown)


def test_an_engraved_file_keeps_a_copy_of_the_score_as_options_ask(qt, tmp_path, monkeypatch):
    from euterpes.core import carrier

    engraver, _ = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver)
    target = tmp_path / "piece.svg"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    shown._lilypond.export("svg")
    settle(qt)
    assert carrier.extract_file(target) == TEXT
    settings.put(settings.EXPORT_COPY, False)
    try:
        shown._lilypond.export("svg")
        settle(qt)
        assert carrier.extract_file(target) is None
    finally:
        settings.put(settings.EXPORT_COPY, True)
    finish(qt, shown)


def test_an_engraving_error_is_shown_and_go_to_line_selects_it(qt, tmp_path, monkeypatch):
    engraver, _ = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver, "first line\nFAIL here\nthird\n")
    target = tmp_path / "piece.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    shown._lilypond.export("pdf")
    settle(qt)
    dialog = shown._lilypond.error_dialog
    assert dialog is not None and not target.exists()
    assert "syntax error" in dialog.output.toPlainText()
    assert dialog.problems.count() == 1 and dialog.go_button.isEnabled()
    dialog.go_button.click()
    cursor = shown._editor.textCursor()
    assert cursor.blockNumber() == 1 and cursor.columnNumber() == 4
    dialog.close()
    finish(qt, shown)


def test_a_score_that_runs_code_is_only_engraved_after_a_yes(qt, tmp_path, monkeypatch):
    engraver, log = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver, '\\include "english.ly"\n' + TEXT)
    target = tmp_path / "piece.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    shown._lilypond.export("pdf")
    settle(qt)
    assert runs(log) == [] and not target.exists()
    asked = []

    def yes(*args, **kwargs):
        asked.append(args[2])
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", yes)
    shown._lilypond.export("pdf")
    settle(qt)
    assert target.exists() and "trust" in asked[0]
    assert "no safe mode" in asked[0], "the question must not promise a safe mode that is gone"
    assert "-dsafe" not in runs(log)[0]["args"]  # LilyPond 2.26 would stop at it
    finish(qt, shown)


def test_the_preview_shows_every_page_and_a_click_goes_to_the_text(qt, tmp_path, monkeypatch):
    engraver, _ = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver, "line one\nline two\n" + TEXT + "PAGES3\n")
    shown._lilypond.preview()
    dialog = shown._lilypond.preview_dialog
    settle(qt)
    assert len(dialog.pages) == 3
    first = dialog.pages[0]
    assert len(first.links) == 2
    dialog.zoom_by(2.0)
    assert first.width() > first.natural_size.width() * 0.5
    assert first.pick(60.0, 60.0) is None  # nothing near
    assert first.pick(41.0, 61.0) is not None  # the fake's first link is at (40, 60)
    cursor = shown._editor.textCursor()
    assert cursor.blockNumber() == 0 and cursor.columnNumber() == 4
    dialog.close()
    finish(qt, shown)


def test_a_failed_preview_shows_the_error(qt, tmp_path, monkeypatch):
    engraver, _ = fake_engraver(tmp_path, monkeypatch)
    shown = make(qt, engraver, "a\nFAIL\n")
    shown._lilypond.preview()
    settle(qt)
    assert shown._lilypond.error_dialog is not None
    assert not shown._lilypond.preview_dialog.pages
    shown._lilypond.error_dialog.close()
    shown._lilypond.preview_dialog.close()
    finish(qt, shown)


def test_options_show_the_state_keep_the_path_and_find_again(qt, tmp_path, monkeypatch):
    adapter = LilyPondAdapter()
    options = LilyPondOptions(adapter)
    assert "not found" in options.status.text()
    program, _ = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    options.path.setText(str(program))
    options.find.click()
    assert "found:" in options.status.text() and adapter.available()
    assert settings.get(settings.LILYPOND_PATH) == str(program)
    options.path.setText("")
    options.find.click()
    assert "not found" in options.status.text()

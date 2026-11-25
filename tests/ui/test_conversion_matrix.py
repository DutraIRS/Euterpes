"""D5: from any format to any other. Euterpes' own files come back exactly, through any chain;
files without a copy come back as far as their format allows; the user is told what is lost."""

from __future__ import annotations

import pytest

from euterpes import settings
from euterpes.adapters.pdf_pages import PdfiumAttachments
from euterpes.adapters.sound_files import SoundFiles
from euterpes.core.lilypond import parse
from euterpes.services.importing import Importer
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.export_checks import message
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

SOURCE = r"""\version "2.26.0"
\header { title = "Round and round" composer = "Anon." }
% a comment no other format keeps
\new Staff \with { instrumentName = "Flute" } \relative c'' {
  \tempo 4 = 100 \time 3/4
  c4( d e) | \tuplet 3/2 { f8 e d } c2\p\< | g'2.\! |
}
\addlyrics { Round and round a -- gain we go }
\markup { Words under the music. }
"""

KINDS = ("pdf", "png", "jpg", "svg", "midi", "musicxml", "wav")
SUFFIX = {"midi": ".mid", "musicxml": ".musicxml"}


def _importer() -> Importer:
    return Importer(None, PdfiumAttachments(), SoundFiles())


@pytest.fixture
def window(qt):
    from euterpes.ui.main_window import MainWindow

    shown = MainWindow(Session(SOURCE), Player(FakeClock(1.0), RecordingSynth()), load_music_font())
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _export(window, kind: str, folder) -> object:
    path = folder / ("piece" + SUFFIX.get(kind, "." + kind))
    window.write_export(kind, path)
    return path


@pytest.mark.parametrize("kind", KINDS)
def test_each_format_euterpes_writes_opens_again_exactly(window, tmp_path, kind):
    imported = _importer().read(_export(window, kind, tmp_path))
    assert imported.exact
    assert imported.texts == (SOURCE,)


@pytest.mark.parametrize("first", KINDS)
def test_any_format_to_any_other_keeps_everything(qt, window, tmp_path, first):
    """Export, open the file, export that to every other format, and open each: nothing lost."""
    from euterpes.ui.main_window import MainWindow

    text = _importer().read(_export(window, first, tmp_path)).texts[0]
    again = MainWindow(Session(text), Player(FakeClock(1.0), RecordingSynth()), load_music_font())
    try:
        for second in KINDS:
            folder = tmp_path / second
            folder.mkdir()
            assert _importer().read(_export(again, second, folder)).texts == (SOURCE,), second
    finally:
        again._session.set_text(again._session._saved)
        again.close()


def _notes(text: str) -> list:
    """Each note struck: a note tied on from the one before is part of that one."""
    found, tied = [], False
    for event in parse(text).score.events():
        if not event.notes:
            continue
        if not tied:
            found.append((event.onset, event.length, tuple(n.pitch.midi for n in event.notes)))
        tied = all(note.tie for note in event.notes)
    return found


@pytest.mark.parametrize("kind", ["musicxml", "midi", "wav"])
def test_without_the_copy_a_file_comes_back_as_far_as_its_format_allows(window, tmp_path, kind):
    settings.put(settings.EXPORT_COPY, False)
    try:
        imported = _importer().read(_export(window, kind, tmp_path))
    finally:
        settings.put(settings.EXPORT_COPY, True)
    assert not imported.exact
    back = _notes(imported.texts[0])
    pitches = [pitches for _onset, _length, pitches in _notes(SOURCE)]
    assert [pitches for _onset, _length, pitches in back] == pitches
    if kind == "musicxml":  # the notation, the lyrics and the instrument too
        assert back == _notes(SOURCE)
        score = parse(imported.texts[0]).score
        sung = [s.text for event in score.events() for s in event.lyrics]
        original = parse(SOURCE).score
        assert sung == [s.text for event in original.events() for s in event.lyrics]
        assert sung
        assert score.staves[0].instrument == "Flute"


def test_the_warning_names_what_each_format_loses(window):
    score = window._document.score
    assert message(score, "ly", True) is None
    heading, lost, note = message(score, "musicxml", True)
    assert "MusicXML" in heading
    assert lost == ["the text as you wrote it, with its comments", "the words set under the music"]
    assert "copy" in note
    _heading, lost, note = message(score, "wav", False)
    assert "the lyrics" in lost and "only the sound" in note and "turned off" in note

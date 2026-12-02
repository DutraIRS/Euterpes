"""The page option is shared by the desktop preview and PDF."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import settings
from euterpes.core.engraving.primitives import Text
from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline
from euterpes.ui.exporting import Look, export_pdf
from euterpes.ui.papers import by_key
from euterpes.ui.score_painter import ScorePainter
from euterpes.ui.score_view import ScoreView, load_music_font
from euterpes.ui.settings_dialog import OptionsDialog


def _words(system):
    return [item.text for item in system.items if isinstance(item, Text)]


def test_option_is_saved_and_notifies_the_view(qt):
    assert settings.get(settings.SCORE_ABBREVIATE_INSTRUMENTS) is False
    dialog = OptionsDialog()
    changes = []
    dialog.spacing_changed.connect(lambda: changes.append(True))
    dialog.abbreviate_instruments.setChecked(True)
    assert settings.get(settings.SCORE_ABBREVIATE_INSTRUMENTS) is True
    assert changes == [True]
    dialog.deleteLater()
    again = OptionsDialog()
    assert again.abbreviate_instruments.isChecked()
    again.deleteLater()


def test_preview_and_pdf_use_physical_pages(qt, tmp_path, monkeypatch):
    staff = (
        r'\new Staff \with { instrumentName = "Flute" shortInstrumentName = "Fl." } { '
        + r"c'4 d' e' f' | " * 100
        + "}"
    )
    score = parse(staff).score
    view = ScoreView(load_music_font())
    view.set_page_size(*by_key("A4").staff_spaces())
    view.set_page_mode(True)
    view.set_layout_spacing(20, 6, 7, abbreviate_instruments=True)
    view.set_score(score, Timeline(score).written_seconds)
    assert len(view._pages) > 1 and len(view._pages[0]) > 1
    for number, page in enumerate(view._pages):
        for system in page:
            assert ("Flute" if number == 0 else "Fl.") in _words(system)

    painted = []
    original = ScorePainter.paint

    def capture(self, painter, layout, zoom, colours, systems=None, **kwargs):
        painted.append(systems)
        return original(self, painter, layout, zoom, colours, systems, **kwargs)

    monkeypatch.setattr(ScorePainter, "paint", capture)
    export_pdf(
        tmp_path / "short-names.pdf",
        score,
        load_music_font(),
        look=Look(abbreviate_instrument_names=True),
    )
    assert len(painted) > 1 and len(painted[0]) > 1
    for number, page in enumerate(painted):
        for system in page:
            assert ("Flute" if number == 0 else "Fl.") in _words(system)
    view.deleteLater()

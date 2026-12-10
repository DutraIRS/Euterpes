"""The instrument-name option is shared by the desktop preview and PDF."""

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

STAVES = (
    r'<< \new Staff \with { instrumentName = "Flute" shortInstrumentName = "Fl." } { '
    + r"c'4 d' e' f' | " * 60
    + r'} \new Staff \with { instrumentName = "Oboe" } { '
    + r"c'4 d' e' f' | " * 60
    + "} >>"
)


def _words(system):
    return [item.text for item in system.items if isinstance(item, Text)]


def _check(systems, repeat):
    first, *later = systems
    assert later and {"Flute", "Oboe"} <= set(_words(first))
    for system in later:
        words = _words(system)
        assert "Fl." in words and "Flute" not in words
        assert ("Oboe" in words) == repeat


def test_option_is_saved_and_notifies_the_view(qt):
    assert settings.get(settings.SCORE_REPEAT_INSTRUMENT_NAMES) is False
    dialog = OptionsDialog()
    changes = []
    dialog.spacing_changed.connect(lambda: changes.append(True))
    dialog.repeat_instrument_names.setChecked(True)
    assert settings.get(settings.SCORE_REPEAT_INSTRUMENT_NAMES) is True
    assert changes == [True]
    dialog.deleteLater()
    again = OptionsDialog()
    assert again.repeat_instrument_names.isChecked()
    again.deleteLater()


@pytest.mark.parametrize("repeat", [False, True])
def test_preview_and_pdf_name_the_lines_alike(qt, tmp_path, monkeypatch, repeat):
    score = parse(STAVES).score
    view = ScoreView(load_music_font())
    view.set_page_size(*by_key("A4").staff_spaces())
    view.set_page_mode(True)
    view.set_layout_spacing(20, 6, 7, repeat_names=repeat)
    view.set_score(score, Timeline(score).written_seconds)
    _check([system for page in view._pages for system in page], repeat)

    painted = []
    original = ScorePainter.paint

    def capture(self, painter, layout, zoom, colours, systems=None, **kwargs):
        painted.append(systems)
        return original(self, painter, layout, zoom, colours, systems, **kwargs)

    monkeypatch.setattr(ScorePainter, "paint", capture)
    export_pdf(
        tmp_path / "names.pdf",
        score,
        load_music_font(),
        look=Look(repeat_instrument_names=repeat),
    )
    _check([system for page in painted for system in page], repeat)
    view.deleteLater()

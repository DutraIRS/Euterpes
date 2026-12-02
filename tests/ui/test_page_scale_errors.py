"""Invalid physical paper is reported instead of silently clipping music."""

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import mobile, mobile_score, settings
from euterpes.core.lilypond import parse
from euterpes.core.page_scale import PageLayoutError
from euterpes.core.timing import Timeline
from euterpes.ui.exporting import export_pdf
from euterpes.ui.papers import custom_paper
from euterpes.ui.score_view import ScoreView, load_music_font


def test_invalid_paper_shows_an_error_and_recovers(qt):
    score = parse("{ c'1 }").score
    paper = custom_paper(100, 20)
    assert paper is not None
    view = ScoreView(load_music_font())
    view.set_page_size(*paper.staff_spaces())
    view.set_page_mode(True)
    view.set_score(score, Timeline(score).written_seconds)
    assert view.layout is None
    assert "no vertical room" in view._layout_error
    view.resize(500, 300)
    view.show()
    qt.processEvents()
    assert not view.grab().isNull()

    view.set_layout_spacing(5, 6, 7)
    assert view.layout is not None
    assert view._layout_error is None
    view.close()


def test_invalid_paper_rejects_pdf_and_mobile_without_a_clipped_file(qt, tmp_path, monkeypatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    score = parse("{ c'1 }").score
    paper = custom_paper(100, 20)
    assert paper is not None
    path = tmp_path / "invalid.pdf"
    with pytest.raises(OSError, match="no vertical room"):
        export_pdf(path, score, load_music_font(), paper, 20)
    assert not path.exists()

    opened = mobile_score._Open("", score, Timeline(score), None)
    with pytest.raises(PageLayoutError, match="no vertical room"):
        mobile_score._engraved(opened, mobile_score.Paper(100, 20, 20), None)


def test_corrupt_persisted_integer_uses_settings_default(monkeypatch):
    monkeypatch.setattr(
        settings, "store", lambda: SimpleNamespace(value=lambda _key, _default: float("nan"))
    )
    assert settings.get(settings.SCORE_PAGE_SCALE) == 100

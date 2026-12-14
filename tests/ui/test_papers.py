"""The papers: their sizes, how they are chosen, and the Options controls that keep one."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.ui import papers
from euterpes.ui.papers import FIT, MM_PER_POINT, Paper, by_key, chosen_paper, custom_paper


@pytest.fixture
def qt():
    return QApplication.instance() or QApplication(["test"])


def test_every_usual_paper_has_its_printed_measure():
    a4 = by_key("A4")
    assert a4 is not None
    width, height = a4.size_mm()
    assert round(width) == 210 and round(height) == 297
    letter = by_key("Letter")
    assert letter is not None
    assert letter.size_mm()[0] == pytest.approx(215.9, abs=0.2)


def test_the_keys_name_the_sheets():
    assert [paper.key for paper in papers.PAPERS] == [
        "A3",
        "A4",
        "A5",
        "Letter",
        "Legal",
        "Tabloid",
    ]
    assert by_key("a4") is None  # keys are exact
    assert by_key("fit") is FIT


def test_a_sheet_holds_its_printed_measure_in_staff_spaces():
    a4 = by_key("A4")
    assert a4 is not None
    width, height = a4.staff_spaces()
    # The sheet's printed measure in 1.75 mm staff spaces: no zoom comes into it.
    assert width == pytest.approx(a4.size_mm()[0] / papers.STAFF_SPACE_MM)
    assert width == pytest.approx(120.0, abs=0.2)
    assert height > width  # the sheet stands upright


def test_a_custom_paper_is_kept_in_millimetres():
    sheet = custom_paper(148.0, 105.0)
    assert sheet is not None
    assert sheet.size_mm() == pytest.approx((148.0, 105.0))
    assert sheet.width == pytest.approx(148.0 / MM_PER_POINT, abs=1.0)


def test_a_custom_paper_outside_the_measure_is_refused():
    assert custom_paper(10.0, 100.0) is None
    assert custom_paper(100.0, 5000.0) is None


def test_the_settings_together_choose_a_sheet():
    paper = chosen_paper("A5", False, 0.0, 0.0)
    assert paper is not None and paper.key == "A5"
    turned = chosen_paper("A5", True, 0.0, 0.0)
    assert turned is not None
    assert (turned.width, turned.height) == (paper.height, paper.width)


def test_fit_names_no_sheet_but_a_print_falls_back():
    assert chosen_paper("fit", False, 0.0, 0.0) is None
    printed = chosen_paper("fit", False, 0.0, 0.0, fallback="A4")
    assert printed is not None and printed.key == "A4"


def test_an_out_of_range_custom_measure_falls_back():
    assert chosen_paper("custom", False, 5.0, 100.0) is None
    assert chosen_paper("custom", False, 100.0, 2000.5) is None
    # 100 × 200 mm is in range, so it is kept — and turned sideways.
    kept = chosen_paper("custom", True, 100.0, 200.0)
    assert kept is not None
    assert (kept.width, kept.height) == (
        pytest.approx(200.0 / MM_PER_POINT),
        pytest.approx(100.0 / MM_PER_POINT),
    )


def test_a_paper_builds_the_writer_page_size():
    a4 = by_key("A4")
    size = a4.page_size().sizePoints()
    assert (size.width(), size.height()) == (a4.width, a4.height)
    sideways = Paper("A4", "A4", a4.height, a4.width).page_size().sizePoints()
    assert (sideways.width(), sideways.height()) == (a4.height, a4.width)


def test_the_dialog_keeps_the_paper_and_shows_the_custom_measures(qt):
    from euterpes.ui.settings_dialog import OptionsDialog

    dialog = OptionsDialog()
    try:
        assert dialog.paper.currentData() == settings.get(settings.SCORE_PAPER)
        assert dialog.paper_width.isHidden()  # the measures only show on a custom sheet

        custom = dialog.paper.findData("custom")
        dialog.paper.setCurrentIndex(custom)
        assert settings.get(settings.SCORE_PAPER) == "custom"
        assert not dialog.paper_width.isHidden() and not dialog.paper_height.isHidden()

        dialog.paper_width.setValue(297)
        assert settings.get(settings.SCORE_PAPER_WIDTH) == 297.0

        a5 = dialog.paper.findData("A5")
        dialog.paper.setCurrentIndex(a5)
        assert settings.get(settings.SCORE_PAPER) == "A5"
        assert dialog.paper_width.isHidden()

        dialog.landscape.setChecked(True)
        assert settings.get(settings.SCORE_PAPER_LANDSCAPE) is True
    finally:
        dialog.deleteLater()


def test_a_chosen_paper_sizes_the_pages_of_the_running_window(qt):
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(900, 500)
    shown.show()
    qt.processEvents()
    try:
        shown.set_page_mode(True)
        settings.put(settings.SCORE_PAPER, "A5")
        shown.display.page_size_changed(0)
        qt.processEvents()

        a5 = by_key("A5")
        width, height = a5.staff_spaces()
        assert shown._view.page_size == pytest.approx((width, height))
        # The sheet's printed measure, through the page's margins, gives the systems' room.
        for page in shown._view._pages:
            assert page, "a page was left empty"
        assert shown._view.page_count >= 1

        settings.put(settings.SCORE_PAPER, "fit")
        shown.display.page_size_changed(0)
        assert shown._view.page_size == (0.0, 0.0)
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_the_options_keep_the_margin_and_the_room_between_lines(qt):
    from euterpes.ui.settings_dialog import OptionsDialog

    dialog = OptionsDialog()
    try:
        changed = []
        dialog.spacing_changed.connect(lambda: changed.append(True))
        dialog.margin.setValue(25.0)
        dialog.line_space.setValue(10.5)
        dialog.staff_space.setValue(9.0)
        assert settings.get(settings.SCORE_MARGIN) == 25.0
        assert settings.get(settings.SCORE_LINE_SPACE) == 10.5
        assert settings.get(settings.SCORE_STAFF_SPACE) == 9.0
        assert len(changed) == 3
    finally:
        dialog.deleteLater()


def test_a_fresh_start_shows_a4_sheets_with_two_centimetre_margins(qt):
    """The defaults: A4 paper, 2 cm on every side, in the page view and in the PDF."""
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.export_controller import export_paper
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import STAFF_SPACE_MM, load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    assert settings.get(settings.SCORE_PAPER) == "A4"
    assert settings.get(settings.SCORE_MARGIN) == 20.0
    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    try:
        view = window._view
        assert view.page_mode
        assert view.page_size == pytest.approx(by_key("A4").staff_spaces())
        assert view.sheet_margins().left == pytest.approx(20.0 / STAFF_SPACE_MM)
        assert export_paper().key == "A4"
    finally:
        window._session.set_text(window._session._saved)
        window.close()

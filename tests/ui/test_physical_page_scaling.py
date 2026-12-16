"""Physical paper scaling is shared by preview, PDF and the mobile bridge."""

import json

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import mobile, mobile_score, settings
from euterpes.core.lilypond import parse
from euterpes.core.page_scale import DEFAULT_SPACE_MM, Margins, staff_space_mm
from euterpes.core.timing import Timeline
from euterpes.ui.exporting import PDF_DPI, Look, export_pdf
from euterpes.ui.papers import custom_paper
from euterpes.ui.score_painter import ScorePainter, text_width
from euterpes.ui.score_view import ScoreView, load_music_font


def _score(staves, bars=1):
    part = r"\new Staff { " + "c'4 d' e' f' | " * bars + "}"
    return parse(r"\new StaffGroup << " + " ".join([part] * staves) + " >>").score


def test_scale_preserves_small_scores_and_is_bounded():
    assert staff_space_mm(_score(2)) == DEFAULT_SPACE_MM
    assert staff_space_mm(_score(6)) == DEFAULT_SPACE_MM
    assert DEFAULT_SPACE_MM > staff_space_mm(_score(9)) > staff_space_mm(_score(12))
    assert staff_space_mm(_score(16)) == staff_space_mm(_score(12))
    assert staff_space_mm(_score(1), 150) == pytest.approx(DEFAULT_SPACE_MM * 1.5)
    assert staff_space_mm(_score(1), 0) == pytest.approx(DEFAULT_SPACE_MM * 0.5)
    assert staff_space_mm(_score(1), 300) == pytest.approx(DEFAULT_SPACE_MM * 2)


def test_print_size_option_is_saved_and_notifies_the_view(qt):
    from euterpes.ui.settings_dialog import OptionsDialog

    assert settings.get(settings.SCORE_PAGE_SCALE) == 100
    dialog = OptionsDialog()
    changes = []
    dialog.spacing_changed.connect(lambda: changes.append(True))
    dialog.page_scale.setValue(150)
    assert settings.get(settings.SCORE_PAGE_SCALE) == 150
    assert changes == [True]
    dialog.deleteLater()
    again = OptionsDialog()
    assert again.page_scale.value() == 150
    again.deleteLater()


def test_pdf_controller_uses_the_saved_print_size(qt, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QWidget

    from euterpes.ui import export_controller

    score = _score(1)
    current = export_controller.Exported(score, "", (), "score")
    settings.put(settings.SCORE_PAGE_SCALE, 150)
    passed = []
    monkeypatch.setattr(
        export_controller, "export_pdf", lambda *args: passed.append(args[5].page_scale)
    )
    window = QWidget()
    controller = export_controller.ExportController(window, lambda: current, lambda _: None, "")
    controller._pdf(tmp_path / "score.pdf", current)
    assert passed == [150]


@pytest.mark.parametrize(
    ("block", "from_options"),
    [
        (r'\paper { top-margin = 5\mm #(set-paper-size "a5") } ', False),
        ("", True),
    ],
)
def test_pdf_controller_leaves_a_files_own_sheet_and_margins(
    qt, monkeypatch, tmp_path, block: str, from_options: bool
):
    from PySide6.QtWidgets import QWidget

    from euterpes.ui import export_controller

    score = parse(block + "{ c'1 }").score
    current = export_controller.Exported(score, "", (), "score")
    passed = []
    monkeypatch.setattr(export_controller, "export_pdf", lambda *args: passed.append(args[3:5]))
    window = QWidget()
    controller = export_controller.ExportController(window, lambda: current, lambda _: None, "")
    controller._pdf(tmp_path / "score.pdf", current)
    ((paper, margin),) = passed
    assert (margin is not None) == from_options
    sheet = (210, 297) if from_options else (148, 210)
    assert paper.size_mm() == pytest.approx(sheet, abs=0.5)


FILE_PAGE = (
    r'\paper { #(set-paper-size "a5") two-sided = ##t inner-margin = 30\mm '
    r"outer-margin = 8\mm top-margin = 25\mm bottom-margin = 12\mm } "
)


def test_the_page_view_shows_the_sheet_and_margins_the_file_sets(tmp_path, qt, monkeypatch):
    """What Options says of the paper gives way to the file's, on screen as in a PDF."""
    music = r"\new Staff { " + "c'4 d' e' f' | " * 120 + "}"
    score = parse(FILE_PAGE + music).score
    view = ScoreView(load_music_font())
    view.set_page_size(*custom_paper(210, 297).staff_spaces())  # Options' A4, and 20 mm
    view.set_layout_spacing(20, 6, 7)
    view.set_page_mode(True)
    view.set_score(score, Timeline(score).written_seconds)
    space = staff_space_mm(score)

    assert view.physical_sheet() == pytest.approx((148 / space, 210 / space), abs=0.3)
    margins = view.sheet_margins()
    # the inner margin has LilyPond's binding offset, 4 mm on A5
    assert margins.each(lambda rim: rim * space) == Margins(25, 12, 34, 8, True)
    assert view.layout.options_width == pytest.approx((148 - 42) / space, abs=0.3)
    assert view.page_count > 1
    left = [
        (pane.dx - pane.sheet.left()) / view.zoom
        + (view.layout.width - view.layout.options_width) / 2
        for pane in view._panes
    ]
    assert [left[0] * space, left[1] * space] == pytest.approx([34, 8])  # inner, then outer

    paper = custom_paper(148, 210)
    pages = export_pdf(tmp_path / "a5.pdf", score, load_music_font(), paper)
    assert pages == view.page_count


def test_a_score_with_no_paper_of_its_own_goes_back_to_the_one_of_options(qt):
    view = ScoreView(load_music_font())
    view.set_page_size(*custom_paper(210, 297).staff_spaces())
    view.set_page_mode(True)
    shown = []
    view.physical_scale_changed.connect(lambda: shown.append(view.physical_sheet()))
    for block in (FILE_PAGE, ""):
        score = parse(block + "{ c'1 }").score
        view.set_score(score, Timeline(score).written_seconds)
    assert [width * DEFAULT_SPACE_MM for width, _height in shown] == pytest.approx(
        [148, 210], abs=0.5
    )  # the zoom that follows the window is fitted again for each
    assert view.sheet_margins().left * DEFAULT_SPACE_MM == pytest.approx(20)


def test_larger_print_is_physical_and_shared_by_preview_pdf_and_mobile(tmp_path, qt, monkeypatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    score = _score(2, 80)
    timeline = Timeline(score)
    paper = custom_paper(210, 297)
    assert paper is not None
    view = ScoreView(load_music_font())
    view.set_page_size(*paper.staff_spaces())
    view.set_page_mode(True)
    view.set_score(score, timeline.written_seconds)
    usual_pages = view.page_count
    view.set_layout_spacing(20, 6, 7, page_scale=150)
    scale = DEFAULT_SPACE_MM * 1.5
    assert view.page_count > usual_pages
    assert view.physical_sheet() == pytest.approx((210 / scale, 297 / scale))
    assert view.sheet_margins().left * scale == pytest.approx(20)
    view.set_zoom(14)
    assert view.physical_sheet() == pytest.approx((210 / scale, 297 / scale))

    class Measurer:
        def width(self, text, size):
            return text_width(text, size)

    opened = mobile_score._Open("", score, timeline, None)
    mobile_score.score_look('{"page_scale": 150}')
    data, _ = mobile_score._engraved(opened, mobile_score.Paper(), Measurer())
    shown = json.loads(data)
    assert shown["space_mm"] == pytest.approx(scale)
    assert len(shown["pages"]) == view.page_count
    assert shown["width"] * scale == pytest.approx(210, abs=0.002)
    assert shown["height"] * scale == pytest.approx(297, abs=0.002)

    zooms = []
    original = ScorePainter.paint

    def capture(self, painter, layout, zoom, *args, **kwargs):
        zooms.append(zoom)
        return original(self, painter, layout, zoom, *args, **kwargs)

    monkeypatch.setattr(ScorePainter, "paint", capture)
    target = tmp_path / "large-print.pdf"
    count = export_pdf(target, score, load_music_font(), paper, look=Look(page_scale=150))
    assert count == view.page_count
    assert zooms == pytest.approx([scale / 25.4 * PDF_DPI] * count)
    pdfium = pytest.importorskip("pypdfium2")
    document = pdfium.PdfDocument(str(target))
    assert len(document) == count
    assert document[0].get_size() == pytest.approx((210 * 72 / 25.4, 297 * 72 / 25.4), abs=1)
    document.close()


def test_pages_physical_dimensions_and_hit_coordinates_match(tmp_path, qt, monkeypatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    score = _score(12, 20)
    timeline = Timeline(score)
    space = staff_space_mm(score)
    paper = custom_paper(210, 297)
    assert paper is not None
    view = ScoreView(load_music_font())
    view.set_page_size(*paper.staff_spaces())
    view.set_layout_spacing(13, 6, 7)
    view.set_page_mode(True)
    view.set_score(score, timeline.written_seconds)

    assert view.physical_sheet() == pytest.approx((210 / space, 297 / space))
    assert view.sheet_margins().left * space == pytest.approx(13)
    assert view.page_count > 1
    box = next(iter(view.layout.boxes.values()))
    x, y = (box.left + box.right) / 2, (box.top + box.bottom) / 2
    assert view._to_layout(view.view_point(x, y)) == pytest.approx((x, y))

    class Measurer:
        def width(self, text, size):
            return text_width(text, size)

    opened = mobile_score._Open("", score, timeline, None)
    data, _ = mobile_score._engraved(opened, mobile_score.Paper(210, 297, 13), Measurer())
    shown = json.loads(data)
    assert shown["space_mm"] == pytest.approx(space)
    assert shown["width"] * space == pytest.approx(210, abs=0.001)
    assert shown["height"] * space == pytest.approx(297, abs=0.001)
    assert len(shown["pages"]) == view.page_count
    count = export_pdf(tmp_path / "score.pdf", score, load_music_font(), paper, 13)
    assert count == view.page_count
    zooms = []
    original = ScorePainter.paint

    def capture(self, painter, layout, zoom, *args, **kwargs):
        zooms.append(zoom)
        return original(self, painter, layout, zoom, *args, **kwargs)

    monkeypatch.setattr(ScorePainter, "paint", capture)
    count = export_pdf(
        tmp_path / "view.pdf", score, load_music_font(), paper, 13, layout=view.layout
    )
    assert count == view.page_count
    assert zooms == pytest.approx([space / 25.4 * PDF_DPI] * count)


def test_page_scale_changes_with_score_and_fit_mode_is_unchanged(qt):
    view = ScoreView(load_music_font())
    paper = custom_paper(180, 260)
    assert paper is not None
    view.set_page_size(*paper.staff_spaces())
    scales = []
    view.physical_scale_changed.connect(lambda: scales.append(True))
    view.set_score(_score(12), lambda position: float(position))
    assert view.physical_sheet()[0] * staff_space_mm(_score(12)) == pytest.approx(180)
    view.set_score(_score(1), lambda position: float(position))
    assert len(scales) == 2
    assert view.physical_sheet() == pytest.approx(paper.staff_spaces())
    view.set_page_size(0, 0)
    assert view.physical_sheet() == (0, 0)


@pytest.mark.parametrize("requested", [100, 200])
def test_tall_systems_are_reflowed_to_fit_every_physical_page(tmp_path, qt, monkeypatch, requested):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    score = _score(16, 36)
    timeline = Timeline(score)
    paper = custom_paper(210, 297)
    assert paper is not None
    view = ScoreView(load_music_font())
    view.set_page_size(*paper.staff_spaces())
    view.set_layout_spacing(13, 6, 22, page_scale=requested)
    view.set_page_mode(True)
    view.set_score(score, timeline.written_seconds)
    scale = 210 / view.physical_sheet()[0]
    assert scale < staff_space_mm(score, requested)
    assert view.page_count > 1
    for number, (systems, pane) in enumerate(zip(view._pages, view._panes, strict=True)):
        top = 0 if number == 0 else systems[0].top - 1
        assert (systems[-1].bottom - top) * scale <= 297 - 26
        assert pane.sheet.height() == pytest.approx(297 / scale * view.zoom)
    box = next(iter(view.layout.boxes.values()))
    x, y = (box.left + box.right) / 2, (box.top + box.bottom) / 2
    assert view._to_layout(view.view_point(x, y)) == pytest.approx((x, y))

    class Measurer:
        def width(self, text, size):
            return text_width(text, size)

    mobile._state.look = mobile_score.ScoreLook(staff_space=22, page_scale=requested)
    opened = mobile_score._Open("", score, timeline, None)
    data, (layout, sheets) = mobile_score._engraved(
        opened, mobile_score.Paper(210, 297, 13), Measurer()
    )
    shown = json.loads(data)
    assert shown["space_mm"] == pytest.approx(scale)
    assert len(shown["pages"]) == view.page_count
    assert shown["width"] * scale == pytest.approx(210, abs=0.001)
    assert shown["height"] * scale == pytest.approx(297, abs=0.001)
    for number, systems in enumerate(sheets.pages):
        assert (systems[-1].bottom + sheets.dy(number)) * scale <= 297 - 13
    assert len(layout.systems) == len(view.layout.systems)

    zooms = []
    original = ScorePainter.paint

    def capture(self, painter, layout, zoom, *args, **kwargs):
        zooms.append(zoom)
        return original(self, painter, layout, zoom, *args, **kwargs)

    monkeypatch.setattr(ScorePainter, "paint", capture)
    target = tmp_path / "tall.pdf"
    count = export_pdf(
        target, score, load_music_font(), paper, 13, Look(staff_space=22, page_scale=requested)
    )
    assert count == view.page_count
    assert zooms == pytest.approx([scale / 25.4 * PDF_DPI] * count)
    pdfium = pytest.importorskip("pypdfium2")
    document = pdfium.PdfDocument(str(target))
    assert len(document) == count
    assert document[0].get_size() == pytest.approx((210 * 72 / 25.4, 297 * 72 / 25.4), abs=1)
    left = (view.layout.width - view.layout.options_width) / 2
    for number, systems in enumerate(view._pages):
        page_top = 0 if number == 0 else systems[0].top - 1
        system = systems[-1]
        # A visible final staff line verifies the bottom of each system survived PDF painting.
        y_mm = 13 + (system.staff_tops[-1] + 4 - page_top) * scale
        x_mm = 13 + (system.left - left + (system.right - system.left) / 2) * scale
        # Greyscale pixels through numpy (a dependency), not Pillow (which is not).
        image = document[number].render(scale=3, grayscale=True).to_numpy()
        image = image.reshape(image.shape[0], image.shape[1], -1)[:, :, 0].astype(int)
        x, y = round(x_mm * 216 / 25.4), round(y_mm * 216 / 25.4)
        assert min(image[yy, x - 30 : x + 30].sum() for yy in range(y - 4, y + 5)) < 60 * 200
    document.close()

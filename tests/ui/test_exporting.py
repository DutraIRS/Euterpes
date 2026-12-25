"""Exporting the engraved score as PDF, SVG and PNG."""

import re

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication

from euterpes.core.annotations import Annotation
from euterpes.core.lilypond import parse
from euterpes.core.page_scale import Margins
from euterpes.core.timing import Timeline
from euterpes.ui import exporting
from euterpes.ui.exporting import Look, export_pdf, export_png, export_svg
from euterpes.ui.papers import chosen_paper, custom_paper
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet as minuet_text


def _media_box(data: bytes) -> tuple[float, float]:
    """The first page's /MediaBox of a PDF, in points, straight from the file's bytes."""
    found = re.search(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]", data)
    assert found, "the PDF has no MediaBox"
    left, bottom, right, top = (float(value) for value in found.groups())
    return right - left, top - bottom


@pytest.fixture(scope="module")
def font():
    QApplication.instance() or QApplication(["test"])
    return load_music_font()


@pytest.fixture(scope="module")
def minuet():
    return parse(minuet_text()).score


def pages(data: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page[^s]", data))


def test_a_pdf_has_a_page_for_a_short_piece(tmp_path, font, minuet):
    target = tmp_path / "minuet.pdf"
    assert export_pdf(target, minuet, font) == 1
    data = target.read_bytes()
    assert data.startswith(b"%PDF") and pages(data) == 1


def test_a_long_piece_runs_over_several_pages(tmp_path, font):
    long_piece = parse(r"\relative c' { " + "c8 d e f g a b c " * 80 + "}").score
    target = tmp_path / "long.pdf"
    count = export_pdf(target, long_piece, font)
    assert count > 1
    assert pages(target.read_bytes()) == count


def test_constant_speed_needs_and_uses_the_timeline(tmp_path, font, minuet):
    target = tmp_path / "even.pdf"
    seconds_at = Timeline(minuet).written_seconds
    assert export_pdf(target, minuet, font, look=Look(seconds_at=seconds_at)) >= 1


def test_a_pdf_of_the_paper_its_name_names(tmp_path, font, minuet):
    target = tmp_path / "five.pdf"
    assert export_pdf(target, minuet, font, paper="A5") >= 1
    box = _media_box(target.read_bytes())
    assert box == pytest.approx((419.5, 595.3), abs=1.5)  # 148 × 210 mm in points


def test_a_pdf_of_a_custom_sheet_laid_sideways(tmp_path, font, minuet):
    target = tmp_path / "wide.pdf"
    sheet = custom_paper(100.0, 150.0)
    assert sheet is not None
    assert export_pdf(target, minuet, font, paper=chosen_paper("custom", True, 100.0, 150.0)) >= 1
    assert _media_box(target.read_bytes()) == pytest.approx((sheet.height, sheet.width), abs=1.0)


def test_fit_and_an_unknown_name_print_a4(tmp_path, font, minuet):
    target = tmp_path / "plain.pdf"
    assert export_pdf(target, minuet, font, paper="fit") >= 1
    assert export_pdf(tmp_path / "unheard.pdf", minuet, font, paper="Quarto") >= 1
    assert _media_box(target.read_bytes()) == pytest.approx((595.3, 841.9), abs=1.5)


def test_an_svg_is_one_picture_with_the_title(tmp_path, font, minuet):
    target = tmp_path / "minuet.svg"
    export_svg(target, minuet, font)
    text = target.read_text(encoding="utf-8")
    assert "<svg" in text and "Minuet" in text
    assert "<text" not in text  # words and glyphs are outlines; a stranger needs no fonts


def test_a_png_is_a_picture_at_the_zoom_asked_for(tmp_path, font, minuet):
    target = tmp_path / "minuet.png"
    size = export_png(target, minuet, font, zoom=10.0)
    assert target.read_bytes().startswith(b"\x89PNG")
    assert size.width() > 1000 and size.height() > 100


def test_a_file_that_cannot_be_written_is_reported(tmp_path, font, minuet):
    with pytest.raises(OSError):
        export_png(tmp_path / "missing" / "minuet.png", minuet, font)


def test_a_line_of_many_staves_fits_its_page_and_clears_the_page_number(tmp_path, font):
    """Sixteen staves are drawn smaller, not off the page and over its number (2026-12-01)."""
    pdfium = pytest.importorskip("pypdfium2")
    pytest.importorskip("PIL")
    staff = r"\new Staff { \repeat unfold 24 { c'4 d'4 e'4 f'4 } }"
    staves = " ".join(staff for _ in range(16))
    score = parse(rf"\new StaffGroup << {staves} >>").score
    path = tmp_path / "orchestra.pdf"
    pages = export_pdf(path, score, font, "A4")
    assert pages >= 2
    page = pdfium.PdfDocument(str(path))[1].render(scale=1.0).to_pil().convert("L")
    width, height = page.size
    foot = page.crop((0, int(height * 0.93), width, height))
    dark = [x for x in range(width) for y in range(foot.height) if foot.getpixel((x, y)) < 128]
    # only the page number, at the middle, stands in the foot of the page
    assert all(abs(x - width / 2) < width * 0.05 for x in dark)


def test_the_file_s_margins_are_kept_unless_others_are_chosen(tmp_path, font):
    pdfium = pytest.importorskip("pypdfium2")
    pytest.importorskip("PIL")
    text = r"""\paper { two-sided = ##t inner-margin = 10\mm outer-margin = 60\mm
  first-page-number = 1 }
{ \repeat unfold 8 { c'1 } }"""
    score = parse(text).score
    assert Margins.of(score, 20.0).sides(2) == (60.0, 15.0)  # a left-hand page: outer left
    assert Margins.of(score, 20.0).sides(3) == (15.0, 60.0)

    def ink_left(path) -> float:
        page = pdfium.PdfDocument(str(path))[0].render(scale=1.0).to_pil().convert("L")
        dark = [
            x
            for x in range(page.width)
            for y in range(0, page.height, 4)
            if page.getpixel((x, y)) < 128
        ]
        return min(dark) / page.width

    export_pdf(tmp_path / "own.pdf", score, font, "A4")
    export_pdf(tmp_path / "chosen.pdf", score, font, "A4", 20.0)
    # page 1 is a right-hand page: its inner margin on the left, 10 mm and the 5 mm binding
    assert ink_left(tmp_path / "own.pdf") < 0.08 < ink_left(tmp_path / "chosen.pdf")


def test_a_magnified_score_keeps_the_page_s_millimetres_and_the_size_of_its_words(
    tmp_path, font, monkeypatch
):
    text = r"""\version "2.24.0"
\markup "Words"
\score { \new Staff \with { \magnifyStaff #1/2 } { c''1 } }
"""
    used = []
    real = exporting._layout

    def watched(score, width, look, space_mm=None):
        layout = real(score, width, look, space_mm)
        used.append((score.paragraphs[0].size, space_mm, layout))
        return layout

    monkeypatch.setattr(exporting, "_layout", watched)
    export_pdf(tmp_path / "out.pdf", parse(text).score, font)

    (_, page_space, _), (words, score_space, _) = used[0], used[-1]
    assert score_space == pytest.approx(page_space / 2)  # its millimetres are its own
    assert words == pytest.approx(6.0)  # six steps up: twice as large on a staff half the size


def test_a_justified_line_keeps_its_width_beside_a_magnified_score(tmp_path, font, monkeypatch):
    r"""A ``\bold`` word makes the line boxes; its ``line-width`` is still the page's."""
    text = r"""\version "2.24.0"
\score { \new Staff \with { \magnifyStaff #1/2 } { c''1 } }
\markup \line { \override #'(line-width . 40) \justify-line { "a" \bold "b" } }
"""
    used = []
    real = exporting._layout

    def watched(score, width, look, space_mm=None):
        used.append(score.paragraphs)
        return real(score, width, look, space_mm)

    monkeypatch.setattr(exporting, "_layout", watched)
    export_pdf(tmp_path / "out.pdf", parse(text).score, font)

    (paragraph,) = used[-1]
    box = paragraph.box
    while box.kind != "spread":
        (box,) = box.children
    assert box.across == pytest.approx(80.0)  # half as large a staff space: twice 40


def _texts(path) -> list[str]:
    """The words on each page of a PDF, its music left out."""
    pages = pytest.importorskip("pypdfium2").PdfDocument(path)
    texts = [page.get_textpage().get_text_range() for page in pages]
    pages.close()
    return [" ".join(re.findall(r"[a-z]{2,}|[0-9]", text)) for text in texts]


@pytest.mark.parametrize(
    ("source", "pages"),
    [
        (r'\markup "alone"', ["alone"]),
        (r'\bookpart { \markup "alone" }', ["alone"]),
        (r'\markup "one" \pageBreak \markup "two" { c4 }', ["one", "two 2"]),
        (
            r'\bookpart { \markup "one" } \bookpart { \markup "two" } \markup "three" { c4 }',
            ["one", "two", "three 3"],
        ),
    ],
)
def test_pages_of_words_stand_before_the_music_of_the_one_score(tmp_path, font, source, pages):
    """A part of words alone carries no number, as LilyPond prints it; the count goes on."""
    path = tmp_path / "words.pdf"
    assert export_pdf(path, parse(source).score, font) == len(pages)
    assert _texts(path) == pages


def test_a_mark_drawn_on_the_music_is_not_on_the_page_of_words(tmp_path, font, monkeypatch):
    score = parse(r'\markup "one" \pageBreak \markup "two" { c4 }').score
    mark = Annotation(0, "text", ((10.0, 10.0),), "mine")
    export_pdf(tmp_path / "marked.pdf", score, font, annotations=(mark,))
    words, music = _texts(tmp_path / "marked.pdf")
    assert "mine" in music and "mine" not in words

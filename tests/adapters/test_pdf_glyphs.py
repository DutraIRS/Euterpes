"""Reading the symbols of a PDF made by LilyPond: glyphs, words and strokes."""

from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

import pytest

from euterpes.adapters.pdf_glyphs import MM, read_pages
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.reading.build import read_score
from euterpes.core.reading.page import from_json, to_json

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "pdf"


def _names(name: str) -> Counter:
    return Counter(glyph.name for glyph in read_pages(FIXTURES / f"{name}.pdf")[0].glyphs)


def test_every_music_character_of_the_fixture_is_named():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    assert Counter(glyph.name for glyph in page.glyphs) == Counter(
        {
            "noteheads.s2": 6,
            "accidentals.sharp": 2,
            "noteheads.s1": 1,
            "rests.2": 1,
            "clefs.G": 1,
            "two": 1,
            "four": 1,
            "scripts.staccato": 1,
            "f": 1,
        }
    )
    assert all(glyph.sure == 1.0 for glyph in page.glyphs)


def test_the_page_is_measured_in_millimetres_from_the_top():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    assert page.width == pytest.approx(210.0, abs=0.1)
    assert page.height == pytest.approx(297.0, abs=0.1)
    clef = next(glyph for glyph in page.glyphs if glyph.name == "clefs.G")
    assert clef.y == pytest.approx(37.767, abs=0.02)
    assert clef.x == pytest.approx(31.406, abs=0.02)
    assert clef.box.top < clef.box.bottom


def test_note_heads_stand_at_their_heights():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    heads = sorted((g for g in page.glyphs if g.name == "noteheads.s2"), key=lambda g: g.x)
    assert [g.y for g in heads] == pytest.approx(
        [37.767, 36.888, 36.010, 35.131, 34.252, 37.767], abs=0.02
    )
    for head in heads:
        assert head.x == pytest.approx(head.box.left, abs=0.02)


def test_words_are_read_with_their_face():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    assert [word.text for word in page.words] == ["Fixture", "Nobody"] or sorted(
        word.text for word in page.words
    ) == ["Fixture", "Nobody"]
    fixture = next(word for word in page.words if word.text == "Fixture")
    nobody = next(word for word in page.words if word.text == "Nobody")
    assert fixture.bold and not nobody.bold
    assert not fixture.italic and not nobody.italic
    assert fixture.size == pytest.approx(17.39, abs=0.05)
    assert fixture.box.left > 90 and fixture.box.right < 120


def test_a_page_without_pictures_says_so():
    assert read_pages(FIXTURES / "glyphs.pdf")[0].pictures == 0


def test_the_piano_fixture_is_named_too():
    page = read_pages(FIXTURES / "piano.pdf")[0]
    names = Counter(glyph.name for glyph in page.glyphs)
    for name, count in {
        "noteheads.s2": 27,
        "noteheads.s1": 4,
        "dots.dot": 4,
        "rests.2": 2,
        "rests.0": 1,
        "accidentals.flat": 2,
        "accidentals.sharp": 1,
        "flags.d3": 1,
        "clefs.G": 1,
        "clefs.F": 1,
        "three": 2,
        "four": 2,
    }.items():
        assert names[name] == count, name
    assert sum(1 for name in names if name.startswith("brace")) == 1
    assert "" not in names
    assert sorted(word.text for word in page.words) == ["Piano", "fixture"]


def test_a_file_that_is_no_pdf_is_refused(tmp_path):
    bad = tmp_path / "x.pdf"
    bad.write_bytes(b"not a pdf")
    with pytest.raises((OSError, RuntimeError, ValueError)):
        read_pages(bad)


def test_the_fixture_has_its_strokes_once_each():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    assert Counter(stroke.shape for stroke in page.strokes) == Counter(
        {"line": 10, "polygon": 8, "curve": 1}
    )


def _lines(page, upright):
    found = []
    for stroke in page.strokes:
        if stroke.shape != "line":
            continue
        (x0, y0), (x1, y1) = stroke.corners
        if upright and abs(x0 - x1) <= 0.01:
            found.append(stroke)
        if not upright and abs(y0 - y1) <= 0.01:
            found.append(stroke)
    return found


def test_the_staff_lines_are_where_lilypond_drew_them():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    staff = sorted(
        (s for s in _lines(page, False) if abs(s.points[0][0] - s.points[1][0]) > 50),
        key=lambda s: s.points[0][1],
    )
    assert len(staff) == 5
    assert [s.points[0][1] for s in staff] == pytest.approx(
        [32.495, 34.252, 36.009, 37.767, 39.524], abs=0.01
    )
    for line in staff:
        assert sorted(p[0] for p in line.points) == pytest.approx([30.088, 99.383], abs=0.01)
        assert line.width == pytest.approx(0.176, abs=0.005)


def test_the_bar_lines_are_upright_lines_with_their_pens():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    bars = sorted(_lines(page, True), key=lambda s: s.points[0][0])
    assert len(bars) == 5
    assert [s.points[0][0] for s in bars] == pytest.approx(
        [60.285, 74.420, 85.525, 97.723, 98.944], abs=0.01
    )
    assert [s.width for s in bars] == pytest.approx([0.334] * 4 + [1.054], abs=0.005)
    for bar in bars:
        assert sorted(p[1] for p in bar.points) == pytest.approx([32.495, 39.524], abs=0.01)


def test_stems_and_beams_are_filled_shapes_with_an_outline():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    polygons = [s for s in page.strokes if s.shape == "polygon"]
    for stroke in polygons:
        assert stroke.filled and stroke.codes == "MLLLL"
        assert stroke.width == pytest.approx(0.141, abs=0.005)
    assert sum(1 for s in polygons if s.box.width < 0.5 and s.box.height > 4) == 7
    assert sum(1 for s in polygons if s.box.width > 3) == 1


def test_the_slur_is_one_curve():
    page = read_pages(FIXTURES / "glyphs.pdf")[0]
    curve = next(s for s in page.strokes if s.shape == "curve")
    assert curve.codes == "MCCCLCCC" and curve.filled
    assert curve.points[0] == pytest.approx((70.425, 32.152), abs=0.01)


def test_the_piano_page_has_its_bar_lines_in_three_pieces():
    page = read_pages(FIXTURES / "piano.pdf")[0]
    upright = _lines(page, True)
    assert len(upright) == 18
    groups = defaultdict(list)
    for stroke in upright:
        groups[round(stroke.points[0][0], 1)].append(stroke)
    assert sorted(len(g) for g in groups.values()) == [3] * 6
    assert sorted(g[0].points[0][0] for g in groups.values()) == pytest.approx(
        [69.875, 91.355, 120.552, 146.401, 164.971, 166.193], abs=0.01
    )
    level = _lines(page, False)
    assert sum(1 for s in level if abs(s.points[0][0] - s.points[1][0]) > 50) == 10
    assert sum(1 for s in level if abs(s.points[0][0] - s.points[1][0]) < 5) == 1


@pytest.mark.parametrize("name", ["glyphs", "piano", "again", "hymn", "leaf", "slashes"])
def test_the_saved_pages_are_the_pages_read(name):
    saved = from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))
    assert saved == from_json(to_json(read_pages(FIXTURES / f"{name}.pdf")[0]))


def test_the_port_reads_pages():
    from euterpes.adapters.pdf_glyphs import PdfiumSymbols

    pages = PdfiumSymbols().pages(FIXTURES / "glyphs.pdf")
    assert len(pages) == 1 and len(pages[0].glyphs) == 15


def _letter(width_pt):
    from types import SimpleNamespace

    from euterpes.core.reading.page import Box

    return SimpleNamespace(
        pt_box=(100.0, 100.0 + width_pt, 50.0, 54.2),
        pt_origin=(100.0, 50.0),
        size=14.0,
        box=Box(0.0, 0.0, 1.0, 1.0),
        origin_x=0.0,
        origin_y=0.0,
        font="Emmentaler-14",
    )


def test_a_small_size_a_little_off_its_design_box_is_named_when_no_other_glyph_comes_near():
    from euterpes.adapters.pdf_glyphs import _glyph

    boxes = {"noteheads.s2": (0.0, 0.0, 0.3, 0.3), "flags.u4": (0.0, 0.0, 2.0, 2.0)}
    assert _glyph(_letter(4.9), boxes).name == "noteheads.s2"
    boxes["noteheads.s1"] = (0.0, 0.0, 0.3, 0.3)
    assert _glyph(_letter(4.9), boxes).name == ""


def _coded(code, width_pt):
    letter = _letter(width_pt)
    letter.letter = chr(code)
    return letter


def test_the_braces_of_a_text_font_do_not_make_it_a_music_font():
    from euterpes.adapters.pdf_glyphs import _is_music

    assert not _is_music({"a", "b", "braceleft", "braceright"}, "Helvetica", {})
    assert _is_music({"brace0", "brace575"}, "Emmentaler-Brace", {})


def test_a_character_is_the_glyph_the_fonts_own_encoding_names_for_its_code():
    from euterpes.adapters.pdf_glyphs import Encoding, _glyph

    boxes = {"noteheads.s2": (0.0, 0.0, 0.35, 0.3), "dots.dot": (0.0, 0.0, 0.35, 0.3)}
    encoding = Encoding({25: "dots.dot", 29: "noteheads.s2"}, frozenset())
    assert _glyph(_coded(25, 4.9), boxes, encoding).name == "dots.dot"
    assert _glyph(_coded(29, 4.9), boxes, encoding).name == "noteheads.s2"


def test_a_code_the_encoding_leaves_out_is_a_glyph_it_leaves_out():
    from euterpes.adapters.pdf_glyphs import Encoding, _glyph

    # A head 0.6 pt taller than its design box (LilyPond 2.10): over FIT, and a rest is as near.
    boxes = {"noteheads.s2": (0.0, 0.0, 0.35, 0.3), "rests.2": (0.0, 0.0, 0.35, 0.28)}
    encoding = Encoding({2: "rests.2"}, frozenset({"noteheads.s2"}))
    head = _glyph(_coded(0, 4.9), boxes, encoding)
    assert head.name == "noteheads.s2" and head.sure == 1.0


def test_a_code_that_the_box_does_not_bear_out_falls_back_to_the_box():
    from euterpes.adapters.pdf_glyphs import Encoding, _glyph

    boxes = {"noteheads.s2": (0.0, 0.0, 0.35, 0.3), "flags.u3": (0.0, 0.0, 1.0, 3.0)}
    encoding = Encoding({7: "flags.u3"}, frozenset())
    assert _glyph(_coded(7, 4.9), boxes, encoding).name == "noteheads.s2"


def test_the_encoding_of_a_cff_font_is_its_names_and_the_glyphs_no_code_names():
    from types import SimpleNamespace

    from euterpes.adapters.pdf_glyphs import _own_encoding

    table = [".notdef", "rests.2", "clefs.G", ".notdef"]
    top = SimpleNamespace(Encoding=table)
    encoding = _own_encoding(top, {"rests.2", "clefs.G", "noteheads.s2"})
    assert encoding.names == {1: "rests.2", 2: "clefs.G"}
    assert encoding.left_out == frozenset({"noteheads.s2"})
    assert _own_encoding(SimpleNamespace(Encoding="StandardEncoding"), {"a"}).left_out == {"a"}


def _placed(path):
    """The signs of a file's first page where they stand, its size and how many strokes it has."""
    page = read_pages(path)[0]
    glyphs = sorted((g.name, round(g.x, 1), round(g.y, 1), g.sure) for g in page.glyphs)
    return glyphs, (round(page.width), round(page.height)), len(page.strokes)


@pytest.mark.parametrize("rotation", [90, 180, 270])
def test_a_page_that_is_shown_on_its_side_is_read_the_way_round_its_words_stand(tmp_path, rotation):
    """/Rotate alone turns the page: a reader's own turn of it, saved with the file."""
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(str(FIXTURES / "glyphs.pdf"))
    document[0].set_rotation(rotation)
    turned = tmp_path / "turned.pdf"
    document.save(str(turned))
    document.close()
    assert _placed(turned) == _placed(FIXTURES / "glyphs.pdf")


@pytest.mark.parametrize("turned_back", [True, False])
@pytest.mark.parametrize("quarters", [1, 2, 3])
def test_a_page_whose_music_is_set_sideways_is_read_as_upright(tmp_path, quarters, turned_back):
    """A piece printed across the sheet (LilyPond's landscape), that /Rotate may turn back."""
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(str(FIXTURES / "glyphs.pdf"))
    page = document[0]
    width, height = page.get_size()
    turn = {
        1: (0, 1, -1, 0, height, 0),
        2: (-1, 0, 0, -1, width, height),
        3: (0, -1, 1, 0, 0, width),
    }[quarters]
    for item in page.get_objects():
        item.transform(pdfium.PdfMatrix(*turn))
    page.set_mediabox(0, 0, *((width, height) if quarters == 2 else (height, width)))
    page.set_rotation(90 * quarters if turned_back else 0)
    page.gen_content()
    turned = tmp_path / "turned.pdf"
    document.save(str(turned))
    document.close()
    assert _placed(turned) == _placed(FIXTURES / "glyphs.pdf")


def _near(found, expected):
    """Whether two pages show the same signs, letters and lines in the same places."""
    assert Counter(g.name for g in found.glyphs) == Counter(g.name for g in expected.glyphs)
    assert all(glyph.sure == 1.0 for glyph in found.glyphs)
    for mine, theirs in zip(found.glyphs, expected.glyphs, strict=True):
        assert (mine.x, mine.y, mine.size) == pytest.approx(
            (theirs.x, theirs.y, theirs.size), abs=0.03
        )
    assert [(w.text, round(w.size, 1)) for w in found.words] == [
        (w.text, round(w.size, 1)) for w in expected.words
    ]
    assert len(found.strokes) == len(expected.strokes)
    for mine, theirs in zip(found.strokes, expected.strokes, strict=True):
        assert (mine.box.left, mine.box.top, mine.width) == pytest.approx(
            (theirs.box.left, theirs.box.top, theirs.width), abs=0.03
        )


@pytest.mark.parametrize("scale", [1.0, 0.5])
def test_music_that_a_page_shows_as_a_drawing_of_its_own_is_read(tmp_path, scale):
    """A book made with lilypond-book sets each line of music into its page as a drawing."""
    import pypdfium2 as pdfium

    source = pdfium.PdfDocument(str(FIXTURES / "piano.pdf"))
    width, height = source[0].get_size()
    book = pdfium.PdfDocument.new()
    drawing = source.page_as_xobject(0, book).as_pageobject()
    drawing.set_matrix(pdfium.PdfMatrix(scale, 0, 0, scale, 0, height * (1 - scale)))
    page = book.new_page(width, height)
    page.insert_obj(drawing)
    page.gen_content()
    path = tmp_path / "book.pdf"
    book.save(str(path))
    book.close()
    source.close()

    whole = read_pages(FIXTURES / "piano.pdf")[0]
    glyphs = tuple(
        replace(g, x=g.x * scale, y=g.y * scale, size=g.size * scale) for g in whole.glyphs
    )
    words = tuple(replace(word, size=word.size * scale) for word in whole.words)
    strokes = tuple(
        replace(s, points=tuple((x * scale, y * scale) for x, y in s.points), width=s.width * scale)
        for s in whole.strokes
    )
    _near(read_pages(path)[0], replace(whole, glyphs=glyphs, words=words, strokes=strokes))


def test_a_cropped_page_is_measured_from_the_corner_that_is_shown(tmp_path):
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(str(FIXTURES / "piano.pdf"))
    width, height = document[0].get_size()
    document[0].set_cropbox(20, 30, width - 10, height - 5)
    cropped = tmp_path / "cropped.pdf"
    document.save(str(cropped))
    document.close()
    whole, shown = read_pages(FIXTURES / "piano.pdf")[0], read_pages(cropped)[0]
    assert (shown.width, shown.height) == pytest.approx(((width - 30) * MM, (height - 35) * MM))
    for mine, theirs in zip(shown.glyphs, whole.glyphs, strict=True):
        assert (mine.x, mine.y) == pytest.approx((theirs.x - 20 * MM, theirs.y - 5 * MM), abs=0.01)
    assert shown.strokes[0].box.left == pytest.approx(whole.strokes[0].box.left - 20 * MM, abs=0.01)


def _two_lines(path, first, second):
    """A PDF of two lines of text."""
    return _drawn(path, f"BT /F1 12 Tf 72 700 Td ({first}) Tj 0 -14 Td ({second}) Tj ET")


def _drawn(path, commands):
    """A PDF of one page, written out by hand."""
    drawn = commands.encode("ascii")
    parts = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(drawn), drawn),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    body, places = b"%PDF-1.4\n", []
    for number, part in enumerate(parts, 1):
        places.append(len(body))
        body += b"%d 0 obj\n%s\nendobj\n" % (number, part)
    table = b"".join(b"%010d 00000 n \n" % place for place in places)
    end = b"xref\n0 6\n0000000000 65535 f \n%strailer\n<< /Size 6 /Root 1 0 R >>\n" % table
    path.write_bytes(body + end + b"startxref\n%d\n%%%%EOF\n" % len(body))
    return path


def _disc(x, y, r, grey):
    """What fills a round patch in one grey: 0 is black and 1 white."""
    k = 0.5523 * r
    return (
        f"{grey} g {x + r} {y} m {x + r} {y + k} {x + k} {y + r} {x} {y + r} c "
        f"{x - k} {y + r} {x - r} {y + k} {x - r} {y} c {x - r} {y - k} {x - k} {y - r} "
        f"{x} {y - r} c {x + k} {y - r} {x + r} {y - k} {x + r} {y} c f\n"
    )


def test_a_white_disc_on_a_black_one_makes_a_ring_of_it(tmp_path):
    discs = [(100, 700, 3, 0), (100, 700, 2.4, 1), (120, 700, 3, 0), (150, 700, 2.4, 1)]
    page = read_pages(_drawn(tmp_path / "discs.pdf", "".join(_disc(*each) for each in discs)))[0]
    assert [stroke.filled for stroke in page.strokes] == [False, True]
    small = [(100, 700, 3, 0), (100, 700, 1, 1)]
    page = read_pages(_drawn(tmp_path / "small.pdf", "".join(_disc(*each) for each in small)))[0]
    assert [stroke.filled for stroke in page.strokes] == [True]


def test_white_letters_are_not_seen_unless_they_stand_on_something(tmp_path):
    def said(grey, x):
        return f"BT {grey} g /F1 12 Tf {x} 700 Td (Word) Tj ET\n"

    drawn = said(0, 100) + said(1, 150) + _disc(212, 704, 20, 0) + said(1, 200)
    page = read_pages(_drawn(tmp_path / "white.pdf", drawn))[0]
    assert [round(word.box.left / 25.4 * 72, -1) for word in page.words] == [100, 200]


def test_a_hyphen_at_the_end_of_a_line_is_a_hyphen(tmp_path):
    (page,) = read_pages(_two_lines(tmp_path / "lines.pdf", "hal-", "lelujah"))
    assert [word.text for word in page.words] == ["hal-", "lelujah"]


def _character(letter, left, right, font="C059-Roman", size=10.0, low=0.0, high=5.0, white=None):
    """A character on a line of text, its left and right edges in points.

    ``white`` is how much its font leaves blank on each side of it, None if that is not known.
    """
    from types import SimpleNamespace

    from euterpes.adapters.pdf_glyphs import MM
    from euterpes.core.reading.page import Box

    return SimpleNamespace(
        letter=letter,
        font=font,
        size=size,
        origin_x=(left - (white or 0.0)) * MM,
        origin_y=50.0,
        end_x=None if white is None else (right + white) * MM,
        pt_origin=(left, 500.0),
        pt_box=(left, right, 500.0 + low, 500.0 + high),
        box=Box(left * MM, 48.0, right * MM, 50.0),
    )


def _texts(*characters):
    from euterpes.adapters.pdf_glyphs import _words

    return [(word.text, word.font) for word in _words(list(characters))]


@pytest.mark.parametrize(
    ("font", "bold", "italic"),
    [
        ("C059-Roman", False, False),
        ("C059-BdIta", True, True),
        ("TeXGyreSchola-BoldItalic", True, True),
        ("MinionPro-It", False, True),
        ("Georgia-0-700", True, False),
        ("Georgia-1-400", False, True),
        ("Bodoni-Book", False, False),
    ],
)
def test_the_name_of_a_font_tells_a_bold_and_a_slanted_face(font, bold, italic):
    from euterpes.adapters.pdf_glyphs import _face

    assert _face(font) == (bold, italic)


def _spaced(text, *gaps):
    """The letters of a text, each 5 points wide and so far from the one before it."""
    found, left = [], 5.0
    for letter, gap in zip(text, (0.0, *gaps), strict=True):
        found.append(_character(letter, left + gap, left + gap + 5))
        left += gap + 5
    return found


def test_syllables_set_near_one_another_are_words_though_no_blank_parts_them():
    size = _character("a", 0, 5).size
    near, wide = 0.05 * size, 0.25 * size
    said = _spaced("low,the", near, near, near, wide, near, near)
    assert [text for text, _font in _texts(*said)] == ["low,", "the"]
    year = _spaced("No.11", near, near, wide, wide)
    assert [text for text, _font in _texts(*year)] == ["No.11"]
    title = _spaced("AIR", wide, wide)  # spaced out, all of it
    assert [text for text, _font in _texts(*title)] == ["AIR"]


def test_a_font_with_white_at_the_sides_of_its_letters_does_not_break_its_words():
    """``Fir`` in DejaVu Sans, whose *i* and *r* are as far apart as two syllables may be."""
    word = [_character("F", 5, 10, white=0.1), _character("i", 10.6, 11.6, white=0.9)]
    word.append(_character("r", 13.4, 16, white=0.9))
    assert [text for text, _font in _texts(*word)] == ["Fir"]
    word[-1] = _character("r", 13.4, 16, white=0.2)
    assert [text for text, _font in _texts(*word)] == ["Fi", "r"]
    typed = [_character("I", 5, 10, white=0.5), _character(".", 13.2, 14.2, white=2.5)]
    assert [text for text, _font in _texts(*typed)] == ["I."]  # as a typewriter's


def test_a_letter_borrowed_from_another_font_is_part_of_its_word():
    """LilyPond takes a sign its font lacks from another, as the tie under two sung vowels."""
    tie = _character("\u203f", 9, 17, "FreeSerif", low=-2.0, high=0.0)
    word = [_character("o", 5, 10), tie, _character("e", 16, 21)]
    assert _texts(*word) == [("o\u203fe", "C059-Roman")]
    italic = _character("p", 28, 33, "C059-Italic")
    assert _texts(*word, italic) == [("o\u203fe", "C059-Roman"), ("p", "C059-Italic")]


def test_a_narrow_character_with_no_letter_high_over_the_line_is_an_apostrophe():
    unnamed = {"font": "", "size": 1.0}
    high = _character("\0", 11, 12, low=4.5, high=7.1, **unnamed)
    assert _texts(_character("m", 5, 10), high, _character("e", 13, 18)) == [("m'e", "C059-Roman")]
    low = _character("\0", 11, 12, low=-1.0, high=1.5, **unnamed)
    assert _texts(_character("m", 5, 10), low, _character("e", 13, 18)) == [
        ("m", "C059-Roman"),
        ("e", "C059-Roman"),
    ]


def test_a_head_drawn_with_no_point_at_its_utmost_has_the_box_of_its_ink():
    """PDFium gives the box of the outline's control points, as wide as 0.4 and not 0.33."""
    from euterpes.adapters.pdf_glyphs import Encoding, _glyph

    boxes = {"noteheads.s2": (-0.035, 0.0, 0.365, 0.3)}
    letter = _coded(62, 0.4 * 14.0)
    letter.pt_box = (letter.pt_origin[0] - 0.035 * letter.size, *letter.pt_box[1:])
    width, height = letter.pt_box[1] - letter.pt_box[0], letter.pt_box[3] - letter.pt_box[2]
    plain = _glyph(letter, boxes, Encoding({62: "noteheads.s2"}, frozenset()))
    ink = {"noteheads.s2": (0.0, 0.0, 0.33, 0.3)}
    letter.box = type(letter.box)(10.0, 20.0, 10.0 + width * MM, 20.0 + height * MM)
    head = _glyph(letter, boxes, Encoding({62: "noteheads.s2"}, frozenset(), ink))
    assert plain.name == head.name == "noteheads.s2"
    assert head.box.left == pytest.approx(10.0 + 0.035 * letter.size * MM)
    assert letter.box.width - head.box.width == pytest.approx(0.07 * letter.size * MM)


def test_a_font_of_digits_as_tall_as_its_size_is_the_old_one_of_time_signatures():
    from euterpes.adapters.pdf_glyphs import Encoding, _is_music

    old, text, new = ({"four": (0.0, 0.0, 0.8 * h, h)} for h in (1.0, 0.67, 0.5))
    assert [_is_music({"four"}, "Fc", boxes) for boxes in (old, text, new)] == [True, False, True]
    assert [Encoding({}, frozenset(), boxes).scale for boxes in (old, new)] == [2.0, 1.0]


def test_a_nameless_font_whose_codes_begin_at_nought_tells_no_letters():
    from euterpes.adapters.pdf_glyphs import _numbered

    def char(font, code):
        letter = _coded(code, 4.9)
        letter.font = font
        return letter

    assert _numbered([char("", 0), char("", 1), None])
    assert not _numbered([char("", 0), char("C059-Roman", 1), char("", ord("a"))])


def test_a_page_of_the_cairo_output_is_read_as_that_of_the_postscript_one():
    """Its font numbers the glyphs and leaves out their names; the pen's corners are arcs."""
    numbered, named = (read_pages(FIXTURES / f"{name}.pdf")[0] for name in ("cairo", "marks"))

    signs = [
        sorted(
            (glyph.name.removeprefix("fattened."), round(glyph.x), round(glyph.y), glyph)
            for glyph in page.glyphs
            if not glyph.name.startswith("brace")
        )
        for page in (numbered, named)
    ]
    for (name, *_, glyph), (other, *_, same) in zip(*signs, strict=True):
        assert name == other
        assert (glyph.x, glyph.y) == pytest.approx((same.x, same.y), abs=0.02)
    assert sum(glyph.name.startswith("brace") for glyph in numbered.glyphs) == 1
    assert {stroke.shape for stroke in numbered.strokes} == {"line", "polygon"}
    assert read_score([numbered])[1] == ()
    notes = [
        [(e.onset, e.length, [n.pitch for n in e.notes]) for e in score.events()]
        for score in (read_musicxml(read_score([page])[0]) for page in (numbered, named))
    ]
    assert notes[0] == notes[1]

"""Importing files of every kind as LilyPond text."""

import io
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from euterpes.core.importers.scanned import PageLine
from euterpes.core.lilypond import parse
from euterpes.core.midifile import write_midi
from euterpes.core.playback import PlayedNote
from euterpes.core.ports import Watch
from euterpes.services.importing import (
    FileKind,
    Importer,
    ImportFailedError,
    NoEngineError,
    bar_list,
    kind_of,
    piece_names,
)

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "musicxml" / "minuet.musicxml"


def notes_of(text):
    return [note.pitch.midi for event in parse(text).score.events() for note in event.notes]


def test_files_are_known_by_their_suffix():
    assert kind_of(Path("a.MXL")) is FileKind.MUSICXML
    assert kind_of(Path("a.mid")) is FileKind.MIDI
    assert kind_of(Path("a.lytex")) is FileKind.TEX
    assert kind_of(Path("a.jpeg")) is FileKind.SCAN
    assert kind_of(Path("a.doc")) is None


def test_musicxml_becomes_lilypond(tmp_path):
    imported = Importer().read(FIXTURE)
    assert imported.name == "minuet"
    (text,) = imported.texts
    assert "\\score" in text and notes_of(text)


def test_midi_becomes_lilypond(tmp_path):
    target = tmp_path / "tune.mid"
    buffer = io.BytesIO()
    write_midi(
        [PlayedNote(0.0, 0.5, 60, 80, 0, 0, 0), PlayedNote(0.5, 1.0, 64, 80, 0, 0, 1)], buffer
    )
    target.write_bytes(buffer.getvalue())
    (text,) = Importer().read(target).texts
    assert notes_of(text) == [60, 64]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1252"])
def test_accented_letters_of_an_abc_file_survive_the_encoding_it_was_written_in(tmp_path, encoding):
    tune = tmp_path / "tune.abc"
    tune.write_text("X:1\nT:Canción\nK:C\nCDE|\n", encoding=encoding)
    assert "Canción" in Importer().read(tune).texts[0]


def test_a_damaged_compressed_score_is_said_to_be_unreadable(tmp_path):
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("score.xml", "<score-partwise/>" * 200)
    data = bytearray(packed.getvalue())
    start = data.index(b"score.xml") + len("score.xml")
    data[start : start + 8] = b"\xff" * 8  # the compressed bytes no longer unpack
    damaged = tmp_path / "damaged.mxl"
    damaged.write_bytes(bytes(data))
    with pytest.raises(ImportFailedError):
        Importer().read(damaged)


def test_abc_and_mei_become_lilypond_and_mei_is_known_inside_an_xml_file(tmp_path):
    assert kind_of(Path("tune.ABC")) is FileKind.ABC
    assert kind_of(Path("edition.mei")) is FileKind.MEI
    book = tmp_path / "book.abc"
    book.write_text("X:1\nT:One\nK:C\nCDE|\n\nX:2\nT:Two\nK:C\nGAB|\n", encoding="utf-8")
    texts = Importer().read(book).texts
    assert [notes_of(text) for text in texts] == [[60, 62, 64], [67, 69, 71]]
    edition = tmp_path / "edition.xml"
    edition.write_text(
        '<mei xmlns="http://www.music-encoding.org/ns/mei"><music><body><mdiv><score>'
        '<scoreDef><staffGrp><staffDef n="1" lines="5"/></staffGrp></scoreDef>'
        '<section><measure n="1"><staff n="1"><layer n="1">'
        '<note pname="c" oct="4" dur="1"/></layer></staff></measure></section>'
        "</score></mdiv></body></music></mei>",
        encoding="utf-8",
    )
    (text,) = Importer().read(edition).texts
    assert notes_of(text) == [60]


def test_every_fragment_of_a_latex_document_is_offered(tmp_path):
    target = tmp_path / "book.tex"
    target.write_text(
        r"""\begin{lilypond}
{ c'4 d' }
\end{lilypond}
text \lilypond{ e'2 }""",
        encoding="utf-8",
    )
    texts = Importer().read(target).texts
    assert len(texts) == 2
    assert all(text.startswith('\\version "2.26.0"') for text in texts)
    assert notes_of(texts[1]) == [64]


def test_a_latex_document_without_music_is_refused(tmp_path):
    target = tmp_path / "plain.tex"
    target.write_text("no music", encoding="utf-8")
    with pytest.raises(ImportFailedError, match="no LilyPond"):
        Importer().read(target)


def test_broken_files_and_unknown_kinds_are_refused(tmp_path):
    broken = tmp_path / "broken.mid"
    broken.write_bytes(b"nonsense")
    with pytest.raises(ImportFailedError):
        Importer().read(broken)
    with pytest.raises(ImportFailedError, match="not a file that can be imported"):
        Importer().read(tmp_path / "notes.doc")


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("rests.abc", "X:1\nK:C\nZ99999999|\n"),
        (
            "beams.mei",
            '<mei xmlns="http://www.music-encoding.org/ns/mei"><music><body><mdiv><score>'
            '<scoreDef><staffGrp><staffDef n="1" lines="5"/></staffGrp></scoreDef>'
            '<section><measure n="1"><staff n="1"><layer n="1">'
            + "<beam>" * 1200
            + '<note pname="c" oct="4" dur="8"/>'
            + "</beam>" * 1200
            + "</layer></staff></measure></section></score></mdiv></body></music></mei>",
        ),
        (
            "laughs.musicxml",
            '<?xml version="1.0"?><!DOCTYPE score-partwise [<!ENTITY a "aaaa">]>'
            "<score-partwise><work><work-title>&a;</work-title></work></score-partwise>",
        ),
    ],
)
def test_a_file_built_oddly_or_to_do_harm_gives_the_ordinary_error(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ImportFailedError):
        Importer().read(path)


def test_an_abc_tuplet_in_the_time_of_no_notes_is_read_as_plain_notes(tmp_path):
    path = tmp_path / "tuplet.abc"
    path.write_text("X:1\nK:C\n(3:0CDE|\n", encoding="utf-8")
    (text,) = Importer().read(path).texts
    assert notes_of(text) == [60, 62, 64]


@pytest.mark.parametrize("trip", [ZeroDivisionError, RecursionError, OverflowError])
def test_a_reader_tripping_over_a_file_gives_the_ordinary_error(tmp_path, monkeypatch, trip):
    def read_abc(_text):
        raise trip("a reader tripped")

    monkeypatch.setattr("euterpes.services.importing.read_abc", read_abc)
    path = tmp_path / "odd.abc"
    path.write_text("X:1\nK:C\nC|\n", encoding="utf-8")
    with pytest.raises(ImportFailedError, match=r"odd\.abc could not be read"):
        Importer().read(path)


class FakeEngine:
    name = "Fake"

    def __init__(self, installed=True, fail=False, source=None):
        self.installed, self.fail, self.folders = installed, fail, []
        self.source = source

    def available(self):
        return self.installed

    def recognise(self, page, out_dir, watch=None):
        self.folders.append(out_dir)
        if watch is not None:
            watch.reached(0.5)
        if self.fail:
            raise RuntimeError("smudged")
        target = out_dir / "page.mxl"
        with zipfile.ZipFile(target, "w") as archive:
            archive.writestr(
                "META-INF/container.xml",
                '<container><rootfiles><rootfile full-path="score.xml"/></rootfiles></container>',
            )
            if self.source is None:
                archive.write(FIXTURE, "score.xml")
            else:
                archive.writestr("score.xml", self.source)
        return target


class FakePdfs:
    """A PDF's text, as the page reader gives it: the lines of the page's head."""

    def __init__(self, lines):
        self.lines_found = lines

    def attach(self, path, source):
        raise AssertionError("nothing is attached when reading")

    def attached(self, path):
        return None

    def lines(self, path):
        return self.lines_found


def test_the_pages_own_titles_go_to_the_first_score_of_a_book_and_its_heads_stay(tmp_path):
    note = (
        "<note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration>"
        "<type>whole</type></note>"
    )
    mark = (
        "<direction placement='above'><direction-type><other-direction>euterpes-piece"
        "</other-direction></direction-type><direction-type>"
        "<words font-weight='bold' justify='center'>N. 2.</words></direction-type></direction>"
    )
    source = (
        "<score-partwise><part-list/><part id='P1'>"
        f"<measure number='1'><attributes><divisions>1</divisions></attributes>{note}</measure>"
        f"<measure number='2'>{mark}{note}</measure></part></score-partwise>"
    )
    page = tmp_path / "page.pdf"
    page.write_bytes(b"%PDF")
    pdfs = FakePdfs([PageLine("Studies", 20.0, 0.4, 0.6, 0.1)])
    text = str(Importer(FakeEngine(source=source), pdfs).read(page).texts[0])
    assert text.count("\\score {") == 2 and text.count("Studies") == 1
    assert text.index("\\score {") < text.index('\\fill-line { \\bold "N. 2." }')


def test_a_scanned_page_is_read_by_the_engine_and_its_files_are_removed(tmp_path):
    page = tmp_path / "page.png"
    page.write_bytes(b"\x89PNG")
    engine = FakeEngine()
    heard = []
    imported = Importer(engine).read(page, Watch(heard.append))
    assert heard == [0.5]
    assert notes_of(imported.texts[0])
    assert engine.folders and not engine.folders[0].exists()


def test_a_scan_needs_an_installed_engine(tmp_path):
    page = tmp_path / "page.pdf"
    page.write_bytes(b"%PDF")
    with pytest.raises(NoEngineError):
        Importer().read(page)
    with pytest.raises(NoEngineError):
        Importer(FakeEngine(installed=False)).read(page)


def test_an_engine_failure_is_reported(tmp_path):
    page = tmp_path / "page.png"
    page.write_bytes(b"\x89PNG")
    with pytest.raises(ImportFailedError, match=r"Fake could not read page\.png: smudged"):
        Importer(FakeEngine(fail=True)).read(page)


PAGES = Path(__file__).resolve().parents[1] / "fixtures" / "pdf"


class FakeSymbols:
    """The signs of a PDF's pages: those of fixture pages, or what the test says."""

    def __init__(self, *names, error=None, pages=None):
        from euterpes.core.reading.page import from_json

        self.error = error
        self.shown = (
            pages
            if pages is not None
            else [
                from_json((PAGES / f"{name}.page.json").read_text(encoding="utf-8"))
                for name in names
            ]
        )

    def pages(self, path):
        if self.error is not None:
            raise self.error
        return self.shown


def _pdf(tmp_path):
    page = tmp_path / "x.pdf"
    page.write_bytes(b"%PDF")
    return page


def test_a_pdf_that_holds_its_signs_is_read_from_them_without_an_engine(tmp_path):
    imported = Importer(symbols=FakeSymbols("glyphs")).read(_pdf(tmp_path))
    score = parse(imported.texts[0]).score
    assert len(score.bars) == 4
    assert sum(len(event.notes) for event in score.events()) == 7


def test_the_parts_that_a_pdf_prints_one_after_another_are_pieces_with_names(tmp_path):
    """The flute's pages, then the second flute's, each with the title over the first."""
    first = FakeSymbols("song").shown[0]
    title = max(first.words, key=lambda word: word.size)
    pages = []
    for number, name in enumerate(("Flute 1", "Flute 2")):
        words = [w for w in first.words if w.box.top >= title.box.top]
        at = replace(title.box, left=20.0, right=35.0, top=title.box.top - 8)
        at = replace(at, bottom=at.top + 3)
        words.append(replace(title, text=name, box=at, size=11.0, bold=False))
        pages.append(replace(first, number=number, words=tuple(words)))
    imported = Importer(symbols=FakeSymbols(pages=pages)).read(_pdf(tmp_path))
    assert len(imported.texts) == 2
    assert piece_names(imported.texts) == [f"{title.text} – Flute {n}" for n in (1, 2)]
    alone = Importer(symbols=FakeSymbols(pages=pages[:1])).read(_pdf(tmp_path))
    assert alone.texts == imported.texts[:1]


def test_a_scanned_pdf_goes_to_the_engine(tmp_path):
    from euterpes.core.reading.page import Page

    engine = FakeEngine()
    scan = FakeSymbols(pages=[Page(0, 210, 297, pictures=1)])
    Importer(engine, symbols=scan).read(_pdf(tmp_path))
    assert engine.folders


@pytest.mark.parametrize(
    "error", [ValueError("no music"), TypeError("a rule slipped"), KeyError(3)]
)
def test_signs_that_cannot_be_read_fall_back_to_the_engine(tmp_path, monkeypatch, error):
    def refuse(_pages):
        raise error

    monkeypatch.setattr("euterpes.core.reading.build.read_score", refuse)
    engine = FakeEngine()
    Importer(engine, symbols=FakeSymbols("glyphs")).read(_pdf(tmp_path))
    assert engine.folders


@pytest.mark.parametrize("error", [RuntimeError("broken"), AssertionError("an odd font")])
def test_a_symbols_reader_that_fails_falls_back_to_the_engine(tmp_path, error):
    engine = FakeEngine()
    Importer(engine, symbols=FakeSymbols(error=error)).read(_pdf(tmp_path))
    assert engine.folders


def test_a_picture_file_never_asks_for_signs(tmp_path):
    picture = tmp_path / "x.png"
    picture.write_bytes(b"\x89PNG")
    engine = FakeEngine()
    Importer(engine, symbols=FakeSymbols(error=AssertionError("asked"))).read(picture)
    assert engine.folders


def test_a_scan_names_the_pages_read_without_one_of_their_parts(tmp_path):
    class Breaking(FakeEngine):
        def recognise(self, page, out_dir, watch=None):
            watch.left_out += [(3, "hairpins not read: no lines"), (3, "words not read: refused")]
            watch.left_out.append((5, "ties not written: list index out of range"))
            return super().recognise(page, out_dir, watch)

    picture = tmp_path / "x.png"
    picture.write_bytes(b"\x89PNG")
    assert Importer(FakeEngine()).read(picture).partly == ()
    read = Importer(Breaking()).read(picture)
    assert read.left_out[0] == (3, "hairpins not read: no lines")
    assert read.partly == (3, 5)


def test_a_scan_names_the_bars_to_compare_with_the_page(tmp_path):
    picture = tmp_path / "x.png"
    picture.write_bytes(b"\x89PNG")
    assert Importer(FakeEngine()).read(picture).doubtful == ()
    note = "<note><pitch><step>C</step><octave>4</octave></pitch><duration>{0}</duration></note>"
    time = "<time><beats>2</beats><beat-type>4</beat-type></time>"
    first = f"<attributes><divisions>1</divisions>{time}</attributes>" + note.format(2)
    holed = note.format(1) + "<forward><duration>1</duration></forward>"
    measures = "".join(
        f'<measure number="{number}">{content}</measure>'
        for number, content in enumerate((first, holed, note.format(2)), start=1)
    )
    source = (
        '<score-partwise><part-list><score-part id="P0"/></part-list>'
        f'<part id="P0">{measures}</part></score-partwise>'
    )
    assert Importer(FakeEngine(source=source)).read(picture).doubtful == (2,)


def test_a_long_list_of_bars_is_cut():
    assert bar_list((3,)) == "3"
    assert bar_list(tuple(range(1, 13))).endswith("11, 12")
    assert bar_list(tuple(range(1, 40))).endswith("11, 12, …")


def test_a_score_whose_music_is_in_an_included_file_is_read_with_it(tmp_path):
    (tmp_path / "notes.ily").write_text("melody = { c'4 d' }\n", encoding="utf-8")
    path = tmp_path / "piece.ly"
    path.write_text('\\include "notes.ily"\n{ \\melody }\n', encoding="utf-8")
    [text] = Importer().read(path).texts
    assert text == "melody = { c'4 d' }\n\n\n{ \\melody }\n"

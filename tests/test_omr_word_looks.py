"""How the words between the staves of a scan are printed and where, from the page to the file."""

import re
from dataclasses import replace
from xml.etree import ElementTree

import pytest

pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes import omr_worker
from euterpes.core.importers import read_musicxml, write_score
from euterpes.omr_word_looks import word_look
from tests.scanned_page import HEIGHT, SIZE, SPACE, WIDTH, ScannedPage


def _look(page, note=1000.0, dpi=300.0):
    layout = page.layout(dpi)
    return word_look(page.picture, page.lines[0], note, layout.lines[0][0], layout)


def test_words_are_told_by_where_their_ink_stands_and_how_large_it_is():
    page = ScannedPage().word("Hall", 760, left=1040)
    said = _look(page)
    assert float(said["relative-x"]) == pytest.approx(20.0, abs=0.6), "two spaces to the right"
    assert float(said["default-y"]) == pytest.approx(-80.0, abs=0.6), "eight under its top line"
    assert float(said["font-size"]) == pytest.approx(SIZE * 72 / 300, abs=0.05)
    assert "font-style" not in said


def test_words_over_the_staff_stand_so_far_over_its_top_line():
    said = _look(ScannedPage().word("Hall", 540, left=980))
    assert float(said["default-y"]) == pytest.approx(30.0, abs=0.6)
    assert float(said["relative-x"]) == pytest.approx(-10.0, abs=0.6)


def test_a_page_of_no_known_size_has_words_of_none():
    assert "font-size" not in _look(ScannedPage().word("Hall", 760, left=1000), dpi=None)


def test_words_on_two_lines_or_with_no_ink_say_nothing():
    page = ScannedPage().word("Hall", 760, left=1000)
    page.lines[0] = replace(page.lines[0], text="Ha\nll")
    assert _look(page) == {}
    blank = ScannedPage().word("Hall", 760, left=1000)
    blank.picture[:] = 255
    assert _look(blank) == {}


SCORE = """<score-partwise><part-list><score-part id="P1"/></part-list><part id="P1">
<measure number="1"><attributes><divisions>1</divisions><time><beats>4</beats>
<beat-type>4</beat-type></time></attributes>
<note><!--AT--><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration>
<type>whole</type></note></measure></part></score-partwise>"""


def _written(tmp_path, page, x=1000.0):
    """The words of a page written into its score: a whole note with its middle at ``x``."""
    file = tmp_path / "page.musicxml"
    file.write_text(SCORE.replace("AT", f"imgpos: {x}, 640.0"))
    parser = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    score = ElementTree.parse(file, parser).getroot()
    layout = page.layout()
    found = omr_worker.PageFound(
        lines=layout.lines,
        space=SPACE,
        beams=(SPACE, page.picture),
        size=(WIDTH, HEIGHT),
        dpi=300.0,
        page=1,
    )
    assert omr_worker._notes_seen(score), "the note is seen where homr says it is"
    staves = [staff for line in layout.lines for staff in line]
    omr_worker._write_between(score, (page.lines, staves), found)
    return score


def test_each_word_of_a_page_is_written_as_it_is_printed(tmp_path):
    score = _written(tmp_path, ScannedPage().word("Hall", 760, left=1040))
    (words,) = score.iter("words")
    assert words.text == "Hall"
    # The left of a whole note is a space from its middle.
    assert float(words.get("relative-x")) == pytest.approx(30.0, abs=0.6)
    assert float(words.get("default-y")) == pytest.approx(-80.0, abs=0.6)
    assert words.get("font-size")


def test_a_page_without_its_picture_has_its_words_plain(tmp_path):
    page = ScannedPage().word("Hall", 760, left=1040)
    file = tmp_path / "page.musicxml"
    file.write_text(SCORE.replace("AT", "imgpos: 1000.0, 640.0"))
    parser = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    score = ElementTree.parse(file, parser).getroot()
    staves = [staff for line in page.layout().lines for staff in line]
    omr_worker._write_between(score, (page.lines, staves), omr_worker.PageFound())
    (words,) = score.iter("words")
    assert (words.text, words.attrib) == ("Hall", {})


def test_a_metronome_mark_with_a_stop_after_it_is_a_tempo():
    """*Sehr langsam. ♩ = 63.*, as Schubert's songs are printed."""
    direction = (
        "<direction><direction-type><words>Sehr langsam. ♩ = 63.</words></direction-type>"
        "</direction><note>"
    )
    xml = SCORE.replace("<note>", direction)
    text = write_score(read_musicxml(xml.encode(), fit_bars=True))
    assert re.search(r'\\tempo "Sehr langsam\." 4 = 63', text)


def _headed(page, header, x=1000.0, **fields):
    """The words over the first note of a page's score, once its header is written there."""
    parser = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    score = ElementTree.fromstring(SCORE.replace("AT", f"imgpos: {x}, 640.0"), parser)
    layout = page.layout()
    found = omr_worker.PageFound(
        header=header,
        lines=layout.lines,
        space=SPACE,
        beams=(SPACE, page.picture),
        size=(WIDTH, HEIGHT),
        dpi=300.0,
        signs=page.lines,
    )
    omr_worker._write_header(score, header, replace(found, **fields))
    return {words.text: words.attrib for words in score.iter("words")}


def test_the_tempo_over_the_first_note_is_written_as_it_is_printed():
    page = ScannedPage().word("Hill", 500, left=900).word("Hall", 540, left=1040)
    said = _headed(page, omr_worker.Header(instruction="Hall"))["Hall"]
    assert float(said["relative-x"]) == pytest.approx(30.0, abs=0.6)
    assert float(said["default-y"]) == pytest.approx(30.0, abs=0.6), "from the page's first staff"
    assert said["font-size"]
    said = _headed(page, omr_worker.Header(instruction="Lento\nHill"))
    assert said["Lento"] == {}, "it was not read on the page"
    assert said["Hill"]


@pytest.mark.parametrize("lost", ["signs", "beams", "size", "lines"])
def test_a_page_not_looked_at_has_its_tempo_plain(lost):
    page = ScannedPage().word("Hall", 540, left=1040)
    assert _headed(page, omr_worker.Header(instruction="Hall"), **{lost: None}) == {"Hall": {}}


def test_a_tempo_mark_is_told_from_the_top_staff_of_its_line(tmp_path):
    """Its note may be on a lower one."""
    page = ScannedPage().word("Hall", 540, left=1040)
    layout = page.layout()
    line = [layout.lines[0][0], replace(layout.lines[0][0], top=800, bottom=880)]
    parser = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    heights = []
    for from_the_top in (True, False):
        score = ElementTree.fromstring(SCORE.replace("AT", "imgpos: 1000.0, 840.0"), parser)
        parser = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
        found = omr_worker.PageFound(
            lines=[line, *layout.lines[1:]],
            space=SPACE,
            beams=(SPACE, page.picture),
            size=(WIDTH, HEIGHT),
            dpi=300.0,
        )
        omr_worker._write_between(score, (page.lines, [line[1]]), found, from_the_top)
        (words,) = score.iter("words")
        heights.append(float(words.get("default-y")))
    assert heights == pytest.approx([30.0, 130.0], abs=0.6)

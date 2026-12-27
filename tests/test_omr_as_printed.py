"""What homr read is mended by the page before it is written, and kept whatever goes wrong."""

from __future__ import annotations

import io
import threading
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from euterpes import omr_worker
from euterpes.omr_rests import Rest
from euterpes.omr_words import Line, Staff
from euterpes.paths import resource_path

cv2 = pytest.importorskip("cv2")
numpy = pytest.importorskip("numpy")
vocabulary = pytest.importorskip("homr.transformer.vocabulary")
image = pytest.importorskip("PIL.Image")
drawing = pytest.importorskip("PIL.ImageDraw")

SPACE = 20
STAFF = Staff(20.0, 200.0, 1980.0, 280.0)
BARS, NOTES, STEP = 3, 12, 48
HEAD = 270
"""How far down the heads stand: in the lowest space."""


def _across(bar: int, note: int) -> int:
    return 100 + bar * (NOTES * STEP + 40) + note * STEP


def _page(folder: Path) -> str:
    """Three bars of twelve quavers, beamed in threes, no figure over any."""
    page = numpy.full((420, 2000), 255, numpy.uint8)
    for line in range(200, 281, SPACE):
        page[line : line + 2, 20:1980] = 0
    for bar in range(BARS):
        for note in range(NOTES):
            x = _across(bar, note)
            cv2.ellipse(page, (x, HEAD), (12, 9), -20, 0, 360, 0, -1)
            page[HEAD - 70 : HEAD, x + 9 : x + 12] = 0
            if note % 3 == 0:
                page[HEAD - 70 : HEAD - 60, x + 9 : x + 2 * STEP + 12] = 0
    file = folder / "page.png"
    cv2.imwrite(str(file), page)
    return str(file)


def _voice(trilled: int | None = None) -> list[Any]:
    """The page as homr reads it: plain quavers, each seen a little off, as many as printed."""
    voice = [vocabulary.EncodedSymbol("timeSignature/4")]
    for bar in range(BARS):
        for note in range(NOTES):
            symbol = vocabulary.EncodedSymbol("note_8", "F4", position="upper")
            symbol.image_coordinates = (_across(bar, note) + 8.0, HEAD - 4.0)
            if bar * NOTES + note == trilled:
                symbol.articulation = "trill"
            voice.append(symbol)
        voice.append(vocabulary.EncodedSymbol("barline"))
    return voice


def _mended(picture: str, voice: list[Any], **known: Any) -> tuple[list[Any], str]:
    found: omr_worker.Found = defaultdict(omr_worker.PageFound)
    for name, value in known.items():
        setattr(found[0], name, value)
    progress = io.StringIO()
    mend = omr_worker._mending({"page": 0}, found, [picture], progress)
    return mend([voice])[0], progress.getvalue()


def _notes(voice: list[Any]) -> list[Any]:
    return [symbol for symbol in voice if symbol.rhythm.startswith("note")]


def test_quavers_the_page_beams_in_threes_are_written_as_triplets_at_their_heads(tmp_path):
    mended, said = _mended(_page(tmp_path), _voice(), lines=[[STAFF]], space=float(SPACE))
    assert said == ""
    assert {note.rhythm for note in _notes(mended)} == {"note_12"}
    off = [
        note.image_coordinates[0] - _across(0, at) for at, note in enumerate(_notes(mended)[:12])
    ]
    assert max(map(abs, off)) <= 2


@pytest.mark.parametrize(("before", "timed"), [(None, 3), (Fraction(3, 2), 3), (Fraction(2), 0)])
def test_a_page_that_prints_no_metre_goes_on_in_that_of_the_page_before(tmp_path, before, timed):
    """Three bars of twelve quavers: with none before it, most of them tell."""
    known = {"lines": [[STAFF]], "space": float(SPACE), "figures": []}
    found = {0: omr_worker.PageFound(metre=before), 1: omr_worker.PageFound(**known)}
    pictures = ["not looked at", _page(tmp_path)]
    mend = omr_worker._mending({"page": 1}, found, pictures, io.StringIO())
    mend([_voice()[1:]])
    assert len(found[1].timed) == timed
    assert found[1].metre == before


def test_notes_and_rests_begin_where_they_are_printed_but_for_the_rest_of_a_bar(tmp_path):
    """homr read the second quaver and the rest of the whole bar as begun with the first."""
    picture = _page(tmp_path)
    page = cv2.imread(picture)
    page[222:234, _across(1, 5) - 14 : _across(1, 5) + 14] = 0
    x = _across(0, 1)
    page[211:290, x - 14 : x + 14] = 255
    for line in range(220, 281, SPACE):
        page[line : line + 2, x - 14 : x + 14] = 0
    cv2.ellipse(page, (x, HEAD - 20), (12, 9), -20, 0, 360, (0, 0, 0), -1)
    page[200 : HEAD - 20, x + 9 : x + 12] = 0
    cv2.imwrite(picture, page)
    voice, chord = _voice(), vocabulary.EncodedSymbol("chord")
    voice[2].pitch, voice[2].image_coordinates = "A4", (x + 8.0, HEAD - 24.0)
    rest = vocabulary.EncodedSymbol("rest_1", position="upper")
    rest.image_coordinates = (_across(1, 5) + 0.0, 228.0)
    voice[15:15] = [chord, rest]
    voice[2:2] = [chord]
    mended, _said = _mended(picture, voice, lines=[[STAFF]], space=float(SPACE))
    said = [symbol.rhythm.partition("_")[0] for symbol in mended]
    assert said[:14] == ["timeSignature/4", *["note"] * 12, "barline"]
    assert said[14:18] == ["note", "chord", "rest", "note"]


def test_a_line_goes_on_in_its_clef_where_the_page_prints_no_other(tmp_path):
    voice = _voice()
    for symbol in voice[:14]:
        symbol.pitch = "A2" if symbol.pitch == "F4" else symbol.pitch  # as in the bass clef
    for at, clef in ((14, "clef_G2"), (0, "clef_F4")):
        read = vocabulary.EncodedSymbol(clef, "_", position="upper")
        read.image_coordinates = (40.0 if at == 0 else _across(1, 0), 240.0)
        voice[at:at] = [vocabulary.EncodedSymbol("newline"), read] if at else [read]
    mended, _said = _mended(_page(tmp_path), voice, lines=[[STAFF]], space=float(SPACE))
    assert {note.pitch for note in _notes(mended)} == {"A2"}


def test_what_only_looks_like_a_digit_on_the_picture_is_left_out(tmp_path):
    """The reader of words takes a turn for a 2, and homr's small page hardly shows a wedge."""
    picture = _page(tmp_path)
    page = cv2.imread(picture)
    page[60:84, 200:260] = page[60:94, 400:423] = 0  # as wide as a turn, and as a digit is
    wedge = numpy.array([[600, 60], [612, 60], [606, 92]])
    cv2.fillPoly(page, [wedge], (0, 0, 0))
    cv2.imwrite(picture, page)
    read = [("2", 200, 260, 84), ("2", 400, 423, 94), ("1", 600, 613, 93)]
    digits = [Line(text, left, 60.0, right, bottom, 0.99) for text, left, right, bottom in read]
    found: omr_worker.Found = defaultdict(omr_worker.PageFound)
    found[0].lines, found[0].space = [[STAFF]], float(SPACE)
    found[0].fingerings = (digits, [STAFF])
    omr_worker._mending({"page": 0}, found, [picture], io.StringIO())([_voice()])
    assert found[0].fingerings == ([digits[1]], [STAFF])


def test_what_stands_in_a_dynamic_or_is_set_lighter_than_the_fingerings_is_none(tmp_path):
    picture = _page(tmp_path)
    page = cv2.imread(picture)
    digits = []
    for at, thick in enumerate([5] * 6 + [2]):
        cv2.putText(page, "2", (100 + 100 * at, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.1, 0, thick)
        digits.append(Line("2", 98.0 + 100 * at, 90.0, 124.0 + 100 * at, 124.0, 0.99))
    cv2.imwrite(picture, page)
    found: omr_worker.Found = defaultdict(omr_worker.PageFound)
    found[0].lines, found[0].space = [[STAFF]], float(SPACE)
    found[0].dynamics = [Line("mf", 80.0, 85.0, 130.0, 130.0, 0.99)]
    found[0].fingerings = (digits, [STAFF])
    omr_worker._mending({"page": 0}, found, [picture], io.StringIO())([_voice()])
    assert found[0].fingerings == (digits[1:6], [STAFF])


def test_a_digit_read_on_the_head_of_a_note_is_a_piece_of_it(tmp_path):
    x = _across(0, 3)
    over = Line("4", x - 9.0, 160.0, x + 9.0, 184.0, 0.99)
    on_it = Line("4", x - 10.0, HEAD - 10.0, x + 4.0, HEAD + 10.0, 0.99)
    found: omr_worker.Found = defaultdict(omr_worker.PageFound)
    found[0].lines, found[0].space = [[STAFF]], float(SPACE)
    found[0].fingerings = ([on_it, over], [STAFF])
    picture = _page(tmp_path)
    page = cv2.imread(picture)
    cv2.putText(page, "4", (x - 9, 184), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    cv2.imwrite(picture, page)
    omr_worker._mending({"page": 0}, found, [picture], io.StringIO())([_voice()])
    assert found[0].fingerings == ([over], [STAFF])


def test_lines_that_a_coarse_scan_made_thick_are_no_beams(tmp_path):
    picture = _page(tmp_path)
    page = cv2.imread(picture)
    for line in range(200, 281, SPACE):
        page[line - 2 : line + 4, 20:1980] = 0
    cv2.imwrite(picture, page)
    mended, _said = _mended(picture, _voice(), lines=[[STAFF]], space=float(SPACE))
    assert {note.rhythm for note in _notes(mended)} == {"note_12"}


def test_a_beat_said_once_more_is_a_rest_whatever_homr_made_of_its_sign(tmp_path):
    """It read a repeat, a metre and a clef there, and the notes after it by that clef."""
    picture = _page(tmp_path)
    page = cv2.imread(picture)
    x = _across(1, 9)
    first = _across(1, 6) - 20
    page[196:290, first : x + 130] = 255
    for line in range(200, 281, SPACE):
        page[line : line + 2, first : x + 130] = 0
    slash = numpy.array([[x + 12, 220], [x + 24, 220], [x, 260], [x - 12, 260]])
    cv2.fillPoly(page, [slash], (0, 0, 0))
    cv2.imwrite(picture, page)
    voice = _voice()
    for symbol in voice[27:]:
        symbol.pitch = "A2" if symbol.pitch == "F4" else symbol.pitch  # as in the bass clef
    made = [vocabulary.EncodedSymbol(what) for what in ("repeatStart", "timeSignature/8")]
    made.append(vocabulary.EncodedSymbol("clef_F4", "_", position="upper"))
    for symbol in made:
        symbol.image_coordinates = (x + 5.0, 240.0)
    clef = vocabulary.EncodedSymbol("clef_G2", "_", position="upper")
    clef.image_coordinates = (40.0, 240.0)
    voice[20:27] = made  # half of the bar is said once more
    known = omr_worker.PageFound(lines=[[STAFF]], space=float(SPACE), figures=[])
    found = {0: omr_worker.PageFound(metre=Fraction(3, 2)), 1: known}
    mend = omr_worker._mending({"page": 1}, found, ["not looked at", picture], io.StringIO())
    (mended,) = mend([[clef, *voice[1:]]])
    assert {note.pitch for note in _notes(mended)} == {"F4"}
    others = [each for each in mended if not each.rhythm.startswith("note")]
    assert [each.rhythm for each in others] == [
        *("clef_G2", "barline", "rest_2.", "barline", "barline")
    ]
    assert others[2].image_coordinates == pytest.approx((x + 6, 240), abs=3)


def test_a_digit_read_over_a_note_takes_its_trill_off(tmp_path):
    x = _across(0, 3)
    digit = Line("4", x - 9.0, 160.0, x + 9.0, 184.0, 0.99)
    known = {"lines": [[STAFF]], "space": float(SPACE), "fingerings": ([digit], [STAFF])}
    mended, _said = _mended(_page(tmp_path), _voice(trilled=3), **known)
    assert not any("trill" in note.articulation for note in _notes(mended))


def test_a_dynamic_is_read_where_it_is_printed_and_homrs_beside_it_given_up(tmp_path, monkeypatch):
    picture, x = _page(tmp_path), _across(1, 0)
    page = cv2.imread(picture)
    page[320:350, x - 12 : x + 12] = 0
    cv2.imwrite(picture, page)

    def reader(crop, **_options):
        assert crop.shape[0] < 40  # the letters alone
        return SimpleNamespace(txts=["sfz"], scores=[0.99])

    monkeypatch.setattr(omr_worker, "_words", reader)
    voice = _voice()
    for name, at in (("dynamic_f", x), ("dynamic_p", _across(2, 0))):
        voice.insert(1, vocabulary.EncodedSymbol(name, position="upper"))
        voice[1].image_coordinates = (float(at), 340.0)
    found = omr_worker.PageFound(lines=[[STAFF]], space=float(SPACE))
    mend = omr_worker._mending({"page": 0}, {0: found}, [picture], io.StringIO())
    (mended,) = mend([voice])
    assert [line.text for line in found.dynamics] == ["sfz"]
    assert [each.rhythm for each in mended if each.rhythm[:3] == "dyn"] == ["dynamic_p"]


def _says(text: str, score: float = 0.99) -> Any:
    return lambda *_args, **_options: SimpleNamespace(txts=[text], scores=[score])


@pytest.mark.parametrize(("text", "figures"), [("3", 12), ("", 0)])
def test_the_figures_that_no_digit_was_found_for_are_read_at_their_beams(
    tmp_path, monkeypatch, text, figures
):
    """Three bars of four times three quavers, in common time."""
    monkeypatch.setattr(omr_worker, "_words", _says(text))
    known = {"lines": [[STAFF]], "space": float(SPACE), "figures": [], "dynamics": []}
    found = {0: omr_worker.PageFound(metre=Fraction(1)), 1: omr_worker.PageFound(**known)}
    pictures = ["not looked at", _page(tmp_path)]
    omr_worker._mending({"page": 1}, found, pictures, io.StringIO())([_voice()[1:]])
    assert [each.number for each in found[1].figured] == [3] * figures


@pytest.mark.parametrize(("bottom", "figures"), [(196, 11), (204, 12)])
def test_a_digit_on_a_staffs_line_may_be_a_figure_however_it_leans(
    tmp_path, monkeypatch, bottom, figures
):
    """What is left of it without the line says nothing of that; one clear of it is a finger's."""
    monkeypatch.setattr(omr_worker, "_words", _says("3"))
    x = _across(0, 1) + 10.0  # at the middle of a beam
    known = {"lines": [[STAFF]], "space": float(SPACE), "figures": [], "dynamics": []}
    known["fingerings"] = [Line("3", x - 5, bottom - 24.0, x + 5, bottom, 0.99)], [STAFF]
    found = {0: omr_worker.PageFound(metre=Fraction(1)), 1: omr_worker.PageFound(**known)}
    pictures = ["not looked at", _page(tmp_path)]
    omr_worker._mending({"page": 1}, found, pictures, io.StringIO())([_voice()[1:]])
    assert len(found[1].figured) == figures


@pytest.mark.parametrize(("dynamic", "figures"), [([], [3]), (["sfz"], [])])
def test_the_letter_of_a_dynamic_is_no_tuplets_figure(tmp_path, dynamic, figures):
    x = float(_across(0, 1))
    known = {"lines": [[STAFF]], "space": float(SPACE)}
    known["figures"] = [Line("3", x - 6, 160.0, x + 6, 180.0, 0.99)]
    known["dynamics"] = [Line(name, x - 40, 155.0, x + 10, 185.0, 0.99) for name in dynamic]
    found = {0: omr_worker.PageFound(metre=Fraction(1)), 1: omr_worker.PageFound(**known)}
    pictures = ["not looked at", _page(tmp_path)]
    omr_worker._mending({"page": 1}, found, pictures, io.StringIO())([_voice()[1:]])
    assert [each.number for each in found[1].figured] == figures


@pytest.mark.parametrize(
    ("score", "digit_at", "text"), [(0.99, 300, "3"), (0.5, 300, ""), (0.99, 110, "")]
)
def test_a_box_of_a_page_says_what_is_read_there_surely_and_not_known(
    tmp_path, monkeypatch, score, digit_at, text
):
    monkeypatch.setattr(omr_worker, "_words", _says("3", score))
    digits = [Line("2", digit_at - 5.0, 100.0, digit_at + 5.0, 120.0, 0.99)]
    text_in = omr_worker._text_in(_page(tmp_path), digits)
    assert text_in((95.0, 90.0, 125.0, 130.0)) == text


def test_a_page_is_opened_once_for_the_boxes_read_in_it_at_one_time(tmp_path, monkeypatch):
    monkeypatch.setattr(omr_worker, "_words", _says("3"))
    opened, begun, go_on = [], threading.Event(), threading.Event()
    open_it = omr_worker.picture_of

    def slowly(path: str) -> Any:
        opened.append(path)
        begun.set()
        go_on.wait(10)
        return open_it(path)

    monkeypatch.setattr(omr_worker, "picture_of", slowly)
    text_in = omr_worker._text_in(_page(tmp_path), [])
    box = (95.0, 90.0, 125.0, 130.0)
    readers = [threading.Thread(target=text_in, args=(box,)) for _ in range(2)]
    readers[0].start()
    assert begun.wait(10)
    readers[1].start()
    readers[1].join(0.2)  # it waits for the first one's picture, and opens none meanwhile
    go_on.set()
    for reader in readers:
        reader.join(10)
    assert len(opened) == 1


def test_a_page_whose_dynamics_cannot_be_read_is_mended_all_the_same(tmp_path, monkeypatch):
    monkeypatch.setattr(omr_worker, "_words", lambda *_args, **_options: None)
    monkeypatch.setattr(omr_worker, "letters_clear", lambda *args: 1 / 0)
    mended, said = _mended(_page(tmp_path), _voice(), lines=[[STAFF]], space=float(SPACE))
    assert said.startswith("left out : letters not read: ")
    assert {note.rhythm for note in _notes(mended)} == {"note_12"}


def test_a_page_whose_staves_were_not_found_is_mended_by_its_bars_alone():
    voice = []
    for value in ("note_8", "note_8", "note_8", "note_12"):  # the last bar's triplets are made up
        voice += [vocabulary.EncodedSymbol(value, "F4", position="upper") for _ in range(8)]
        voice.append(vocabulary.EncodedSymbol("barline"))
    mended, said = _mended("no picture is looked at", voice)
    assert said == ""
    assert [note.rhythm for note in _notes(mended)] == ["note_8"] * 32


def test_a_page_that_cannot_be_mended_is_written_as_homr_read_it(tmp_path):
    voice = _voice()
    lost = str(tmp_path / "gone.png")
    mended, said = _mended(lost, voice, lines=[[STAFF]], space=float(SPACE))
    assert mended is voice
    assert said.startswith("left out : lengths not mended: ")


def _five_at_the_end(folder: Path) -> tuple[str, list[Any]]:
    """Two bars of four crotchets, then three and a beam of five; homr reads the five in threes."""
    page = numpy.full((420, 2000), 255, numpy.uint8)
    for line in range(200, 281, SPACE):
        page[line : line + 2, 20:1980] = 0
    voice = [vocabulary.EncodedSymbol("timeSignature/4")]
    across = 40
    for rhythms in [["note_4"] * 4, ["note_4"] * 4, ["note_4"] * 3 + ["note_24"] * 5]:
        for rhythm in rhythms:
            across += 80
            cv2.ellipse(page, (across, HEAD), (12, 9), -20, 0, 360, 0, -1)
            page[HEAD - 70 : HEAD, across + 9 : across + 12] = 0
            symbol = vocabulary.EncodedSymbol(rhythm, "F4", position="upper")
            symbol.image_coordinates = (float(across), float(HEAD))
            voice.append(symbol)
        voice.append(vocabulary.EncodedSymbol("barline"))
        across += 40
    first, last = (note.image_coordinates[0] for note in (voice[-6], voice[-2]))
    for beam in (0, 14):
        page[HEAD - 70 + beam : HEAD - 60 + beam, int(first) + 9 : int(last) + 12] = 0
    file = folder / "page.png"
    cv2.imwrite(str(file), page)
    return str(file), voice


def test_a_printed_five_over_its_beam_makes_a_quintuplet(tmp_path):
    picture, voice = _five_at_the_end(tmp_path)
    middle = sum(each.image_coordinates[0] for each in voice[-6:-1]) / 5
    five = Line("5", middle - 6, HEAD - 105, middle + 6, HEAD - 85)
    mended, said = _mended(picture, voice, lines=[[STAFF]], space=float(SPACE), figures=[five])
    assert said == ""
    assert [note.rhythm for note in _notes(mended)] == ["note_4"] * 11 + ["note_20"] * 5


def test_tuplets_stay_as_they_were_read_where_no_digit_was_looked_for(tmp_path):
    picture, voice = _five_at_the_end(tmp_path)
    mended, said = _mended(picture, voice, lines=[[STAFF]], space=float(SPACE))
    assert said == ""
    assert [note.rhythm for note in _notes(mended)][-5:] == ["note_24"] * 5


def _with_a_c(folder: Path) -> str:
    """The page with a C before its first note, as the music font has it."""
    fonts = pytest.importorskip("PIL.ImageFont")
    page = image.new("L", (2160, 420), 255)
    page.paste(image.open(_page(folder)).crop((20, 0, 2000, 420)), (180, 0))
    draw = drawing.Draw(page)
    for line in range(200, 281, SPACE):
        draw.rectangle((20, line, 180, line + 1), fill=0)
    font = fonts.truetype(str(resource_path("fonts", "Bravura.otf")), 4 * SPACE)
    draw.text((165, 240), chr(0xE08A), font=font, fill=0, anchor="ms")
    page.save(folder / "page.png")
    return str(folder / "page.png")


@pytest.mark.parametrize("is_read", [True, False])
def test_what_looks_like_a_sign_in_a_time_signature_is_none(tmp_path, monkeypatch, is_read):
    """Half of a C is like a rest, and with one there homr's missing metre would not be found."""
    _time, *voice = _voice()
    for symbol in _notes(voice):
        symbol.image_coordinates = (symbol.image_coordinates[0] + 160, HEAD - 4.0)
    sign = vocabulary.EncodedSymbol("timeSignature/4", position="upper")
    sign.image_coordinates = (165.0, 240.0)
    voice = [vocabulary.EncodedSymbol("clef_G2", position="upper"), *[sign][: int(is_read)], *voice]
    monkeypatch.setattr(omr_worker, "find_rests", lambda *_: [Rest((155, 215, 175, 265), 2)])
    staff = Staff(20.0, STAFF.top, 2140.0, STAFF.bottom)
    mended, said = _mended(_with_a_c(tmp_path), voice, lines=[[staff]], space=float(SPACE))
    assert said == ""
    assert [each.rhythm for each in mended[:3]] == ["clef_G2", "timeSignature4/4", "note_12"]
    assert len(_notes(mended)) == BARS * NOTES


def _rest(x: float) -> Any:
    symbol = vocabulary.EncodedSymbol("rest_8", position="upper")
    symbol.image_coordinates = (x, 240.0)
    return symbol


def test_a_printed_metre_stays_though_homr_saw_the_rest_after_it_upon_it(tmp_path, monkeypatch):
    """The rest stands farther right: its place is known once the page's own rests are."""
    _time, *voice = _voice()
    for symbol in _notes(voice):
        symbol.image_coordinates = (symbol.image_coordinates[0] + 160, HEAD - 4.0)
    sign = vocabulary.EncodedSymbol("timeSignature/4", position="upper")
    sign.image_coordinates = (165.0, 240.0)
    clef = vocabulary.EncodedSymbol("clef_G2", position="upper")
    monkeypatch.setattr(omr_worker, "find_rests", lambda *_: [Rest((215, 225, 235, 260), 8)])
    staff = Staff(20.0, STAFF.top, 2140.0, STAFF.bottom)
    known = {"lines": [[staff]], "space": float(SPACE)}
    voice = [clef, sign, _rest(180.0), *voice]
    mended, said = _mended(_with_a_c(tmp_path), voice, **known)
    assert said == ""
    kinds = [each.rhythm.split("_")[0] for each in mended[:3]]
    assert kinds == ["clef", "timeSignature4/4", "rest"]


def test_a_metre_read_where_a_rest_stands_is_none(tmp_path, monkeypatch):
    x = _across(1, 0) - 30.0
    monkeypatch.setattr(
        omr_worker, "find_rests", lambda *_: [Rest((int(x) - 10, 225, int(x) + 10, 260), 8)]
    )
    sign = vocabulary.EncodedSymbol("timeSignature/4", position="upper")
    sign.image_coordinates = (x, 240.0)
    voice = _voice()
    at = 1 + next(k for k, each in enumerate(voice) if each.rhythm == "barline")
    voice[at:at] = [sign, _rest(x)]
    mended, said = _mended(_page(tmp_path), voice, lines=[[STAFF]], space=float(SPACE))
    assert said == ""
    assert len([each for each in mended if each.rhythm.startswith("timeSignature")]) == 1
    assert any(each.rhythm.startswith("rest") for each in mended)


@pytest.mark.parametrize("signed", [True, False])
def test_the_sign_of_a_head_is_no_rest_beside_it(tmp_path, monkeypatch, signed):
    """A natural's two uprights are like a rest's stroke with a flag at each end."""
    x = _across(1, 6) - 13
    monkeypatch.setattr(omr_worker, "find_rests", lambda *_: [Rest((x - 14, 250, x, 290), 8)])
    monkeypatch.setattr(
        omr_worker,
        "signs_at",
        lambda columns, *_: {
            head: "N" if signed and 0 <= head[0] - x < STEP / 2 else ""
            for column in columns
            for head in column
        },
    )
    mended, said = _mended(_page(tmp_path), _voice(), lines=[[STAFF]], space=float(SPACE))
    assert said == ""
    assert any(each.rhythm.startswith("rest") for each in mended) is not signed


def test_a_digit_or_two_over_a_breath_mark_are_no_words_that_it_is_a_comma_of(tmp_path):
    page = numpy.full((420, 2000), 255, numpy.uint8)
    cv2.circle(page, (500, 190), 4, 0, -1)
    cv2.ellipse(page, (496, 192), (9, 13), 0, -20, 80, 0, 3)
    cv2.imwrite(str(tmp_path / "comma.png"), page)

    def breaths(text: str) -> int:
        word = Line(text, 440, 150, 560, 230, 0.9)
        return len(omr_worker._breaths(str(tmp_path / "comma.png"), [STAFF], [word], float(SPACE)))

    assert [breaths(text) for text in ("9 3", "il, le")] == [1, 0]


def test_what_homr_read_stands_at_the_heads_that_the_mending_found(tmp_path):
    """The words sung, the curves and the fingerings of a bar that stays go by its places."""
    found = omr_worker.PageFound(lines=[[STAFF]], space=float(SPACE))
    voice = _voice()
    voice[3].image_coordinates = (_across(0, 2) + 26.0, HEAD - 4.0)  # nearer to the next head
    omr_worker._mending({"page": 0}, {0: found}, [_page(tmp_path)], io.StringIO())([voice])
    (as_read,) = found.as_read
    seen = [each.image_coordinates[0] for each in as_read if each.rhythm.startswith("note")]
    heads = [_across(bar, note) for bar in range(BARS) for note in range(NOTES)]
    assert seen == [pytest.approx(x, abs=2) for x in heads]


def test_a_line_has_the_clef_that_is_printed_in_both_readings(tmp_path):
    picture = _page(tmp_path)
    page = cv2.imread(picture)
    page[180:260, 35:77] = 0  # as tall as a C clef, its middle on the fourth line
    cv2.imwrite(picture, page)
    voice = _voice()
    voice.insert(0, vocabulary.EncodedSymbol("clef_C3", position="upper"))
    voice[0].image_coordinates = (60.0, 240.0)
    found = omr_worker.PageFound(lines=[[STAFF]], space=float(SPACE))
    mend = omr_worker._mending({"page": 0}, {0: found}, [picture], io.StringIO())
    for (read,) in (mend([voice]), found.as_read):
        assert [each.rhythm for each in read if each.rhythm.startswith("clef")] == ["clef_C4"]


def test_plain_notes_read_as_triplets_are_plain_in_a_bar_as_homr_read_it_too():
    """Under long notes that fill the bar nothing else would tell, and it would stay so."""
    voice = []
    for bar in range(4):
        for at in range(16):
            held = [vocabulary.EncodedSymbol("note_2", "C4", position="upper2")]
            joined = [*held, vocabulary.EncodedSymbol("chord")] if at % 8 == 0 else []
            short = "note_24" if bar == 2 else "note_16"
            voice += [*joined, vocabulary.EncodedSymbol(short, "F4", position="upper")]
        voice.append(vocabulary.EncodedSymbol("barline"))
    blank = numpy.full((420, 2000), 255, numpy.uint8)
    (read,) = omr_worker._as_read([voice], [], lambda _place: False, blank, [[STAFF]], SPACE)
    assert {note.rhythm for note in _notes(read)} == {"note_2", "note_16"}

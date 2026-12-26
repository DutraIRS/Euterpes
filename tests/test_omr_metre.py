"""The metre a page prints: read off its figures, and no time signature where a note stands."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.core.importers import read_musicxml
from euterpes.omr_metre import (
    Metre,
    lengths_as_drawn,
    metre_left,
    metres_at,
    metres_at_the_end,
    metres_seen,
    say_signs,
    with_metres_passed_over,
    with_units_as_printed,
    without_lone_metres,
    without_made_up_metres,
    without_unprinted_metres,
)
from euterpes.omr_words import Staff
from euterpes.paths import resource_path

cv2 = pytest.importorskip("cv2")
numpy = pytest.importorskip("numpy")
image = pytest.importorskip("PIL.Image")
drawing = pytest.importorskip("PIL.ImageDraw")
fonts = pytest.importorskip("PIL.ImageFont")
vocabulary = pytest.importorskip("homr.transformer.vocabulary")

SPACE = 22
STAFF = Staff(30.0, 200.0, 1980.0, 200.0 + 4 * SPACE)
SIGN = (150.0, 230.0)
"""Where homr sees the time signature: a little off, as it does."""


def _page(*rows: tuple[str, int]) -> Any:
    """A staff with signs of the music font on it, each row so far under its top line."""
    picture = image.new("L", (2010, 480), 235)
    draw = drawing.Draw(picture)
    for line in range(5):
        down = 200 + line * SPACE
        draw.rectangle((30, down - 1, 1980, down + 1), fill=20)
    font = fonts.truetype(str(resource_path("fonts", "Bravura.otf")), 4 * SPACE)
    for text, down in rows:
        draw.text((156, 200 + down * SPACE), text, font=font, fill=20, anchor="ms")
    return cv2.GaussianBlur(numpy.array(picture), (0, 0), 1.5)


def _figures(beats: int, unit: int) -> Any:
    return _page(
        *(
            ("".join(chr(0xE080 + int(figure)) for figure in str(number)), down)
            for number, down in ((beats, 1), (unit, 3))
        )
    )


def _symbol(rhythm: str, x: float | None = None, y: float = 250.0) -> Any:
    symbol = vocabulary.EncodedSymbol(rhythm, "F4", position="upper")
    symbol.image_coordinates = None if x is None else (x, y)
    return symbol


def _sign(unit: int) -> Any:
    return _symbol(f"timeSignature/{unit}", *SIGN)


def _voice(sign: Any, rhythm: str, notes: int, bars: int = 4) -> list[Any]:
    voice = [sign]
    for bar in range(bars):
        voice += [_symbol(rhythm, 260.0 + 400 * bar + 28 * at) for at in range(notes)]
        voice.append(_symbol("barline"))
    return voice


def _best(page: Any, staff: Staff = STAFF) -> Metre:
    sign = _sign(4)
    likeness = metres_seen([sign], page, [[staff]], float(SPACE))[id(sign)]
    return max(likeness, key=lambda metre: likeness[metre])


@pytest.mark.parametrize("metre", [(2, 4), (3, 4), (6, 8), (9, 8), (12, 8), (3, 2)])
def test_a_time_signature_is_read_off_its_figures(metre):
    assert _best(_figures(*metre)) == Metre(*metre)


def test_a_c_is_four_crotchets_and_with_a_stroke_two_minims():
    assert _best(_page(("\ue08a", 2))) == Metre(4, 4, "common")
    assert _best(_page(("\ue08b", 2))) == Metre(2, 2, "cut")


def test_figures_are_read_on_a_staff_that_lies_lower_there_than_where_it_was_found():
    askew = Staff(STAFF.left, STAFF.top - 10, STAFF.right, STAFF.bottom - 10)
    assert _best(_figures(3, 4), askew) == Metre(3, 4)


@pytest.mark.parametrize(
    ("first", "x", "kept"),
    [("note_8", 153.0, False), ("rest_8", 153.0, False), ("note_8", 200.0, True)],
)
def test_a_time_signature_where_the_first_note_stands_is_none(first, x, kept):
    voice = [_sign(4), _symbol(first, x), _symbol("note_8", 400.0)]
    left = without_made_up_metres(voice, float(SPACE))
    assert [each.rhythm for each in left] == [each.rhythm for each in voice][0 if kept else 1 :]


def test_a_time_signature_stays_where_only_a_rest_not_yet_in_its_place_stands_on_it():
    voice = [_sign(4), _symbol("rest_2", 153.0), _symbol("note_8", 156.0)]
    assert without_made_up_metres(voice, float(SPACE), by_rests=False) == voice
    assert without_made_up_metres(voice, float(SPACE)) == voice[1:]
    assert without_made_up_metres([voice[0], voice[2]], float(SPACE), by_rests=False) == voice[2:]


def test_a_time_signature_whose_place_is_not_known_stays():
    voice = [_symbol("timeSignature/4"), _symbol("note_8", 153.0)]
    assert without_made_up_metres(voice, float(SPACE)) == voice


@pytest.mark.parametrize(
    ("three", "told"),
    [(0.75, Fraction(3, 4)), (0.71, None), (0.5, None)],
    ids=["as drawn", "hardly more", "as read"],
)
def test_the_metre_says_which_of_two_lengths_the_bars_have(three, told):
    """Twelve semiquavers: two crotchets if they are triplets, three as they are drawn."""
    sign = _sign(4)
    voice = _voice(sign, "note_24", 12)
    likeness = {Metre(2, 4): 0.7, Metre(3, 4): three, Metre(9, 4): 0.9}
    assert lengths_as_drawn([[each] for each in voice], {id(sign): likeness}) == [told] * 4


def test_what_looks_like_no_metre_says_nothing_of_the_bars():
    """The time signature was seen in the wrong place: bare lines look a little like each."""
    sign = _sign(4)
    voice = _voice(sign, "note_24", 12)
    likeness = {Metre(2, 4): 0.3, Metre(3, 4): 0.45}
    assert lengths_as_drawn([[each] for each in voice], {id(sign): likeness}) == [None] * 4
    assert with_units_as_printed(voice, [[each] for each in voice], {id(sign): likeness}) == voice


@pytest.mark.parametrize("place", [SIGN, (1000.0, 230.0)], ids=["on it", "beside it"])
def test_quintuplets_under_a_printed_metre_stay(tmp_path: Path, place: tuple[float, float]):
    """Ten quavers in fives fill two minims; as plain ones they would come to five crotchets."""
    picture = str(tmp_path / "page.png")
    cv2.imwrite(picture, _figures(2, 2))
    voice = _voice(_symbol("timeSignature/2", *place), "note_10", 10)
    (mended,) = omr_worker._as_printed([voice], picture, [[STAFF]], float(SPACE), [], [])
    read = [each.rhythm for each in voice]
    if place == SIGN:  # the figures are plain on the page: homr is told both
        read[0] = "timeSignature2/2"
    assert [each.rhythm for each in mended] == read


def test_a_page_goes_on_in_the_metre_that_the_one_before_it_ends_in():
    before, plain = Fraction(3, 2), _sign(4)
    plain.printed = Fraction(3, 4)
    assert metre_left(_voice(_symbol("clef_G2"), "note_4", 2), before) == before
    assert metre_left(_voice(plain, "note_4", 2), before) == Fraction(3, 4)
    assert metre_left([plain, *_voice(_sign(4), "note_4", 2)], before) is None  # not plain


def test_bars_under_no_time_signature_are_told_nothing():
    voice = _voice(_symbol("clef_G2"), "note_24", 12)
    assert lengths_as_drawn([[each] for each in voice], {}) == [None] * 4


@pytest.mark.parametrize(("quavers", "unit"), [(0.5, 4), (0.74, 8)])
def test_bars_of_three_crotchets_are_no_six_quavers_where_the_page_prints_three(quavers, unit):
    sign = _sign(8)
    voice = _voice(sign, "note_16", 12)
    likeness = {Metre(3, 4): 0.75, Metre(6, 8): quavers, Metre(4, 4): 0.79}  # not plain
    left = with_units_as_printed(voice, [[each] for each in voice], {id(sign): likeness})
    assert left[0].rhythm == f"timeSignature/{unit}"
    assert left[0].image_coordinates == SIGN
    assert left[1:] == voice[1:]


@pytest.mark.parametrize(("beats", "rhythm"), [(3, "note_16"), (2, "note_24")])
def test_a_page_whose_every_semiquaver_is_read_as_a_triplets_is_told_by_its_metre(
    tmp_path: Path, beats: int, rhythm: str
):
    picture = str(tmp_path / "page.png")
    cv2.imwrite(picture, _figures(beats, 4))
    voice = _voice(_sign(4), "note_24", 12)
    (mended,) = omr_worker._as_printed([voice], picture, [[STAFF]], float(SPACE), [], [])
    assert {each.rhythm for each in mended if each.rhythm.startswith("note")} == {rhythm}


def _written(*parts: list[str]) -> tuple[list[tuple[str, str | None]], Any]:
    """What homr writes of a page with these parts: each part's metre, and whether it is printed."""
    generator = pytest.importorskip("homr.music_xml_generator")
    voices = [[_symbol(rhythm) for rhythm in part] for part in parts]
    score = generator.generate_xml(generator.XmlGeneratorArguments(), voices, "")
    without_unprinted_metres(score, voices)
    said = [
        ("/".join(time.itertext()), time.get("print-object"))
        for time in score.iterfind("part/measure/attributes/time")
    ]
    return said, score


EIGHTHS = ["note_8"] * 6 + ["barline"]


def test_a_metre_that_homr_adds_to_a_page_is_told_from_a_printed_one() -> None:
    assert _written(["clef_G2", *EIGHTHS, *EIGHTHS])[0] == [("3/4", "no")]
    assert _written(["clef_G2", "timeSignature/8", *EIGHTHS])[0] == [("6/8", None)]


def test_a_metre_that_changes_later_on_the_page_was_not_printed_at_its_beginning() -> None:
    page = ["clef_G2", *EIGHTHS, "timeSignature/4", "note_2", "barline"]
    assert [printed for _, printed in _written(page)[0]] == ["no", None]


def test_one_part_prints_the_metre_of_the_others() -> None:
    page = ["clef_G2", *EIGHTHS], ["clef_G2", "timeSignature/8", *EIGHTHS]
    assert _written(*page)[0] == [("6/8", None)]


def _time_written(picture: Path, voice: list[Any]) -> list[str]:
    """The metres that homr writes for a page of one staff, mended by its picture."""
    generator = pytest.importorskip("homr.music_xml_generator")
    writer = SimpleNamespace(generate_xml=generator.generate_xml)

    def mend(voices: Any) -> Any:
        return omr_worker._as_printed(voices, str(picture), [[STAFF]], float(SPACE), [], [])

    found = {0: omr_worker.PageFound()}
    with omr_worker._patched(*omr_worker._writing_patches(writer, mend, {"page": 0}, found)):
        score = writer.generate_xml(generator.XmlGeneratorArguments(), [voice], "")
    return ["/".join(time.itertext()) for time in score.iter("time")]


def test_a_page_is_written_in_the_metre_that_the_page_before_it_ended_in() -> None:
    """homr is given one page at a time: by itself it takes six quavers a bar for 3/4."""
    generator = pytest.importorskip("homr.music_xml_generator")
    writer = SimpleNamespace(generate_xml=generator.generate_xml)
    first = _voice(_symbol("timeSignature6/8", *SIGN), "note_8", 6)
    second = _voice(_symbol("clef_G2", 60.0), "note_8", 6)
    state, found = {"page": 0}, {0: omr_worker.PageFound(), 1: omr_worker.PageFound()}
    patches = omr_worker._writing_patches(writer, lambda voices: voices, state, found)
    alone = generator.generate_xml(generator.XmlGeneratorArguments(), [second], "")
    assert ["/".join(time.itertext()) for time in alone.iter("time")] == ["3/4"]
    with omr_worker._patched(*patches):
        writer.generate_xml(generator.XmlGeneratorArguments(), [first], "")
        state["page"] = 1
        after = writer.generate_xml(generator.XmlGeneratorArguments(), [second], "")
    assert found[0].times == [("6", "8")]
    assert ["/".join(time.itertext()) for time in after.iter("time")] == ["6/8"]
    assert [time.get("print-object") for time in after.iter("time")] == ["no"]


def test_a_metre_plain_on_the_page_is_it_whatever_its_bars_come_to(tmp_path: Path) -> None:
    picture = tmp_path / "page.png"
    cv2.imwrite(str(picture), _page(("\ue08b", 2)))
    voice = _voice(_symbol("timeSignature/8", *SIGN), "note_8", 9)
    assert _time_written(picture, voice) == ["2/2"]


def test_a_metre_that_is_not_plain_on_the_page_is_worked_out_from_its_bars(tmp_path: Path) -> None:
    picture = tmp_path / "page.png"
    cv2.imwrite(str(picture), _page())
    voice = _voice(_symbol("timeSignature/8", *SIGN), "note_8", 9)
    assert _time_written(picture, voice) == ["9/8"]


@pytest.mark.parametrize(
    ("four", "told"),
    [(0.88, "timeSignature2/2"), (0.92, "timeSignature/8")],
    ids=["surer", "as sure"],
)
def test_a_metre_is_plain_only_where_no_other_looks_much_like_it(four, told) -> None:
    """One that is plain is spelled with both its figures; of another homr works out the upper."""
    sign = _symbol("timeSignature/8", *SIGN)
    chords = [[each] for each in _voice(sign, "note_8", 9)]
    likeness = {Metre(2, 2): 0.94, Metre(3, 4): four}
    voice = with_units_as_printed([each[0] for each in chords], chords, {id(sign): likeness})
    assert voice[0].rhythm == told


@pytest.mark.parametrize(
    ("read", "left"),
    [("timeSignature3/4", "timeSignature3/4"), ("timeSignature/4", "timeSignature/8")],
    ids=["both figures", "the lower one"],
)
def test_figures_that_homr_read_stay_where_the_page_says_no_others_plainly(read, left) -> None:
    """Six quavers a bar under what looks a little more like 6/8 than like 3/4."""
    sign = _symbol(read, *SIGN)
    voice = _voice(sign, "note_8", 6)
    likeness = {Metre(6, 8): 0.75, Metre(3, 4): 0.6}
    mended = with_units_as_printed(voice, [[each] for each in voice], {id(sign): likeness})
    assert mended[0].rhythm == left


_THREE_OR_NINE = {Metre(3, 4): 0.94, Metre(9, 4): 0.91, Metre(6, 4): 0.85, Metre(9, 8): 0.5}


@pytest.mark.parametrize(
    ("bars", "likeness", "told"),
    [
        ([6, 6, 9], _THREE_OR_NINE, Fraction(3, 4)),
        ([9, 9, 9, 6], _THREE_OR_NINE, Fraction(3, 4)),
        ([9, 9, 18, 18, 6], _THREE_OR_NINE, Fraction(9, 4)),
        ([9, 9, 9, 18, 6], _THREE_OR_NINE, None),
        ([9, 9, 8], _THREE_OR_NINE, None),
        ([12, 12, 6], _THREE_OR_NINE, Fraction(3, 4)),  # it looks less like a 6
        ([6, 6], {Metre(3, 4): 0.76, Metre(9, 4): 0.75}, None),  # it looks like no metre much
        ([8, 6], {Metre(4, 4): 0.94, Metre(4, 4, "common"): 0.93}, Fraction(1)),
    ],
)
def test_of_two_metres_that_look_alike_the_bars_tell_which_is_printed(bars, likeness, told) -> None:
    """Whatever length most of the bars were misread to have."""
    sign = _sign(4)
    voice = [sign]
    for quavers in bars:
        voice += [*(_symbol("note_8", 300.0) for _ in range(quavers)), _symbol("barline")]
    left = with_units_as_printed(voice, [[each] for each in voice], {id(sign): likeness})
    assert getattr(left[0], "printed", None) == told


def _found(page: Any, *voice: Any) -> list[str]:
    return [each.rhythm for each in with_metres_passed_over(voice, page, [[STAFF]], float(SPACE))]


def _line(first: float = 300.0) -> list[Any]:
    """A line of music as homr reads one: a clef, two notes and the line's end."""
    notes = [_symbol("note_4", first), _symbol("note_4", first + 60)]
    return [_symbol("clef_G2", 60.0), *notes, _symbol("newline")]


def test_a_metre_that_homr_passed_over_is_found_before_the_first_note_of_its_line() -> None:
    found = _found(_figures(2, 4), *_line(), *_line())
    line = ["clef_G2", "timeSignature2/4", "note_4", "note_4", "newline"]  # with both figures
    assert found == line * 2  # both lines of notes lie on the one staff there is
    (sign,) = [
        each
        for each in with_metres_passed_over(_line(), _figures(2, 4), [[STAFF]], float(SPACE))
        if each.rhythm.startswith("time")
    ]
    assert abs(sign.image_coordinates[0] - 156) < SPACE / 2  # where it is drawn


@pytest.mark.parametrize("first", [120.0, 160.0], ids=["after a note", "on a note"])
def test_what_looks_like_a_metre_where_the_notes_have_begun_is_none(first: float) -> None:
    """A head and its stem look a little like a C with a stroke through it."""
    assert _found(_page(("\ue08b", 2)), *_line(first)) == [each.rhythm for each in _line()]


def test_a_metre_that_homr_read_is_not_found_again() -> None:
    clef, *notes = _line()
    voice = [clef, _sign(4), *notes]
    assert _found(_figures(2, 4), *voice) == [each.rhythm for each in voice]


def test_a_line_that_prints_no_metre_is_given_none() -> None:
    assert _found(_page(), *_line()) == [each.rhythm for each in _line()]


def test_a_five_may_be_a_three_with_a_flat_top_and_the_bars_tell() -> None:
    sign = _sign(4)
    voice = _voice(sign, "note_4", 3)
    chords = [[each] for each in voice]
    left = with_units_as_printed(voice, chords, {id(sign): {Metre(5, 4): 0.9, Metre(3, 4): 0.8}})
    assert left[0].rhythm == "timeSignature/4"  # not plain: the bars say how many


@pytest.mark.parametrize("first", [90.0, 180.0, 186.0, 192.0])
def test_a_staff_larger_than_the_pages_others_is_looked_at_by_its_own_size(first: float) -> None:
    """What stands before its first note is too narrow for a metre, though not for a small one."""
    voice, staff = _line(first), Staff(80.0, STAFF.top, STAFF.right, STAFF.bottom)
    page = _page(("\ue08b", 2))
    assert len(with_metres_passed_over(voice, page, [[staff]], SPACE / 1.5)) == len(voice)


def _signs_written(
    page: Any, unit: int, beats: int
) -> list[tuple[str | None, str | None, str | None]]:
    """The time signatures homr's own writer makes of a sign on a page, over bars of ``beats``."""
    generator = pytest.importorskip("homr.music_xml_generator")
    voice = _voice(_sign(unit), f"note_{unit}", beats)
    seen = metres_seen(voice, page, [[STAFF]], float(SPACE))
    left = with_units_as_printed(voice, [[each] for each in voice], seen)
    score = generator.generate_xml(generator.XmlGeneratorArguments(), [left], "")
    say_signs(score, [[[each] for each in left]])
    return [
        (time.findtext("beats"), time.findtext("beat-type"), time.get("symbol"))
        for time in score.iter("time")
    ]


def test_a_c_is_written_as_a_c_and_figures_as_figures() -> None:
    assert _signs_written(_page(("\ue08a", 2)), 4, 4) == [("4", "4", "common")]
    assert _signs_written(_page(("\ue08b", 2)), 4, 4) == [("2", "2", "cut")]
    assert _signs_written(_figures(4, 4), 4, 4) == [("4", "4", None)]
    assert _signs_written(_figures(3, 4), 4, 3) == [("3", "4", None)]


def test_a_c_over_bars_that_come_to_another_length_is_no_sign_of_theirs() -> None:
    """The bars are three crotchets long: whatever is written, MusicXML has no C for it."""
    generator = pytest.importorskip("homr.music_xml_generator")
    sign = _sign(4)
    sign.drawn = Metre(4, 4, "common")
    voice = _voice(sign, "note_4", 3)
    score = generator.generate_xml(generator.XmlGeneratorArguments(), [voice], "")
    say_signs(score, [[[each] for each in voice]])
    assert [(time.findtext("beats"), time.get("symbol")) for time in score.iter("time")] == [
        ("3", None)
    ]


def test_a_part_with_another_number_of_signs_than_homr_wrote_is_left_as_it_is() -> None:
    """A page that begins without one is given one by homr: that one is no sign of the page's."""
    generator = pytest.importorskip("homr.music_xml_generator")
    sign = _sign(4)
    sign.drawn = Metre(4, 4, "common")
    notes = [_symbol("note_4", 300.0 + 30 * at) for at in range(4)]
    voice = [*notes, _symbol("barline"), sign, *_voice(sign, "note_4", 4)[1:]]
    score = generator.generate_xml(generator.XmlGeneratorArguments(), [voice], "")
    assert len(list(score.iter("time"))) == 2
    say_signs(score, [[[each] for each in voice]])
    assert [time.get("symbol") for time in score.iter("time")] == [None, None]
    without_unprinted_metres(score, [voice])
    say_signs(score, [[[each] for each in voice]])
    assert [time.get("symbol") for time in score.iter("time")] == [None, "common"]


def test_the_page_after_goes_on_in_the_figures_a_page_ends_in() -> None:
    generator = pytest.importorskip("homr.music_xml_generator")
    first = _voice(_symbol("timeSignature3/4", *SIGN), "note_4", 3, bars=2)
    second = _voice(_symbol("timeSignature6/8", *SIGN), "note_8", 6, bars=2)
    page = generator.generate_xml(generator.XmlGeneratorArguments(), [first, first + second], "")
    assert metres_at_the_end(page) == [("3", "4"), ("6", "8")]
    bare = ElementTree.fromstring("<score-partwise><part/></score-partwise>")
    assert metres_at_the_end(bare) == [None]


def test_a_page_that_prints_no_metre_ends_in_that_of_the_page_before() -> None:
    worked_out = '<time print-object="no"><beats>13</beats><beat-type>8</beat-type></time>'
    page = ElementTree.fromstring(
        f"<score-partwise><part><measure><attributes>{worked_out}</attributes></measure></part>"
        "</score-partwise>"
    )
    assert metres_at_the_end(page, [("12", "8")]) == [("12", "8")]
    assert metres_at_the_end(page) == [None]


@pytest.mark.parametrize(
    ("parts", "goes_on", "kept"),
    [
        ((" 3", "  ", "  "), False, 0),  # on one staff of three: a tuplet's figure
        ((" 3", " 3", "  "), True, 2),  # one was not seen
        ((" 3", "  "), True, 1),  # nothing tells which of the two is right
        ((" 3",), True, 1),
        (("3 ", "  ", "  "), False, 1),  # a piece begins: one part has it for all
        (("3 ", "  ", "  "), True, 0),  # the metre is known from the page before
        ((" 3", "   ", "   "), True, 1),  # which bar is which is not known
    ],
)
def test_a_time_signature_stands_on_every_staff(parts, goes_on, kept) -> None:
    said = "<attributes><time><beats>3</beats><beat-type>4</beat-type></time></attributes>"
    page = ElementTree.fromstring(
        "<score-partwise>"
        + "".join(
            f"<part>{''.join(f'<measure>{said if bar == "3" else ""}</measure>' for bar in part)}"
            "</part>"
            for part in parts
        )
        + "</score-partwise>"
    )
    without_lone_metres(page, goes_on)
    assert len(list(page.iter("time"))) == kept


@pytest.mark.parametrize(("shown", "numeric"), [("yes", True), ("no", False)])
def test_a_metre_that_is_not_printed_does_not_say_how_the_others_are_drawn(shown, numeric) -> None:
    note = "<note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration></note>"
    time = "<beats>4</beats><beat-type>4</beat-type>"
    page = (
        '<score-partwise><part-list><score-part id="P1"/></part-list><part id="P1">'
        f'<measure number="1"><attributes><divisions>1</divisions><time print-object="{shown}">'
        f"{time}</time></attributes>{note}</measure></part></score-partwise>"
    )
    assert read_musicxml(page.encode()).numeric_time is numeric


def test_a_metre_that_changes_in_a_line_is_found_after_the_bar_line_before_it() -> None:
    """Signs stand about 156 pixels along; without a bar line before it only the first is one."""
    page = _figures(3, 4)
    bar_line = _symbol("barline", 100.0)
    voice = [_symbol("clef_G2", 40.0), _symbol("note_4", 70.0), bar_line, *_line()[1:]]
    assert _found(page, *voice)[2:5] == ["barline", "timeSignature3/4", "note_4"]
    bar_line.image_coordinates = None  # nobody knows where it stands
    assert _found(page, *voice) == [each.rhythm for each in voice]


def test_a_metre_much_like_two_is_one_of_them_all_the_same(monkeypatch) -> None:
    """A 3/4 and a 9/4: that there is a metre is sure, and the bars tell which."""
    alike = {Metre(3, 4): (0.95, 40.0), Metre(9, 4): (0.93, 40.0), Metre(2, 4): (0.3, 0.0)}
    monkeypatch.setattr("euterpes.omr_metre._looks_like", lambda piece: alike)
    page = _figures(3, 4)
    assert "timeSignature3/4" in _found(page, *_line())
    alike[Metre(3, 4)], alike[Metre(9, 4)] = (0.75, 40.0), (0.74, 40.0)
    assert _found(page, *_line()) == [each.rhythm for each in _line()]


LOWER = Staff(STAFF.left, STAFF.top + 480, STAFF.right, STAFF.bottom + 480)
"""The staff of a second page under the first, in one picture."""


def test_a_time_signature_is_not_compared_with_that_of_the_next_line_of_music() -> None:
    sign, page = _sign(4), numpy.vstack([_page(), _figures(3, 4)])
    apart = metres_seen([sign], page, [[STAFF], [LOWER]], float(SPACE))[id(sign)]
    assert max(apart.values()) == 0.0
    together = metres_seen([sign], page, [[STAFF, LOWER]], float(SPACE))[id(sign)]
    assert max(together, key=together.__getitem__) == Metre(3, 4)


def _worn(page: Any, seed: int) -> Any:
    """A page of a print so worn that its figures by themselves are not surely any."""
    noise = numpy.random.default_rng(seed).normal(0, 1, (page.shape[0] // 4, page.shape[1] // 4))
    large = cv2.resize(noise, page.shape[::-1], interpolation=cv2.INTER_CUBIC)
    return numpy.clip(page + 90 * large, 0, 255).astype(numpy.uint8)


def _found_on(page: Any, *lines: list[Staff]) -> list[str]:
    voice = _line()
    found = with_metres_passed_over(voice, page, lines, float(SPACE))
    return [each.rhythm for each in found if each not in voice]


def test_a_worn_metre_is_told_by_all_the_staves_of_its_line_together() -> None:
    """It is in every one of them, at one place."""
    page = numpy.vstack([_worn(_figures(3, 4), 1), _worn(_figures(3, 4), 2)])
    assert _found_on(page, [STAFF], [LOWER]) == []
    assert _found_on(page, [STAFF, LOWER]) == ["timeSignature3/4"]
    page[480:] = numpy.roll(page[480:], 8, axis=1)  # the picture leans a little
    assert _found_on(page, [STAFF, LOWER]) == ["timeSignature3/4"]
    page = numpy.vstack([_worn(_figures(3, 4), 1), _worn(_page(), 2)])
    assert _found_on(page, [STAFF, LOWER]) == []


def test_a_bar_line_through_all_the_staves_is_no_metre() -> None:
    """It looks like the 1 of a time signature, in every staff."""
    page = numpy.vstack([_page(), _page()])
    page[200:768, 154:160] = 20
    assert _found_on(page, [STAFF, LOWER]) == []


def test_the_rests_of_a_whole_bar_in_all_the_staves_are_no_metre() -> None:
    """They look a little like a C with a stroke, and as much in every staff."""
    page = numpy.vstack([_page(), _page()])
    for top in (STAFF.top, LOWER.top):
        page[int(top) + SPACE : int(top) + SPACE + 14, 170:203] = 20
    assert _found_on(page, [STAFF, LOWER]) == []


def test_a_time_signature_is_on_every_staff_of_its_line() -> None:
    page = numpy.vstack([_figures(3, 4), _figures(3, 4)])
    boxes = metres_at([[_sign(4), _symbol("note_4", 300.0)]], page, [[STAFF, LOWER]], float(SPACE))
    assert [(top, bottom) for _left, top, _right, bottom in boxes] == [
        (staff.top, staff.bottom) for staff in (STAFF, LOWER)
    ]
    assert all(left < 156 < right and right - left < 3 * SPACE for left, _t, right, _b in boxes)
    assert metres_at([[_sign(4)]], numpy.vstack([_page()] * 2), [[STAFF, LOWER]], SPACE) == []

"""The signs that say the beat or the bar before once more, found and written out as notes."""

from __future__ import annotations

import io
from fractions import Fraction
from typing import Any
from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.omr_heads import centre
from euterpes.omr_lines import Lines
from euterpes.omr_repeats import (
    Repeat,
    as_long_as_they_repeat,
    as_rests,
    find_repeats,
    is_at_one_of,
    without_what_was_made_of_them,
    write_repeats,
)
from euterpes.omr_rests import Rest
from euterpes.omr_words import Staff

cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
vocabulary = pytest.importorskip("homr.transformer.vocabulary")

SPACE = 20
STAFF = Lines(Staff(20, 100, 980, 180), (20,), (100,), SPACE)
MIDDLE = 140


def _page() -> Any:
    ink = numpy.zeros((300, 1000), numpy.uint8)
    for line in range(100, 181, SPACE):
        ink[line : line + 2, 20:980] = 1
    return ink


def _slash(
    ink: Any, x: int, *, wide: int = 12, slant: float = 0.6, up: float = 1.0, down: float = 1.0
) -> None:
    """A slash that crosses the middle line at ``x``, so many spaces up and down from there."""
    ends = [(x + slant * SPACE * up, -up), (x - slant * SPACE * down, down)]
    corners = [(a, MIDDLE + b * SPACE) for a, b in ends]
    corners += [(a + wide, MIDDLE + b * SPACE) for a, b in reversed(ends)]
    cv2.fillPoly(ink, [numpy.array(corners).round().astype(numpy.int32)], (1,))


def _dots(ink: Any, left: int, right: int) -> None:
    cv2.circle(ink, (left, MIDDLE - 9), 4, 1, -1)
    cv2.circle(ink, (right, MIDDLE + 11), 4, 1, -1)


def _found(ink: Any) -> list[tuple[int, int]]:
    """About where each sign is, to the nearest ten pixels, and how many bars back it says."""
    return [(round(centre(each.box)[0], -1), each.bars) for each in find_repeats(ink > 0, [STAFF])]


def test_a_slash_across_the_middle_of_a_staff_is_the_beat_before_once_more():
    ink = _page()
    _slash(ink, 200)
    _slash(ink, 400)
    _slash(ink, 420)
    assert _found(ink) == [(210, 0), (420, 0)]  # two side by side are one sign


def test_a_slash_between_two_dots_is_the_bar_before_and_two_on_a_bar_line_two_bars():
    ink = _page()
    _slash(ink, 200, slant=1.0, wide=14)
    _dots(ink, 192, 222)
    for x in (400, 422, 600, 622):
        _slash(ink, x, slant=1.0, wide=14)
    _dots(ink, 392, 444)
    _dots(ink, 592, 644)
    ink[100:180, 618:620] = 1  # the bar line that the last two stand on
    assert _found(ink) == [(210, 1), (420, 0), (610, 2), (630, 2)]


def test_dots_on_the_other_sides_of_a_slash_are_no_part_of_it():
    ink = _page()
    _slash(ink, 200, slant=1.0, wide=14)
    _dots(ink, 170, 245)
    ink[MIDDLE - 18 : MIDDLE - 1, 170:180] = 1  # the first is a piece of something taller
    _slash(ink, 400, slant=1.0, wide=14)
    _dots(ink, 360, 454)  # too far away
    _slash(ink, 600, slant=1.0, wide=14)
    _dots(ink, 592, 622)
    ink[MIDDLE - 14 : MIDDLE - 4, 577:597] = 1  # the first is a dash
    assert _found(ink) == [(210, 0), (410, 0), (610, 0)]


@pytest.mark.parametrize(
    "drawn",
    [
        {"up": 0.6},  # not all of its height
        {"up": 1.6},  # past the lines: a stroke of something else
        {"wide": 4},
        {"wide": 28},
        {"slant": 0.0},  # a stem, or a bar
        {"slant": -0.6},  # leaning to the left
    ],
)
def test_what_is_no_slash_across_two_spaces_is_none(drawn):
    ink = _page()
    _slash(ink, 200, **drawn)
    assert _found(ink) == []


def test_strokes_with_hardly_any_paper_between_them_are_none():
    ink = _page()
    _slash(ink, 200)
    _slash(ink, 215)
    assert _found(ink) == []


def test_a_sign_is_found_where_the_staff_slopes():
    ink = _page()
    _slash(ink, 800)
    ink = cv2.warpAffine(ink, numpy.float32([[1, 0, 0], [0.03, 1, 0]]), (1000, 300))
    sloping = Lines(Staff(20, 100, 980, 210), (0, 1000), (100, 130), SPACE)
    (sign,) = find_repeats(ink > 0, [sloping])
    assert centre(sign.box) == pytest.approx((806, 165), abs=3)


BEAT, BAR = Repeat((295, 120, 307, 160), 0, SPACE), Repeat((495, 120, 509, 160), 1, SPACE)


def _symbol(rhythm: str, place: tuple[float, float] | None = None, hand: str = "upper") -> Any:
    kind = vocabulary.EncodedSymbol
    if not rhythm.startswith(("note", "rest")):
        symbol = kind(rhythm)
    else:
        symbol = kind(rhythm, "_" if rhythm[0] == "r" else "B4", "_", "_", "_", hand)
    symbol.image_coordinates = place
    return symbol


def _said(voice: list[Any]) -> str:
    return " ".join(symbol.rhythm for symbol in voice)


def test_a_sign_is_a_rest_until_it_is_written_out():
    assert as_rests([BEAT, BAR]) == [Rest(BEAT.box, 2), Rest(BAR.box, 0)]


def test_what_homr_made_of_a_sign_goes_but_the_bar_line_after_it_stays():
    voice = [_symbol("timeSignature/4", (60, 140)), _symbol("note_4", (120, 140))]
    voice += [_symbol("timeSignature/8", (300, 142)), _symbol("repeatStart", (320, 140))]
    voice += [_symbol("note_4", (400, 140)), _symbol("repeatEnd", (700, 140))]
    left = without_what_was_made_of_them(voice, [BEAT, BAR])
    assert _said(left) == "timeSignature/4 note_4 barline note_4 repeatEnd"
    assert left[2].image_coordinates == (327, 140)  # after the sign


def test_what_was_seen_at_a_sign_is_known_by_its_place():
    assert is_at_one_of([BEAT, BAR], _symbol("clef_F4", (310, 150)))
    for place in ((340, 150), (270, 150), (300, 190), (300, 90), None):
        assert not is_at_one_of([BEAT, BAR], _symbol("clef_F4", place))


def _lengths(metre: Fraction | None, *rhythms: str, sign: str = "beat", over: str = "") -> str:
    """The lengths of the symbols after the signs, each ``//``, have theirs."""
    voice, signs = [_symbol(f"timeSignature/{over}")] if over else [], []
    if over:
        voice[0].printed = metre
    for at, rhythm in enumerate(rhythms):
        if rhythm in ("//", "%"):
            box = (100 * at, 120, 100 * at + 12, 160)
            signs.append(Repeat(box, int(rhythm == "%"), SPACE))
            voice.append(_symbol("rest_1" if rhythm == "%" else "rest_4", centre(box)))
            if rhythm == "%":
                voice[-1].read_as = "rest_4"
        else:
            voice.append(_symbol(rhythm, (100 * at + 50, 140)))
    out = as_long_as_they_repeat(voice, signs, None if over else metre)
    said = [getattr(each, "read_as", each.rhythm) for each in out[bool(over) :]]
    return " ".join(said).replace("note_", "").replace("rest_", "r")


FOUR, THREE = Fraction(1), Fraction(3, 4)


def test_the_signs_of_a_bar_share_what_its_notes_leave_of_it():
    assert _lengths(FOUR, "note_16", "note_16", "note_16", "note_16", "//", "//", "//") == (
        "16 16 16 16 r4 r4 r4"
    )
    assert _lengths(FOUR, "note_4", "note_4", "//") == "4 4 r2"
    assert _lengths(FOUR, "note_2", "note_2", "barline", "//", "note_2") == "2 2 barline r2 2"
    assert _lengths(Fraction(1, 2), "note_8", "note_8", "note_16", "note_16", "//") == (
        "8 8 16 16 r8"
    )


def test_a_sign_is_a_beat_where_the_notes_before_it_end_in_no_stretch_so_long():
    """Six semiquavers are a beat of three as well: they are a tuplet that is not told yet."""
    assert _lengths(THREE, *["note_16"] * 6, "//", "//") == " ".join(["16"] * 6 + ["r4", "r4"])
    assert _lengths(FOUR, "note_4", "//") == "4 r4"
    assert _lengths(None, "note_4", "note_4", "//") == "4 4 r4"
    assert _lengths(None, "note_8", "note_8", "note_8", "//", over="8") == "8 8 8 r4."
    assert _lengths(Fraction(1, 4), "note_2", "//") == "2 r4"


def test_the_first_sign_of_a_bar_says_the_end_of_the_bar_before_once_more():
    assert _lengths(Fraction(1, 2), "note_4", "note_4", "barline", "//", "note_4") == (
        "4 4 barline r4 4"
    )


def test_the_notes_of_a_chord_and_of_the_other_hand_count_once_and_not_at_all():
    voice = [_symbol("note_8", (50, 140)), _symbol("chord"), _symbol("note_8", (50, 120))]
    voice += [_symbol("chord"), _symbol("note_2", (50, 300), "lower"), _symbol("note_8", (90, 140))]
    voice.append(_symbol("rest_4", centre(BEAT.box)))
    out = as_long_as_they_repeat(voice, [BEAT], Fraction(1, 2))
    assert out[-1].rhythm == "rest_4"


def test_a_bars_sign_is_as_long_as_that_bar():
    line = ("note_4", "note_4", "note_4", "barline", "%", "barline", "%")
    assert _lengths(None, *line) == "4 4 4 barline r2. barline r2."
    assert _lengths(None, "%", "barline", "note_4") == "r4 barline 4"  # there is no bar before it


def _note(step: str, length: int, *more: str, voice: int = 1, staff: int = 1) -> str:
    what = "<rest />" if step == "r" else f"<pitch><step>{step}</step></pitch>"
    chord = "<chord />" if "chord" in more else ""
    rest = "".join(each for each in more if each != "chord")
    length_or_grace = f"<duration>{length}</duration>" if length else "<grace />"
    return (
        f"<note default-x='9'>{chord}{what}{length_or_grace}"
        f"<voice>{voice}</voice><staff>{staff}</staff>{rest}</note>"
    )


def _written(*bars: str, signs: tuple[Repeat, ...] = (BEAT,)) -> str:
    """The notes of a score once its signs are written: the rest at a sign says ``at`` which."""
    inner = "".join(f"<measure>{bar}</measure>" for bar in bars)
    score = ElementTree.fromstring(f"<score-partwise><part>{inner}</part></score-partwise>")

    def seen(score: ElementTree.Element) -> Any:
        rests = [note for note in score.iter("note") if note.find("at") is not None]
        return [(note, centre(signs[int(note.findtext("at") or 0)].box)) for note in rests]

    write_repeats(score, signs, seen)
    out = []
    for measure in score.iter("measure"):
        said = []
        for each in measure:
            step = each.findtext("pitch/step") or ("r" if each.tag == "note" else each.tag)
            marks = [child.tag for child in each if child.tag in ("accidental", "lyric", "beam")]
            marks += [child.tag for child in each.iter() if child.tag in ("slur", "fingering")]
            chord = "&" if each.find("chord") is not None else ""
            said.append(chord + step + "".join(f"-{mark}" for mark in marks))
        out.append(" ".join(said))
    return " | ".join(out)


AT = tuple(f"<at>{number}</at>" for number in range(3))


def test_the_beat_before_is_written_once_more_and_again():
    bar = _note("C", 4) + _note("E", 2) + _note("G", 2) + _note("B", 2, "chord")
    assert _written(bar + _note("r", 4, AT[0]) * 2) == "C E G &B E G &B E G &B"


def test_the_signs_of_a_page_are_written_into_the_file_of_its_notes(tmp_path):
    x, y = centre(BEAT.box)
    rest = f"<note><rest /><duration>4</duration><!-- imgpos: {x:.0f}, {y:.0f} --></note>"
    note = "<note><pitch><step>C</step></pitch><duration>4</duration></note>"
    page = tmp_path / "page.musicxml"
    page.write_text(
        f"<score-partwise><part><measure>{note}{rest}</measure></part></score-partwise>", "utf-8"
    )
    found = omr_worker.PageFound(repeats=[BEAT])
    omr_worker._write_found(found, page, io.StringIO())
    assert len(ElementTree.parse(page).findall(".//step")) == 2


def test_grace_notes_before_the_beat_are_said_once_more():
    bar = _note("C", 4) + _note("D", 0) + _note("E", 4)
    assert _written(bar + _note("r", 4, AT[0])) == "C D E D E"


def test_a_sign_whose_length_no_notes_before_it_have_stays_a_rest():
    assert _written(_note("C", 3) + _note("r", 2, AT[0])) == "C r"
    assert _written(_note("r", 4, AT[0])) == "r"
    assert _written(_note("C", 4) + _note("r", 4)) == "C r"  # a rest that is one
    assert _written(_note("C", 4) + _note("E", 4, AT[0])) == "C E"  # a note is no rest


def test_only_the_notes_of_its_own_voice_are_said_once_more():
    lower = _note("A", 4, voice=2) + _note("B", 4, staff=2)
    assert _written(_note("C", 4) + lower + _note("r", 4, AT[0])) == "C A B C"


def test_a_beat_may_be_in_the_bar_before():
    assert _written(_note("C", 4) + _note("D", 4), _note("r", 4, AT[0])) == "C D | D"


def test_a_bar_is_written_once_more_with_all_the_voices_of_its_staff():
    back = "<backup><duration>4</duration></backup>"
    bar = _note("C", 2) + _note("D", 2) + back + _note("E", 4, voice=2)
    bar += back + _note("F", 4, voice=3, staff=2) + back + _note("G", 3, voice=4)
    rest = _note("r", 4, AT[0])
    own = "C D backup E"
    assert _written(bar, rest, rest, signs=(BAR,)) == f"{own} backup F backup G | {own} | {own}"
    two = Repeat(BAR.box, 2, SPACE)
    assert _written(bar, _note("B", 4), rest, signs=(two,)).endswith(f"| B | {own}")
    assert _written(rest, _note("C", 4), signs=(BAR,)) == "r | C"  # no bar is before the first


def test_a_note_said_once_more_has_its_fingering_but_no_words_or_accidental():
    note = _note("C", 4, "<accidental>sharp</accidental>", "<lyric />", "<fingering>1</fingering>")
    assert _written(note + _note("r", 4, AT[0])) == "C-accidental-lyric-fingering C-fingering"


def test_what_ties_the_notes_to_others_than_these_is_not_written_again():
    begin, end = '<slur type="start" />', '<slur type="stop" />'
    beam = [f"<beam>{each}</beam>" for each in ("begin", "end")]
    first, last = _note("C", 2, beam[0], begin), _note("D", 2, beam[1], end)
    assert _written(first + last + _note("r", 4, AT[0])) == " ".join(
        ["C-beam-slur D-beam-slur"] * 2
    )
    assert _written(first + last + _note("r", 2, AT[0])) == "C-beam-slur D-beam-slur D"

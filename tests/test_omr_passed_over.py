"""The notes that the recogniser passed over, put in by their heads, stems, beams and flags."""

from __future__ import annotations

from typing import Any

import pytest

from euterpes.omr_beams import Head
from euterpes.omr_lines import Lines
from euterpes.omr_passed_over import with_notes_passed_over
from euterpes.omr_words import Staff

cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
vocabulary = pytest.importorskip("homr.transformer.vocabulary")

SPACE = 20
UPPER, LOWER = 100, 400
"""How far down the page the two staves begin."""
STAVES = [Lines(Staff(20, top, 980, top + 80), (20,), (top,), SPACE) for top in (UPPER, LOWER)]
B4, C5, A4, G4 = 140, 130, 150, 160
"""How far down some notes of the upper staff are, in the treble clef."""


class _Page:
    """Two staves, and the black notes drawn on them: each a head with a stem."""

    def __init__(self) -> None:
        self.ink = numpy.zeros((600, 1000), numpy.uint8)
        for top in (UPPER, LOWER):
            for line in range(top, top + 81, SPACE):
                self.ink[line : line + 2, 20:980] = 1
        self.black: list[Head] = []
        self.white: list[Head] = []

    def head(self, x: int, y: int, *, wide: int = 13, white: bool = False) -> tuple[int, int]:
        cv2.ellipse(self.ink, (x, y), (wide, 9), 0, 0, 360, 1, 2 if white else -1)
        heads = self.white if white else self.black
        heads.append((x - wide, y - 9, x + wide, y + 9))
        return x, y

    def note(self, x: int, *ys: int, up: bool = True, stem: int = 70) -> tuple[int, int]:
        """The heads of a chord and their stem; where the first of them is."""
        for y in ys:
            self.head(x, y)
        if up:
            self.ink[min(ys) - stem : max(ys), x + 11 : x + 13] = 1
        else:
            self.ink[min(ys) : max(ys) + stem, x - 13 : x - 11] = 1
        return x, ys[0]

    def beam(self, first: int, last: int, y: int, count: int = 1) -> None:
        """Beams that join the stems up of two notes, from ``y`` down."""
        for at in range(count):
            self.ink[y + 15 * at : y + 15 * at + 10, first + 11 : last + 13] = 1

    def flags(self, x: int, y: int, count: int, *, up: bool = True) -> None:
        """Flags at the end of a note's stem."""
        for at in range(count):
            tip = y - 70 + 16 * at if up else y + 70 - 16 * at
            way, side = (1, 12) if up else (-1, -12)
            cv2.line(self.ink, (x + side, tip + 5 * way), (x + side + 14, tip + 14 * way), 1, 7)

    def short_lines(self, x: int, *ys: int) -> None:
        """The lines of the staff that a head far over or under it stands on, or past."""
        for y in ys:
            self.ink[y : y + 2, x - 20 : x + 20] = 1

    def dot(self, x: int, y: int) -> None:
        cv2.circle(self.ink, (x, y), 4, 1, -1)

    def read(self, voice: list[Any], *, bars: tuple[int, ...] = ()) -> list[Any]:
        heads = self.black, self.white
        (out,) = with_notes_passed_over([voice], STAVES, heads, [bars], self.ink > 0, SPACE)
        return out


def _symbol(
    rhythm: str, place: tuple[float, float] | None = None, pitch: str = "B4", hand: str = "upper"
) -> Any:
    symbol = vocabulary.EncodedSymbol(rhythm, pitch, "_", "_", "_", hand if place else ".")
    symbol.image_coordinates = place
    return symbol


def _said(voice: list[Any]) -> str:
    """The notes and rests by their length and where they are; those of one time joined by &."""
    said = ""
    for symbol in voice:
        if symbol.rhythm == "chord":
            said += "&"
        elif "barline" in symbol.rhythm:
            said += " |"
        elif symbol.image_coordinates:
            x, y = symbol.image_coordinates
            hand = {"upper": "", "upper2": "'", "lower": "_"}[symbol.position]
            said += f" {symbol.rhythm.partition('_')[2]}{hand}@{x:.0f},{y:.0f}"
    return said.replace("& ", "&").strip()


def _between_two(page: _Page) -> list[Any]:
    """Two crotchets that were read, far enough from each other for a third."""
    return [_symbol("note_4", page.note(100, B4)), _symbol("note_4", page.note(500, B4))]


def test_a_bar_line_and_a_note_after_it_that_were_passed_over_are_put_in():
    page = _Page()
    voice = _between_two(page)
    page.note(300, C5)
    assert _said(page.read(voice, bars=(200,))) == "4@100,140 | 4@300,130 4@500,140"


def test_a_head_with_a_stem_that_no_note_has_is_a_note():
    page = _Page()
    voice = _between_two(page)
    page.note(300, C5)
    out = page.read(voice)
    assert _said(out) == "4@100,140 4@300,130 4@500,140"
    assert out[1].lift == ""  # not told before its place on the staff is


def test_a_note_read_in_the_other_hand_is_that_ones_on_whose_staff_it_stands():
    page = _Page()
    below = [_symbol("note_4", page.note(x, 460), hand="lower") for x in (100, 500)]
    voice = _between_two(page)
    stray = _symbol("note_4", page.note(300, C5), hand="lower")
    joined = [_symbol("chord"), below[0], stray, voice[1], _symbol("chord"), below[1]]
    assert _said(page.read([voice[0], *joined])) == (
        "4@100,140&4_@100,460 4@300,130 4@500,140&4_@500,460"
    )


def test_a_note_that_stands_on_the_staff_of_another_part_stays_in_its_own():
    page = _Page()
    voice = [*_between_two(page), _symbol("note_4", page.note(300, 460))]
    below = [_symbol("note_4", page.note(x, 460), hand="lower") for x in (100, 500)]
    heads = page.black, page.white
    out, _other = with_notes_passed_over([voice, below], STAVES, heads, [()], page.ink > 0, SPACE)
    assert _said(out) == "4@100,140 4@500,140 4@300,460"


def test_two_voices_on_one_pitch_side_by_side_are_two_notes_and_no_three():
    """homr sees both at the first of the heads: the second is no note passed over."""
    page = _Page()
    voice = _between_two(page)
    page.note(300, B4, up=False)
    page.beam(277, 377, B4 + 60)
    page.note(326, B4)
    both = [
        _symbol("note_4", (300, B4)),
        _symbol("chord"),
        _symbol("note_8", (300, B4), hand="upper2"),
    ]
    said = _said(page.read([voice[0], *both, voice[1]]))
    assert said == "4@100,140 4@326,140&8'@300,140 4@500,140"


@pytest.mark.parametrize("count", [1, 2, 3])
def test_a_note_under_beams_is_as_short_as_they_are_many(count):
    page = _Page()
    voice = _between_two(page)
    page.note(300, C5)
    page.note(400, C5)
    page.beam(300, 400, C5 - 70, count)
    rhythm = 4 * 2**count
    assert _said(page.read(voice)) == (f"4@100,140 {rhythm}@300,130 {rhythm}@400,130 4@500,140")


@pytest.mark.parametrize("up", [True, False])
@pytest.mark.parametrize("count", [1, 2])
def test_a_note_with_flags_is_as_short_as_they_are_many(count, up):
    page = _Page()
    voice = _between_two(page)
    page.note(300, C5, up=up)
    page.flags(300, C5, count, up=up)
    assert _said(page.read(voice)) == f"4@100,140 {4 * 2**count}@300,130 4@500,140"


def test_the_short_lines_that_cross_a_stem_are_no_flags():
    page = _Page()
    voice = _between_two(page)
    page.note(300, 280, stem=60)  # five spaces under the staff
    for y in range(200, 290, SPACE):
        page.ink[y : y + 5, 280:325] = 1
    assert _said(page.read(voice)) == "4@100,140 4@300,280 4@500,140"


def test_what_is_more_than_the_flags_of_the_shortest_note_is_none():
    page = _Page()
    voice = _between_two(page)
    page.note(300, 280, stem=150)
    page.short_lines(300, 200, 220, 240, 260, 280)
    for at in range(6):
        page.ink[135 + 20 * at : 142 + 20 * at, 312:335] = 1
    assert _said(page.read(voice)) == "4@100,140 4@300,280 4@500,140"


def test_a_head_between_two_staves_is_on_the_one_its_short_lines_lead_from():
    page = _Page()
    voice = [*_between_two(page), _symbol("note_4", page.note(700, 440), hand="lower")]
    page.note(300, 320)  # nearer to the lower staff, seven spaces under the upper one
    page.note(400, 320)
    page.short_lines(400, 320, 340, 360, 380)
    page.note(600, 320)  # no staff's
    page.short_lines(300, *range(200, 321, SPACE))
    said = "4@100,140 4@300,320 4_@400,320 4@500,140 4_@700,440"
    assert _said(page.read(voice)) == said


def test_the_dots_beside_a_head_are_its_notes():
    page = _Page()
    voice = _between_two(page)
    page.note(300, B4)
    page.dot(323, B4 - 10)  # over the line that the note is on
    page.dot(345, B4 - 10)  # far from the head, but not from the first dot
    page.dot(300, B4 + 25)  # a staccato's
    page.dot(400, B4 - 10)

    page.note(700, B4)
    page.dot(723, B4 + 30)  # two spaces under its note
    assert _said(page.read(voice)) == "4@100,140 4..@300,140 4@500,140 4@700,140"


def test_a_note_that_was_read_without_its_dots_has_them():
    page = _Page()
    voice = [
        _symbol("note_4", page.note(100, B4)),
        _symbol("note_2", page.head(300, C5, white=True)),
    ]
    voice += [_symbol("note_8.", page.note(500, B4)), _symbol("note_8G", page.note(700, B4))]
    page.dot(123, B4 - 10)
    page.dot(323, C5)
    page.dot(341, C5)
    page.dot(723, B4 - 10)  # a small note's is not read
    page.dot(200, B4)
    assert _said(page.read(voice)) == "4.@100,140 2..@300,130 8.@500,140 8G@700,140"


def test_the_dots_of_a_repeat_sign_are_not_the_last_notes():
    page = _Page()
    voice = [_symbol("note_4", page.note(100, B4))]
    page.dot(134, B4 - 10)
    page.dot(134, B4 + 10)
    assert _said(page.read(voice)) == "4@100,140"


@pytest.mark.parametrize(
    ("down", "said"),
    [
        (7, "8.@100,140&4'@100,160"),
        (8, "8@100,140&4.'@100,160"),  # as near to both, but for a line's width
        (10, "8@100,140&4.'@100,160"),
        (14, "8@100,140&4.'@100,160"),
    ],
)
def test_a_dot_is_that_of_the_nearer_head_and_the_lower_ones_between_two(down, said):
    """The stem of each of them is a third away from the other, and no stem of that one's."""
    page = _Page()
    voice = [_symbol("note_8", page.note(100, B4)), _symbol("chord")]
    voice.append(_symbol("note_4", page.note(100, B4 + 20, up=False), "G4", "upper2"))
    page.ink[B4 + down - 4 : B4 + down + 4, 119:127] = 1
    assert _said(page.read(voice)) == said


def _of_two_voices(page: _Page) -> tuple[int, int]:
    """A head with a stem up, under a beam to the next note, and one down."""
    page.note(300, B4)
    page.note(360, B4)
    page.beam(300, 360, B4 - 70)
    page.ink[B4 : B4 + 70, 287:289] = 1
    return 300, B4


@pytest.mark.parametrize(("read", "other"), [("note_8", "4."), ("note_4", "8"), ("note_4.", "8")])
def test_a_head_with_a_stem_each_way_is_a_note_of_two_voices(read, other):
    """Each is as long as its own stem says, and the dot is the longer one's."""
    page = _Page()
    voice = _between_two(page)
    voice.insert(1, _symbol("note_8", (360, B4)))
    voice.insert(1, _symbol(read, _of_two_voices(page)))
    page.dot(323, B4 - 10)
    own = "8" if other == "4." else "4."
    assert (
        _said(page.read(voice)) == f"4@100,140 {own}@300,140&{other}'@300,140 8@360,140 4@500,140"
    )


def test_a_piece_of_the_beam_at_the_end_of_a_second_stem_is_no_head_that_ends_it():
    page = _Page()
    voice = _between_two(page)
    voice.insert(1, _symbol("note_8", (360, B4)))
    voice.insert(1, _symbol("note_8", _of_two_voices(page)))
    page.ink[198:210, 262:289] = 1
    page.black.append((262, 198, 289, 210))
    assert "8@300,140&4'@300,140" in _said(page.read(voice))


def test_the_second_note_of_a_head_is_of_the_chord_on_its_stem():
    """homr read the head for the voice under it alone."""
    page = _Page()
    voice = _between_two(page)
    shared = _of_two_voices(page)
    voice.insert(1, _symbol("note_8", (360, B4)))
    chord = [_symbol("note_8", page.head(300, 110)), _symbol("chord")]
    voice[1:1] = [*chord, _symbol("note_4", shared, hand="upper2")]
    said = _said(page.read(voice)).split()
    assert said[1] == "8@300,110&4'@300,140&8@300,140"


@pytest.mark.parametrize("up", [True, False])
def test_the_ink_of_a_chord_whose_heads_touch_is_no_second_stem(up):
    page = _Page()
    voice = _between_two(page)
    page.note(300, 94, 117, B4, up=up)
    side = 292 if up else 304
    page.ink[94:B4, side : side + 5] = 1
    chord = [_symbol("note_4", (300, y)) for y in (94, 117, B4)]
    voice[1:1] = [chord[0], _symbol("chord"), chord[1], _symbol("chord"), chord[2]]
    assert "'" not in _said(page.read(voice))


def test_the_ink_of_two_voices_whose_heads_touch_is_no_second_stem_of_either():
    page = _Page()
    voice = _between_two(page)
    upper, lower = page.note(300, 116), page.note(300, B4, up=False)
    page.ink[105:152, 304:309] = 1
    voice[1:1] = [
        _symbol("note_4", upper),
        _symbol("chord"),
        _symbol("note_4", lower, hand="upper2"),
    ]
    assert _said(page.read(voice)) == "4@100,140 4@300,116&4'@300,140 4@500,140"


def test_a_head_that_two_notes_were_read_at_gets_no_third():
    page = _Page()
    place = _of_two_voices(page)
    voice = [_symbol("note_8", place), _symbol("chord"), _symbol("note_4", place, hand="upper2")]
    voice.append(_symbol("note_8", (360, B4)))
    assert _said(page.read(voice)) == "8@300,140&4'@300,140 8@360,140"
    page.dot(323, B4 - 10)  # the longer one's
    assert _said(page.read(voice)) == "8@300,140&4.'@300,140 8@360,140"


def test_a_white_head_with_a_stem_each_way_is_as_long_as_it_was_read():
    page = _Page()
    voice = [_symbol("note_4", page.note(100, B4))]
    voice.append(_symbol("note_2", page.head(300, B4, white=True)))
    page.ink[B4 - 70 : B4, 311:313] = page.ink[B4 : B4 + 70, 287:289] = 1
    assert _said(page.read(voice)) == "4@100,140 2@300,140"


def test_a_note_that_was_read_with_a_dot_too_many_has_those_beside_it():
    page = _Page()
    voice = _between_two(page)
    page.dot(123, B4 - 10)
    voice[0].rhythm = "note_4.."
    assert _said(page.read(voice)) == "4.@100,140 4@500,140"


def test_a_dot_that_was_read_and_is_not_seen_stays():
    page = _Page()
    voice = [_symbol("note_4..", page.note(100, B4))]
    page.dot(140, B4 - 10)  # farther than a dot is from its head
    assert _said(page.read(voice)) == "4..@100,140"


def test_what_is_not_all_of_a_note_is_none():
    page = _Page()
    voice = _between_two(page)
    page.head(200, C5)  # no stem
    page.head(260, C5, wide=9)
    page.ink[C5 - 70 : C5, 267:269] = 1  # narrow as a letter
    page.note(320, C5 + 5)  # on no line or space
    page.head(400, C5, white=True)
    page.ink[C5 - 70 : C5, 411:413] = 1
    assert _said(page.read(voice)) == "4@100,140 4@500,140"


class _HalfNotes(_Page):
    """A page with a half note that was read at each end, and room for more between."""

    def __init__(self) -> None:
        super().__init__()
        self.voice = [_symbol("note_2", self.half(x, B4)) for x in (100, 500)]

    def half(self, x: int, *ys: int, stem: int = 70, wide: int = 13) -> tuple[int, int]:
        """A half note, or a chord of them, with its stem up; where the first of its heads is."""
        for y in ys:
            self.head(x, y, wide=wide, white=True)
        self.ink[min(ys) - stem : max(ys), x + 11 : x + 13] = 1
        return x, ys[0]

    def said(self) -> str:
        """What is read between the two."""
        said = _said(self.read(self.voice))
        assert said.startswith("2@100,140") and said.endswith("2@500,140")
        return said[len("2@100,140") : -len("2@500,140")].strip()


def test_a_white_head_with_a_stem_is_a_half_note_and_keeps_its_dot():
    page = _HalfNotes()
    page.half(300, C5)
    page.half(400, C5, stem=46)
    page.dot(423, C5)
    assert page.said() == "2@300,130 2.@400,130"


def test_a_ring_with_a_short_line_or_unlike_the_other_half_notes_is_none():
    page = _HalfNotes()
    page.half(200, C5, stem=42)
    page.half(260, C5, wide=10)
    page.head(330, C5, white=True)
    page.half(400, C5 + 5)  # on no line or space
    assert page.said() == ""


@pytest.mark.parametrize("ring", [(325, 90), (300, 110), (320, 90)])
def test_a_ring_on_the_stem_of_a_black_note_is_no_half_note(ring):
    """Its beams or its flags close it off."""
    page = _HalfNotes()
    page.voice.insert(1, _symbol("note_4", page.note(300, G4)))
    page.head(*ring, white=True)
    assert page.said() == "4@300,160"


@pytest.mark.parametrize(
    ("x", "pitch", "read"),
    [
        (325, "_", "16@300,160"),
        (325, "C6", "16@300,160&2@325,104"),  # another voice's
        (345, "_", "16@300,160&2@345,104"),
    ],
)
def test_a_half_note_read_at_what_two_flags_close_off_was_made_up(x, pitch, read):
    """It is at the stem, and homr could not tell its pitch."""
    page = _HalfNotes()
    short = _symbol("note_16", page.note(300, G4))
    ring = page.head(x, 104, white=True)
    page.voice[1:1] = [short, _symbol("chord"), _symbol("note_2", ring, pitch, hand="upper2")]
    assert page.said().replace("'", "") == read


@pytest.mark.parametrize(
    ("x", "y", "up", "stem"),
    [
        (224, B4, False, 70),  # beside it, on the space under it
        (228, C5 - 2, False, 70),  # beside it, as high
        (232, 80, False, 70),
        (176, 90, True, 70),
        (200, 190, True, 40),
    ],
)
def test_a_black_note_of_another_voice_beside_a_white_head_is_not_on_its_stem(x, y, up, stem):
    page = _HalfNotes()
    page.half(200, C5)
    page.voice.insert(1, _symbol("note_4", page.note(x, y, up=up, stem=stem)))
    assert "2@200,130" in page.said().replace("'", "")


def test_a_white_head_on_the_stem_of_a_half_note_is_of_that_chord():
    page = _HalfNotes()
    page.voice.insert(1, _symbol("note_2", page.half(300, B4, G4)))
    assert page.said() == "2@300,140&2@300,160"


def test_a_white_head_is_not_of_a_chord_of_black_ones():
    page = _HalfNotes()
    page.voice.insert(1, _symbol("note_4", page.note(300, G4)))
    page.head(300, C5, white=True)
    assert page.said() == "4@300,160"


def test_a_white_head_that_any_note_has_is_no_half_note_more():
    page = _HalfNotes()
    page.voice.insert(1, _symbol("note_1", page.half(300, B4)))
    assert page.said() == "1@300,140"


def test_a_black_note_without_a_head_takes_no_white_one():
    page = _HalfNotes()
    page.half(300, B4)
    page.voice.insert(1, _symbol("note_4", (250, B4)))
    assert page.said() == "4@250,140 2@300,140"


def test_a_white_head_is_no_second_note_where_one_was_read_that_has_none():
    page = _HalfNotes()
    page.half(300, C5)
    page.voice.insert(1, _symbol("note_2", (340, B4), "F5"))
    assert page.said() == "2@340,140"
    page.voice[1] = _symbol("note_2", (340, LOWER + 40), hand="lower")
    assert page.said() == "2@300,130 2_@340,440"


def test_nothing_is_put_on_a_staff_of_no_hand_or_a_page_of_no_notes():
    page = _Page()
    voice = _between_two(page)
    page.note(300, LOWER + 40)
    assert _said(page.read(voice)) == "4@100,140 4@500,140"
    alone = _Page()
    alone.note(300, C5)
    assert _said(alone.read([_symbol("note_4", (100, B4))])) == "4@100,140"


def test_a_head_on_the_stem_of_a_chord_is_of_that_chord():
    page = _Page()
    page.note(100, B4)
    page.note(300, G4, C5, G4 - 60)
    voice = [
        _symbol("note_4", (100, B4)),
        _symbol("note_12.", (300, G4), "G4", "upper2"),
        _symbol("chord"),
        _symbol("note_12.", (300, G4 - 60), "F5", "upper2"),
    ]
    assert _said(page.read(voice)) == "4@100,140 12.'@300,160&12.'@300,130&12.'@300,100"


def test_a_head_on_the_other_side_of_a_chords_stem_is_of_that_chord_too():
    page = _Page()
    voice = _between_two(page)
    page.note(300, G4)
    page.head(324, A4)
    voice.insert(1, _symbol("note_8", (300, G4), "G4"))
    assert _said(page.read(voice)) == "4@100,140 8@300,160&8@324,150 4@500,140"


def test_a_chord_nobody_read_is_put_in_whole():
    page = _Page()
    voice = _between_two(page)
    page.note(300, G4 - 60, C5, G4)
    said = _said(page.read(voice)).split()
    assert said[0] == "4@100,140" and said[2] == "4@500,140"
    assert sorted(said[1].split("&")) == ["4@300,100", "4@300,130", "4@300,160"]


def test_a_note_right_over_another_with_a_stem_of_its_own_is_a_second_voices():
    page = _Page()
    voice = _between_two(page)
    page.note(300, C5 - 20)
    page.note(300, G4 + 20, up=False)
    voice.insert(1, _symbol("note_4", (300, C5 - 20), "E5"))
    assert _said(page.read(voice)) == "4@100,140 4@300,110&4'@300,180 4@500,140"


def test_notes_of_one_pitch_each_seen_at_the_head_before_move_on_in_order():
    page = _Page()
    heads = [page.note(x, B4) for x in (100, 200, 300, 400)]
    voice = [
        _symbol("note_4", heads[0]),
        _symbol("note_8.", (140, B4)),
        _symbol("note_16", (170, B4)),
        _symbol("barline"),
        _symbol("note_2.", (200, B4)),
    ]
    voice[-1].rhythm = "note_8"
    assert _said(page.read(voice)) == "4@100,140 8.@200,140 16@300,140 | 8@400,140"
    assert voice[1].image_coordinates == (140, B4)  # what homr read is not changed


def test_half_notes_move_on_to_the_white_heads_as_black_ones_do_to_theirs():
    page = _HalfNotes()
    page.half(200, B4)
    page.voice[1:1] = [_symbol("note_2", (130, B4)), _symbol("note_2", page.half(300, B4))]
    page.half(400, B4)
    page.voice.insert(3, _symbol("note_2", (310, B4)))
    page.voice.insert(4, _symbol("note_4", (450, B4)))
    page.note(450, B4)
    assert page.said() == "2@200,140 2@300,140 2@400,140 4@450,140"


def test_notes_seen_at_the_head_after_move_back_in_order():
    page = _Page()
    heads = [page.note(x, B4) for x in (100, 200, 300)]
    voice = [
        _symbol("note_4", heads[1]),
        _symbol("note_8", heads[2]),
        _symbol("note_16", (350, B4)),
    ]
    assert _said(page.read(voice)) == "4@100,140 8@200,140 16@300,140"


def _slipped(page: _Page, *pitches: str) -> list[Any]:
    """Four notes read: the second has no head, and the third is seen at the second's."""
    known = [page.note(100, B4), page.note(200, A4), page.note(400, B4)]
    first, second, third, fourth = pitches
    return [
        _symbol("note_4", known[0], first),
        _symbol("note_8", (150, B4), second),
        _symbol("note_8", known[1], third),
        _symbol("note_4", known[2], fourth),
    ]


def test_notes_move_on_where_each_comes_to_a_head_of_its_own_pitch():
    page = _Page()
    voice = _slipped(page, "B4", "A4", "C5", "B4")
    page.note(300, C5)
    assert _said(page.read(voice)) == "4@100,140 8@200,150 8@300,130 4@400,140"


@pytest.mark.parametrize(
    ("pitches", "left"),
    [
        (("B4", "A4", "A4", "B4"), 160),  # the third would come to a head of another pitch
        (("B4", "D5", "A4", "B4"), 150),  # the second is far from the head it would come to
    ],
)
def test_notes_stay_where_moving_on_takes_them_from_their_pitch(pitches, left):
    page = _Page()
    voice = _slipped(page, *pitches)
    page.note(300, left)
    assert f"4@300,{left}" in _said(page.read(voice))


def test_notes_that_were_read_as_quite_others_do_not_move_on():
    """The head left over is the third's by its pitch, but the second's would be three steps off."""
    page = _Page()
    voice = _slipped(page, "B4", "D5", "A5", "B4")
    page.note(300, 80)
    page.short_lines(300, 80)
    assert "4@300,80" in _said(page.read(voice))


def test_of_the_notes_before_and_after_a_head_the_fewer_move():
    page = _Page()
    known = [page.note(x, B4) for x in (100, 200, 300, 500)]
    voice = [
        _symbol("note_8", (75, B4)),
        *(_symbol("note_4", place) for place in known[:3]),
        _symbol("note_16", (470, B4)),
        _symbol("note_4", known[3]),
    ]
    page.note(400, B4)
    said = "4@100,140 4@200,140 4@300,140 16@400,140 4@500,140"  # the first was read twice
    assert _said(page.read(voice)) == said


def test_a_chord_takes_no_head_that_is_left_over():
    page = _Page()
    voice = _between_two(page)
    page.note(300, C5)
    lost = [_symbol("note_8", (275, C5), "C5"), _symbol("chord"), _symbol("note_8", (275, C5))]
    out = _said(page.read([voice[0], *lost, voice[1]]))
    assert out == "4@100,140 4@300,130 4@500,140"  # the chord was made up


def test_a_head_on_no_line_is_none_even_where_a_note_was_read_past_the_staves_end():
    page = _Page()
    voice = [*_between_two(page), _symbol("note_4", page.note(985, B4))]
    page.note(300, C5 + 5)
    assert len(page.read(voice)) == 3


def test_a_black_note_seen_where_there_is_no_head_was_made_up():
    page = _Page()
    voice = _between_two(page)
    made_up = _symbol("note_8", (300, C5), "C5")
    assert _said(page.read([voice[0], made_up, voice[1]])) == "4@100,140 4@500,140"
    beside = [_symbol("note_8", (500, C5 - 40), "G5"), _symbol("chord"), voice[1]]
    assert _said(page.read([voice[0], *beside])) == "4@100,140 4@500,140"


def test_a_chord_that_was_read_twice_is_there_once():
    page = _Page()
    voice = _between_two(page)
    chord = page.note(300, C5, G4)
    once = [_symbol("note_8", chord, "C5"), _symbol("chord"), _symbol("note_8", (300, G4), "G4")]
    again = [
        _symbol("note_8", (322, C5), "C5"),
        _symbol("chord"),
        _symbol("note_8", (322, G4), "G4"),
    ]
    said = "4@100,140 8@300,130&8@300,160 4@500,140"
    assert _said(page.read([voice[0], *once, *again, voice[1]])) == said
    low = _symbol("note_8", (322, C5), "C5", "lower")  # another hand's may be there too
    assert "8_@322,130" in _said(page.read([voice[0], *once, low, voice[1]]))


def test_where_most_notes_of_a_hand_have_no_head_none_of_them_was_made_up():
    page = _Page()
    voice = _between_two(page)
    lost = [_symbol("note_8", (x, C5), "C5") for x in (200, 300)]
    assert len(page.read([voice[0], *lost, voice[1]])) == 4
    low = [_symbol("note_8", (300, LOWER + 30), "C3", "lower")]
    assert len(page.read([voice[0], *low, voice[1]])) == 3


def test_a_note_beside_the_head_of_another_was_made_up_where_no_ink_is_left_for_it():
    page = _Page()
    voice = _between_two(page)
    voice += [_symbol("chord"), _symbol("note_4", page.note(500, B4 - 20), "D5")]
    voice.insert(1, _symbol("note_8", (478, C5), "C5"))
    page.ink[C5 - 60 : C5 + 60, 473:480] = 1  # a stem is none, nor is a speck
    page.ink[C5 - 5 : C5 + 6, 460:471] = 1
    assert _said(page.read(voice)) == "4@100,140 4@500,140&4@500,120"
    page.ink[C5 - 11 : C5 + 11, 455:478] = 1  # a head that was not told, for it is of no such shape
    assert _said(page.read(voice)) == "4@100,140 8@478,130 4@500,140&4@500,120"


def test_a_note_beside_a_head_that_no_note_has_stays():
    page = _Page()
    voice = _between_two(page)
    page.head(300, C5)  # without a stem: it is not put in
    voice.insert(1, _symbol("note_8", (278, C5), "C5"))
    assert _said(page.read(voice)) == "4@100,140 8@278,130 4@500,140"


def test_a_note_beside_a_white_head_may_be_the_second_one_there():
    page = _Page()
    voice = _between_two(page)
    ring = _symbol("note_2", page.note(300, C5, stem=0), "C5")
    page.white, page.black = page.black[-1:], page.black[:-1]
    voice[1:1] = [ring, _symbol("chord"), _symbol("note_4", (303, C5), "D5", "upper2")]
    voice += [_symbol("note_4", page.note(x, B4), hand="upper2") for x in (700, 800)]
    assert "4'@303,130" in _said(page.read(voice))


@pytest.mark.parametrize(
    ("rhythm", "pitch", "place"),
    [
        ("note_2", "C5", (300, C5)),  # a white head may not have been found
        ("note_8G", "C5", (300, C5)),  # nor a small one
        ("note_8", "_", (300, C5)),  # nobody knows what it is, and it lasted so long
        ("rest_8", "_", (300, C5)),
    ],
)
def test_a_note_that_may_be_there_all_the_same_stays(rhythm, pitch, place):
    page = _Page()
    voice = _between_two(page)
    out = page.read([voice[0], _symbol(rhythm, place, pitch), voice[1]])
    assert len(out) == 3

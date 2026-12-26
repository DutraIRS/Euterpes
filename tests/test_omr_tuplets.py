"""Tuplets are those the page's figures show, over the notes that then fill their bar."""

from __future__ import annotations

import threading
from collections.abc import Sequence
from fractions import Fraction
from typing import Any

import pytest

from euterpes import omr_tuplets
from euterpes.omr_beams import Head, Stem
from euterpes.omr_brackets import Bracket
from euterpes.omr_columns import Loose
from euterpes.omr_staves import THREADS_VARIABLE
from euterpes.omr_timing import TimedBar, TimedChord
from euterpes.omr_tuplets import Drawn, Figured, is_on, tuplet_figures, with_tuplets_as_printed
from euterpes.omr_words import Line, Staff

vocabulary = pytest.importorskip("homr.transformer.vocabulary")

SPACE = 20.0
STAVES = [(100.0, 180.0), (300.0, 380.0)]
"""From where to where the upper and the lower staff go, down the page."""
STEP = 60.0

Group = tuple[int, str]
"""So many notes, or rests, of this rhythm, or of these by turns; those shorter than a crotchet
are under one beam."""


class _Page:
    """A page of one line of music, its notes put down one after another."""

    def __init__(self) -> None:
        self.parts: list[list[Any]] = [[]]
        self.beam: dict[tuple[int, int], int] = {}  # by where its stem stands and ends
        self.beams = 0
        self.seem: set[tuple[float, float]] = set()  # where two stems seem to be under one
        self.heads: dict[tuple[float, float], Head] = {}
        self.down: set[Head] = set()  # the heads whose stem goes down
        self.together: dict[int, list[Any]] = {}  # those that begin with a note, by its id
        self.figures: list[Line] = []
        self.brackets: dict[Line, Bracket] = {}  # of the figures that stand in one
        self.texts: list[tuple[str, float, float]] = []  # what is read where one looks for it
        self.looked: list[tuple[float, float, float, float]] = []
        self.apart = False  # whether a stem is looked for at the heads it goes down from too
        self.through: set[Head] = set()  # those another voice's stem ends beside
        self.left = 100.0
        self.step = STEP
        self.lower = 0.0  # how far down the page the notes put down next are

    def bar(self, *upper: Group, lower: Sequence[Group] = (), over: str = "", at: int = 0) -> None:
        """A bar of the last part, with the figure ``over`` its group at the place ``at``."""
        begun: dict[float, list[Any]] = {}
        for staff, groups in enumerate((upper, lower)):
            across = self.left
            for index, (count, rhythm) in enumerate(groups):
                places = [across + self.step * k for k in range(count)]
                across += self.step * count
                self.beams += 1
                rhythms = rhythm.split()
                for k, x in enumerate(places):
                    begun.setdefault(x, []).append(
                        self._symbol(rhythms[k % len(rhythms)], x, staff)
                    )
                if over and staff == 0 and index == at:
                    self.figure(over, (places[0] + places[-1]) / 2)
        for _x, chord in sorted(begun.items()):
            for symbol in chord:
                self.parts[-1] += [vocabulary.EncodedSymbol("chord"), symbol]
        self.sign("barline")
        self.left += STEP * max(sum(count for count, _ in own) for own in (upper, lower)) + 40

    def _symbol(self, rhythm: str, x: float, staff: int) -> Any:
        position = ("upper", "lower")[staff]
        symbol = vocabulary.EncodedSymbol(rhythm, "C4", position=position)
        y = STAVES[staff][0] + 50 + 400 * (len(self.parts) - 1) + self.lower
        symbol.image_coordinates = (x, y)
        if rhythm.startswith("note"):
            self.heads[x, y] = (int(x) - 12, int(y) - 9, int(x) + 12, int(y) + 9)
            if symbol.remove_tuplet().get_duration().fraction < Fraction(1, 4):
                self.beam[int(x) + 12, int(y) - 59] = self.beams
        return symbol

    def figure(self, text: str, x: float, y: float = 60.0) -> None:
        self.figures.append(Line(text, x - 6, y - 10, x + 6, y + 10))

    def bracket(self, text: str, first: Any, last: Any, turned: int = 1, y: float = 60.0) -> None:
        """A figure in a bracket over two notes and those between, or under them."""
        left, right = (each.image_coordinates[0] for each in (first, last))
        self.figure(text, (left + right) / 2, y)
        self.brackets[self.figures[-1]] = Bracket(left - 10, right + 10, turned, (y, y))

    def text_in(self, box: tuple[float, float, float, float]) -> str:
        """What stands in a box on the page, its middle in it."""
        self.looked.append(box)
        left, top, right, bottom = box
        return "".join(t for t, x, y in self.texts if left < x < right and top < y < bottom)

    def sign(self, rhythm: str) -> None:
        self.parts[-1].append(vocabulary.EncodedSymbol(rhythm))

    def read(
        self,
        reach: Sequence[tuple[float, float]] = STAVES,
        goes_on: Fraction | None = None,
        lines: Sequence[Sequence[tuple[float, float]]] | None = None,
    ) -> list[list[str]]:
        """The rhythms of each part's notes and rests once its tuplets are as printed."""

        def stem(heads: tuple[Head, ...], up: bool | None) -> Stem | None:
            ways = {head not in self.down for head in heads if head not in self.through}
            if self.apart and (len(ways) > 1 or (up is not None and up not in ways)):
                return None
            highest = min(heads, key=lambda head: head[1])
            goes_up = highest not in self.down if up is None else up
            across = highest[2] if goes_up else highest[0]
            if (across, highest[1] - 50) not in self.beam and not goes_up:  # its beam hangs low
                self.beam[across, highest[1] + 80] = self.beam.get((highest[2], highest[1] - 50), 0)
            return Stem(across, highest[1] - 50 if goes_up else highest[1] + 80, goes_up)

        def joined(one: Stem, other: Stem) -> bool:
            if (one.x, other.x) in self.seem:
                return True
            return self.beam.get((one.x, one.tip), -1) == self.beam.get((other.x, other.tip), -2)

        chords = [
            [self.together.get(id(each), [each]) for each in part if each.rhythm != "chord"]
            for part in self.parts
        ]
        drawn = Drawn(self.heads, stem, joined, self.brackets.get, SPACE, self.text_in)
        self.figured: list[Figured] = []
        self.timed: list[TimedBar] = []
        left = with_tuplets_as_printed(
            self.parts,
            chords,
            self.figures,
            drawn,
            lines or [reach],
            self.figured,
            self.timed,
            goes_on,
        )
        return [
            [each.rhythm for each in part if each.rhythm.startswith(("note", "rest"))]
            for part in left
        ]

    def begins(self, staff: int) -> dict[int, str]:
        """When each note of a staff begins in the last bar that is timed, by where it was seen."""
        return {
            chord.places[0][0]: str(chord.onset)
            for on, voice in self.timed[-1].voices
            for chord in voice
            if on == staff
        }


def _in_common_time() -> _Page:
    """A page whose first two bars tell how long the others are."""
    page = _Page()
    page.bar((4, "note_4"))
    page.bar((4, "note_4"))
    return page


PLAIN = ["note_4"] * 8


def test_a_five_over_five_notes_read_in_threes_makes_them_five_in_the_time_of_four():
    page = _in_common_time()
    page.bar((3, "note_4"), (5, "note_24"), over="5", at=1)
    assert page.read() == [[*PLAIN, *["note_4"] * 3, *["note_20"] * 5]]


def test_a_three_over_quavers_read_plain_makes_them_a_triplet():
    page = _in_common_time()
    page.bar((3, "note_4"), (3, "note_8"), over="3", at=1)
    assert page.read() == [[*PLAIN, *["note_4"] * 3, *["note_12"] * 3]]


def test_notes_read_in_threes_under_no_figure_are_plain_where_they_then_fill_the_bar():
    page = _in_common_time()
    page.bar((3, "note_4"), (4, "note_24"))
    assert page.read() == [[*PLAIN, *["note_4"] * 3, *["note_16"] * 4]]


def test_a_bar_without_notes_has_no_figure_over_it():
    """Two bar lines side by side, as at a page's first repeat."""
    page = _in_common_time()
    page.sign("barline")
    page.bar((3, "note_4"), (3, "note_8"), over="3", at=1)
    assert page.read() == [[*PLAIN, *["note_4"] * 3, *["note_12"] * 3]]


def test_a_bar_with_no_figure_and_nothing_read_in_threes_is_left_alone():
    """Six quavers more than fill it, and as triplets would; nobody printed any."""
    page = _in_common_time()
    page.bar((2, "note_4"), (3, "note_8"), (3, "note_8"))
    assert page.read() == [[*PLAIN, *["note_4"] * 2, *["note_8"] * 6]]


def test_a_digit_over_no_notes_of_its_number_leaves_a_bar_that_adds_up():
    """A sign read as a 7: seven in the time of eight and three in that of two would fill it too."""
    page = _in_common_time()
    mixed = "note_8 note_16 note_16"
    page.bar((1, "rest_16"), (3, "note_16"), (3, mixed), (4, "note_16"), (3, mixed))
    page.figure("7", page.left - 40 - STEP * 7.5)
    (rhythms,) = page.read()
    sixteenths = ["note_16"]
    assert rhythms[8:12] == ["rest_16", *sixteenths * 3]
    assert rhythms[12:] == [*mixed.split(), *sixteenths * 4, *mixed.split()]


def test_the_figure_of_one_bar_says_nothing_of_the_next():
    page = _in_common_time()
    page.bar((3, "note_4"), (3, "note_8"), over="3", at=1)
    page.bar((2, "note_4"), (3, "note_8"), (3, "note_8"))
    (rhythms,) = page.read()
    assert rhythms[11:] == ["note_12"] * 3 + ["note_4"] * 2 + ["note_8"] * 6


def test_a_staff_that_lacks_a_note_does_not_keep_the_others_figures_from_them():
    page = _in_common_time()
    page.bar((3, "note_4"), (5, "note_16"), lower=[(3, "note_4")], over="5", at=1)
    (rhythms,) = page.read()
    assert rhythms.count("note_20") == 5 and rhythms.count("note_4") == 14


@pytest.mark.parametrize("lower", [[(5, "note_4")], [(1, "note_4."), (6, "note_4")]])
def test_a_voice_that_is_full_with_plain_notes_has_them_whatever_the_other_staff_has(lower):
    page = _in_common_time()
    page.bar((3, "note_4"), (4, "note_24"), lower=lower)
    (rhythms,) = page.read()
    assert rhythms.count("note_16") == 4


def test_a_voice_that_plain_notes_overfill_stays_as_it_was_read():
    """Dotted crotchets with their stems slashed: twelve notes in threes, and no figure."""
    page = _in_common_time()
    page.bar((4, "note_6."), lower=[(5, "note_4")])
    (rhythms,) = page.read()
    assert rhythms.count("note_6.") == 4


def test_a_staff_that_is_full_as_it_is_takes_a_finger_for_no_figure():
    """A 3 over a beam of three, in a bar whose other staff has a note too many."""
    page = _in_common_time()
    page.bar((2, "note_4"), (3, "note_8"), (1, "note_8"), lower=[(5, "note_4")], over="3", at=1)
    (rhythms,) = page.read()
    assert rhythms.count("note_8") == 4


def test_a_figure_at_the_middle_of_its_notes_is_theirs_in_a_bar_nothing_fills():
    page = _in_common_time()
    page.bar((1, "note_4"), (5, "note_16"), over="5", at=1)
    assert page.read() == [[*PLAIN, "note_4", *["note_20"] * 5]]


def _crossed(text: str, y: float = 70.0, count: int = 5) -> _Page:
    """A page with a text at the middle of its last beam that no search for digits found.

    The beam is at 91, 9 over the staff.
    """
    page = _in_common_time()
    page.bar((3, "note_4"), (count, "note_24"))
    begun = page.beams  # the last beam's
    across = [x for (x, _tip), beam in page.beam.items() if beam == begun]
    page.texts.append((text, (across[0] + across[-1]) / 2, y))
    return page


@pytest.mark.parametrize("text", ["5", "52", "15"])
def test_a_figure_that_a_slur_or_a_finger_runs_through_is_read_where_it_must_be(text: str):
    assert _crossed(text).read() == [[*PLAIN, *["note_4"] * 3, *["note_20"] * 5]]


@pytest.mark.parametrize(("text", "y"), [("4", 70.0), ("5a", 70.0), ("", 70.0), ("5", 20.0)])
def test_what_is_no_number_of_its_notes_or_far_from_them_is_no_crossed_figure(text: str, y: float):
    page = _crossed(text, y)
    assert page.read() == _crossed("").read()
    assert page.looked


def test_a_figure_that_is_crossed_is_read_under_a_beam_that_hangs_low():
    page = _in_common_time()
    page.bar((3, "note_4"), (5, "note_24"))
    page.down = {*list(page.heads.values())[-5:]}
    page.texts.append(("5", _last_notes(page, 3)[0].image_coordinates[0], 242.0))
    page.read()
    assert [len(each.places) for each in page.figured] == [5]


def test_the_crossed_figures_of_a_page_are_read_at_one_time_and_each_bar_has_its_own(monkeypatch):
    monkeypatch.setenv(THREADS_VARIABLE, "4")  # two at a time, whatever the computer has
    page = _in_common_time()
    for text, count, rhythm in (("5", 5, "note_24"), ("3", 3, "note_8")):
        page.bar((3, "note_4"), (count, rhythm))
        across = [x for (x, _tip), beam in page.beam.items() if beam == page.beams]
        page.texts.append((text, (across[0] + across[-1]) / 2, 70.0))
    first, second, asking = threading.Event(), threading.Event(), threading.Lock()
    met: list[bool] = []
    read_in = page.text_in

    def text_in(box: tuple[float, float, float, float]) -> str:
        with asking:
            leads = not first.is_set()
            first.set()
        if leads:
            met.append(second.wait(10))  # the first box is still being read when another is
        else:
            second.set()
        return read_in(box)

    page.text_in = text_in  # type: ignore[method-assign]
    fives, threes = [*["note_4"] * 3, *["note_20"] * 5], [*["note_4"] * 3, *["note_12"] * 3]
    assert page.read() == [[*PLAIN, *fives, *threes]]
    assert met == [True]


@pytest.mark.parametrize(("aside", "y"), [(0.0, -60.0), (-60.0, 70.0)])
def test_a_figure_known_elsewhere_does_not_keep_a_crossed_one_from_being_read(aside, y):
    page = _crossed("5")
    page.figure("2", page.texts[0][1] + aside, y)
    page.read()
    assert [len(each.places) for each in page.figured] == [5]


def test_a_number_over_a_beam_that_lacks_a_note_of_it_is_a_fingers():
    page = _in_common_time()
    page.bar((3, "note_4"), (3, "note_24 note_12 note_24"))
    across = [x for (x, _tip), beam in page.beam.items() if beam == page.beams]
    page.texts.append(("5", (across[0] + across[-1]) / 2, 70.0))
    page.read()
    assert page.looked
    assert page.figured == []


@pytest.mark.parametrize(
    ("left", "top", "on"), [(500, 90, True), (500, 85, False), (500, 181, False), (20, 120, False)]
)
def test_a_digit_is_on_a_staff_where_a_line_of_it_may_go_through_it(left, top, on):
    staff = Staff(100.0, 100.0, 900.0, 180.0)
    assert is_on(Line("3", left, top, left + 10.0, top + 14.0, 0.9), staff) is on


def test_a_figure_is_looked_for_only_where_none_was_found():
    page = _crossed("6")
    page.figure("5", page.texts[0][1], 70.0)
    assert page.read() == [[*PLAIN, *["note_4"] * 3, *["note_20"] * 5]]
    assert not page.looked


def test_a_figure_is_not_looked_for_in_a_bar_that_adds_up():
    page = _in_common_time()
    page.bar((3, "note_4"), (4, "note_16"))
    page.read()
    assert not page.looked


def test_a_beam_that_lacks_one_note_of_its_figure_is_a_tuplet_all_the_same():
    page = _in_common_time()
    page.bar((1, "note_4"), (4, "note_16"), over="5", at=1)
    assert page.read() == [[*PLAIN, "note_4", *["note_20"] * 4]]


def test_a_note_of_another_voice_among_those_of_a_beam_is_not_counted_with_them():
    page = _in_common_time()
    page.bar((1, "note_4"), (5, "note_16"), over="5", at=1)
    third = page.parts[0][-6]  # before the last three, each after its "chord", and the bar line
    page.beams += 1
    stray = page._symbol("note_16", third.image_coordinates[0] + STEP / 2, 0)
    page.down.add(page.heads[stray.image_coordinates])
    page.parts[0][-5:-5] = [vocabulary.EncodedSymbol("chord"), stray]
    (rhythms,) = page.read()
    assert (rhythms.count("note_20"), rhythms.count("note_16")) == (5, 1)


def test_a_beam_that_ended_at_the_note_before_goes_on_to_none_after_it():
    page = _in_common_time()
    page.bar((2, "note_8. note_16"), (3, "note_8 rest_8 note_8"), (4, "note_4"))
    first = page.left - 40 - 9 * STEP
    page.figure("3", first + 3 * STEP)
    page.beam = {place: beam for place, beam in page.beam.items() if place[0] < first + 2 * STEP}
    page.seem = {(first, first + 2 * STEP)}
    threes = ["note_12", "rest_12", "note_12"]
    assert page.read() == [[*PLAIN, "note_8.", "note_16", *threes, *["note_4"] * 4]]


def test_two_figures_over_one_long_beam_have_half_of_its_notes_each():
    page = _in_common_time()
    page.bar((10, "note_16"))
    last = page.left - 40 - STEP
    page.figure("5", last - 7 * STEP)
    page.figure("5", last - 2 * STEP)
    assert page.read() == [[*PLAIN, *["note_20"] * 10]]


@pytest.mark.parametrize(("count", "aside"), [(10, 6), (9, 6)], ids=["not at a half", "no halves"])
def test_a_figure_over_some_other_part_of_a_beam_is_no_tuplets(count: int, aside: int):
    page = _in_common_time()
    page.bar((1, "note_4"), (count, "note_16"))
    page.figure("5", page.left - 40 - STEP - aside * STEP)
    assert page.read() == [[*PLAIN, "note_4", *["note_16"] * count]]


def test_a_part_of_a_beam_that_does_not_last_like_a_tuplet_is_none():
    page = _in_common_time()
    page.bar((10, "note_8 note_16"))
    page.figure("5", page.left - 40 - STEP - 7 * STEP)
    assert page.read() == [[*PLAIN, *["note_8", "note_16"] * 5]]


def test_a_bar_is_not_filled_against_the_figure_over_its_notes():
    """Threes throughout would fill it, but five notes stand under a 5."""
    page = _in_common_time()
    page.bar((4, "note_4"), (5, "note_16"), (1, "note_8."), over="5", at=1)
    assert page.read() == [[*PLAIN, *["note_4"] * 4, *["note_20"] * 5, "note_8."]]


@pytest.mark.parametrize(
    ("groups", "figure"),
    [([(1, "note_8")] * 3, "5"), ([(4, "note_16")], "3")],
    ids=["under no beam", "more than the number"],
)
def test_only_a_beam_of_fewer_notes_may_lack_some(groups: list[Group], figure: str):
    """In a bar of too many notes, which says nothing of them."""
    page = _in_common_time()
    page.bar((1, "note_4."), *groups, (6, "note_1"))
    page.figure(figure, page.left - 40 - STEP * (6 + (1 + sum(count for count, _ in groups)) / 2))
    (rhythms,) = page.read()
    assert rhythms[9:-6] == [rhythm for count, rhythm in groups for _ in range(count)]


def test_a_figure_is_not_that_of_fewer_than_half_as_many_notes():
    """Three crotchets last as long as six quavers, but a 6 at their middle is another voice's."""
    page = _in_common_time()
    page.bar((3, "note_4"), over="6")
    assert page.read() == [[*PLAIN, *["note_4"] * 3]]


def test_a_figure_far_from_any_notes_it_could_be_for_is_no_tuplets():
    page = _in_common_time()
    page.bar((1, "note_4"), (3, "note_8"))
    page.figure("3", page.left - 150 - STEP * 2)
    assert page.read() == [[*PLAIN, "note_4", *["note_8"] * 3]]


def test_a_figure_far_over_the_notes_it_is_at_the_middle_of_is_no_tuplets():
    page = _in_common_time()
    page.bar((1, "note_4"), (3, "note_8"))
    page.figure("3", page.left - 100 - STEP, y=-40.0)
    assert page.read() == [[*PLAIN, "note_4", *["note_8"] * 3]]


def test_a_figure_may_stand_over_the_numbers_of_the_fingers():
    page = _in_common_time()
    page.bar((1, "note_4"), (3, "note_8"))
    page.figure("3", page.left - 100 - STEP, y=-10.0)
    assert page.read() == [[*PLAIN, "note_4", *["note_12"] * 3]]


@pytest.mark.parametrize("count", [4, 5])
def test_a_figure_under_a_low_beam_is_not_of_the_next_line_it_is_nearer_to(count: int):
    page = _in_common_time()
    page.bar((3, "note_4"), (5, "note_16"))
    page.down = {*list(page.heads.values())[-5:]}
    page.figure("5", _last_notes(page, 3)[0].image_coordinates[0], y=250.0)
    page.sign("newline")
    page.left, page.lower = 100.0 + 3 * STEP, 200.0
    page.bar((count, "note_16"))
    page.read(lines=[[STAVES[0]], [(300.0, 380.0)]])
    assert [{y for _x, y in each.places} for each in page.figured] == [{150}]


def test_each_time_signature_has_bars_of_its_own_length():
    """Quavers read as a triplet's fill a bar of two crotchets, under a figure that was not read."""
    page = _in_common_time()
    page.bar((4, "note_4"))
    page.sign("timeSignature/4")
    page.bar((2, "note_4"))
    page.bar((2, "note_4"))
    page.bar((1, "note_4"), (3, "note_12"))
    (rhythms,) = page.read()
    assert rhythms[-3:] == ["note_12"] * 3


def test_a_bar_is_as_long_as_the_time_signature_over_it_says_where_that_is_plain():
    """However many were read shorter; without it, most of them tell."""
    for printed, full in ((Fraction(1), 1), (None, 3)):
        page = _Page()
        page.sign("timeSignature/4")
        page.parts[0][-1].printed = printed
        page.bar((4, "note_4"))
        for _ in range(3):
            page.bar((3, "note_4"))
        page.read()
        assert len(page.timed) == full


def test_the_rest_of_a_whole_bar_is_as_long_as_the_bar_and_does_not_tell_how_long_that_is():
    page = _Page()
    page.bar((3, "note_4"))
    for _ in range(3):
        page.bar((1, "rest_1"))
    page.bar((2, "note_4"), (2, "note_12"))
    page.read()
    assert [*page.begins(0).values()] == ["0", "1/4", "1/2", "5/8"]


def test_a_digit_leaves_a_bar_that_adds_up_beside_the_rest_of_a_whole_bar():
    page = _Page()
    page.bar((3, "note_4"))
    page.bar((3, "note_4"))
    mixed = "note_8 note_16 note_16"
    page.bar((1, "rest_16"), (3, "note_16"), (3, mixed), (3, mixed), lower=[(1, "rest_1")])
    page.figure("7", page.left - 40 - STEP * 5.5)
    (rhythms,) = page.read()
    assert rhythms[-9:] == [*["note_16"] * 3, *mixed.split() * 2]


def test_the_bars_before_a_pages_first_time_signature_are_as_long_as_those_of_the_page_before():
    for goes_on, full in ((Fraction(1), 1), (None, 3)):
        page = _Page()
        page.bar((4, "note_4"))
        for _ in range(3):
            page.bar((3, "note_4"))
        page.read(goes_on=goes_on)
        assert len(page.timed) == full


def _without(page: _Page, place: int) -> Any:
    """Take a symbol of the last bar off a page, by its place from the bar's end; that symbol."""
    symbol = page.parts[-1][place]
    del page.parts[-1][place - 1 : place + 1]
    return symbol


def test_a_staff_that_lacks_a_note_is_timed_by_the_one_that_fills_the_bar():
    """The second crotchet was not read: the third begins with that of the other staff."""
    page = _in_common_time()
    page.bar((4, "note_4"), lower=[(4, "note_4")])
    _without(page, -12)
    page.read()
    assert list(page.begins(0).values()) == ["0", "1/2", "3/4"]
    assert list(page.begins(1).values()) == ["0", "1/4", "1/2", "3/4"]


def test_threes_without_a_figure_are_told_by_the_notes_of_the_other_staff():
    """Printed music gives the figures up once the first bars have shown them."""
    page = _in_common_time()
    page.bar(*[(3, "note_8")] * 4)
    own = page.parts[-1]
    for at in range(len(own) - 6, len(own) - 25, -6):  # one with the first of each three
        crotchet = page._symbol("note_4", own[at].image_coordinates[0], 1)
        own[at + 1 : at + 1] = [vocabulary.EncodedSymbol("chord"), crotchet]
    (rhythms,) = page.read()
    assert rhythms[8:] == ["note_12", "note_4", "note_12", "note_12"] * 4
    assert list(page.begins(0).values())[:4] == ["0", "1/12", "1/6", "1/4"]


def _of_a_printed_metre(printed: Fraction | None, *beams: Group) -> list[str]:
    """The rhythms of a bar of beams under a time signature of two crotchets, no figure over any."""
    page = _Page()
    page.sign("timeSignature/4")
    page.parts[0][-1].printed = printed
    page.bar((2, "note_4"))
    page.bar((2, "note_4"))
    page.bar(*beams)
    (rhythms,) = page.read()
    return rhythms[4:]


def test_six_under_a_beam_without_a_figure_are_two_threes_where_a_printed_metre_says_so():
    beams = (6, "note_16"), (4, "note_16")
    solved = ["note_24"] * 6 + ["note_16"] * 4
    assert _of_a_printed_metre(Fraction(1, 2), *beams) == solved
    assert _of_a_printed_metre(None, *beams) == ["note_16"] * 10


def test_three_under_a_beam_without_a_figure_are_as_read_whatever_the_metre_says():
    """More likely one was read that is not there, or a rest beside them was not."""
    assert _of_a_printed_metre(Fraction(1, 2), (3, "note_8"), (1, "note_4")) == [
        *["note_8"] * 3,
        "note_4",
    ]


def test_notes_under_no_beam_are_no_tuplet_beside_six_that_are_one():
    loose = (1, "note_4"), (1, "note_8")
    read = ["note_16"] * 6 + ["note_4", "note_8"]
    assert _of_a_printed_metre(Fraction(1, 2), (6, "note_16"), *loose) == read


def test_a_voice_that_fills_the_bar_only_against_its_figure_does_not_time_it():
    """Five semiquavers under a five, and a dot misread: as plain ones they would fill it."""
    groups = [(1, "note_4."), (1, "note_16"), (1, "note_4"), (5, "note_16")]
    for over, timed in (("5", 0), ("", 1)):
        page = _in_common_time()
        page.bar(*groups, lower=[(3, "note_4")], over=over, at=3)
        page.read()
        assert len(page.timed) - 2 == timed


def test_a_voice_with_a_silence_that_nothing_places_does_not_time_the_bar():
    page = _in_common_time()
    page.sign("timeSignature/2")
    page.parts[0][-1].printed = Fraction(3, 2)
    page.bar((1, "rest_2."), (1, "note_4."), lower=[(1, "note_4")])
    page.read()
    assert len(page.timed) == 2


def test_a_beams_notes_are_a_tuplets_whatever_voices_homr_gave_them():
    page = _in_common_time()
    page.bar((1, "note_4"), (5, "note_16"), over="5", at=1)
    page.parts[0][-4].position = "upper2"
    assert page.read() == [[*PLAIN, "note_4", *["note_20"] * 5]]


@pytest.mark.parametrize(("low", "length"), [("D3", "1/4"), ("B4", "3/8")])
def test_a_dot_is_of_the_note_it_stands_by_and_of_no_other_voices_far_over_it(low, length):
    """One a step off is set beside it, and the dot after both may be either's."""
    page = _Page()
    page.sign("timeSignature/8")
    page.parts[0][-1].printed = Fraction(3, 4)
    page.bar((3, "note_8"), (3, "note_8"))
    own = page.parts[0]
    for at in (len(own) - 8, len(own) - 2):
        x, _y = own[at].image_coordinates
        for rhythm, pitch, y in (("note_4", "C5", 120), ("note_4.", low, 220)):
            symbol = vocabulary.EncodedSymbol(rhythm, pitch, position="upper2")
            symbol.image_coordinates = (x, y)
            page.heads[x, y] = (int(x) - 12, y - 9, int(x) + 12, y + 9)
            own[at + 1 : at + 1] = [vocabulary.EncodedSymbol("chord"), symbol]
        page.down.add(page.heads[x, 220])
    page.apart = True
    page.read()
    lengths = {
        str(chord.length)
        for _on, voice in page.timed[-1].voices
        for chord in voice
        if chord.places[0][1] == 120
    }
    assert lengths == {length}


def _whole_note_with(page: _Page, first: Any) -> None:
    """A second voice's whole note that begins with another, on the same staff."""
    x, y = first.image_coordinates
    whole = page._symbol("note_1", x + 4, 0)
    page.heads[x + 4, y + 30] = (int(x) - 8, int(y) + 21, int(x) + 16, int(y) + 39)
    whole.image_coordinates, whole.position = (x + 4, y + 30), "upper2"
    page.down.add(page.heads[x + 4, y + 30])
    own = page.parts[-1]
    at = next(k for k, each in enumerate(own) if each is first)
    own[at + 1 : at + 1] = [vocabulary.EncodedSymbol("chord"), whole]


@pytest.mark.parametrize(("aside", "chords"), [(0, 1), (12, 2)])
def test_a_note_off_the_stem_of_its_chord_is_another_voices(aside, chords):
    """The upper one's stem ends beside the lower, which is moved aside and has its own."""
    page = _in_common_time()
    page.bar((4, "note_4"))
    first = page.parts[0][-8]
    x, y = first.image_coordinates
    other = page._symbol("note_4", x - aside, 0)
    del page.heads[other.image_coordinates]
    other.image_coordinates = (x - aside, y + 20)
    head = (int(x) - 12 - aside, int(y) + 11, int(x) + 12 - aside, int(y) + 29)
    page.heads[other.image_coordinates] = head
    page.down, page.through, page.apart = {head}, {head}, True
    page.together[id(first)] = [first, other]
    page.read()
    begin = [chord for _on, voice in page.timed[-1].voices for chord in voice if not chord.onset]
    assert (len(begin), sum(len(chord.places) for chord in begin)) == (chords, 2)


@pytest.mark.parametrize("other", [-16, -14])
def test_the_notes_of_a_beam_are_all_of_the_voice_most_of_them_were_read_in(other):
    """The eighths are two triplets without a figure, and the bar is too long as it was read."""
    page = _in_common_time()
    page.bar((3, "note_8"), (3, "note_8"), (2, "note_4"))
    first = page.parts[0][-16]
    page.parts[0][other].position = "upper2"  # the first or the second under the first beam
    _whole_note_with(page, first)
    page.read()
    both = {first.image_coordinates[0] + STEP * at for at in range(6)}
    voices = [{chord.places[0][0] for chord in voice} for _staff, voice in page.timed[-1].voices]
    assert any(both <= voice for voice in voices)


def _last_notes(page: _Page, count: int) -> list[Any]:
    """The last notes and rests put down, those that begin together from the first read on."""
    own = [each for each in page.parts[-1] if each.rhythm.startswith(("note", "rest"))]
    return own[-count:]


def test_a_figure_in_a_bracket_is_that_of_the_notes_in_it():
    """It is no finger's though the bar adds up without it, nor need it be at their middle."""
    page = _in_common_time()
    page.bar((2, "note_4 note_8"), (1, "note_4"), (1, "note_2"))
    first, second, *_ = _last_notes(page, 4)
    page.bracket("3", first, second)
    assert page.read()[0][8:] == ["note_6", "note_12", "note_4", "note_2"]
    plain = _in_common_time()
    plain.bar((4, "note_4"))
    first, _second, third, _last = _last_notes(plain, 4)
    plain.bracket("3", first, third)
    assert plain.read()[0][8:] == ["note_6"] * 3 + ["note_4"]


def test_a_bracket_whose_notes_are_not_of_its_number_is_nobodys():
    page = _in_common_time()
    page.bar((4, "note_4"))
    first, *_ = _last_notes(page, 4)
    page.bracket("3", first, first)
    page.read()
    assert page.figured == []


def test_one_note_in_a_bracket_may_not_have_been_read():
    page = _in_common_time()
    page.bar((4, "note_16"), (2, "note_4"))
    notes = _last_notes(page, 6)
    page.beam = {}
    page.bracket("5", notes[0], notes[3])
    page.read()
    assert [len(each.places) for each in page.figured] == [4]


def test_all_the_notes_in_a_bracket_are_its_own_not_only_those_of_a_beam():
    page = _in_common_time()
    page.bar((3, "note_16"), (1, "rest_16"), (2, "note_16"), (3, "note_4"))
    first, *_, last = _last_notes(page, 9)[:6]
    page.bracket("6", first, last)
    page.read()
    assert [len(each.places) for each in page.figured] == [6]


def test_the_notes_of_a_beam_in_a_bracket_are_its_own_whatever_begins_with_them():
    page = _in_common_time()
    page.bar((5, "note_16"), (3, "note_4"))
    first, *_, last = _last_notes(page, 8)[:5]
    x, y = first.image_coordinates
    other = _second_voice(page, first, "note_4")
    other.image_coordinates, other.position = (x + 16, y + 40), "upper"
    page.heads[x + 16, y + 40] = (int(x) + 4, int(y) + 31, int(x) + 28, int(y) + 49)
    page.bracket("5", first, last)
    page.read()
    assert [len(each.places) for each in page.figured] == [5]


def test_a_brackets_ends_turn_to_its_notes():
    """Between the staves it is of the upper one's when they turn up, of the lower one's else."""
    for turned, staff in ((-1, 0), (1, 1)):
        page = _in_common_time()
        page.bar((5, "note_4"), lower=[(5, "note_4")])
        pairs = _last_notes(page, 10)
        page.bracket("3", pairs[0], pairs[5], turned, y=240)
        page.read()
        ((_figure, places),) = [(each.number, each.places) for each in page.figured]
        assert {y for _x, y in places} == {STAVES[staff][0] + 50}


def test_a_bracket_is_not_of_the_other_staffs_notes_because_they_make_its_number():
    page = _in_common_time()
    page.bar((3, "note_4 note_8 note_8"), (2, "note_4"), lower=[(5, "note_4")])
    notes = _last_notes(page, 10)
    page.bracket("3", notes[0], notes[5])
    page.read()
    assert {y for each in page.figured for _x, y in each.places} <= {STAVES[0][0] + 50}


def test_a_figure_between_two_beams_is_of_the_one_it_is_nearer_to():
    for y, own in ((250.0, 150), (270.0, 350)):
        page = _in_common_time()
        page.bar((3, "note_4"), (5, "note_16"))
        page.down = {*list(page.heads.values())[-5:]}
        page.figure("5", _last_notes(page, 3)[0].image_coordinates[0], y)
        page.sign("newline")
        page.left, page.lower = _last_notes(page, 5)[0].image_coordinates[0], 200.0
        page.bar((5, "note_16"))
        page.read(lines=[[STAVES[0]], [(300.0, 380.0)]])
        assert [{y for _x, y in each.places} for each in page.figured] == [{own}], y


def test_a_figure_under_a_low_beam_is_of_the_staff_it_hangs_from():
    page = _in_common_time()
    page.bar((1, "rest_1"), lower=[(3, "note_4"), (5, "note_16")])
    page.down = {*list(page.heads.values())[-5:]}
    low = page.parts[-1][-2].image_coordinates[1]
    page.figure("5", _last_notes(page, 3)[0].image_coordinates[0], y=low + 100.0)
    page.sign("newline")
    page.left, page.lower = 100.0, low
    page.bar((4, "note_4"))
    page.read(lines=[STAVES, [(low + 120.0, low + 200.0), (low + 320.0, low + 400.0)]])
    assert [{y for _x, y in each.places} for each in page.figured] == [{round(low)}]


def test_a_bracket_is_of_the_line_of_music_that_its_ends_turn_to():
    """One nearer to the next line of music may be under the notes of the first."""
    for turned, found in ((-1, 1), (1, 0)):
        page = _in_common_time()
        page.bar((5, "note_4"), lower=[(5, "note_4")])
        notes = _last_notes(page, 10)
        page.bracket("3", notes[0], notes[5], turned, y=460)
        page.read(lines=[STAVES, [(500.0, 580.0), (700.0, 780.0)]])
        assert len(page.figured) == found


def test_a_brackets_notes_are_those_whose_stems_go_to_its_side_whatever_voices_they_were_read_in():
    page = _in_common_time()
    page.bar((3, "note_4"), (1, "note_2"))
    notes = _last_notes(page, 4)
    _second_voice(page, notes[0], "note_16")
    notes[2].position = "upper2"
    rest = page._symbol("rest_16", notes[0].image_coordinates[0] + 30, 0)
    rest.position = "upper2"
    after = next(k for k, each in enumerate(page.parts[0]) if each is notes[0]) + 1
    page.parts[0][after:after] = [vocabulary.EncodedSymbol("chord"), rest]
    page.bracket("3", notes[0], notes[2])
    page.read()
    ((_number, places),) = [(each.number, each.places) for each in page.figured]
    assert places == {(round(each.image_coordinates[0]), 150) for each in notes[:3]}


def test_no_notes_are_ten_in_the_time_of_seven_where_a_figure_was_not_read():
    """Four times five semiquavers, two of them with no figure: the other staff's notes tell."""
    page = _in_common_time()
    page.step = 36
    page.bar(*[(5, "note_16")] * 4)
    notes = _last_notes(page, 20)
    for at, rhythm in ((0, "note_4"), (5, "note_4"), (10, "note_4."), (17, "note_8")):
        low = page._symbol(rhythm, notes[at].image_coordinates[0], 1)
        page.together[id(notes[at])] = [notes[at], low]
    page.bracket("5", notes[10], notes[14])
    page.bracket("5", notes[15], notes[19])
    assert page.read() == [[*PLAIN, *["note_20"] * 20]]


def test_the_rests_in_a_bracket_are_its_own_but_not_a_whole_bars():
    page = _in_common_time()
    page.bar((3, "note_4 rest_4 note_4"), (1, "note_2"))
    notes = _last_notes(page, 4)
    notes[1].position = "upper2"
    page.bracket("3", notes[0], notes[2])
    assert page.read()[0][8:] == ["note_6", "rest_6", "note_6", "note_2"]
    assert [len(each.places) for each in page.figured] == [3]
    page = _in_common_time()
    page.bar((3, "note_4 rest_1 note_4"), (1, "note_2"))
    notes = _last_notes(page, 4)
    page.bracket("3", notes[0], notes[2])
    page.read()
    ((_number, places),) = [(each.number, each.places) for each in page.figured]
    assert places == {(round(each.image_coordinates[0]), 150) for each in (notes[0], notes[2])}


def test_a_rest_that_begins_with_a_note_in_a_bracket_is_another_voices():
    page = _in_common_time()
    page.bar((2, "note_4"), (1, "note_2"))
    notes = _last_notes(page, 3)
    rest = page._symbol("rest_4", notes[1].image_coordinates[0], 0)
    rest.image_coordinates = (rest.image_coordinates[0], 170)
    rest.position = "upper2"
    page.together[id(notes[1])] = [notes[1], rest]
    page.bracket("3", notes[0], notes[1])
    assert "note_6" in page.read()[0]
    ((_number, places),) = [(each.number, each.places) for each in page.figured]
    assert len(places) == 2


def _second_voice(page: _Page, first: Any, rhythm: str) -> Any:
    """A note of a second voice that begins with another, its stem down, a little lower."""
    x, y = first.image_coordinates
    other = page._symbol(rhythm, x, 0)
    page.heads[x, y + 40] = (int(x) - 12, int(y) + 31, int(x) + 12, int(y) + 49)
    page.down.add(page.heads[x, y + 40])
    other.image_coordinates, other.position = (x, y + 40), "upper2"
    page.together.setdefault(id(first), [first]).append(other)
    return other


def test_notes_read_as_one_chord_are_two_where_their_stems_go_each_way():
    """So the bar has two voices, each of which fills it."""
    page = _in_common_time()
    page.bar((4, "note_4"))
    for note in _last_notes(page, 4):
        _second_voice(page, note, "note_4").position = "upper"
    page.apart = True
    page.read()
    assert [len(voice) for _staff, voice in page.timed[-1].voices] == [4, 4]


def test_a_figure_over_notes_that_all_but_touch_is_no_tuplets():
    page = _in_common_time()
    page.step = SPACE - 5
    page.bar((3, "note_8"), over="3")
    assert page.read() == [[*PLAIN, *["note_8"] * 3]]


def test_a_note_that_is_nowhere_on_the_page_stands_where_homr_read_it_in_the_bar():
    """homr saw it at the first of the bar and read it as the third, before the fourth."""
    page = _in_common_time()
    page.bar((4, "note_4"))
    first, third = page.parts[0][-8], page.parts[0][-4]
    del page.heads[third.image_coordinates]
    third.image_coordinates = (first.image_coordinates[0] + 5, first.image_coordinates[1])
    page.read()
    assert list(page.begins(0).values()) == ["0", "1/4", "1/2", "3/4"]


def test_a_note_that_is_nowhere_on_the_page_stands_with_those_it_begins_with():
    page = _in_common_time()
    page.bar((4, "note_4"), lower=[(4, "note_4")])
    upper = page.parts[0][-4]
    _without(page, -12)
    del page.heads[upper.image_coordinates]
    first = page.parts[0][-14].image_coordinates[0]
    upper.image_coordinates = (first + 5, 150.0)
    page.together = {id(upper): [upper, _without(page, -2)]}
    page.read()
    begins = page.begins(0)
    assert begins[round(first)] == "0"
    assert begins[round(first + 5)] == "3/4"
    lost, *_ = _last(page)
    assert lost.chord.x == max(each.chord.x for _, voice in page.timed[-1].voices for each in voice)


def _last(page: _Page) -> list[TimedChord]:
    """What was nowhere to be seen in the last bar that is timed."""
    return [each for _, voice in page.timed[-1].voices for each in voice if not each.seen]


def test_a_note_that_is_nowhere_on_the_page_is_known_to_be_so():
    page = _in_common_time()
    page.bar((3, "note_8"), (1, "rest_8"))
    del page.heads[page.parts[0][-6].image_coordinates]
    assert [each.seen for each in _given(page)] == [True, False, True, True]


def _given(page: _Page) -> list[Loose]:
    """The chords of a page's last bar that are to be timed by their columns."""
    given: list[Loose] = []
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(omr_tuplets, "by_columns", lambda sure, loose, *_: given.extend(loose))
        page.read()
    return given


def test_what_is_to_be_timed_by_its_column_is_told_with_its_voice_and_its_tuplet():
    """Of the two fives the second lacks a note: only the first is a tuplet with all of its own."""
    page = _in_common_time()
    page.bar((5, "note_16"), (4, "note_16"), (1, "note_4"), over="5", at=0)
    page.figure("5", page.parts[0][-8].image_coordinates[0] + STEP / 2)
    page.parts[0][-2].position = "upper2"
    given = _given(page)
    assert [each.tuplet for each in given] == [0] * 5 + [-1] * 5
    assert [each.voice for each in given] == [0] * 9 + [1]
    assert [each.chord.ratio for each in given] == [(5, 4)] * 9 + [None]
    assert all(each.seen for each in given)


def test_a_bar_that_comes_out_full_is_told_with_when_each_note_begins():
    page = _in_common_time()
    page.bar((3, "note_4"), (3, "note_8"), lower=[(1, "note_2"), (1, "note_4")], over="3", at=1)
    page.read()
    assert {staff for staff, _voice in page.timed[-1].voices} == {0, 1}
    upper = sorted(
        (
            (chord.onset, chord.chord.ratio)
            for staff, own in page.timed[-1].voices
            for chord in own
            if staff == 0
        ),
        key=lambda each: each[0],
    )
    assert [str(onset) for onset, _ratio in upper] == ["0", "1/4", "1/2", "3/4", "5/6", "11/12"]
    assert [ratio for _onset, ratio in upper] == [None] * 3 + [(3, 2)] * 3


@pytest.mark.parametrize(
    ("rhythm", "goes_down", "chords"),
    [("note_4", False, 4), ("note_8", False, 4), ("note_4", True, 5), ("note_2", False, 5)],
)
def test_heads_on_one_stem_are_one_chord_whatever_voice_homr_gave_them(rhythm, goes_down, chords):
    """One whose stem goes down, in line with that one, and a hollow one are another voice's."""
    page = _in_common_time()
    page.bar((4, "note_4"))
    first = page.parts[0][-8]
    x, y = first.image_coordinates
    below = page._symbol(rhythm, x, 0)
    below.position = "upper2"
    below.image_coordinates = (x, y + 20)
    page.heads[x, y + 20] = (int(x) - 12, int(y) + 11, int(x) + 12, int(y) + 29)
    page.together = {id(first): [first, below]}
    page.down = {page.heads[x, y + 20]} if goes_down else set()
    page.read()
    assert sum(len(voice) for _staff, voice in page.timed[-1].voices) == chords


@pytest.mark.parametrize(
    ("over", "turned", "goes_down", "chords"),
    [(None, False, False, 5), (None, True, True, 4), (True, False, None, 5)],
)
def test_a_note_known_to_have_a_stem_one_way_is_not_on_the_other_one(
    over, turned, goes_down, chords
):
    """Of a head with two stems the one down is seen first."""
    page = _in_common_time()
    page.bar((4, "note_4"))
    first = page.parts[0][-8]
    x, y = first.image_coordinates
    below = page._symbol("note_4", x, 0)
    below.position, below.image_coordinates, below.turned = "upper2", (x, y + 20), turned
    page.heads[x, y + 20] = (int(x) - 12, int(y) + 11, int(x) + 12, int(y) + 29)
    page.together = {id(first): [first, below]}
    first.turned = over
    page.down = {page.heads[x, y]} if goes_down else set()
    page.apart = goes_down is False
    page.read()
    assert sum(len(voice) for _staff, voice in page.timed[-1].voices) == chords


def test_a_head_that_two_voices_share_is_a_note_of_each_with_its_own_stem():
    page = _in_common_time()
    page.bar((4, "note_4"))
    first = page.parts[0][-8]
    again = page._symbol("note_4", first.image_coordinates[0], 0)
    again.position, first.turned, again.turned = "upper2", True, False
    page.together = {id(first): [first, again]}
    page.read()
    begin = [voice[0].chord.stem for _staff, voice in page.timed[-1].voices]
    assert sorted(begin) == [-1, 1]


def test_a_tuplet_that_homr_has_no_name_for_stays_as_it_was_read():
    page = _in_common_time()
    page.bar((3, "note_4"), (9, "note_32"), over="9", at=1)
    (rhythms,) = page.read()
    assert rhythms[-9:] == ["note_36"] * 9


def test_each_figure_is_told_with_the_places_of_its_notes():
    page = _in_common_time()
    page.bar((2, "note_4"), (3, "note_8"), (3, "note_12"), over="3", at=1)
    places = {each.image_coordinates for each in page.parts[0] if each.image_coordinates}
    page.read()
    own = frozenset((round(x), round(y)) for x, y in sorted(places)[10:13])
    (figure,) = page.figures
    assert page.figured == [
        Figured(3, own, ((figure.left + figure.right) / 2, 60.0))
    ]  # none for the three after them


THREE_STAVES = [*STAVES, (500.0, 580.0)]


def _of_two_parts() -> _Page:
    """A part of two staves over one of one staff, both with a beam in their third bar.

    The lower one's joins five notes read in threes. Its figure stands a little aside.
    """
    page = _in_common_time()
    page.bar((3, "note_4"), (2, "note_8"), lower=[(4, "note_4")])
    page.parts.append([])
    page.left = 100.0
    page.bar((4, "note_4"))
    page.bar((4, "note_4"))
    page.bar((3, "note_4"), (5, "note_24"))
    middle = page.parts[1][-6].image_coordinates[0]
    page.figure("5", middle + 2 * SPACE, y=460.0)
    return page


def test_parts_are_told_apart_and_timed_together():
    upper, lower = _of_two_parts().read(THREE_STAVES)
    assert upper == ["note_4"] * 8 + ["note_4"] * 2 * 3 + ["note_8", "note_4", "note_8"]
    assert lower == ["note_4"] * 11 + ["note_20"] * 5


def test_a_line_whose_parts_have_not_as_many_bars_is_timed_part_by_part():
    page = _of_two_parts()
    page.bar((4, "note_4"))
    assert page.read(THREE_STAVES)[1] == ["note_4"] * 11 + ["note_20"] * 5 + ["note_4"] * 4


def test_whole_notes_in_threes_have_no_name_and_stay():
    page = _in_common_time()
    page.bar((3, "note_1"))
    page.figure("3", page.left - 40 - 2 * STEP, y=100.0)
    assert page.read() == [[*PLAIN, *["note_1"] * 3]]


def _digit(text: str, y: float = 60.0, score: float = 1.0) -> Line:
    return Line(text, 200, y - 10, 212, y + 10, score)


STAFF = [Staff(50, 100, 900, 180)]


def test_italic_digits_are_figures_and_upright_ones_fingerings():
    three, finger, two = _digit("3"), _digit("3"), _digit("2")
    figures = tuplet_figures([three, finger, two], [0.2, -0.02, 0.0], STAFF)
    assert [id(line) for line in figures] == [id(three)]


def test_a_seven_leans_when_it_is_upright_and_a_five_leans_back():
    lines = [_digit("7"), _digit("5"), _digit("words")]
    assert tuplet_figures(lines, [0.15, 0.1, 0.3], STAFF) == [lines[1]]


def test_where_the_fingerings_are_italic_too_every_digit_may_be_a_figure():
    lines = [_digit("2"), _digit("4"), _digit("3")]
    assert tuplet_figures(lines, [0.2, 0.2, 0.05], STAFF) == lines


def test_the_curl_of_a_clef_says_nothing_of_the_fingerings():
    curl, three = _digit("2", y=140.0), _digit("3")
    assert tuplet_figures([curl, three], [0.2, 0.0], STAFF) == [curl]


def test_the_hook_of_a_bracket_read_as_a_seven_is_no_figure():
    hook, three = _digit("7", score=0.67), _digit("3")
    assert tuplet_figures([hook, three], [0.3, 0.2], STAFF) == [three]


def test_nothing_inside_a_staff_is_a_figure_only_because_the_fingerings_lean():
    curl, finger = _digit("2", y=140.0), _digit("4")
    assert tuplet_figures([curl, finger], [0.0, 0.2], STAFF) == [finger]


def _to_the_lower_staff(page: _Page, note: Any) -> None:
    (x, y), down = note.image_coordinates, STAVES[1][0] - STAVES[0][0]
    left, top, right, bottom = page.heads.pop((x, y))
    note.image_coordinates, note.position = (x, y + down), "lower"
    page.heads[x, y + down] = (left, top + int(down), right, bottom + int(down))


def test_where_a_hand_goes_from_staff_to_staff_both_together_fill_the_bar():
    """Neither has all of the four crotchets of any."""
    page = _Page()
    for on_the_lower in (1, 3, 2):
        page.bar((4, "note_4"))
        for note in _last_notes(page, on_the_lower):
            _to_the_lower_staff(page, note)
    page.read()
    assert [*page.begins(0).values(), *page.begins(1).values()] == ["0", "1/4", "1/2", "3/4"]


def test_two_instruments_do_not_fill_a_bar_together():
    """A hand goes from staff to staff in one part alone. Here one instrument lacks notes."""
    page = _Page()
    left = page.left
    for group in ((3, "note_4"), (6, "note_8"), (7, "note_8")):
        page.bar(group)
    page.parts.append([])
    page.left = left
    for group in ((2, "note_2"), (4, "note_4"), (4, "note_4")):
        page.bar(group)
    page.read(lines=[STAVES, [(500.0, 580.0), (700.0, 780.0)]])
    ends = [
        max(chord.onset + chord.length for _staff, voice in bar.voices for chord in voice)
        for bar in page.timed
    ]
    assert ends == [1, 1, 1]

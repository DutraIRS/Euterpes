"""Tuplets are those the page's figures show, over the notes that then fill their bar."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction
from typing import Any

import pytest

from euterpes.omr_beams import Head, Stem
from euterpes.omr_tuplets import Drawn, tuplet_figures, with_tuplets_as_printed
from euterpes.omr_words import Line, Staff

vocabulary = pytest.importorskip("homr.transformer.vocabulary")

SPACE = 20.0
STAVES = [(100.0, 180.0), (300.0, 380.0)]
"""From where to where the upper and the lower staff go, down the page."""
STEP = 60.0

Group = tuple[int, str]
"""So many notes, or rests, of this rhythm; those shorter than a crotchet are under one beam."""


class _Page:
    """A page of one line of music, its notes put down one after another."""

    def __init__(self) -> None:
        self.parts: list[list[Any]] = [[]]
        self.beam: dict[tuple[int, int], int] = {}  # by where its stem stands and ends
        self.beams = 0
        self.heads: dict[tuple[float, float], Head] = {}
        self.figures: list[Line] = []
        self.left = 100.0

    def bar(self, *upper: Group, lower: Sequence[Group] = (), over: str = "", at: int = 0) -> None:
        """A bar of the last part, with the figure ``over`` its group at the place ``at``."""
        begun: dict[float, list[Any]] = {}
        for staff, groups in enumerate((upper, lower)):
            across = self.left
            for index, (count, rhythm) in enumerate(groups):
                places = [across + STEP * k for k in range(count)]
                across += STEP * count
                self.beams += 1
                for x in places:
                    begun.setdefault(x, []).append(self._symbol(rhythm, x, staff))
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
        y = STAVES[staff][0] + 50 + 400 * (len(self.parts) - 1)
        symbol.image_coordinates = (x, y)
        if rhythm.startswith("note"):
            self.heads[x, y] = (int(x) - 12, int(y) - 9, int(x) + 12, int(y) + 9)
            if symbol.remove_tuplet().get_duration().fraction < Fraction(1, 4):
                self.beam[int(x), int(y) - 59] = self.beams
        return symbol

    def figure(self, text: str, x: float, y: float = 60.0) -> None:
        self.figures.append(Line(text, x - 6, y - 10, x + 6, y + 10))

    def sign(self, rhythm: str) -> None:
        self.parts[-1].append(vocabulary.EncodedSymbol(rhythm))

    def read(self, reach: Sequence[tuple[float, float]] = STAVES) -> list[list[str]]:
        """The rhythms of each part's notes and rests once its tuplets are as printed."""

        def stem(head: Head) -> Stem:
            return Stem(round((head[0] + head[2]) / 2), head[1] - 50, True)

        def joined(one: Stem, other: Stem) -> bool:
            return self.beam.get((one.x, one.tip), -1) == self.beam.get((other.x, other.tip), -2)

        chords = [[[each] for each in part if each.rhythm != "chord"] for part in self.parts]
        left = with_tuplets_as_printed(
            self.parts, chords, self.figures, Drawn(self.heads, stem, joined, SPACE), [reach]
        )
        return [
            [each.rhythm for each in part if each.rhythm.startswith(("note", "rest"))]
            for part in left
        ]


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


def test_a_bar_with_no_figure_and_nothing_read_in_threes_is_left_alone():
    """Six quavers more than fill it, and as triplets would; nobody printed any."""
    page = _in_common_time()
    page.bar((2, "note_4"), (3, "note_8"), (3, "note_8"))
    assert page.read() == [[*PLAIN, *["note_4"] * 2, *["note_8"] * 6]]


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


def test_a_beam_that_lacks_one_note_of_its_figure_is_a_tuplet_all_the_same():
    page = _in_common_time()
    page.bar((1, "note_4"), (4, "note_16"), over="5", at=1)
    assert page.read() == [[*PLAIN, "note_4", *["note_20"] * 4]]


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


def test_a_tuplet_that_homr_has_no_name_for_stays_as_it_was_read():
    page = _in_common_time()
    page.bar((3, "note_4"), (9, "note_32"), over="9", at=1)
    (rhythms,) = page.read()
    assert rhythms[-9:] == ["note_36"] * 9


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


def _digit(text: str, y: float = 60.0) -> Line:
    return Line(text, 200, y - 10, 212, y + 10)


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


def test_nothing_inside_a_staff_is_a_figure_only_because_the_fingerings_lean():
    curl, finger = _digit("2", y=140.0), _digit("4")
    assert tuplet_figures([curl, finger], [0.0, 0.2], STAFF) == [finger]

"""What begins together, told by where the heads stand on the page."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy
import pytest

from euterpes.omr_lines import Lines
from euterpes.omr_moments import with_moments_as_printed
from euterpes.omr_put_in import Music
from euterpes.omr_words import Staff

SPACE = 20
STAFF = Lines(Staff(20, 100, 980, 180), (20,), (100,), SPACE)


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float] | None = None
    position: str = "."


def _ink(*stems: int, beam: bool = False) -> Any:
    """A page with stems up from the height of the heads, and a beam over them all, or none."""
    ink = numpy.zeros((300, 1000), numpy.uint8)
    for x in stems:
        ink[60:140, x : x + 2] = 1
    if beam:
        ink[60:70, min(stems) : max(stems) + 2] = 1
    return ink > 0


def _moments(*groups: str, off: tuple[float, ...] = (), ink: Any = None) -> str:
    """The symbols once parted and joined, each ``place`` or ``place/height`` with its length.

    ``100:8`` is a quaver at 100, ``100:8r`` a rest and ``100:8'`` of the second voice; ``|`` is a
    bar line. Of the notes ``off`` no head was found.
    """
    voice: list[_Symbol] = []
    heads, rests = {}, {}
    for group in groups:
        for at, each in enumerate(group.split("&")):
            voice += [_Symbol("chord")] if at else []
            if each == "|":
                voice.append(_Symbol("barline"))
                continue
            where, _, length = each.partition(":")
            x, _, y = where.partition("/")
            place = float(x), float(y or 140)
            kind = "rest" if "r" in length else "note"
            position = "upper2" if "'" in length else "upper"
            voice.append(_Symbol(f"{kind}_{length.strip(chr(39) + 'r')}", place, position))
            if kind == "rest":
                rests[place] = length != "1r"
            if place[0] not in off and length != "8r":  # the block of a rest may pass for a head
                heads[place] = (place[0] - 12, place[1] - 9, place[0] + 12, place[1] + 9)
    music = Music([voice], [STAFF], heads, [()], SPACE)
    said = ""
    for each in with_moments_as_printed(music, rests, _ink() if ink is None else ink)[0]:
        if each.image_coordinates:
            x, y = each.image_coordinates
            second = {"upper": "", "upper2": "'"}[each.position]
            rest = "r" if each.rhythm.startswith("rest") else ""
            height = "" if y == 140 else f"/{y:.0f}"
            said += f" {x:.0f}{height}:{each.rhythm[5:]}{rest}{second}"
        else:
            said += "&" if each.rhythm == "chord" else " |"
    return said.replace("& ", "&").strip()


def test_a_note_right_of_the_chord_it_was_read_in_begins_after_it():
    assert _moments("100:4&140:8&100/120:4") == "100:4&100/120:4 140:8"
    assert _moments("100/200:4&130:8r", "300:4") == "100/200:4 130:8r 300:4"


def test_two_that_stand_over_each_other_begin_together_though_read_one_after_the_other():
    assert _moments("100:8", "109/200:8", "300:4") == "100:8&109/200:8 300:4"
    assert _moments("100:8", "111/200:8") == "100:8 111/200:8"
    # as long as each other they are a chord, and else two voices
    assert _moments("100:8", "100/200:4") == "100:8&100/200:4'"
    assert _moments("100:8", "100/200:4'") == "100:8&100/200:4'"
    assert _moments("100:8&100/180:2'", "100/200:4'") == "100:8&100/180:2'&100/200:4'"
    assert _moments("100:8", "98/200:8") == "100:8&98/200:8"  # a little to the left of it


def test_what_was_read_out_of_turn_stands_where_its_head_does():
    assert _moments("100:8", "300:8", "200:8", "400:8") == "100:8 200:8 300:8 400:8"
    assert _moments("100:8", "300:8", "200:8", "200/100:8") == "100:8 200:8&200/100:8 300:8"
    assert _moments("100:8", "300:8", "|", "200:8") == "100:8 300:8 | 200:8"  # of another bar


def test_the_heads_of_a_second_stand_side_by_side():
    assert _moments("100:4&125/130:4") == "100:4&125/130:4"
    assert _moments("100:4&125/120:4") == "100:4 125/120:4"  # a third stands in one column
    assert _moments("100:4&135/130:4") == "100:4 135/130:4"
    # what stands over either of the two begins with both
    assert _moments("125/130:4&100/200:8&100:4") == "125/130:4&100/200:8&100:4"


@pytest.mark.parametrize(("beam", "read"), [(True, "100:16 125/130:16"), (False, "")])
def test_two_steps_that_a_beam_joins_follow_each_other(beam: bool, read: str):
    together = "100:16&125/130:16"
    assert _moments(together, ink=_ink(110, 135, beam=beam)) == (read or together)
    assert _moments(together, ink=_ink(112, beam=beam)) == together  # on one stem


def test_two_steps_on_one_stem_begin_together_though_read_one_after_the_other():
    apart = "100:16", "125/130:16"
    assert _moments(*apart, ink=_ink(112)) == "100:16&125/130:16"
    assert _moments(*reversed(apart), ink=_ink(112)) == "125/130:16&100:16"
    assert _moments(*apart, ink=_ink(112, 137)) == "100:16 125/130:16"
    assert _moments(*apart) == "100:16 125/130:16"
    assert _moments("100:16", "125/130:8", ink=_ink(112)) == "100:16&125/130:8'"


def test_the_rest_of_a_whole_bar_begins_with_what_it_was_read_with():
    assert _moments("100:8&200/120:1r", "200:8", "300:8") == "100:8&200/120:1r 200:8 300:8"
    assert _moments("100:8", "200/120:2r", "200:4") == "100:8 200/120:2r&200:4'"


def test_what_has_no_head_on_the_page_stays_with_what_it_was_read_with():
    assert _moments("100:4&130:8", off=(130,)) == "100:4&130:8"
    assert _moments("100:4&130:8&200:8", off=(130,)) == "100:4&130:8 200:8"
    assert _moments("100:4", "100/200:8", off=(100,)) == "100:4 100/200:8"
    assert _moments("300:4", "200:8", off=(300,)) == "300:4 200:8"
    assert _moments("100:4&160:8", off=(160,)) == "100:4&160:8"
    assert _moments("140:8&100:4&160:8", off=(160,)) == "100:4&160:8 140:8"
    assert _moments("100:4", "105/200:8", off=(100,)) == "100:4 105/200:8"

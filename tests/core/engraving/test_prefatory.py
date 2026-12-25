r"""The signs that open lines and bars, where LilyPond has them, and the clefs that close bars.

The numbers are LilyPond 2.26's, read from its PDF of the same music in staff spaces: where the
ink of each sign begins, from the left end of the staff's lines or from the bar line before it.
"""

from dataclasses import replace
from itertools import pairwise

import pytest

from euterpes.core.engraving import (
    Curve,
    Glyph,
    LayoutOptions,
    Line,
    Spacing,
    layout_score,
    metrics,
    pinned_signs,
)
from euterpes.core.engraving.analysis import analyse
from euterpes.core.engraving.planning import Planner
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.extensions import BARS, PLACES, block_text

PLACE = r"NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
PLACED = f"\\once \\override Score.{PLACE} "
ENGRAVED = LayoutOptions(width=100.0, title=False)
SPEED = LayoutOptions(width=80.0, title=False, spacing=Spacing.CONSTANT_SPEED)


def _document(music, before=PLACED):
    return parse(
        f'\\version "2.26.0"\n{block_text([BARS, PLACES])}\n\\new Staff {{ {before}{music} }}'
    )


def _systems(music, before=PLACED, options=ENGRAVED):
    return layout_score(_document(music, before).score, options, _seconds).systems


def _seconds(position):
    return float(position) * 4


def _left(system):
    """Where the lines of its staves begin."""
    return min(item.x1 for item in system.items if isinstance(item, Line) and item.y1 == item.y2)


def _signs(system):
    """Each sign and head with where its ink begins, and each bar line with both its edges."""
    left = _left(system)
    found = []
    for item in system.items:
        if isinstance(item, Glyph) and not item.name.startswith(("flag", "augmentation")):
            found.append((item.x + metrics.box(item.name).left * item.scale - left, item.name))
        elif isinstance(item, Line) and item.x1 == item.x2 and abs(item.y2 - item.y1) > 3.9:
            found.append((item.x1 - item.width / 2 - left, "|"))
    return sorted(found)


def _of_line(system):
    """The signs of a line up to its first bar line, and where they begin."""
    signs = _signs(system)
    until = next(number for number, (_x, name) in enumerate(signs) if name == "|")
    return [name for _x, name in signs[:until]], [x for x, _name in signs[:until]]


@pytest.mark.parametrize(
    ("music", "places"),
    [
        (r"\time 4/4 c''1", [0.76, 4.83, 8.54]),
        (r"\clef bass \time 3/8 c4.", [0.7, 4.95, 5.0, 8.44]),
        (r"\clef alto \key bes \major \time 4/4 c'1", [0.75, 4.31, 5.23, 7.28, 10.98]),
        (r"\key as \major \time 4/4 c''1", [0.76, 4.15, 5.07, 5.99, 6.91, 8.97, 12.67]),
        (r"\time 10/8 c''1 c''4", [0.76, 4.83, 5.42, 6.0, 9.46]),
        (r"\time 1/1 c''1", [0.76, 4.83, 4.83, 8.1]),
        (r"\time 4/4 cis''1", [0.76, 4.83, 7.84, 9.1]),
    ],
    ids=["C", "bass", "alto", "flats", "wide", "narrow", "accidental"],
)
def test_the_signs_of_a_line_stand_where_lilypond_has_them(music, places):
    _names, found = _of_line(_systems(music)[0])
    assert found[: len(places)] == pytest.approx(places, abs=0.14)


@pytest.mark.parametrize(
    ("music", "head"),
    [
        (r"c''1", 5.75),
        (r"cis''1", 5.75),
        (r"<cis'' dis''>1", 6.5),
        (r"\grace d''8 c''1", 6.53),
        (r"\key g \major c''1", 7.74),
        (r"\key g \major cis''1", 7.95),
        (r"\key g \major \grace d''8 c''1", 8.37),
        (r"r1", 5.75),
    ],
)
def test_the_first_head_of_a_line_has_its_room_from_the_signs(music, head):
    """An accidental or a grace note moves it only where it would come too near them."""
    line = _systems(rf"\time 4/4 c''1 \break {music}")[1]
    names, found = _of_line(line)
    whole = next(x for x, name in zip(found, names, strict=True) if name.endswith("Whole"))
    assert whole == pytest.approx(head, abs=0.22)


def test_the_words_under_a_first_note_do_not_move_it():
    sung = _document(r"\time 4/4 c''1 } \addlyrics { Strengthsss").score
    layout = layout_score(sung, ENGRAVED)
    assert _of_line(layout.systems[0])[1][-1] == pytest.approx(8.54, abs=0.1)


@pytest.mark.parametrize(
    ("music", "places"),
    [
        (
            r"\key d \major c''1",
            [("Sharp", 1.0), ("Sharp", 2.1), ("Natural", 5.85), ("Whole", 6.7)],
        ),
        (r"\key bes \major c''1", [("Flat", 1.0), ("Flat", 1.93), ("Whole", 6.34)]),
        (r"\time 3/4 c''2.", [("Sig4", 0.74), ("Sig3", 0.88), ("Half", 5.35)]),
    ],
)
def test_the_signs_of_a_bar_stand_where_lilypond_has_them(music, places):
    signs = _signs(_systems(rf"\time 4/4 c''1 {music}")[0])
    bar = next(number for number, (_x, name) in enumerate(signs) if name == "|")
    after = [(name, x - signs[bar][0] - 0.16) for x, name in signs[bar + 1 :]][: len(places)]
    for (name, x), (kind, place) in zip(after, places, strict=True):
        assert name.endswith(kind)
        assert x == pytest.approx(place, abs=0.1)


def test_a_line_ends_with_the_clef_and_after_its_bar_line_the_key_and_time_of_the_next():
    music = r"\key d \major \time 4/4 c''1 \clef bass \key f \major \time 3/4 \break c2."
    signs = _signs(_systems(music)[0])
    bar = next(number for number, (_x, name) in enumerate(signs) if name == "|")
    assert signs[bar - 1][1] == "fClefChange"
    clef_ends = signs[bar - 1][0] + metrics.box("fClefChange").width
    assert signs[bar][0] - clef_ends == pytest.approx(0.73, abs=0.05)
    after = [(name, x - signs[bar][0] - 0.16) for x, name in signs[bar + 1 :]]
    naturals, flat = ["accidentalNatural"] * 2, "accidentalFlat"
    assert [name for name, _x in after] == [*naturals, flat, "timeSig4", "timeSig3"]
    assert [x for _name, x in after] == pytest.approx([0.98, 1.94, 3.15, 5.2, 5.34], abs=0.1)


@pytest.mark.parametrize("before", [PLACED, ""], ids=["lilypond", "house"])
@pytest.mark.parametrize("options", [ENGRAVED, SPEED], ids=["engraved", "constant speed"])
def test_what_a_line_warns_of_stays_within_its_staves_and_the_page(before, options):
    music = r"\time 4/4 c''1 c''1 \key as \major \time 12/8 \break c''1. \key c \major \break c''1."
    for system in _systems(music, before, options)[:2]:
        staves = [i for i in system.items if isinstance(i, Line) and i.y1 == i.y2 and i.x2 > 30]
        ends = max(line.x2 for line in staves)
        last = max(
            item.x + metrics.box(item.name).right
            for item in system.items
            if isinstance(item, Glyph)
        )
        signs = _signs(system)
        assert signs[-1][1].startswith(("timeSig", "accidentalNatural"))
        bar = max(number for number, (_x, name) in enumerate(signs) if name == "|")
        assert signs[bar + 1][0] - signs[bar][0] < 1.2
        assert last < ends <= options.width + 1.0 + 1e-6


def test_what_does_not_change_is_not_said_at_the_end_of_a_line():
    system = _systems(r"\key d \major \time 4/4 c''1 \break c''1")[0]
    assert _signs(system)[-1][1] == "|"


@pytest.mark.parametrize("options", [ENGRAVED, SPEED], ids=["engraved", "constant speed"])
@pytest.mark.parametrize("before", [PLACED, ""], ids=["lilypond", "house"])
@pytest.mark.parametrize("notes", ["c''4 c'' c'' c''", "c''4 c'' c'' d''16 c'' d'' c''"])
def test_a_clef_stands_between_the_last_note_of_a_bar_and_its_bar_line(notes, before, options):
    music = rf"\time 4/4 {notes} \clef bass c1 \clef treble c''1"
    signs = [sign for system in _systems(music, before, options) for sign in _signs(system)]
    names = [name for _x, name in signs]
    clefs = [number for number, name in enumerate(names) if name.endswith("ClefChange")]
    assert [names[number + 1] for number in clefs] == ["|", "|"]
    for number in clefs:
        head, clef, bar = signs[number - 1 : number + 2]
        assert head[0] + metrics.box(head[1]).width + 0.3 < clef[0]
        assert clef[0] + metrics.box(clef[1]).width + 0.6 < bar[0]


def test_a_rest_of_a_whole_bar_stands_midway_from_the_ink_of_the_signs_to_the_bar_line():
    music = r"\time 4/4 R1 \key g \major R1 R1 \break \time 3/4 R2."
    first, second = (_signs(system) for system in _systems(music))
    half = metrics.box("restWhole").width / 2
    for signs, count in ((first, 3), (second, 1)):
        rests = [number for number, (_x, name) in enumerate(signs) if name == "restWhole"]
        assert len(rests) == count
        for number in rests:
            (x, before), (rest, _name), (bar, _bar) = signs[number - 1 : number + 2]
            ends = x + (0.16 if before == "|" else metrics.box(before).width)
            assert rest + half == pytest.approx((ends + bar) / 2, abs=0.08)


def test_a_rest_of_a_whole_bar_leaves_the_clef_that_ends_the_bar_its_place():
    signs = _signs(_systems(r"\time 4/4 c''1 R1 \clef bass c1")[0])
    bars = [x for x, name in signs if name == "|"]
    rest = next(x for x, name in signs if name == "restWhole") + metrics.box("restWhole").width / 2
    clef = next(x for x, name in signs if name == "fClefChange")
    assert rest == pytest.approx((bars[0] + clef) / 2, abs=0.4)
    assert rest < (bars[0] + bars[1]) / 2 - 1.0


def test_at_constant_speed_the_notes_keep_their_pace_past_clefs_keys_and_times():
    music = (
        r"\time 4/4 c''4 c'' c'' c'' \clef bass c c c c \clef treble \key as \major \time 3/4 "
        r"c''4 c'' c'' \break \time 4/4 c''4 c'' c'' c''"
    )
    analysis = analyse(_document(music, "").score)
    for width in range(80, 160, 5):
        steps = set()
        for plan in Planner(analysis, replace(SPEED, width=width), _seconds).plans():
            notes = [column.onset for index in plan.bars for column in analysis.columns[index]]
            for one, two in pairwise(notes):
                steps.add(round((plan.centres[two] - plan.centres[one]) / float(two - one), 6))
            assert plan.end <= width + 1e-6
        assert len(steps) == 1, width


def test_bar_lines_told_by_the_file_stay_where_it_has_them_beside_the_signs_after_the_last():
    music = r"\time 4/4 \euterpes-bars " + '"40 80" ' + r"c''1 c''1 \key as \major \break c''1"
    bars = [x for x, name in _signs(_systems(music)[0]) if name == "|"]
    assert bars == pytest.approx([40.0, 80.0], abs=0.01)
    wide = music.replace("80", "99")  # no room there for the new key: the page has none
    signs = _signs(_systems(wide)[0])
    assert [x for x, name in signs if name == "|"] == pytest.approx([40.0, 99.0], abs=0.01)
    assert not [x for x, _name in signs if x > 99.0]
    tight = music.replace("80", "96")  # some of it: the line is drawn in for the rest
    bars = [x for x, name in _signs(_systems(tight)[0]) if name == "|"]
    assert bars[0] / bars[1] == pytest.approx(40 / 96)
    assert bars[1] < 95.9


@pytest.mark.parametrize(
    ("old", "new", "names"),
    [
        (r"\key g \major", r"\key d \major", ["Sharp", "Sharp"]),
        (r"\key d \major", r"\key g \major", ["Natural", "Sharp"]),
        (r"\key d \major", r"\key f \major", ["Natural", "Natural", "Flat"]),
        (r"\key d \major", r"\key c \major", ["Natural", "Natural"]),
    ],
)
def test_a_new_key_cancels_what_it_drops(old, new, names):
    signs = _signs(_systems(rf"{old} \time 4/4 b'1 {new} b'1")[0])
    bar = next(number for number, (_x, name) in enumerate(signs) if name == "|")
    found = [name.removeprefix("accidental") for _x, name in signs[bar + 1 :]]
    assert found[: len(names)] == names


ROWS = (
    r"""\time 4/4 c''4 d'' c'' d'' \bar ":|." \cadenzaOn \stopStaff s4 \bar "" \startStaff """
    r"""\cadenzaOff \set Staff.forceClef = ##t \clef treble \time 4/4 a''4 d'' a'' d''"""
)


@pytest.mark.parametrize("before", [PLACED, ""], ids=["lilypond", "house"])
def test_a_clef_asked_for_where_a_staff_begins_again_opens_its_lines(before):
    """Rows of one staff, a hidden stretch between them, as small studies are printed."""
    signs = _signs(_systems(ROWS, before)[0])
    names = [name for _x, name in signs]
    again = names.index("gClef", 1)
    assert names.count("gClef") == 2
    assert names[again - 1] in ("|", "repeatDots", "restQuarter")
    assert names[again + 1] == "timeSigCommon"
    heads = [x for x, name in signs[again:] if name.startswith("notehead")]
    assert heads[0] > signs[again][0] + metrics.box("gClef").width + 1.5


@pytest.mark.parametrize("before", [PLACED, ""], ids=["lilypond", "house"])
def test_a_clef_that_changes_nothing_is_not_printed_where_a_staff_begins_again(before):
    plain = ROWS.replace(r"\set Staff.forceClef = ##t ", "")
    names = [name for _x, name in _signs(_systems(plain, before)[0])]
    assert [name for name in names if name.startswith("gClef")] == ["gClef"]


def test_a_clef_asked_for_at_a_bar_line_is_as_large_as_at_the_start_of_a_line():
    music = r"\time 4/4 c''1 \set Staff.forceClef = ##t \clef treble c''1"
    signs = _signs(_systems(music)[0])
    names = [name for _x, name in signs]
    assert names[-4:] == ["gClef", "|", "noteheadWhole", "|"]


def test_the_keys_of_all_staves_stand_past_the_widest_clef():
    treble = rf"\new Staff {{ {PLACED}\key g \major \time 4/4 c''1 }}"
    alto = r"\new Staff { \clef alto \key g \major \time 4/4 c'1 }"
    system = layout_score(parse(f"<< {treble} {alto} >>").score, ENGRAVED).systems[0]
    signs = _signs(system)
    keys = [x for x, name in signs if name == "accidentalSharp"]
    assert keys == pytest.approx([4.31, 4.31], abs=0.05)


def test_a_clef_that_opens_the_lines_of_a_staff_anew_is_not_said_the_line_before():
    music = (
        r"\time 4/4 c''1 \stopStaff s1 \break \startStaff \set Staff.forceClef = ##t "
        r"\clef treble c''1"
    )
    analysis = analyse(_document(music).score)
    first, _second = Planner(analysis, ENGRAVED, _seconds).plans()
    assert first.warning == 0
    assert analysis.columns[1][-1].closing == 0
    assert first.right == pytest.approx(ENGRAVED.width)


def test_the_editing_staff_has_its_signs_where_the_ones_kept_in_view_stand():
    r"""They are pinned over the music as it goes by, whatever the manner of the page is."""
    score = _document(r"\clef bass \key as \major \time 3/4 c2.").score
    system = layout_score(score, replace(ENGRAVED, single_line=True), _seconds).systems[0]
    pinned, _right = pinned_signs(score, system, score.bars[0].start)
    kinds = ("fClef", "accidental", "timeSig")
    kept = [item.x for item in pinned if isinstance(item, Glyph) and item.name.startswith(kinds)]
    drawn = [i.x for i in system.items if isinstance(i, Glyph) and i.name.startswith(kinds)]
    assert drawn == pytest.approx(kept)


# What LilyPond 2.26 prints after the signs that open a line: \override X.after-line-breaking


@pytest.mark.parametrize(
    ("opens", "repeat", "music"),
    [
        (r"", 4.06, 7.21),
        (r"\key d \major", 7.48, 10.96),
        (r"\time 3/4", 7.49, 10.64),
    ],
)
def test_a_repeat_sign_that_opens_a_line_stands_after_its_signs(opens, repeat, music):
    notes = "c''2." if "time" in opens else "c''1"
    line = _systems(rf"c''1 {opens} \break \repeat volta 2 {{ {notes} {notes} }}")[1]
    strokes = [item for item in line.items if isinstance(item, Line) and item.x1 == item.x2]
    thick = max(strokes, key=lambda item: item.width)
    assert thick.x1 - thick.width / 2 - _left(line) == pytest.approx(repeat, abs=0.06)
    head = next(x for x, name in _signs(line) if name.startswith("notehead"))
    assert head == pytest.approx(music, abs=0.12)


def test_what_stands_before_the_head_keeps_its_room_after_such_a_repeat_sign():
    source = r"\key d \major c''1 \break \repeat volta 2 {{ {0} d''1 }}"
    accidental = _signs(_systems(source.format("ces''1"))[1])
    flat = next(x for x, name in accidental if name == "accidentalFlat")
    assert flat == pytest.approx(9.93, abs=0.2)
    grace = _signs(_systems(source.format(r"\grace b'8 d''1"))[1])
    head = next(x for x, name in grace if name == "noteheadWhole")
    assert head == pytest.approx(11.56, abs=0.12)


@pytest.mark.parametrize(
    ("opens", "again", "tie", "slur"),
    [
        (r"", r"", 3.52, 3.82),
        (r"\key es \major", r"", 7.1, 6.9),
        (r"\key d \major", r"\repeat volta 2", 9.49, 6.35),
    ],
)
def test_a_curve_from_the_line_before_begins_where_the_signs_end(opens, again, tie, slur):
    ends = {}
    for mark, last in (("~", ""), ("(", ")")):
        first, second = _systems(rf"{opens} c''1{mark} \break {again} {{ c''1{last} c''1 }}")
        (left,), (right,) = (
            [item for item in line.items if isinstance(item, Curve)] for line in (first, second)
        )
        bar = max(x for x, name in _signs(first) if name == "|") + _left(first)
        ends[mark] = right.start[0] - _left(second), left.end[0] - bar
    assert ends["~"] == pytest.approx((tie, -0.16), abs=0.06)
    assert ends["("] == pytest.approx((slur, 0.04), abs=0.06)

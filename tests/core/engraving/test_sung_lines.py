r"""Syllables in a file that places its lines, held against LilyPond 2.26.

The numbers are read from PDFs engraved by it, in staff spaces: where hyphens and the lines of
held syllables begin and end, and that a syllable held over notes begins at the left of its own.
"""

from types import SimpleNamespace

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score, metrics
from euterpes.core.engraving.primitives import Anchor, Glyph, Line, Text
from euterpes.core.engraving.sung_lines import SungLines, _Set
from euterpes.core.lilypond import parse

PLACED = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30)) "
)
WIDE = 4.0
"""How wide each syllable is taken to be."""


def _lines(music, words, placed=PLACED, width=91.0):
    text = (
        rf"<< \new Staff {{ \new Voice = v {{ \time 4/4 {placed} {music} }} }} "
        rf"\new Lyrics \lyricsto v {{ {words} }} >>"
    )
    options = LayoutOptions(width=width, title=False, text_width=lambda _words, _size: WIDE)
    return layout_score(parse(text).score, options).systems


def _syllables(line):
    under = line.staff_tops[0] + 6
    return {item.text: item for item in line.items if isinstance(item, Text) and item.y > under}


def _heads(line):
    """Where each head of a line begins and ends."""
    found = []
    for item in line.items:
        if isinstance(item, Glyph) and item.name.startswith("notehead"):
            box = metrics.box(item.name)
            found.append((item.x + box.left, item.x + box.right))
    return sorted(found)


def _rules(line, width):
    """The level lines so thick under a line of music, from the left: hyphens or held lines."""
    under = line.staff_tops[0] + 6
    return sorted(
        (item.x1, item.x2)
        for item in line.items
        if isinstance(item, Line) and item.y1 == item.y2 > under and item.width == width
    )


@pytest.mark.parametrize(
    ("music", "words"),
    [
        ("g'2( a') g'1", "one two"),
        ("g'2 ~ g' g'1", "one two"),
        (r"g'2\melisma a'\melismaEnd g'1", "one two"),
        (r"\autoBeamOff g'8[ a'] r4 r2 g'1", "one two"),
        ("g'2 a' g'1", "one _ two"),
        ("g'2 r4 a' g'1", "one _ two"),
    ],
)
def test_a_syllable_held_over_notes_begins_at_the_left_of_its_own(music, words):
    (line,) = _lines(music, words)
    heads, said = _heads(line), _syllables(line)
    assert (said["one"].x, said["one"].anchor) == (pytest.approx(heads[0][0]), Anchor.LEFT)
    assert said["two"].x == pytest.approx(sum(heads[-1]) / 2 - WIDE / 2), "in its note's middle"


def test_a_line_of_words_that_ends_before_its_notes_holds_nothing():
    (line,) = _lines("g'2 a' g'1", "one")
    assert _syllables(line)["one"].x == pytest.approx(sum(_heads(line)[0]) / 2 - WIDE / 2)


def test_a_file_that_leaves_its_lines_to_the_program_has_syllables_in_the_middle():
    (line,) = _lines("g'2( a') g'1", "one two", placed="")
    assert _syllables(line)["one"].anchor is Anchor.CENTRE


@pytest.mark.parametrize(
    ("room", "hyphens"),
    [
        (0.4, []),
        (0.51, [(0.07, 0.44)]),
        (3.42, [(1.38, 2.04)]),
        (13.95, [(6.64, 7.3)]),
        (20.06, [(4.7, 5.36), (14.7, 15.36)]),
        (26.93, [(3.13, 3.79), (13.13, 13.79), (23.13, 23.79)]),
    ],
)
def test_hyphens_are_centred_and_more_where_there_is_room(room, hyphens):
    canvas = SimpleNamespace(analysis=SimpleNamespace(sung=lambda _staff: []))
    before, after = _Set(None, -WIDE, 0.0), _Set(None, room, room + WIDE)
    drawn = list(SungLines(canvas, None)._hyphens(before, after, 7.0))
    assert [value for line in drawn for value in (line.x1, line.x2)] == pytest.approx(
        [value for each in hyphens for value in each], abs=0.02
    )
    assert all((line.y1, line.y2) == (7.0, 7.0) for line in drawn)


def test_the_line_of_a_held_syllable_ends_with_its_last_note():
    (line,) = _lines("g'1( | a' | b') | g'1", "one __ two")
    ((left, right),) = _rules(line, 0.08)
    assert left == pytest.approx(_syllables(line)["one"].x + WIDE + 0.1)
    assert right == pytest.approx(_heads(line)[2][1])


def test_it_ends_at_the_next_syllable_where_that_is_nearer():
    (line,) = _lines("g'2 g'2 g'1", "one __ two three")
    ((_left, right),) = _rules(line, 0.08)
    assert right == pytest.approx(_syllables(line)["two"].x - 0.1)


BROKEN = r"g'1( | a' | \break b' | c'') | g'1"


def test_a_held_line_goes_on_in_the_next_line_of_music():
    first, second = _lines(BROKEN, "one __ two")
    ((_left, end),) = _rules(first, 0.08)
    assert end == pytest.approx(first.right, abs=0.25)
    ((left, right),) = _rules(second, 0.08)
    heads = _heads(second)
    assert (left, right) == pytest.approx((heads[0][0], heads[1][1]), abs=0.11)


def test_hyphens_go_on_in_the_next_line_only_where_the_syllable_is_held_there():
    first, second = _lines(BROKEN, "one -- two")
    assert _rules(first, 0.13) and _rules(second, 0.13)
    held = _syllables(second)["two"].x
    signs = _rules(second, 0.13)
    before = signs[0][0] + signs[-1][1] - held
    assert 3.0 < before < 4.5, "they are centred between the clef and the next syllable"
    first, second = _lines(r"g'1 | g'1 | \break g'1", "one -- two -- three")
    assert len(_rules(first, 0.13)) > 1 and not _rules(second, 0.13)


def test_syllables_keep_clear_of_low_notes():
    (high,), (low,) = _lines("g'1", "one"), _lines("g1", "one")
    assert _syllables(low)["one"].y - low.staff_tops[0] > (
        _syllables(high)["one"].y - high.staff_tops[0] + 1.0
    )


def test_a_held_syllable_takes_its_room_after_its_note():
    """What stands before the note of a wide syllable may come as near as it does to others."""
    held, alone = (
        _heads(_lines(f"g'4 g'4{slur} a'4{end} r4", "a two" + skip, width=400.0)[0])
        for slur, end, skip in (("(", ")", ""), ("", "", " a"))
    )
    assert held[1][0] - held[0][0] < alone[1][0] - alone[0][0]
    assert held[2][0] - held[1][0] > alone[2][0] - alone[1][0]


def _under(line, word):
    """How far under the middle of its staff a syllable stands."""
    return _syllables(line)[word].y - line.staff_tops[0] - 2.0


def test_a_slur_under_the_staff_moves_the_whole_line_of_words():
    (line,) = _lines("e'2 g' | e'1( | f'2 g') | g'1", "one two three four")
    heights = {round(_under(line, word), 3) for word in ("one", "two", "three", "four")}
    assert len(heights) == 1 and heights.pop() > 5.6
    (line,) = _lines("e'2 g' | e'1 | g'1", "one two three four")
    assert _under(line, "three") == pytest.approx(5.5)


@pytest.mark.parametrize("sign", ["--", "__"])
def test_hyphens_and_held_lines_keep_clear_of_low_notes_too(sign):
    held = r"\slurUp g'1( | c'4 g c' g) | g'1"
    (plain,) = _lines(held, "one two")
    (line,) = _lines(held, f"one {sign} two")
    assert _under(plain, "one") == pytest.approx(5.5)
    assert _under(line, "one") > 5.55
    low = max(
        item.y + metrics.box(item.name).bottom
        for item in line.items
        if isinstance(item, Glyph) and item.name.startswith("notehead")
    )
    signs = [
        i.y1 - i.width / 2 for i in line.items if isinstance(i, Line) and i.width in (0.13, 0.08)
    ]
    assert min(y for y in signs if y > low) == pytest.approx(low + 0.5, abs=0.02)


def test_the_room_a_file_asks_for_is_kept_from_low_notes():
    layout = (
        r"\layout { \context { \Lyrics "
        r"\override VerticalAxisGroup.nonstaff-relatedstaff-spacing.padding = #1.2 } }"
    )
    text = (
        rf"\score {{ << \new Staff {{ \new Voice = v {{ \time 4/4 {PLACED} g1 }} }} "
        rf"\new Lyrics \lyricsto v {{ one }} >> {{}} }}"
    )
    options = LayoutOptions(width=60.0, title=False, text_width=lambda _words, _size: WIDE)
    usual, asked = (
        layout_score(parse(text.replace("{}", more)).score, options).systems[0]
        for more in ("", layout)
    )
    assert _under(asked, "one") - _under(usual, "one") == pytest.approx(0.7)


def test_a_wide_first_syllable_passes_beside_the_tail_of_the_clef():
    """The clef reaches far down only on its left: words beside its tail stay where they are."""
    text = (
        rf"<< \new Staff {{ \new Voice = v {{ {PLACED} g'1 }} }} "
        rf"\new Lyrics \lyricsto v {{ bb }} >>"
    )
    for wide, moved in ((12.4, False), (14.0, True)):
        options = LayoutOptions(width=60, title=False, text_width=lambda _words, _size, w=wide: w)
        (line,) = layout_score(parse(text).score, options).systems
        assert (_under(line, "bb") > 5.6) is moved, wide


BETWEEN = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details "
    r"= #'((Y-offset . 10) (alignment-distances . ({}))) "
)


def _words_under(upper, lower, words="fa ma do lo", apart=10, room=0.5):
    """How far under the middle of its staff a line of words stands, over a staff so far down."""
    text = rf"""\score {{
      << \new Staff {{ {BETWEEN.format(apart)} {upper} }} \addlyrics {{ {words} }}
         \new Staff {{ \clef bass {lower} }} >>
      \layout {{ \context {{ \Lyrics
        \override VerticalAxisGroup.nonstaff-relatedstaff-spacing.basic-distance = #8
        \override VerticalAxisGroup.nonstaff-relatedstaff-spacing.padding = #{room} }} }} }}"""
    (line,) = layout_score(parse(text).score, LayoutOptions(width=91.0, title=False)).systems
    first = words.split()[0]
    (y,) = {item.y for item in line.items if isinstance(item, Text) and item.text == first}
    return y - line.staff_tops[0] - 2.0


@pytest.mark.parametrize(
    ("apart", "lower", "under"),
    [
        (16, "e'4 e' e' e'", 8.0),
        (14, "e'4 e' e' e'", 7.92),
        (13, "e'4 e' e' e'", 6.92),
        (12, "e'4 e' e' e'", 5.92),
        (13, "g'4 g' g' g'", 5.92),
        (12, "c4 c c c", 7.47),
        (11, "c4 c c c", 6.47),
        (11, "e4 e e e", 7.42),
    ],
)
def test_the_next_staff_and_its_notes_draw_the_words_nearer_their_own(apart, lower, under):
    assert _words_under("b'4 b' b' b'", lower, apart=apart) == pytest.approx(under, abs=0.06)


def test_letters_that_hang_under_their_line_keep_as_far_from_the_next_staff():
    plain, hanging = (_words_under("b'4 b'", "e'4 e'", words, 13) for words in ("fa do", "pa ga"))
    assert plain - hanging == pytest.approx(0.5, abs=0.06)


@pytest.mark.parametrize("lower", ["c4 c c c", "e'4 e' e' e'", "g'4 g' g' g'"])
@pytest.mark.parametrize("apart", [6, 8, 10])
def test_words_never_go_past_the_next_staff_for_want_of_room(apart, lower):
    """They stand as near under their own staff's notes as they may, whatever is there."""
    assert _words_under("b'4 b' b' b'", lower, apart=apart) == pytest.approx(5.66, abs=0.06)
    assert _words_under("c'4 c' c' c'", lower, apart=apart, room=1.8) == pytest.approx(
        7.17, abs=0.06
    )


def test_a_line_with_no_more_than_a_silent_syllable_has_nothing_to_place():
    (line,) = _lines("g'1", '""')
    assert not any(line.text for line in _syllables(line).values())


def test_words_keep_from_the_lowest_line_of_their_staff_where_no_note_is_under_it():
    assert _words_under("g'4 g' g' g'", "g'4 g' g' g'", apart=6) == pytest.approx(4.37, abs=0.06)


def test_the_stems_between_two_staves_do_not_move_the_words():
    upper = r"b''8[ \change Staff = down g d g] \change Staff = up b''2"
    text = rf"""<< \new Staff = up {{ {BETWEEN.format(14)} \new Voice = v {{ {upper} }} }}
      \new Lyrics \lyricsto v {{ fa ma do lo re }}
      \new Staff = down {{ \clef bass s1 }} >>"""
    (line,) = layout_score(parse(text).score, LayoutOptions(width=91.0, title=False)).systems
    (y,) = {item.y for item in line.items if isinstance(item, Text) and item.text == "fa"}
    assert y - line.staff_tops[0] - 2.0 == pytest.approx(5.5)

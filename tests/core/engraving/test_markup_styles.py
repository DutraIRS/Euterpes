r"""How a markup sets its words: size, colour, a frame, bold and italics together."""

from __future__ import annotations

import math

import pytest

from euterpes.core.engraving import LayoutOptions, Line, Text, layout_score
from euterpes.core.engraving.canvas import text_width
from euterpes.core.engraving.primitives import TextStyle, magnified, raised, underlined_runs
from euterpes.core.engraving.svg import _letters, write_svg
from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.markup_reader import colour_of, font_size


def _mark(markup: str):
    (event,) = parse("{ c''4^\\markup " + markup + " }").score.events()
    (mark,) = event.texts
    return mark


def test_concat_joins_its_words_and_super_raises_one():
    ordinal = r'{ "the" \concat { "3" \super \underline "rd" "," } \concat { "4" \super "th" } }'
    assert _mark(ordinal).text == "the 3ʳ̲ᵈ̲, 4ᵗʰ"
    score = parse(r'\markup \line { "for" \concat { "5" \super "th" } "fingers" } { c1 }').score
    assert [p.text for p in score.paragraphs] == ["for 5ᵗʰ fingers"]


def test_whiteout_breaks_the_staff_lines_around_the_words():
    r"""Hanon Nos. 32-34 hang words over the staff, ``\whiteout`` keeping the lines out of them."""
    written = r"""\new Staff << {{ c''2. c''2. }}
\new Voice {{ s2.^\markup \with-dimensions #'(0 . 0) #'(0 . 0) \translate #'(0 . -3.5)
  {} \fontsize #-1 \center-column {{ "Repeat this" "measure 4 times." }} }} >>"""

    def level_lines(whiteout: str) -> list[Line]:
        layout = layout_score(parse(written.format(whiteout)).score, LayoutOptions(width=100.0))
        items = layout.systems[0].items
        return [i for i in items if isinstance(i, Line) and i.y1 == i.y2 and i.x2 > i.x1]

    plain, broken = level_lines(""), level_lines(r"\whiteout")
    assert len(broken) == len(plain) + 1  # one staff line in two pieces, a gap under the words
    assert _mark(r'\whiteout "w"').whiteout and not _mark('"w"').whiteout


def test_a_center_column_centres_its_lines_on_one_another():
    r"""Hanon No. 34: "Repeat this" stands centred over "measure 10 times."."""
    written = r"""{{ c''2^\markup \{} {{ "Repeat this" "measure 10 times." }} c''2 }}"""

    def starts(column: str) -> dict[str, float]:
        layout = layout_score(parse(written.format(column)).score, LayoutOptions(width=100.0))
        return {i.text: i.x for i in layout.systems[0].items if isinstance(i, Text)}

    left, centred = starts("column"), starts("center-column")
    assert left["Repeat this"] == pytest.approx(left["measure 10 times."])
    long, short = centred["measure 10 times."], centred["Repeat this"]
    room = (len("measure 10 times.") - len("Repeat this")) * 0.3
    assert long + room < short < long + 4 * room  # pushed right, about half the difference
    right = starts("right-column")
    assert right["Repeat this"] > short


def test_rotate_slants_the_words_and_keeps_them_clear_of_the_notes():
    r"""Hanon No. 1's "ascending" and "descending" (``\rotate #15``, ``#-15``)."""
    assert _mark(r'\rotate #15 "ascending"').angle == 15.0
    assert _mark(r'\rotate #-15 "descending"').angle == -15.0
    assert _mark('"level"').angle == 0.0

    def placed(markup: str) -> tuple[float, float]:
        score = parse(r"{ c''4 d'' e'' f''^\markup " + markup + " | g''1 }").score
        (system,) = layout_score(score, LayoutOptions(width=100.0)).systems
        words = next(i for i in system.items if isinstance(i, Text) and i.text == "descending")
        return words.y - system.staff_tops[0], words.angle

    (level, _flat), (turned, angle) = placed('"descending"'), placed(r'\rotate #-15 "descending"')
    assert angle == -15.0
    assert turned < level - 0.5  # its low end would reach the note after it: set higher


def test_a_mark_keeps_how_its_markup_sets_it_and_level_words_are_listed():
    (note,) = parse(r'{ \mark \markup \rotate #15 \whiteout "Trio" c\'1 }').score.events()
    assert (note.texts[0].angle, note.texts[0].whiteout) == (15.0, True)
    document = parse('\\markup \\rotate #15 "between"\n{ c\'1 }')
    listed = [d.arguments for d in document.diagnostics if d.severity is Severity.INFO]
    assert (("what", "\\rotate"),) in listed


def test_an_underline_marks_letters_the_painters_rule_under():
    plain, runs = underlined_runs("4ᵗ̲ʰ̲ and")
    assert (plain, runs) == ("4ᵗʰ and", [(1, 3)])
    assert raised(plain[1:3]) and not raised("th")
    assert text_width("ᵗ̲ʰ̲") == text_width("ᵗʰ")  # the marks take no room
    svg = _letters("4ᵗ̲ʰ̲ & 5")
    assert svg == '4<tspan text-decoration="underline">ᵗʰ</tspan> &amp; 5'


def test_a_fill_line_with_an_empty_item_sets_the_other_against_the_far_side():
    text = r'\markup \fill-line { "" \line { "C." "L." "HANON." } } { c1 }'
    score = parse(text).score
    assert [(p.centred, p.side) for p in score.paragraphs] == [(False, "right")]
    layout = layout_score(score, LayoutOptions(width=120.0, title=True))
    (words,) = [item for item in layout.header if isinstance(item, Text)]
    assert words.anchor.value == "right" and words.x == pytest.approx(layout.width - 4.0, abs=4.0)
    assert parse(r'\markup \fill-line { "a" "b" } { c1 }').score.paragraphs[0].centred


@pytest.mark.parametrize(
    ("markup", "size"),
    [
        (r'\fontsize #3 "big"', 3.0),
        (r'\fontsize #-2 "small"', -2.0),
        (r'\fontsize # -1 "spaced"', -1.0),
        (r'\fontsize #2 \fontsize #1 "both"', 3.0),
        (r'\small "small"', -1.0),
        (r'\large "large"', 1.0),
        (r'\huge "huge"', 2.0),
        (r'\teeny "teeny"', -3.0),
        (r'\large \larger "larger"', 2.0),
        (r'\magnify #2 "double"', 6.0),
        (r'\abs-fontsize #22 "points"', 6.0),
        (r'"plain"', 0.0),
    ],
)
def test_a_markup_size_is_read_in_lilypond_steps(markup, size):
    assert _mark(markup).size == pytest.approx(size)


@pytest.mark.parametrize(
    ("written", "colour"),
    [
        ("#red", "#ff0000"),
        ("#green", "#00ff00"),  # LilyPond's green is pure, not CSS's darker one
        ("#darkyellow", "#808000"),
        ("#(rgb-color 1 0 0.5)", "#ff0080"),
        ("#(x11-color 'DarkRed)", "darkred"),
        ('#(x11-color "SteelBlue")', "steelblue"),
        ("#(x11-color 'green)", "#00ff00"),
        ('"#00ff00"', "#00ff00"),
        ('"lightsteelblue"', "lightsteelblue"),
        ("#myColour", ""),  # kept in a variable: not known
    ],
)
def test_a_colour_is_read_as_lilypond_mixes_it(written, colour):
    assert colour_of(written) == colour


def test_with_color_reaches_the_words_at_a_note():
    assert _mark(r'\with-color #red "rosso"').colour == "#ff0000"
    assert _mark(r'\with-color "#123456" \bold "dark"').colour == "#123456"


def test_bold_and_italic_together_are_both_kept():
    mark = _mark(r'\bold \italic "both"')
    assert (mark.bold, mark.italic) == (True, True)


def test_a_markup_takes_the_size_and_colour_of_its_first_words():
    mark = _mark(r'{ \bold "Andante (" \tiny \note-by-number #3 #0 #1 \tiny "=132)" }')
    assert mark.size == 0.0
    assert _mark(r'{ "plain" \with-color #red "red" }').colour == ""
    assert _mark(r'{ \tiny "small" \large "large" }').size == -2.0


def test_font_size_steps_double_every_six():
    assert magnified(6) == pytest.approx(2.0)
    assert magnified(-6) == pytest.approx(0.5)
    assert font_size("magnify", "#0.5", 0.0) == pytest.approx(-6.0)
    assert font_size("fontsize", "#x", 1.0) == 1.0  # not a number: unchanged
    assert math.isclose(font_size("abs-fontsize", "#11", 4.0), 0.0)


def _words(text: str) -> dict[str, Text]:
    layout = layout_score(parse(text).score, LayoutOptions(width=120.0, title=True))
    items = [i for s in layout.systems for i in s.items]
    return {item.text: item for item in items if isinstance(item, Text)}


def test_words_at_notes_are_drawn_in_their_size_colour_and_style():
    words = _words(
        r"""{ c''4^\markup \fontsize #6 "big" d''^\markup \with-color #blue "blue"
        e''^\markup \bold \italic "both" f''^"plain" }"""
    )
    assert words["big"].size == pytest.approx(2 * words["plain"].size)
    assert words["blue"].colour == "#0000ff"
    assert words["plain"].colour == ""
    assert words["both"].style is TextStyle.BOLD_ITALIC


def test_a_paragraph_is_drawn_in_its_size_and_colour_and_framed_when_boxed():
    text = r"""{ c''1 }
    \markup \box { Boxed words }
    \markup \fontsize #-2 \with-color #red { Small red words }
    \markup { Plain words }"""
    words = _words(text)
    assert words["Small red words"].size == pytest.approx(words["Plain words"].size * 2 ** (-1 / 3))
    assert words["Small red words"].colour == "#ff0000"
    layout = layout_score(parse(text).score, LayoutOptions(width=120.0, title=True))
    boxed = words["Boxed words"]
    frame = [
        i
        for s in layout.systems
        for i in s.items
        if isinstance(i, Line) and min(i.y1, i.y2) < boxed.y < max(i.y1, i.y2)
    ]
    assert len(frame) == 2  # the two sides of the box stand either side of its words
    assert min(f.x1 for f in frame) < boxed.x


def test_the_picture_keeps_the_colour_and_both_styles():
    layout = layout_score(
        parse(r"""{ c''4^\markup \with-color #red \bold \italic "both" }""").score,
        LayoutOptions(width=120.0, title=False),
    )
    svg = write_svg(layout, lambda point: "")
    element = next(line for line in svg.split("<text") if ">both<" in line)
    assert 'font-weight="bold"' in element
    assert 'font-style="italic"' in element
    assert 'fill="#ff0000"' in element


def test_words_written_before_the_music_stand_above_it_under_the_title():
    text = r"""\header { title = "Exercise" }
    \markup { Before the music }
    \score { { c''1 } }
    \markup { After the music }"""
    score = parse(text).score
    assert [p.before for p in score.paragraphs] == [True, False]
    layout = layout_score(score, LayoutOptions(width=120.0, title=True))
    header = {item.text: item for item in layout.header if isinstance(item, Text)}
    (system,) = layout.systems
    words = {item.text: item for item in system.items if isinstance(item, Text)}
    assert header["Exercise"].y < header["Before the music"].y < system.staff_tops[0]
    assert "Before the music" not in words
    assert words["After the music"].y > system.staff_tops[0] + 4


def test_a_tempo_shows_the_note_it_counts_whatever_its_length():
    assert "\U0001d161 = 60" in _words(r"{ \tempo 16 = 60 c''1 }")
    assert "\U0001d15d = 60" in _words(r"{ \tempo 1 = 60 c''1 }")

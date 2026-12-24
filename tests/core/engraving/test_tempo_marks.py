r"""Tempo marks as LilyPond sets them in a file that places its own lines.

The numbers are LilyPond 2.26's, read from its PDF in staff spaces: how far right of the note
each part begins and ends, and how high over the line the words stand on.
"""

import pytest

from euterpes.core.duration import Duration
from euterpes.core.engraving import Glyph, LayoutOptions, Line, Text, layout_score
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.primitives import BOLD_WIDTH
from euterpes.core.engraving.tempo_marks import beat_note
from euterpes.core.lilypond import parse

PLACED = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
)


@pytest.mark.parametrize(
    ("beat", "end", "stem", "flag_end", "dots"),
    [
        (Duration(0), 1.74, None, None, []),
        (Duration(1), 1.22, 3.15, None, []),
        (Duration(2, 2), 2.74, 3.15, None, [1.55, 2.35]),
        (Duration(3), 1.89, 3.15, 1.89, []),
        (Duration(3, 1), 2.45, 3.15, 1.89, [2.05]),
        (Duration(4), 1.90, 3.15, 1.90, []),
        (Duration(5), 1.89, 4.05, 1.89, []),
        (Duration(6, 1), 2.45, 4.94, 1.89, [2.05]),
    ],
)
def test_the_note_of_a_beat_is_built_as_lilyponds(beat, end, stem, flag_end, dots):
    parts, right = beat_note(beat, 0.0)
    assert right == pytest.approx(end, abs=0.27), "Bravura's flags and heads are not Feta's"
    tops = [-part.y2 for part in parts if isinstance(part, Line)]
    assert tops == ([] if stem is None else [pytest.approx(stem, abs=0.06)])
    glyphs = [part for part in parts if isinstance(part, Glyph)]
    assert all(glyph.scale == pytest.approx(0.891, abs=0.001) for glyph in glyphs)
    assert -glyphs[0].y == pytest.approx(0.5 * 0.891, abs=0.001), "its head stands on the line"
    assert [glyph.name.startswith("flag") for glyph in glyphs].count(True) == bool(flag_end)
    placed = [glyph.x for glyph in glyphs if glyph.name == "augmentationDot"]
    assert placed == pytest.approx(dots, abs=0.12)


def _mark(tempo, before="", width=lambda words, size: 0.5 * len(words) * size):
    score = parse(f"{{ {PLACED} {before} \\tempo {tempo} c''1 }}").score
    items = layout_score(score, LayoutOptions(width=90.0, text_width=width)).systems[0].items
    texts = [item for item in items if isinstance(item, Text)]
    heads = [item for item in items if isinstance(item, Glyph) and item.scale != 1.0]
    return texts, heads


def test_the_number_after_the_words_is_plain_and_in_brackets():
    texts, (head, *_) = _mark('"Allegro" 4 = 120')
    assert [(text.text, text.style.value) for text in texts] == [
        ("Allegro", "bold"),
        ("(", "regular"),
        ("\u00a0= 120)", "regular"),
    ]
    assert {text.size for text in texts} == {WORDS}
    assert len({text.y for text in texts}) == 1
    letter = 0.5 * WORDS
    words, bracket, number = (text.x for text in texts)
    assert bracket - words == pytest.approx(8 * letter * BOLD_WIDTH), "a space after the words"
    assert head.x - bracket == pytest.approx(letter)
    assert number - head.x == pytest.approx(1.18 * 0.891, abs=0.001)


def test_a_number_alone_is_plain_and_has_no_brackets():
    texts, heads = _mark("2 = 60")
    assert [(text.text, text.style.value) for text in texts] == [("\u00a0= 60", "regular")]
    assert [head.name for head in heads] == ["noteheadHalf"]
    texts, _ = _mark("8 = 80-90")
    assert texts[0].text == "\u00a0= 80\u2009\u2013\u200990"


def test_words_alone_have_no_note():
    texts, heads = _mark('"Presto"')
    assert ([text.text for text in texts], heads) == (["Presto"], [])


@pytest.mark.parametrize(
    ("tempo", "high_one"), [('"Allegro" 4 = 120', 4), ('"Allegro assai"', 4), ("4 = 120", 2)]
)
def test_a_mark_clears_the_high_notes_under_all_of_it(tempo, high_one):
    def over_the_staff(notes):
        score = parse(f"{{ {PLACED} \\tempo {tempo} {notes} }}").score
        options = LayoutOptions(width=90.0, text_width=lambda words, size: 0.4 * len(words) * size)
        line = layout_score(score, options).systems[0]
        words = next(item for item in line.items if isinstance(item, Text))
        return line.staff_tops[0] - words.y

    notes = ["c''16"] * 4 + ["c''2."]
    level = over_the_staff(" ".join(notes))
    notes[high_one - 1] = "c''''16"
    assert over_the_staff(" ".join(notes)) > level + 2, "that note is under the end of the mark"


def test_words_in_normal_text_stay_plain_and_italic_ones_slant():
    (words, *_), _ = _mark(r'\markup \normal-text "Allegro" 4 = 60')
    assert words.style.value == "regular"
    (words, *_), _ = _mark(r'\markup \italic "Lento" 4 = 60')
    assert words.style.value == "bold italic"


@pytest.mark.parametrize(
    ("steps", "words_end", "head", "head_end"), [(3, 11.76, 13.75, 15.39), (-3, 5.91, 6.92, 7.74)]
)
def test_a_mark_set_larger_is_so_with_its_note_and_its_number(steps, words_end, head, head_end):
    """As far as the letters of this font go: what LilyPond has grows as much, all of it."""
    asked = rf"\once \override Score.MetronomeMark.font-size = #{steps}"
    texts, (note,) = _mark('"Allegro" 4 = 63')
    larger, (its_note,) = _mark('"Allegro" 4 = 63', asked)
    times = 2 ** (steps / 6)
    assert [text.size for text in larger] == pytest.approx([times * WORDS] * 3)
    assert its_note.scale == pytest.approx(times * note.scale)
    assert its_note.x - larger[0].x == pytest.approx(times * (note.x - texts[0].x))
    assert (head_end - head) / 1.16 == pytest.approx(times, abs=0.02), "LilyPond's note"
    assert words_end / 8.34 == pytest.approx(times, abs=0.02), "LilyPond's word"


def test_a_mark_moved_takes_no_room_where_it_goes():
    """LilyPond's ``extra-offset`` moves what has its place: the line does not make way for it."""

    def line(move):
        score = parse(f"{{ {PLACED} {move} \\tempo \"Allegro\" c''1 }}").score
        return layout_score(score, LayoutOptions(width=90.0)).systems[0]

    kept = line("")
    moved = line(r"\once \override Score.MetronomeMark.extra-offset = #'(2 . 5)")
    assert moved.staff_tops == kept.staff_tops and moved.tempos == kept.tempos
    words, others = (
        next(item for item in each.items if isinstance(item, Text)) for each in (kept, moved)
    )
    assert (others.x - words.x, others.y - words.y) == pytest.approx((2, -5))


@pytest.mark.parametrize(
    ("tempo", "over"),
    [
        ('"Andante"', 0.85),
        ('"Andante" 4 = 72', 1.09),
        ('"Largo"', 1.27),
        ('"Largo" 4 = 72', 1.27),
        ("4 = 72", 0.85),
    ],
)
def test_a_mark_stands_by_the_letter_that_hangs_lowest(tempo, over):
    score = parse(f"{{ {PLACED} \\tempo {tempo} c''1 }}").score
    (line,) = layout_score(score, LayoutOptions(width=90.0)).systems
    assert line.tempos[0][1] == pytest.approx(over, abs=0.04)


def test_what_hangs_stands_beside_what_is_high_rather_than_over_it():
    """The ``)`` after the number goes down past the end of high words, as LilyPond's."""

    def over(words):
        notes = rf"c''4 c''^\markup {{ \italic {words} }} c''2"
        score = parse(f"{{ {PLACED} \\tempo \"Andante\" 4 = 72 {notes} }}").score
        options = LayoutOptions(width=22.0, text_width=lambda each, size: 0.5 * len(each) * size)
        return layout_score(score, options).systems[0].tempos[0][1]

    assert over("l") > over("a") + 0.3

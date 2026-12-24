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


def _mark(tempo, width=lambda words, size: 0.5 * len(words) * size):
    score = parse(f"{{ {PLACED} \\tempo {tempo} c''1 }}").score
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

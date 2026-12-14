r"""A file of several ``\score`` blocks, printed one after another as LilyPond prints a book."""

from euterpes.core.engraving import LayoutOptions, Text, layout_score
from euterpes.core.engraving.pages import book_pages
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.document import book

BOOK = r"""\header { title = "Two Little Pieces" composer = "Anon." }
\markup { "Play both without a break." }
\score {
  \header { piece = "No. 1" }
  { c'1 d'1 }
}
\markup { "The second is in G." }
\score {
  \header { piece = "No. 2" }
  { \key g \major e'1 fis'1 g'1 }
  \layout { \context { \Score \omit BarNumber } }
}
\markup { "End." }
"""


def test_each_score_is_read_with_its_own_words_settings_and_titles():
    first, second = book(BOOK)
    assert dict(first.header) == {
        "title": "Two Little Pieces",
        "composer": "Anon.",
        "piece": "No. 1",
    }
    assert dict(second.header) == {"piece": "No. 2"}  # the book's title is printed once
    assert [(p.text, p.before) for p in first.paragraphs] == [("Play both without a break.", True)]
    assert [(p.text, p.before) for p in second.paragraphs] == [
        ("The second is in G.", True),
        ("End.", False),
    ]
    assert len(first.bars) == 2 and len(second.bars) == 3
    assert first.bar_numbers and not second.bar_numbers  # a score's \layout is its own


def test_the_editor_still_shows_the_first_score_and_says_so():
    document = parse(BOOK)
    assert len(document.score.bars) == 2
    assert any("Only the first score" in d.message for d in document.diagnostics)
    assert book(r"{ c'1 }")[0].bars == parse(r"{ c'1 }").score.bars


MIDI = r"""music = { c'1 d'1 }
\score { \new Staff \music \layout { } }
\markup { "Between." }
\score { \new Staff \music \midi { } }
\markup { "After." }
"""


def test_a_score_for_midi_alone_is_not_printed():
    (only,) = book(MIDI)
    assert [p.text for p in only.paragraphs] == ["Between.", "After."]
    first, second = book(r"\score { c'1 \midi { } } \score { d'1 } \score { e'1 }")
    assert [e.notes[0].pitch.step for s in (first, second) for e in s.events()] == [1, 2]
    (alone,) = book(r"\score { c'1 \midi { } }")  # with nothing else to print, it is shown
    assert len(list(alone.events())) == 1


def test_signs_hidden_in_another_scores_music_stay_there():
    text = r"""\score { c'1 }
\score { { \omit Score.BarNumber \omit Staff.TimeSignature \hide Staff.BarLine d'1 } }"""
    shown = parse(text).score
    assert shown.bar_numbers and shown.time_signatures and shown.bar_lines
    second = book(text)[1]
    assert not (second.bar_numbers or second.time_signatures or second.bar_lines)


def test_settings_outside_the_scores_reach_every_one_and_those_inside_only_their_own():
    text = r"""\accidentalStyle modern
\score { c'1 \layout { #(layout-set-staff-size 14) } }
#(set-global-staff-size 24)
\score { d'1 }
\paper { paper-width = 150\mm paper-height = 200\mm }
\score { e'1 \paper { indent = 0\mm } }"""
    first, second, third = book(text)
    assert {score.accidental_style for score in (first, second, third)} == {"modern"}
    assert [score.staff_size for score in (first, second, third)] == [24, 24, 24]
    assert first.paper_mm == second.paper_mm == third.paper_mm == (150.0, 200.0)
    assert [score.indents_mm[0] for score in (first, second, third)] == [None, None, 0.0]


def test_a_part_of_a_book_keeps_its_own_paper():
    text = r"""\book {
\bookpart { \paper { paper-width = 100\mm paper-height = 120\mm }
\score { c'1 } \score { d'1 \paper { indent = 0\mm } } }
\bookpart { \score { e'1 } }
}"""
    first, second, third = book(text)
    assert first.paper_mm == second.paper_mm == (100.0, 120.0)
    assert third.paper_mm is None
    assert [score.indents_mm[0] for score in (first, second, third)] == [None, 0.0, None]


def _words(layout):
    return [item.text for item in layout.header if isinstance(item, Text)]


def test_the_piece_stands_under_the_words_before_the_music():
    first, second = book(BOOK)
    options = LayoutOptions(width=100.0)
    words = _words(layout_score(first, options, None))
    assert words.index("Play both without a break.") < words.index("No. 1")
    assert _words(layout_score(second, options, None))[-1] == "No. 2"


def test_a_score_begins_where_the_one_before_ends_if_it_fits():
    layouts = [layout_score(score, LayoutOptions(width=100.0), None) for score in book(BOOK)]
    pages = book_pages(layouts, 200.0)
    assert len(pages) == 1 and [part.score for part in pages[0]] == [0, 1]
    first, second = pages[0]
    assert second.top < -first.systems[-1].bottom  # below the first score, with room between
    short = book_pages(layouts, layouts[0].systems[-1].bottom + 1.0)
    assert [[part.score for part in page] for page in short] == [[0], [1]]
    assert all(part.header for page in short for part in page)


def test_a_page_break_before_a_score_or_at_its_start_begins_a_page():
    between = r"""\score { \new Staff { c'4 d' e' f' | g'1 } }  \pageBreak  \markup "Second"
\score { \new Staff { c''4 b' a' g' | f'1 } }"""
    inside = r"""\score { \new Staff { c'4 d' e' f' | g'1 } }
\score { \new Staff { \pageBreak c''4 b' a' g' | f'1 } }"""
    for text in (between, inside):
        scores = book(text)
        assert len(scores) == 2  # the break is no score of its own
        assert [score.opens_page for score in scores] == [False, True]
        layouts = [layout_score(score, LayoutOptions(width=100.0), None) for score in scores]
        assert [[part.score for part in page] for page in book_pages(layouts, 200.0)] == [[0], [1]]
    assert len(parse(between).score.bars) == 2  # the editor shows the first as before


def test_words_before_a_page_break_end_the_page_of_the_score_before():
    text = r"""\score { \new Staff { c'1 } }
\noPageBreak
\markup "(1) A footnote."
\pageBreak
\markup "No. 2"
\score { \new Staff { d'1 } }"""
    first, second = book(text)
    assert [(p.text, p.before) for p in first.paragraphs] == [("(1) A footnote.", False)]
    assert [(p.text, p.before) for p in second.paragraphs] == [("No. 2", True)]
    layouts = [layout_score(score, LayoutOptions(width=100.0), None) for score in (first, second)]
    pages = book_pages(layouts, 200.0)
    assert [[part.score for part in page] for page in pages] == [[0], [1]]
    words = [item.text for item in pages[0][0].systems[-1].items if isinstance(item, Text)]
    assert "(1) A footnote." in words  # under the first score's music, on its page


PARTS = r"""\paper { oddFooterMarkup = \markup "plain" }
\book {
  \bookpart { \score { { c'1 } } \score { { d'1 } } }
  \bookpart {
    \paper { oddFooterMarkup = \markup \column { \if \on-first-page-of-part "Note" "plain" } }
    \score { { e'1 } }
  }
}"""


def test_each_book_part_begins_a_page_with_its_own_footer():
    scores = book(PARTS)
    assert [score.part for score in scores] == [1, 1, 2]
    assert [score.opens_page for score in scores] == [False, False, True]
    assert [line.text for line in scores[0].footer] == ["plain"]
    assert [(line.text, line.part_first) for line in scores[2].footer] == [
        ("Note", True),
        ("plain", False),
    ]


PLACED = r"""\score {{ \new Staff {{ c'1 }} }}
\markup "No. 2"
\score {{ \new Staff {{
  \once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . {}))
  d'1 }} }}"""


def test_a_placed_score_stands_at_its_offset_and_its_words_follow_the_one_before():
    for offset in (60.0, 8.0):  # 8 is over the first score: as LilyPond would set it
        layouts = [
            layout_score(score, LayoutOptions(width=100.0), None)
            for score in book(PLACED.format(offset))
        ]
        first, second = book_pages(layouts, 200.0)[0]
        system = second.systems[0]
        assert abs(system.top - second.top - offset) < 1e-9  # its ink top, below the page top
        assert abs(-second.top - (first.systems[-1].bottom - first.top + 1.0)) < 1e-9

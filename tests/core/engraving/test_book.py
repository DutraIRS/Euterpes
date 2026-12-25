r"""A file of several ``\score`` blocks, printed one after another as LilyPond prints a book."""

import pytest

from euterpes.core.engraving import Curve, Glyph, LayoutOptions, Line, Text, layout_score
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


def test_a_score_layout_sets_that_scores_indents_and_old_bar_names_read():
    text = r"""\paper { indent = 0\mm }
\score { c'1 \layout { indent = 12.1\mm short-indent = 3\mm } }
\score { d'1 \bar ":|" }"""
    first, second = book(text)
    assert first.indents_mm == (12.1, 3.0)
    assert second.indents_mm == (0.0, None)


def test_a_start_repeat_written_at_the_very_beginning_is_drawn():
    (score,) = book('\\score { { \\bar ".|:" c\'1 d\'1 \\bar ":|." } }')
    assert score.opens_with_repeat
    drawn = layout_score(score, LayoutOptions(width=100.0), None)
    plain = layout_score(
        book("\\score { { c'1 d'1 \\bar \":|.\" } }")[0], LayoutOptions(width=100.0), None
    )
    assert len(drawn.systems[0].items) > len(plain.systems[0].items)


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


def test_a_tweaked_chord_note_takes_the_head_asked_for() -> None:
    source = r"\new Staff \relative c' { <\tweak duration-log #1 c \tweak color #red e>8 }"
    parsed = parse(source)
    assert not parsed.diagnostics
    notes = parsed.score.staves[0].voices[0].events[0].notes
    assert [note.head_log for note in notes] == [1, None]


def test_an_accent_written_with_a_side_keeps_it_whatever_the_stem() -> None:
    def mark_height(side: str) -> float:
        score = parse(rf"\new Staff {{ c''8{side}> r8 r4 r2 }}").score
        staff = score.staves[0].voices[0].events[0]
        assert bool(staff.forced_above) == (side == "^")
        lines = layout_score(score, LayoutOptions())
        accents = [
            item.y
            for system in lines.systems
            for item in system.items
            if "Accent" in getattr(item, "name", "")
        ]
        assert len(accents) == 1
        return accents[0]

    assert mark_height("^") < mark_height("_")


def test_a_slur_written_with_a_side_keeps_it() -> None:
    score = parse(r"\new Staff \relative c'' { c4^( d) e_( f) g( a) }").score
    events = score.staves[0].voices[0].events
    assert [events[index].slur_side for index in (0, 2, 4)] == [1, -1, 0]


def test_omitted_tuplet_number_and_tuplet_side() -> None:
    r"""``\omit TupletNumber`` hides the numeral; ``\tupletDown`` puts it under the notes."""

    def digits(source: str) -> list[float]:
        layout = layout_score(parse(source).score, LayoutOptions())
        return [
            item.y
            for system in layout.systems
            for item in system.items
            if isinstance(item, Glyph) and item.name == "tuplet3"
        ]

    triplet = r"\tuplet 3/2 { c'8 d' c' } r4 r2 }"
    assert not digits(r"{ \omit TupletNumber " + triplet)
    (above,), (below,) = digits("{ " + triplet), digits(r"{ \tupletDown " + triplet)
    assert below > above + 4
    assert digits(r"{ \tuplet 3/2 { \tupletDown c'8 d' c' } r4 r2 }") == [below]


def test_once_stem_direction_lasts_one_note() -> None:
    score = parse(r"\new Staff \relative c'' { \once \stemDown c4 c c c }").score
    events = score.staves[0].voices[0].events
    assert [event.stem for event in events] == [-1, 0, 0, 0]


def test_one_note_takes_every_fingering_written_after_it() -> None:
    score = parse(r"\new Staff \relative c'' { c4-1-3 c_2^4 c c }").score
    notes = [event.notes[0] for event in score.staves[0].voices[0].events]
    assert [notes[0].stacked_fingers(below) for below in (False, True)] == [(1, 3), ()]
    assert [notes[1].stacked_fingers(below) for below in (False, True)] == [(4,), (2,)]
    layout = layout_score(score, LayoutOptions())
    drawn = sorted(
        item.name
        for system in layout.systems
        for item in system.items
        if isinstance(item, Glyph) and item.name.startswith("fingering")
    )
    assert drawn == ["fingering1", "fingering2", "fingering3", "fingering4"]


def test_a_hairpin_and_a_slur_broken_between_lines_are_drawn_on_both() -> None:
    hairpin = parse(r"{ c''4\< d'' e'' f'' \break g'' a''\! b''2 }").score
    for system in layout_score(hairpin, LayoutOptions()).systems:
        slanted = [i for i in system.items if isinstance(i, Line) and i.y1 != i.y2 and i.x1 != i.x2]
        assert len(slanted) == 2
    slur = parse(r"{ c''4( d'' e'' f'' \break g'' a'' b''2) }").score
    _first, second = layout_score(slur, LayoutOptions()).systems
    (piece,) = (item for item in second.items if isinstance(item, Curve))
    assert piece.end[0] - piece.start[0] > 6


def test_a_side_asked_for_a_slur_is_not_the_phrasing_slurs() -> None:
    score = parse(r"{ c'8_\(^( g c' e') f'( e' d' c')\) }").score
    first = score.staves[0].voices[0].events[0]
    assert (first.slur_side, first.phrase_side) == (1, -1)


def test_a_bookpart_of_words_alone_takes_pages_of_its_own() -> None:
    source = r"""\bookpart { \markup "one" \pageBreak \markup "two" }
\score { { c''1 } }"""
    (score,) = book(source)
    layout = layout_score(score, LayoutOptions())
    assert [leaf.bare for leaf in layout.leaves] == [True, True]
    pages = book_pages([layout], 200.0)
    assert [page[0].leaf for page in pages] == [0, 1, None]


def test_a_boxed_column_justifies_its_lines_and_is_framed() -> None:
    source = r"""\markup \box \column { \line { \override #'(line-width . 60) \justify-line
{ "a" "b" } } } \score { { c''1 } }"""
    (paragraph,) = parse(source).score.paragraphs
    assert paragraph.box is not None and paragraph.box.kind == "frame"
    header = layout_score(parse(source).score, LayoutOptions()).header
    a, b = sorted((i for i in header if isinstance(i, Text) and i.text in "ab"), key=lambda i: i.x)
    assert b.x - a.x > 50
    assert sum(isinstance(item, Line) for item in header) == 4


def test_each_book_part_has_the_files_titles_with_its_own_in_their_place():
    """As LilyPond prints them, over the first score of each part."""
    source = r"""\header { title = "File" composer = "R" opus = "Op. 1" }
    \score { { c'1 } }
    \bookpart { \score { \header { piece = "two" } { d'1 } } }
    \bookpart {
      \header { title = "Own" opus = ##f }
      \score { { e'1 } }
      \score { \header { piece = "four" } { f'1 } }
    }"""
    fields = [{name: value for name, value in score.header if value} for score in book(source)]
    assert fields == [
        {"title": "File", "composer": "R", "opus": "Op. 1"},
        {"title": "File", "composer": "R", "opus": "Op. 1", "piece": "two"},
        {"title": "Own", "composer": "R"},
        {"piece": "four"},
    ]


def test_the_title_of_a_file_whose_parts_have_their_own_is_the_firsts():
    source = r"""\bookpart { \header { title = "First" } \score { { d'1 } } }
    \bookpart { \header { title = "Second" } \score { { e'1 } } }"""
    assert parse(source).score.title == "First"


def _tuplet_heights(source: str) -> tuple[list[float], list[float]]:
    """How far down each tuplet's figure stands, and each note's head."""
    items = layout_score(parse(source).score, LayoutOptions()).systems[0].items
    glyphs = [item for item in items if isinstance(item, Glyph)]
    figures = [glyph.y for glyph in glyphs if glyph.name.startswith("tuplet")]
    return figures, [glyph.y for glyph in glyphs if glyph.name.startswith("notehead")]


def test_a_figure_goes_to_the_side_of_most_of_its_stems() -> None:
    """As LilyPond counts them, whichever way the first goes; it keeps clear of every head."""
    (figure,), heads = _tuplet_heights(r"{ \tuplet 3/2 { c'4 c''' c''' } r2 }")
    assert figure > max(heads) + 0.5
    (figure,), heads = _tuplet_heights(r"{ \tuplet 3/2 { c'''4 c' c' } r2 }")
    assert figure < min(heads) - 0.5


@pytest.mark.parametrize(
    ("notes", "over"),
    [
        ("3/2 { c''4 e'8 }", True),
        ("3/2 { g''4 e'8 }", False),
        ("6/4 { c''8 d'' e'' g' a' g' }", True),
        ("3/2 { <c a'>4 <c'' b''>8 }", True),
        ("3/2 { <c a'>4 <d'' b''>8 }", False),
    ],
)
def test_with_as_many_stems_up_as_down_a_figure_is_where_they_reach_less_far(
    notes: str, over: bool
) -> None:
    """LilyPond 2.26 places these so, whichever of the two come first."""
    (figure, *_more), heads = _tuplet_heights(rf"{{ \tuplet {notes} r2 }}")
    assert (figure < min(heads)) if over else (figure > max(heads))


def test_a_figure_of_a_numbered_voice_goes_to_its_side_though_its_stems_do_not() -> None:
    (figure,), heads = _tuplet_heights(r"{ \voiceOne \stemDown \tuplet 3/2 { c'4 d' e' } r2 }")
    assert figure < min(heads) - 0.5


def test_a_voices_command_undoes_the_side_its_tuplets_were_given() -> None:
    (figure,), heads = _tuplet_heights(r"{ \tupletDown \oneVoice \tuplet 3/2 { c'4 d' e' } r2 }")
    assert figure < min(heads) - 0.5

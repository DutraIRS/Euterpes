r"""Lines and pages begun where the score asks: ``\break`` and ``\pageBreak``."""

from fractions import Fraction

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Text, layout_score
from euterpes.core.engraving.pages import SCORE_GAP, book_pages, page_breaks
from euterpes.core.lilypond import parse

BARS = "c''4 d'' e'' f'' | "


def _lines(text: str, width: float = 400.0) -> list[list[int]]:
    document = parse(text)
    assert not [d for d in document.diagnostics if d.severity.name != "INFO"]
    layout = layout_score(document.score, LayoutOptions(width=width, title=False), None)
    return [list(system.bars) for system in layout.systems]


def test_a_break_begins_a_line_where_all_would_fit_on_one():
    assert _lines("{ " + BARS * 4 + "}") == [[0, 1, 2, 3]]
    assert _lines("{ " + BARS * 2 + r"\break " + BARS * 2 + "}") == [[0, 1], [2, 3]]


def test_a_break_inside_a_bar_begins_the_line_with_the_next_bar():
    text = r"{ c''4 d'' \break e'' f'' | " + BARS * 2 + "}"
    assert parse(text).score.breaks == (Fraction(1, 2),)
    assert _lines(text) == [[0], [1, 2]]


@pytest.mark.parametrize(
    "music",
    [
        r"\repeat volta 2 { c''4 d'' | e'' } \break \repeat volta 2 { f'' | g'' a'' }",
        r"c''4 d'' | e'' \bar " + '"||"' + r" \break f'' | g'' a'' |",
    ],
)
def test_a_break_at_a_bar_line_inside_a_bar_breaks_there(music):
    """As LilyPond does: the bar is on two lines, with one number, printed on neither's start."""
    score = parse(r"{ \time 2/4 " + music + " }").score
    assert [(bar.number, bar.length) for bar in score.bars] == [
        (1, Fraction(1, 2)),
        (2, Fraction(1, 4)),
        (2, Fraction(1, 4)),
        (3, Fraction(1, 2)),
    ]
    assert not score.inner_signs
    layout = layout_score(score, LayoutOptions(width=400.0, title=False), None)
    assert [list(system.bars) for system in layout.systems] == [[0, 1], [2, 3]]
    words = [item for system in layout.systems for item in system.items if isinstance(item, Text)]
    assert "2" not in [word.text for word in words]


def test_lines_still_break_where_the_music_does_not_fit():
    text = "{ " + BARS * 12 + r"\break " + BARS + "}"
    lines = _lines(text, width=110.0)
    assert len(lines) > 2
    assert lines[-1] == [12]


def test_bars_laid_out_by_hand_are_packed_rather_than_one_wrapped_alone():
    plain = "{ " + BARS * 5 + "}"
    width = next(w for w in range(400, 20, -1) if len(_lines(plain, float(w))) == 2)
    assert _lines(plain, float(width)) == [[0, 1, 2, 3], [4]]
    by_hand = "{ " + BARS * 5 + r"\break " + BARS + "}"
    assert _lines(by_hand, float(width)) == [[0, 1, 2, 3, 4], [5]]


def test_a_break_at_the_end_or_in_one_staff_only_is_harmless():
    assert _lines("{ " + BARS * 2 + r"\break }") == [[0, 1]]
    text = "<< { " + BARS + r"\break " + BARS + "} \\new Staff { " + BARS * 2 + "} >>"
    assert _lines(text) == [[0], [1]]


def test_no_line_begins_at_a_no_break_however_full():
    wrapped = _lines("{ " + BARS * 8 + "}", width=60.0)
    assert len(wrapped) > 1
    held = "{ " + BARS + "".join(r"\noBreak " + BARS for _ in range(7)) + "}"
    assert parse(held).score.held == tuple(Fraction(n) for n in range(1, 8))
    assert _lines(held, width=60.0) == [list(range(8))]
    both = "{ " + BARS + r"\noBreak \break " + BARS + "}"  # a \break wins where both stand
    assert _lines(both) == [[0], [1]]


@pytest.mark.parametrize(
    ("command", "lines", "pages"),
    [
        (r"\autoBreaksOff", True, True),
        (r"\autoLineBreaksOff", True, False),
        (r"\autoPageBreaksOff", False, True),
    ],
)
def test_auto_breaks_off_is_said_of_lines_of_pages_or_of_both(command, lines, pages):
    until = command.replace("Off", "On")
    score = parse("{ " + BARS + command + " " + BARS * 2 + until + " " + BARS + "}").score
    stretch = ((Fraction(1), Fraction(3)),)
    assert score.fixed_lines == (stretch if lines else ())
    assert score.fixed_pages == (stretch if pages else ())


def test_with_auto_breaks_off_a_line_begins_only_where_the_file_breaks_it():
    music = BARS * 12 + r"\break " + BARS * 2
    assert len(_lines("{ " + music + "}", width=100.0)) == 3
    off = r"{ \autoBreaksOff " + music + "}"
    assert _lines(off, width=100.0) == [list(range(12)), [12, 13]]
    # Bars written into the line later begin another before their notes are over one another.
    assert len(_lines(r"{ \autoBreaksOff " + BARS * 30 + "}", width=100.0)) > 1
    # Where it ends, lines break by themselves again.
    ended = r"{ \autoBreaksOff " + BARS * 10 + r"\autoBreaksOn " + BARS * 12 + "}"
    first, *others = _lines(ended, width=100.0)
    assert first == list(range(10)) and len(others) == 2


def test_with_auto_breaks_off_a_page_holds_its_lines_down_to_the_edge_of_the_paper():
    music = (BARS * 2 + r"\break ") * 3 + BARS * 2
    for command, pages in (("", 2), (r"\autoPageBreaksOff ", 1)):
        score = parse("{ " + command + music + "}").score
        layout = layout_score(score, LayoutOptions(width=100.0, title=False), None)
        room = layout.systems[-1].bottom - 3.0  # the last line reaches three spaces too far
        assert len(page_breaks(layout, room, below=5.0)) == pages
        assert len(page_breaks(layout, room, below=2.0)) == 2, "past the paper it cannot go"
        assert len(book_pages([layout], room, below=5.0)) == pages
        assert len(book_pages([layout], room, below=2.0)) == 2
        # The margin is as wide under a piece that begins below another on its page.
        under = room + layout.systems[-1].bottom + SCORE_GAP
        assert len(book_pages([layout, layout], under, below=5.0)) == pages
        assert len(book_pages([layout, layout], under, below=2.0)) == 2


def test_a_repeat_that_begins_and_ends_inside_a_bar_is_drawn_there():
    text = r"{ c'4 \repeat volta 2 { d' e' f' | g' a' } b' c'' }"
    layout = layout_score(parse(text).score, LayoutOptions(width=80.0, title=False), None)
    (line,) = layout.systems
    dots = sorted(i.x for i in line.items if isinstance(i, Glyph) and i.name == "repeatDots")
    heads = sorted(i.x for i in line.items if isinstance(i, Glyph) and "notehead" in i.name)
    opening, closing = dots
    assert heads[0] < opening < heads[1]  # after the first crotchet, before the repeated d
    assert heads[5] < closing < heads[6]  # after the a, before the b that follows


def test_a_repeat_sign_at_a_break_closes_one_line_and_opens_the_next():
    r"""``:|.|:`` at a break: ``:|.`` ends the line, ``.|:`` begins the next after the key."""
    text = r"""{ \key d \major c'1 \bar ".|:" d'1 \bar ":|.|:" \break e'1 \bar ":|." f'1 }"""
    layout = layout_score(parse(text).score, LayoutOptions(width=60.0, title=False), None)
    first, second = layout.systems

    def dots(system) -> list[float]:
        return sorted(i.x for i in system.items if isinstance(i, Glyph) and i.name == "repeatDots")

    def heads(system) -> list[float]:
        found = [i.x for i in system.items if isinstance(i, Glyph) and "notehead" in i.name]
        return sorted(found)

    keys = [i.x for i in second.items if isinstance(i, Glyph) and i.name == "accidentalSharp"]
    assert len(dots(first)) == 2  # .|: between the bars, :|. at the end; no .|: hanging there
    assert dots(first)[-1] > heads(first)[-1]
    opening, closing = dots(second)
    assert max(keys) < opening < heads(second)[0] < closing


def test_a_page_break_begins_a_page_and_a_line():
    text = "{ " + BARS * 2 + r"\pageBreak " + BARS * 2 + "}"
    document = parse(text)
    assert document.score.page_breaks == (Fraction(2),)
    layout = layout_score(document.score, LayoutOptions(width=400.0, title=False), None)
    pages = page_breaks(layout, 1000.0)
    assert [[list(system.bars) for system in page] for page in pages] == [[[0, 1]], [[2, 3]]]

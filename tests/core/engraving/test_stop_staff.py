r"""A staff stopped with ``\stopStaff``, and words set where it was."""

import pytest

from euterpes.core.engraving import LayoutOptions, Line, Text, layout_score
from euterpes.core.lilypond import parse

CLOSING = r"""\new Staff = "upper" <<
  \new Voice { \time 2/4 c''4 d'' | e''2 | c''2 }
  \new Voice { s2*2 \stopStaff s2^\markup \with-dimensions #'(0 . 0) #'(0 . 0)
    \translate #'(-6 . 0) \fontsize #-1 \column { "As soon as Ex." "1 is mastered," } }
>>"""


def test_the_words_on_a_skip_are_kept_line_under_line_and_moved():
    document = parse(CLOSING)
    assert not [d for d in document.diagnostics if d.severity.name == "ERROR"]
    staff = document.score.staves[0]
    assert staff.unlined == ((1, None),)
    [mark] = [mark for voice in staff.voices for e in voice.events for mark in e.texts]
    assert mark.text == "As soon as Ex.\n1 is mastered,"
    assert mark.hangs and mark.shift == (-6.0, 0.0) and mark.size == -1.0
    layout = layout_score(document.score, LayoutOptions(width=80.0, single_line=True), None)
    first, second = (i for i in layout.systems[0].items if isinstance(i, Text) and "s" in i.text)
    assert first.text == "As soon as Ex." and second.text == "1 is mastered,"
    assert second.x == first.x and second.y > first.y


def test_a_bar_line_after_the_stop_leaves_the_stopped_staff_out():
    text = r"""\new PianoStaff <<
  \new Staff { c''2 | d''2 | \stopStaff s2 \bar "|." }
  \new Staff { \clef bass c2 | d2 | e2 }
>>"""
    layout = layout_score(parse(text).score, LayoutOptions(width=80.0, single_line=True), None)
    system = layout.systems[0]
    upper, lower = system.staff_tops
    upright = [  # bar lines, a staff tall at least: not stems
        i
        for i in system.items
        if isinstance(i, Line) and i.x1 == i.x2 and i.x1 > 5 and abs(i.y2 - i.y1) >= 3.99
    ]
    last = max(upright, key=lambda line: line.x1)
    assert min(last.y1, last.y2) == pytest.approx(lower)  # the lower staff only
    first_bar = min(upright, key=lambda line: line.x1)
    assert min(first_bar.y1, first_bar.y2) == pytest.approx(upper)  # before the stop: both


def test_the_staff_lines_end_where_it_is_stopped():
    def lines(text):
        layout = layout_score(parse(text).score, LayoutOptions(width=80.0, single_line=True), None)
        system = layout.systems[0]
        top = system.staff_tops[0]
        return [
            i
            for i in system.items
            if isinstance(i, Line) and i.y1 == i.y2 and abs(i.y1 - top) < 1e-6
        ]

    [whole] = lines(r"{ c''2 | d''2 | e''2 }")
    [cut] = lines(r"{ c''2 | d''2 | \stopStaff e''2 }")
    assert cut.x2 < whole.x2 - 3.0
    pieces = lines(r"{ c''2 | \stopStaff d''2 | \startStaff e''2 }")
    assert len(pieces) == 2 and pieces[1].x1 > pieces[0].x2 + 3.0
    assert pieces[1].x2 == pytest.approx(whole.x2)

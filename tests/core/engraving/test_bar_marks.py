r"""Marks over the bar lines: ``\mark``, ``\textMark`` and their like.

Where they stand is LilyPond 2.26's, measured from its PDF in staff spaces.
"""

from fractions import Fraction

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Line, Text, layout_score, metrics
from euterpes.core.engraving.canvas import TEXT_SIZE, text_width
from euterpes.core.engraving.primitives import Polygon
from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import OverBar, TextMark


def _score(music: str, layout: str = ""):
    read = parse(f'\\version "2.24.0"\n\\score {{ {{ {music} }} \\layout {{ {layout} }} }}')
    assert not [d for d in read.diagnostics if d.severity.value == "error"]
    return read.score


def _marks(score) -> list[TextMark]:
    found = [m for event in score.events() for m in event.texts if m.over_bar is not None]
    return sorted(found, key=lambda mark: mark.over_bar.moment)


def _names(music: str, layout: str = "") -> list[tuple[Fraction, str]]:
    return [(m.over_bar.moment, m.text or m.marks[0]) for m in _marks(_score(music, layout))]


def _systems(music: str):
    options = LayoutOptions(width=200, title=False)
    return layout_score(_score(music), options).systems


def _items(music: str, kind: type) -> list:
    return [i for system in _systems(music) for i in system.items if isinstance(i, kind)]


def _bar_lines(items) -> list[float]:
    lines = [i for i in items if isinstance(i, Line) and i.event_id is None]
    return sorted({line.x1 for line in lines if line.x1 == line.x2 and abs(line.y1 - line.y2) >= 4})


def _middle(text: Text) -> float:
    return text.x + _wide(text) / 2


def _wide(text: Text) -> float:
    return text_width(text.text) * text.size / TEXT_SIZE


def _top(items) -> float:
    return min(i.y1 for i in items if isinstance(i, Line) and i.y1 == i.y2 and i.x2 - i.x1 > 8)


# What they say ------------------------------------------------------------------------------


def test_counted_marks_are_letters_without_the_i():
    marks = " ".join("c'1 \\mark \\default" for _ in range(27)) + " c'"
    names = [name for _at, name in _names(marks)]
    assert names[:2] == ["A", "B"]
    assert names[7:9] == ["H", "J"]
    assert names[24:] == ["Z", "AA", "AB"]


@pytest.mark.parametrize(
    ("formatter", "text", "boxed", "circled"),
    [
        ("letters", "J", False, False),
        ("box-alphabet", "I", True, False),
        ("circle-numbers", "9", False, True),
        ("box-barnumbers", "2", True, False),
    ],
)
def test_the_file_says_how_marks_are_counted(formatter, text, boxed, circled):
    for name in ("rehearsalMarkFormatter", "markFormatter"):
        asked = f"\\set Score.{name} = #format-mark-{formatter}"
        (mark,) = _marks(_score(f"{asked} c'1 \\mark 9 d'"))
        assert (mark.text, mark.boxed, mark.circled, mark.bold) == (text, boxed, circled, True)


def test_a_layout_says_how_marks_are_counted():
    layout = "\\context { \\Score rehearsalMarkFormatter = #format-mark-numbers }"
    assert _names("c'1 \\mark \\default d'", layout) == [(1, "1")]


def test_a_mark_given_a_number_is_counted_on_from():
    music = (
        "c'1 \\mark #5 c' \\mark \\default c' \\set Score.rehearsalMark = #2 \\mark \\default c'"
    )
    assert _names(music) == [(1, "E"), (2, "F"), (3, "B")]


def test_marks_are_counted_in_the_order_of_the_music_whichever_part_has_them():
    late, early = (
        "\\new Staff { c'1 c' \\mark \\default c' }",
        "\\new Staff { c'1 \\mark \\default c' c' }",
    )
    assert _names(f"<< {late} {early} >>") == [(1, "A"), (2, "B")]
    assert _names(f"<< {early} {early} >>") == [(1, "A")]


def test_a_mark_stands_where_it_is_written_among_skips():
    assert _names('s1*3 \\mark "X" s1 e\'1') == [(3, "X")]
    beside = "<< \\new Staff { s1*2 \\mark \\default s1 } \\new Staff { c'1 c' c' } >>"
    assert _names(beside) == [(2, "A")]
    before = "<< \\new Staff { \\mark \\default s1 } \\new Staff { c'1 } >>"
    assert _names(before) == [(0, "A")]


def test_a_mark_may_be_a_name_a_sign_or_a_column():
    named = "trio = \\markup \\bold \"Trio\"\n\\score { { c'1 \\mark \\trio d' } }"
    (mark,) = _marks(parse(named).score)
    assert (mark.text, mark.bold) == ("Trio", True)
    assert _names("c'1 \\mark \\markup { \\musicglyph \"scripts.segno\" } d'") == [(1, "segno")]
    assert _names("c'1 \\segnoMark \\default d' \\codaMark \\default e'") == [
        (1, "segno"),
        (2, "coda"),
    ]
    (mark,) = _marks(_score('c\'1 \\mark \\markup \\right-column { "one" "two" } d\''))
    assert (mark.text, mark.align) == ("one\ntwo", "right")


def test_overrides_of_a_mark_hold_for_the_next_or_for_all():
    music = (
        "c'1 \\once \\override Score.RehearsalMark.self-alignment-X = #RIGHT"
        " \\once \\override Score.RehearsalMark #'break-visibility = ##(#t #t #f)"
        " \\once \\override Score.RehearsalMark.extra-offset = #'(1 . 1.5) \\mark \"x\" d'"
        " \\override Score.RehearsalMark.direction = #DOWN"
        ' \\override Score.RehearsalMark.font-size = #0 \\mark "y" e\''
        ' \\revert Score.RehearsalMark.direction \\mark "z" f\''
    )
    x, y, z = _marks(_score(music))
    assert (x.over_bar, x.shift) == (OverBar(Fraction(1), "right", ends=True), (1.0, -1.5))
    assert (y.over_bar, y.below, y.size) == (OverBar(Fraction(2)), True, -2.0)
    assert (z.over_bar, z.below, z.size) == (OverBar(Fraction(3)), False, -2.0)


# Where they stand ---------------------------------------------------------------------------


@pytest.mark.parametrize("line", ["|", "||", "|.", ".|:", ":|.", ":|.|:"])
def test_a_mark_stands_in_the_middle_of_its_bar_line(line):
    items = _systems(f'c\'1 \\bar "{line}" \\mark \\default d\'1 \\bar "|"')[0].items
    strokes = _bar_lines(items)[:-1]
    edges = [
        x + side * i.width / 2
        for i in items
        if isinstance(i, Line) and i.x1 == i.x2 and i.x1 in strokes
        for x, side in ((i.x1, -1), (i.x1, 1))
    ]
    (mark,) = [i for i in items if isinstance(i, Text)]
    assert _middle(mark) == pytest.approx((min(edges) + max(edges)) / 2, abs=0.01)
    assert mark.y == pytest.approx(_top(items) - 0.85, abs=0.01)


def test_a_mark_where_a_line_starts_begins_after_the_clef_and_the_key():
    first, second = _systems("\\key d \\major \\time 3/4 c'2. \\break \\mark \\default d'2.")
    (mark,) = [i for i in second.items if isinstance(i, Text) and i.text == "A"]
    sharps = [i for i in second.items if isinstance(i, Glyph) and i.name == "accidentalSharp"]
    end = max(sharp.x + metrics.box(sharp.name).right for sharp in sharps)
    assert mark.x == pytest.approx(end, abs=0.01)
    assert not [i for i in first.items if isinstance(i, Text) and i.text == "A"]


def test_a_mark_that_ends_the_music_before_it_stays_at_the_end_of_its_line():
    first, second = _systems("c'1 \\textEndMark \"Fine\" \\break d'1")
    (mark,) = [i for i in first.items if isinstance(i, Text) and i.text == "Fine"]
    assert mark.x + _wide(mark) == pytest.approx(_bar_lines(first.items)[-1], abs=0.01)
    assert not [i for i in second.items if isinstance(i, Text) and i.text == "Fine"]


def test_a_repeat_sign_split_over_two_lines_has_its_mark_over_the_part_drawn():
    turn = '\\bar ":|.|:" \\textEndMark "Fine" \\break'
    first = _systems(f"c'1 {turn} d'1")[0].items
    (mark,) = [i for i in first if isinstance(i, Text) and i.text == "Fine"]
    thin, thick = _bar_lines(first)[-2:]
    middle = (thin - 0.08 + thick + 0.25) / 2
    assert mark.x + _wide(mark) == pytest.approx(middle, abs=0.01)


def test_a_mark_after_the_last_note_stands_over_the_last_bar_line():
    items = _systems("c'1 d'1 \\mark \"end\"")[0].items
    (mark,) = [i for i in items if isinstance(i, Text)]
    assert _middle(mark) == pytest.approx(_bar_lines(items)[-1], abs=0.01)


def test_a_mark_inside_a_bar_stands_before_its_note():
    items = _systems("c'2 \\mark \\default d'2")[0].items
    (mark,) = [i for i in items if isinstance(i, Text)]
    left = max(i.x for i in items if isinstance(i, Glyph) and i.name == "noteheadHalf")
    assert _middle(mark) == pytest.approx(left - 0.5, abs=0.1)


def test_text_marks_are_set_from_the_bar_line_on():
    items = _systems("c'1 \\textMark \"on\" d'1")[0].items
    (mark,) = [i for i in items if isinstance(i, Text)]
    (counted,) = _items("c'1 \\mark \\default d'1", Text)
    assert mark.x == pytest.approx(_bar_lines(items)[0], abs=0.01)
    assert mark.size / counted.size == pytest.approx(2 ** (-1.5 / 6), abs=0.01)


def test_a_mark_clears_high_notes_and_the_tempo_marks():
    def rise(note: str) -> float:
        items = _systems(f'c\'1 \\mark "some words" {note}')[0].items
        (mark,) = [i for i in items if isinstance(i, Text)]
        return _top(items) - mark.y

    assert rise("d'1") == pytest.approx(0.85, abs=0.01)
    assert rise("d'''1") > 2.5  # the head reaches two spaces over the staff
    texts = _items('c\'1 \\tempo "Vivo" \\mark "some words" d\'1', Text)
    tempo, mark = sorted(texts, key=lambda text: -text.y)
    assert (tempo.text, mark.text) == ("Vivo", "some words")
    assert mark.y < tempo.y - 1


def test_a_mark_stands_over_the_first_staff_or_under_the_last():
    staves = "<< \\new Staff { c'1 c' } \\new Staff { c'1 %s \\mark \\default c' } >>"
    items = _systems(staves % "")[0].items
    (mark,) = [i for i in items if isinstance(i, Text)]
    assert mark.y < _top(items)
    under = _systems(staves % "\\override Score.RehearsalMark.direction = #DOWN")[0].items
    (mark,) = [i for i in under if isinstance(i, Text)]
    bottom = max(i.y1 for i in under if isinstance(i, Line) and i.y1 == i.y2 and i.x2 - i.x1 > 8)
    assert mark.y > bottom + 0.85


def test_a_mark_has_its_frame_a_box_or_a_circle():
    def frame(command: str, kind: type) -> list:
        items = _items(f"c'1 \\mark \\markup {command} \"12\" d'1", kind)
        return [item for item in items if item.event_id is not None]

    lines = [i for i in frame("\\box", Line) if abs(i.x1 - i.x2) < 8]
    assert len(lines) == 4
    (ring,) = frame("\\circle", Polygon)
    xs, ys = zip(*ring.points, strict=True)
    assert max(xs) - min(xs) == pytest.approx(max(ys) - min(ys), abs=0.01)
    assert not frame("\\bold", Polygon)


def test_a_sign_is_drawn_over_its_bar_line():
    items = _systems("c'1 \\mark \\markup \\musicglyph \"scripts.segno\" d'1")[0].items
    (sign,) = [i for i in items if isinstance(i, Glyph) and i.name == "segno"]
    box = metrics.box("segno")
    middle = sign.x + (box.left + box.right) / 2 * sign.scale
    assert middle == pytest.approx(_bar_lines(items)[0], abs=0.01)
    assert sign.y + box.bottom * sign.scale == pytest.approx(_top(items) - 0.85, abs=0.01)


def test_a_circle_round_words_at_a_note():
    (ring,) = _items("c'1^\\markup \\circle \"7\" d'1", Polygon)
    assert ring.event_id is not None


# Played, written and exchanged --------------------------------------------------------------


def test_a_segno_and_a_coda_over_bar_lines_are_played():
    segno, coda = (f'\\mark \\markup \\musicglyph "scripts.{name}"' for name in ("segno", "coda"))
    score = _score(f"c'1 {segno} d' {coda} e' f'^\"D.S. al Coda\" {coda} g'")
    assert [(s.start, s.end) for s in score.play_order] == [(0, 4), (1, 2), (4, 5)]


MARKED = """
    c'1 \\mark \\default d' \\mark \\markup \\box \\bold "12" e' \\mark \\markup \\circle "7" f'
    \\mark \\markup \\musicglyph "scripts.segno" g' \\textEndMark "D.S. al Fine" a'
    \\once \\override Score.RehearsalMark.direction = #DOWN \\mark "low"
"""


def test_marks_are_written_as_they_were_read():
    score = _score(MARKED)
    again = parse(write_score(score)).score
    assert [replaced(mark) for mark in _marks(again)] == [replaced(mark) for mark in _marks(score)]


def replaced(mark: TextMark) -> tuple:
    """What of a mark is written: not its size."""
    return mark.text, mark.marks, mark.bold, mark.boxed, mark.circled, mark.below, mark.over_bar


def test_marks_go_through_musicxml():
    xml = write_musicxml(_score(MARKED))
    assert '<rehearsal font-weight="bold" enclosure="none">A</rehearsal>' in xml
    assert '<rehearsal font-weight="bold" enclosure="rectangle">12</rehearsal>' in xml
    assert "<segno />" in xml
    assert "<words>D.S. al Fine</words>" in xml
    marks = _marks(read_musicxml(xml.encode()))
    assert [(m.text or m.marks[0], m.boxed, m.circled) for m in marks] == [
        ("A", False, False),
        ("12", True, False),
        ("7", False, True),
        ("segno", False, False),
        ("low", False, False),
    ]


def test_a_rehearsal_mark_of_musicxml_is_in_a_box_unless_it_says_otherwise():
    xml = write_musicxml(_score("c'1 \\mark \\default d'")).replace(' enclosure="none"', "")
    (mark,) = _marks(read_musicxml(xml.encode()))
    assert (mark.text, mark.boxed, mark.over_bar) == ("A", True, OverBar(Fraction(1)))

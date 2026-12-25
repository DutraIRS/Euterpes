"""What the staves of a scanned page are called."""

from xml.etree import ElementTree

import pytest

from euterpes.core.general_midi import program_for_name
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.omr_staff_names import names_before, write_names
from euterpes.omr_words import Line, Staff

SPACE = 20.0
LEFT = 400
TOPS = 200, 400, 560


def _staves(over=0.0, left=LEFT):
    """A line of music: a staff alone and the two of a piano."""
    return [Staff(left, over + top, 2000, over + top + 80) for top in TOPS]


def _word(text, middle, right=350.0, score=0.9):
    return Line(text, right - 20 * len(text), middle - 15, right, middle + 15, score)


def _names(*words):
    return names_before(words, _staves(), [1], SPACE)


def test_a_name_stands_left_of_its_staff_and_a_pianos_between_its_two():
    assert _names(_word("Violin", 240), _word("Piano", 520)) == ["Violin", "Piano", ""]


def test_two_players_at_one_piano_are_called_each_by_his_own():
    assert _names(_word("Primo", 440), _word("Secondo", 600)) == ["", "Primo", "Secondo"]


def test_a_name_in_rows_is_read_from_the_top():
    assert _names(_word("Bass", 258), _word("Ground", 222)) == ["Ground Bass", "", ""]


@pytest.mark.parametrize(
    "word",
    [
        _word("12", 240),  # the number of a bar
        _word("Violin", 160),  # over the staff
        _word("Violin", 320),  # under it
        _word("Allegro", 240, right=430),  # it reaches into it
        _word("Violin", 240, score=0.3),
        _word("V", 520),  # the brace's tip
    ],
)
def test_what_is_no_name(word):
    assert _names(word) == ["", "", ""]


def test_a_letter_before_a_single_staff_is_a_voices():
    assert _names(_word("S", 240)) == ["S", "", ""]


def _score(bars):
    def part(number, staves):
        measures = "".join(
            f"<measure number='{bar + 1}'>"
            + (
                f"<attributes><divisions>1</divisions><staves>{staves}</staves></attributes>"
                if not bar
                else "<print new-system='yes'/>"
            )
            + "".join(
                "<note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration>"
                f"<voice>{staff}</voice><type>whole</type><staff>{staff}</staff></note>"
                + ("<backup><duration>4</duration></backup>" if staff < staves else "")
                for staff in range(1, staves + 1)
            )
            + "</measure>"
            for bar in range(bars)
        )
        return f"<part id='P{number}'>{measures}</part>"

    listed = "".join(f"<score-part id='P{n}'><part-name/></score-part>" for n in (1, 2))
    return ElementTree.fromstring(
        f"<score-partwise><part-list>{listed}</part-list>{part(1, 1)}{part(2, 2)}</score-partwise>"
    )


WORDS = [
    _word("Violin", 240),
    _word("Piano", 520),
    _word("Vl.", 1240, right=150),
    _word("Pno.", 1520, right=150),
]


def _written(words, bars=2, first_page=True, lines=None):
    score = _score(bars)
    lines = lines or [_staves(), _staves(1000, left=200)]
    line_of = iter(range(bars)).__next__
    write_names(score, words, lines, lambda _bar: line_of(), SPACE, first_page=first_page)
    return read_musicxml(ElementTree.tostring(score))


def test_the_first_line_has_the_whole_names_and_the_others_the_short_ones():
    score = _written(WORDS)
    assert [(staff.instrument, staff.short_instrument) for staff in score.staves] == [
        ("Violin", "Vl."),
        ("Piano", "Pno."),
        ("", ""),
    ]
    assert score.staves[0].program == program_for_name("Violin")


def test_a_later_page_has_none_but_short_names():
    score = _written(WORDS, first_page=False)
    assert [staff.instrument for staff in score.staves] == ["", "", ""]
    assert score.staves[0].short_instrument == "Vl."


def test_a_line_of_other_staves_than_the_score_has_is_not_named():
    score = _written(WORDS, lines=[_staves()[:2], _staves(1000, left=200)])
    assert score.staves[0].instrument == ""
    assert score.staves[0].short_instrument == "Vl."


def test_a_name_is_said_once_where_its_line_begins():
    score = _score(3)
    lines = iter([None, 0, 0])
    write_names(score, WORDS, [_staves()], lambda _bar: next(lines), SPACE, first_page=True)
    said = [measure.findall("direction") for measure in score.iterfind("part[1]/measure")]
    assert list(map(len, said)) == [0, 1, 0]


def test_a_name_before_one_line_among_many_is_no_short_name():
    """The ground bass of a division, printed after it, has its name before its own line."""
    lines = [_staves(1000 * line, left=400 if line in (0, 3) else 200) for line in range(4)]
    own = [_word("Ground Bass", 3240)]
    score = _written(WORDS[:2] + own, bars=4, lines=lines)
    assert [staff.instrument for staff in score.staves] == ["Violin", "Piano", ""]
    assert not any(staff.short_instrument for staff in score.staves)
    short = [_word("Vl.", 1000 * line + 240, right=150) for line in (1, 2)]
    score = _written(WORDS[:2] + short, bars=4, lines=lines)
    assert [staff.short_instrument for staff in score.staves] == ["Vl.", "", ""]

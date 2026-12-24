r"""How often a repeat is played, and bars that are not as long as their time signature."""

from fractions import Fraction

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Barline

F = Fraction


def _note(step: str, quarters: int = 1, octave: int = 4) -> str:
    return (
        f"<note><pitch><step>{step}</step><octave>{octave}</octave></pitch>"
        f"<duration>{quarters}</duration></note>"
    )


_ATTRIBUTES = (
    "<attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time>"
    "</attributes>"
)


def _file(*parts: list[str]) -> bytes:
    """A partwise file of these parts, each a list of what its measures hold."""
    names = "".join(f'<score-part id="P{n}"/>' for n in range(len(parts)))
    written = "".join(
        f'<part id="P{n}">'
        + "".join(
            f'<measure number="{number}">{_ATTRIBUTES if number == 1 else ""}{body}</measure>'
            for number, body in enumerate(measures, 1)
        )
        + "</part>"
        for n, measures in enumerate(parts)
    )
    return f"<score-partwise><part-list>{names}</part-list>{written}</score-partwise>".encode()


def _rewritten(score):
    """The score written as LilyPond and read again, with nothing amiss."""
    document = parse(write_score(score))
    assert [d.text() for d in document.diagnostics] == []
    return document.score


def _bars(score):
    return [bar.length for bar in score.bars]


def _starts(score, staff=0):
    return [event.onset for event in score.staves[staff].voices[0].events if event.notes]


@pytest.mark.parametrize(
    "music",
    [
        r"\repeat volta 3 { c'1 } d'1",
        r"d'1 \repeat volta 4 { c'1 | e'1 }",
        r'\repeat volta 3 { c1 } \bar "||" \repeat volta 2 { d1 } e1',
        r"\partial 4 g4 \repeat volta 3 { c'2. g4 } c'1",
    ],
)
def test_a_repeat_played_three_times_stays_so_in_musicxml_and_lilypond(music):
    score = parse("{ " + music + " }").score
    xml = write_musicxml(score)
    assert 'times="' in xml
    assert read_musicxml(xml.encode()).play_order == score.play_order
    assert _rewritten(score).play_order == score.play_order


@pytest.mark.parametrize(("times", "passes"), [("3", 3), ("1000000000", 64), ("x", 2), ("0", 2)])
def test_the_times_of_a_musicxml_repeat_are_read_within_reason(times, passes):
    sign = f'<barline location="right"><repeat direction="backward" times="{times}"/></barline>'
    score = read_musicxml(_file([_note("C", 4) + sign, _note("D", 4)]))
    assert len([s for s in score.play_order if s.start == 0]) == passes


@pytest.mark.parametrize(
    ("music", "ends"),
    [
        (r"c'1 | \partial 2 e'4 e' | d'1 | f'1 |", [1, F(3, 2), F(5, 2), F(7, 2)]),
        (r"c'1 | d'4 d' \partial 4 e'4 | d'1 |", [1, F(7, 4), F(11, 4)]),
        (r"c'1 | \partial 1. e'1 e'2 | d'1 |", [1, F(5, 2), F(7, 2)]),
        (r"\repeat volta 2 { c'1 | \partial 2 e'2 | } d'1 |", [1, F(3, 2), F(5, 2)]),
    ],
)
def test_a_partial_later_in_the_piece_places_the_bar_lines_as_lilypond_does(music, ends):
    document = parse("{ " + music + " }")
    assert [d.text() for d in document.diagnostics] == []
    assert [bar.end for bar in document.score.bars] == ends


def test_a_short_measure_in_the_middle_stays_a_bar_of_its_own():
    full, short = _note("C") * 4, _note("E") * 2
    score = read_musicxml(_file([full, short, _note("D", 4), _note("F", 4)]))
    assert _bars(score) == [1, F(1, 2), 1, 1]
    again = _rewritten(score)
    assert _bars(again) == [1, F(1, 2), 1, 1]
    assert _starts(again) == _starts(score)


def test_a_measure_split_by_a_repeat_keeps_the_repeat():
    sign = '<barline location="right"><repeat direction="backward"/></barline>'
    score = read_musicxml(_file([_note("C", 4), _note("D") * 3 + sign, _note("E"), _note("F", 4)]))
    assert _bars(score) == [1, F(3, 4), F(1, 4), 1]
    assert [(s.start, s.end) for s in score.play_order] == [(0, F(7, 4)), (0, 3)]
    assert _rewritten(score).play_order == score.play_order


def test_a_measure_too_long_for_its_time_is_written_without_a_failed_bar_check():
    score = read_musicxml(_file([_note("C") * 5, _note("D", 4)]))
    assert _bars(score) == [F(5, 4), 1]
    assert _bars(_rewritten(score)) == [F(5, 4), 1]


def test_an_empty_measure_is_a_bar_of_silence():
    alone = read_musicxml(_file([_note("C", 4), "", _note("D", 4)]))
    assert _starts(alone) == [0, 2]
    low = _note("G", 4, 3)
    both = read_musicxml(
        _file([_note("C", 4), _note("D", 4), _note("E", 4)], [low, "", _note("B", 4, 3)])
    )
    assert _starts(both, 1) == [0, 2]


def test_a_part_that_stops_short_in_a_measure_does_not_run_ahead_of_the_others():
    both = read_musicxml(
        _file(
            [_note("C", 4), _note("D", 4), _note("E", 4)],
            [_note("G", 4, 3), _note("A", 2, 3), _note("B", 4, 3)],
        )
    )
    assert _bars(both) == [1, 1, 1]
    assert _starts(both, 1) == [0, 1, 2]
    assert _starts(_rewritten(both), 1) == [0, 1, 2]


def test_a_bar_a_repeat_sign_divides_is_one_bar_and_the_short_last_bar_stays_short():
    """A section ends mid-bar and the next begins with the pickup that completes it."""
    back = '<barline location="right"><repeat direction="backward"/></barline>'
    forward = '<barline location="left"><repeat direction="forward"/></barline>'
    score = read_musicxml(
        _file(
            [
                _note("C", 4),
                _note("D", 3) + back,
                forward + '<print new-system="yes"/>' + _note("E"),
                _note("F", 4),
                _note("G", 3) + back,
            ]
        ),
        fit_bars=True,
    )

    assert score.bars[-1].length == F(3, 4)  # no silent beat after the last note
    written = write_score(score)
    assert "\\partial" not in written
    again = _rewritten(score)
    assert [(bar.number, bar.length) for bar in again.bars] == [
        (1, F(1)),
        (2, F(3, 4)),  # the two parts of the bar the line break cut
        (2, F(1, 4)),
        (3, F(1)),
        (4, F(3, 4)),
    ]
    assert again.bars[1].barline is Barline.REPEAT_END_START
    assert [(bar.number, bar.length) for bar in score.bars] == [
        (1, F(1)),
        (2, F(1)),  # one bar where no line is broken in it
        (3, F(1)),
        (4, F(3, 4)),
    ]


@pytest.mark.parametrize(("kind", "staff"), [("upright", 0), ("inverted", 1)])
def test_a_fermata_over_a_bar_line_is_held_right_before_the_line(kind, staff):
    """No note has it: it hangs on a rest that is not printed."""
    piano = "<attributes><staves>2</staves></attributes>"
    line = f'<barline location="right"><fermata type="{kind}"/></barline>'
    begins = f'<barline location="left"><fermata type="{kind}"/></barline>'  # none a bar has
    score = read_musicxml(_file([piano + _note("C", 4) + line, begins + _note("D", 4)]))
    for each in (score, _rewritten(score)):
        held = [
            (number, event.onset, bool(event.notes))
            for number, own in enumerate(each.staves)
            for voice in own.voices
            for event in voice.events
            if "fermata" in event.articulations
        ]
        assert held == [(staff, F(31, 32), False)]

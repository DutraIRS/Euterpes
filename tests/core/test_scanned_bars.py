"""A recognition engine's MusicXML, held to its bars however wrong a bar was read."""

from fractions import Fraction

from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.importers.musicxml import bars_adding_up
from euterpes.core.lilypond import parse
from euterpes.core.model import Barline


def _note(step, duration, extra="", staff=""):
    kind = {1: "eighth", 2: "quarter", 4: "half", 8: "whole"}.get(duration, "quarter")
    on = f"<staff>{staff}</staff>" if staff else ""
    return (
        f"<note>{extra}<pitch><step>{step}</step><octave>4</octave></pitch>"
        f"<duration>{duration}</duration><voice>1</voice><type>{kind}</type>{on}</note>"
    )


def _score(*parts, time="<time><beats>2</beats><beat-type>4</beat-type></time>"):
    """MusicXML of parts, each a list of (measure number, content), with two divisions."""
    listed = "".join(f'<score-part id="P{n}"/>' for n in range(len(parts)))
    written = ""
    for n, measures in enumerate(parts):
        written += f'<part id="P{n}">'
        for index, (number, content) in enumerate(measures):
            head = f"<attributes><divisions>2</divisions>{time}</attributes>" if not index else ""
            written += f'<measure number="{number}">{head}{content}</measure>'
        written += "</part>"
    xml = f"<score-partwise><part-list>{listed}</part-list>{written}</score-partwise>"
    return read_musicxml(xml.encode("utf-8"), fit_bars=True)


def _heard(score, staff=0):
    return [
        (event.onset, event.length, [note.pitch.step for note in event.notes])
        for voice in score.staves[staff].voices
        for event in voice.events
        if event.notes
    ]


def _readable(score):
    document = parse(write_score(score))
    assert not document.diagnostics, [d.message for d in document.diagnostics]
    assert [bar.length for bar in document.score.bars] == [bar.length for bar in score.bars]


def test_a_bar_with_too_much_spoils_no_other():
    over = _note("C", 2) + _note("D", 4) + _note("E", 2)  # five quavers... eight in two four
    score = _score([("1", over), ("2", _note("F", 4))])
    assert _heard(score) == [
        (Fraction(0), Fraction(1, 4), [0]),
        (Fraction(1, 4), Fraction(1, 4), [1]),  # cut at the bar line
        (Fraction(1, 2), Fraction(1, 2), [3]),
    ]
    assert len(score.bars) == 2
    _readable(score)


def test_a_bar_one_part_lacks_stays_empty_there():
    full = [("1", _note("C", 4)), ("2", _note("D", 4)), ("3", _note("E", 4))]
    score = _score(full, [("1", _note("F", 4)), ("3", _note("G", 4))])
    assert [onset for onset, *_rest in _heard(score, 1)] == [Fraction(0), Fraction(1)]
    _readable(score)


def test_a_time_signature_the_engine_missed_is_worked_out_from_the_bars():
    bars = [(str(n), _note("C", 4)) for n in range(1, 5)] + [("5", _note("D", 2))]
    score = _score(bars, time="")
    time = score.times[0].time
    assert (time.numerator, time.denominator) == (2, 4)
    assert len(score.bars) == 5


_BOLD_END = '<barline location="right"><bar-style>heavy-heavy</bar-style></barline>'


def test_a_meter_worked_out_for_the_whole_page_gives_way_to_the_bars():
    """A study in 4/4 read as 2/4 because the next one, in 2/4, holds more bars."""
    whole = _note("C", 2) * 4
    half = _note("D", 2) * 2
    four = [(str(n), whole) for n in (1, 2)] + [("3", whole + _BOLD_END)]
    two = [(str(n), half) for n in range(4, 9)]
    score = _score(four + two)
    found = [
        (change.position, change.time.numerator, change.time.denominator) for change in score.times
    ]
    assert found == [(Fraction(0), 4, 4), (Fraction(3), 2, 4)]
    assert len(_heard(score)) == 4 * 3 + 2 * 5  # no note of a whole bar cut away
    assert score.bars[2].barline is Barline.FINAL
    _readable(score)


def test_a_few_misread_bars_do_not_make_a_meter():
    bars = [(str(n), _note("C", 2) * 2) for n in range(1, 5)]
    bars += [("5", _note("C", 2) * 4), ("6", _note("C", 2) * 4)]
    score = _score(bars)
    assert [(c.time.numerator, c.time.denominator) for c in score.times] == [(2, 4)]


def test_a_second_staff_the_engine_never_declared_is_kept():
    both = _note("C", 4, staff="1") + "<backup><duration>4</duration></backup>"
    both += _note("D", 4, staff="2").replace("<voice>1</voice>", "<voice>5</voice>")
    score = _score([("1", both)])
    assert len(score.staves) == 2
    assert _heard(score, 1) == [(Fraction(0), Fraction(1, 2), [1])]


def test_a_step_back_past_the_bar_and_a_chord_alone_stay_in_their_bar():
    back = _note("C", 4) + "<backup><duration>20</duration></backup>"
    back += _note("D", 2).replace("<voice>1</voice>", "<voice>2</voice>")
    alone = _note("E", 4, extra="<chord/>")
    score = _score([("1", _note("F", 4)), ("2", back), ("3", alone)])
    assert all(onset >= Fraction(0) for onset, *_rest in _heard(score))
    assert (Fraction(1, 2), Fraction(1, 4), [1]) in _heard(score)
    assert (Fraction(1), Fraction(1, 2), [2]) in _heard(score)
    _readable(score)


def test_a_chord_written_across_the_staves_stays_one_chord():
    across = _note("C", 4, staff="1") + _note("E", 4, extra="<chord/>", staff="2")
    score = _score([("1", across)])
    assert _heard(score, 0) == [(Fraction(0), Fraction(1, 2), [0, 2])]


def test_a_pickup_keeps_its_length():
    xml_pickup = [("0", _note("C", 2)), ("1", _note("D", 4))]
    score = _score(xml_pickup)
    assert score.bars[0].length == Fraction(1, 2)  # not marked as a pickup: padded
    marked = (
        "<score-partwise><part-list><score-part id='P'/></part-list><part id='P'>"
        "<measure number='0' implicit='yes'><attributes><divisions>2</divisions>"
        "<time><beats>2</beats><beat-type>4</beat-type></time></attributes>"
        f"{_note('C', 2)}</measure><measure number='1'>{_note('D', 4)}</measure>"
        "</part></score-partwise>"
    )
    held = read_musicxml(marked.encode("utf-8"), fit_bars=True)
    assert [bar.length for bar in held.bars] == [Fraction(1, 4), Fraction(1, 2)]
    _readable(held)


def test_the_bars_that_add_up_are_counted_to_choose_between_two_readings():
    full, short, over = _note("C", 4), _note("D", 2), _note("E", 4) + _note("F", 2)
    listed = '<score-part id="P0"/>'
    measures = "".join(
        f'<measure number="{n}">'
        + (
            "<attributes><divisions>2</divisions><time><beats>2</beats>"
            "<beat-type>4</beat-type></time></attributes>"
            if n == 1
            else ""
        )
        + content
        + "</measure>"
        for n, content in enumerate((full, short, over, full), start=1)
    )
    xml = f'<score-partwise><part-list>{listed}</part-list><part id="P0">{measures}</part>'
    assert bars_adding_up((xml + "</score-partwise>").encode()) == (2, 4)

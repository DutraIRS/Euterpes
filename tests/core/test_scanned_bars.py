"""A recognition engine's MusicXML, held to its bars however wrong a bar was read."""

from fractions import Fraction

import pytest

from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.importers.musicxml import bars_adding_up
from euterpes.core.importers.scanned import doubtful_bars, overfull_bars, with_usual_repeats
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


def test_a_bar_with_too_much_keeps_its_notes_and_spoils_no_other():
    over = _note("C", 2) + _note("D", 4) + _note("E", 2)  # four beats in two four
    score = _score([("1", over), ("2", _note("F", 4))])
    assert _heard(score) == [
        (Fraction(0), Fraction(1, 4), [0]),
        (Fraction(1, 4), Fraction(1, 2), [1]),
        (Fraction(3, 4), Fraction(1, 4), [2]),  # past the bar's end, and kept
        (Fraction(1), Fraction(1, 2), [3]),
    ]
    assert len(score.bars) == 2
    _readable(score)


def _turn(*steps):
    """The small notes that close a trill, as an engine writes them after it."""
    return "".join(
        f"<note><grace/><pitch><step>{step}</step><octave>4</octave></pitch>"
        "<voice>1</voice><type>16th</type></note>"
        for step in steps
    )


def test_the_turn_after_a_trill_is_kept_at_the_end_of_its_bar():
    score = _score([("1", _note("C", 4) + _turn("B", "C")), ("2", _note("D", 4) + _turn("C", "D"))])
    assert _heard(score) == [
        (Fraction(0), Fraction(1, 2), [0]),
        (Fraction(1, 2), Fraction(0), [6]),
        (Fraction(1, 2), Fraction(0), [0]),
        (Fraction(1, 2), Fraction(1, 2), [1]),
        (Fraction(1), Fraction(0), [0]),  # after the last note of all, too
        (Fraction(1), Fraction(0), [1]),
    ]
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


@pytest.mark.parametrize(
    ("again", "shown"),
    [
        ("<time><beats>2</beats><beat-type>4</beat-type></time>", [0, 1]),
        ('<time print-object="no"><beats>2</beats><beat-type>4</beat-type></time>', [0]),
        ("", [0]),
    ],
)
def test_a_time_signature_printed_again_is_there_again(again, shown):
    head = f"<attributes>{again}</attributes>" if again else ""
    score = _score([("1", _note("C", 4)), ("2", _note("D", 4)), ("3", head + _note("E", 4))])
    assert [change.position for change in score.times] == shown
    assert len(score.bars) == 3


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


_NEW_LINE = '<print new-system="yes"/>'


def test_a_page_without_bar_lines_keeps_each_line_whole():
    """One measure a line, each of its own length: the engine's meter cut every line."""
    lines = [("1", _note("C", 2) * 6), ("2", _NEW_LINE + _note("D", 2) * 5)]
    lines += [("3", _NEW_LINE + _note("E", 2) * 7), ("4", _NEW_LINE + _note("F", 2) * 4)]
    score = _score(lines, time="<time><beats>6</beats><beat-type>4</beat-type></time>")
    assert [bar.length for bar in score.bars] == [Fraction(n, 4) for n in (6, 5, 7, 4)]
    assert len(_heard(score)) == 22
    assert not score.bar_lines and not score.time_signatures
    _readable(score)
    written = write_score(score)
    again = parse(written).score
    assert not again.bar_lines and not again.time_signatures


_GUESSED = '<time print-object="no"><beats>{}</beats><beat-type>4</beat-type></time>'


def _bars_of(*counts: int, duration: int, time: str):
    """Bars of so many notes each, all of one length."""
    bars = [(str(at), _note("C", duration) * count) for at, count in enumerate(counts, 1)]
    return _score(bars, time=time)


def _lengths(score) -> list[Fraction]:
    return [bar.length for bar in score.bars]


def test_the_bars_of_a_page_that_prints_no_metre_are_each_as_long_as_their_notes():
    """The first exercises of a method: whole notes, so many to a bar."""
    score = _bars_of(4, 4, 6, 8, 8, 8, 8, 18, duration=8, time=_GUESSED.format(32))
    assert _lengths(score) == [4, 4, 6, 8, 8, 8, 8, 18]
    metres = [(change.time.numerator, change.time.denominator) for change in score.times]
    assert metres == [(4, 1), (6, 1), (8, 1), (18, 1)]
    assert score.bar_lines and not score.time_signatures
    _readable(score)


def test_most_bars_may_be_of_a_length_that_no_metre_has():
    score = _bars_of(4, 4, 2, 4, duration=8, time=_GUESSED.format(16))
    assert _lengths(score) == [4, 4, 2, 4]


def test_a_page_without_a_metre_or_a_note_is_read():
    assert len(_lengths(_bars_of(0, 0, duration=2, time=_GUESSED.format(4)))) == 2


def test_bars_that_agree_on_no_length_are_in_no_metre():
    counts = 3, 5, 8, 4, 6
    score = _bars_of(*counts, duration=2, time=_GUESSED.format(4))
    assert _lengths(score) == [Fraction(count, 4) for count in counts]
    assert all(change.time.denominator > 1 for change in score.times)  # they are no whole notes


@pytest.mark.parametrize("duration", [2, 4])
def test_a_page_that_goes_on_in_a_metre_keeps_it_and_prints_none(duration):
    """A page from the middle of a piece, one of its bars misread."""
    score = _bars_of(3, 3, 2, 3, duration=duration, time=_GUESSED.format(3 * duration // 2))
    assert _lengths(score) == [Fraction(3 * duration, 8)] * 4
    assert not score.time_signatures


def test_bars_of_any_length_keep_the_metre_that_is_printed():
    printed = "<time><beats>4</beats><beat-type>4</beat-type></time>"
    score = _bars_of(3, 5, 2, 4, 6, duration=2, time=printed)
    assert _lengths(score) != [Fraction(count, 4) for count in (3, 5, 2, 4, 6)]
    assert score.time_signatures


def test_one_full_bar_a_line_keeps_its_meter():
    lines = [("1", _note("C", 2) * 4)] + [
        (str(n), _NEW_LINE + _note("D", 2) * 4) for n in (2, 3, 4)
    ]
    score = _score(lines, time="<time><beats>4</beats><beat-type>4</beat-type></time>")
    assert score.bar_lines and score.time_signatures


def _six(step, duration, tuplet="", rest=False):
    """A note or rest in a file of six divisions, ``tuplet`` its place in a triplet."""
    pitch = "<rest/>" if rest else f"<pitch><step>{step}</step><octave>4</octave></pitch>"
    modified = ""
    if tuplet:
        modified = "<time-modification><actual-notes>3</actual-notes>"
        modified += "<normal-notes>2</normal-notes></time-modification>"
        if tuplet in ("start", "stop"):
            modified += f'<notations><tuplet type="{tuplet}"/></notations>'
        elif tuplet == "alone":
            modified += '<notations><tuplet type="start"/><tuplet type="stop"/></notations>'
    kind = {2: "eighth", 3: "eighth", 4: "quarter", 6: "quarter"}[duration]
    return (
        f"<note>{pitch}<duration>{duration}</duration><voice>1</voice><type>{kind}</type>"
        f"{modified}</note>"
    )


@pytest.mark.parametrize("misread", [True, False], ids=["rest-read", "bar-short"])
def test_tuplets_made_up_around_a_misread_rest_are_undone(misread):
    """The print has eight plain quavers; a pencilled 7 under them was read as a rest, or the
    engine made its triplets and left the bar short (Wohlfahrt Op. 45 p. 3)."""
    bar = "".join(_six(step, 3) for step in "GBED")
    bar += _six("C", 2, "start") + _six("B", 2, "middle") + _six("A", 2, "stop")
    bar += _six("G", 2, "alone") + (_six("", 4, "alone", rest=True) if misread else "")
    xml = (
        '<score-partwise><part-list><score-part id="P0"/></part-list><part id="P0">'
        '<measure number="1"><attributes><divisions>6</divisions>'
        f"<time><beats>4</beats><beat-type>4</beat-type></time></attributes>{bar}</measure>"
        "</part></score-partwise>"
    )
    score = read_musicxml(xml.encode(), fit_bars=True)
    heard = _heard(score)
    assert [length for _onset, length, _steps in heard] == [Fraction(1, 8)] * 8
    assert not any(event.tuplets for event in score.events())
    assert not any(event.kind.name == "REST" for event in score.events())


def test_the_tuplets_of_a_measure_that_is_timed_stay():
    """Nothing in it is made up: a triplet that lacks two notes, there, is one all the same."""
    bar = "".join(_six(step, 3) for step in "GBED")
    bar += _six("C", 2, "start") + _six("B", 2, "middle") + _six("A", 2, "stop")
    bar += _six("G", 2, "alone")
    for timed, tuplets in ((' euterpes-timed="yes"', 4), ("", 0)):
        xml = (
            '<score-partwise><part-list><score-part id="P0"/></part-list><part id="P0">'
            f'<measure number="1"{timed}><attributes><divisions>6</divisions>'
            f"<time><beats>4</beats><beat-type>4</beat-type></time></attributes>{bar}</measure>"
            "</part></score-partwise>"
        )
        score = read_musicxml(xml.encode(), fit_bars=True)
        assert sum(bool(event.tuplets) for event in score.events() if event.notes) == tuplets


def test_a_whole_triplet_beside_a_rest_stays():
    bar = _six("C", 2, "start") + _six("D", 2, "middle") + _six("E", 2, "stop")
    bar += _six("F", 3) + _six("", 3, rest=True)
    xml = (
        '<score-partwise><part-list><score-part id="P0"/></part-list><part id="P0">'
        '<measure number="1"><attributes><divisions>6</divisions>'
        f"<time><beats>2</beats><beat-type>4</beat-type></time></attributes>{bar}</measure>"
        "</part></score-partwise>"
    )
    score = read_musicxml(xml.encode(), fit_bars=True)
    assert sum(1 for event in score.events() if event.tuplets) == 3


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
    assert score.bars[0].length == Fraction(1, 4)  # one, though the file does not say so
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


def test_the_bars_that_hold_too_much_are_numbered_as_they_are_written():
    """By their place in the score: the measures' own numbers are the engine's."""
    full, over = _note("C", 4), _note("E", 4) + _note("F", 2)
    score = _score([("7", full), ("8", over), ("9", full), ("10", over)])
    assert overfull_bars(score) == (2, 4)
    written = parse(write_score(score)).score
    assert overfull_bars(written) == (2, 4)


def test_a_pickup_and_bars_that_add_up_are_not_among_them():
    score = _score([("1", _note("C", 1)), ("2", _note("D", 4)), ("3", _note("E", 4))])
    assert score.bars[0].length == Fraction(1, 8)
    assert overfull_bars(score) == ()


def test_a_bar_with_a_silent_moment_is_worth_a_look():
    """A page fills every moment of a staff: with nothing there, something was not read."""
    bars = r"c'4 d' | c'4 s | s4 d' | s2 | << { e'4 s } \\ { s c' } >> |"
    piece = parse(rf"\new Staff {{ \time 2/4 {bars} }}").score
    assert doubtful_bars(piece) == (2, 3, 4)


def test_a_bar_of_which_one_staff_was_not_read_is_worth_a_look():
    """A bar's rest is printed too. A staff left out of a line, or not begun yet, is no such bar."""
    upper = r"\new Staff { \time 2/4 " + "c'2 | " * 7 + "}"
    lower = r"\new Staff { \time 2/4 s2 | c2 | s2 | c2 | s2 | s2 | c2 | }"
    assert doubtful_bars(parse(f"<< {upper} {lower} >>").score) == (3,)
    held = r"\new Staff { \time 2/4 c'2~ | c'2 | R2 | c'2 | }"
    assert doubtful_bars(parse(held).score) == ()


def test_an_overfull_bar_is_worth_a_look_too():
    full, over = _note("C", 4), _note("E", 4) + _note("F", 2)
    assert doubtful_bars(_score([("1", full), ("2", over), ("3", full)])) == (2,)


def test_a_time_signature_misread_in_one_bar_is_not_the_one_in_force_printed_again():
    three = "<attributes><time><beats>3</beats><beat-type>4</beat-type></time></attributes>"
    bars = [(str(n), (three if n == 5 else "") + _note("C", 4)) for n in range(1, 11)]
    assert [change.position for change in _score(bars).times] == [0]


def test_a_hidden_time_signature_that_changes_nothing_is_none():
    def times(beats: int) -> list[Fraction]:
        hidden = (
            f'<attributes><time print-object="no"><beats>{beats}</beats>'
            "<beat-type>4</beat-type></time></attributes>"
        )
        first = "<attributes><divisions>2</divisions><time><beats>2</beats><beat-type>4</beat-type>"
        measures = (
            f'<measure number="1">{first}</time></attributes>{_note("C", 4)}</measure>'
            f'<measure number="2">{hidden}{_note("D", 2 * beats)}</measure>'
        )
        xml = f'<score-partwise><part id="P1">{measures}</part></score-partwise>'
        return [change.position for change in read_musicxml(xml.encode()).times]

    assert times(2) == [0]
    assert times(3) == [0, Fraction(1, 2)]


def _barline(style: str, direction: str) -> str:
    place = "left" if direction == "forward" else "right"
    return (
        f'<barline location="{place}"><bar-style>{style}</bar-style>'
        f'<repeat direction="{direction}"/></barline>'
    )


def _bar_style(style: str) -> str:
    return f'<barline location="right"><bar-style>{style}</bar-style></barline>'


def test_a_repeat_that_no_sign_begins_goes_back_to_the_double_bar_its_section_begins_at():
    note, ends = _note("C", 4), _barline("light-heavy", "backward")
    bars = [note + ends, note, note + _bar_style("light-light"), note, note + ends]
    score = with_usual_repeats(_score([(str(n), bar) for n, bar in enumerate(bars, 1)]))
    text = write_score(score)
    again = parse(text).score
    assert [bar.barline.value for bar in again.bars] == [":|.", "|", "||", "|", ":|."]
    assert [section.start for section in again.play_order] == [0, 0, Fraction(3, 2)]


def test_a_repeat_goes_back_to_the_beginning_where_nothing_was_repeated_before():
    note, ends = _note("C", 4), _barline("light-heavy", "backward")
    bars = [note, note + _bar_style("light-light"), note, note + ends]
    score = with_usual_repeats(_score([(str(n), bar) for n, bar in enumerate(bars, 1)]))
    again = parse(write_score(score)).score
    assert [section.start for section in again.play_order] == [0, 0]
    assert [bar.barline.value for bar in again.bars] == ["|", "||", "|", ":|."]


def test_a_repeat_goes_back_no_farther_than_its_own_sign():
    note, ends = _note("C", 4), _barline("light-heavy", "backward")
    begins = _barline("heavy-light", "forward")
    bars = [note, begins + note, note + _bar_style("light-light"), note + ends]
    score = with_usual_repeats(_score([(str(n), bar) for n, bar in enumerate(bars, 1)]))
    assert Barline.REPEAT_START not in dict(score.inner_signs).values()


def test_no_repeat_sign_is_put_where_the_page_shows_a_plain_line():
    note, ends = _note("C", 4), _barline("light-heavy", "backward")
    first, second = (
        '<barline location="left"><ending number="1" type="start"/></barline>',
        '<barline location="left"><ending number="2" type="start"/></barline>',
    )
    closed = (
        '<barline location="right"><bar-style>light-heavy</bar-style>'
        '<ending number="1" type="stop"/><repeat direction="backward"/></barline>'
    )
    open_end = '<barline location="right"><ending number="2" type="discontinue"/></barline>'
    bars = [note, first + note + closed, second + note + open_end, note, note + ends]
    score = with_usual_repeats(_score([(str(n), bar) for n, bar in enumerate(bars, 1)]))
    again = parse(write_score(score)).score
    assert [bar.barline.value for bar in again.bars] == ["|", ":|.", "|", "|", ":|."]


def test_a_double_bar_inside_a_bar_is_kept_there():
    """Read as two measures, the second the upbeat of what follows."""
    whole, most = _note("C", 4), "".join(_note(step, 1) for step in "CDE")
    bars = [whole, most + _bar_style("light-light"), _note("G", 1), whole, whole]
    score = _score([(str(n), bar) for n, bar in enumerate(bars, 1)])
    assert [(at, sign.value) for at, sign in score.inner_signs] == [(Fraction(7, 8), "||")]
    assert len(score.bars) == 4


def test_two_repeats_of_a_scan_meet_in_the_line_lilypond_draws():
    """The engine tells where they are, not how thick the line is: no ``\\bar`` is written."""
    ends, begins = _barline("light-heavy", "backward"), _barline("heavy-light", "forward")
    note = _note("C", 4)
    for second in (begins + note + ends, note + ends):  # the sign of a new line may be missed
        score = with_usual_repeats(_score([("1", note + ends), ("2", second)]))
        text = write_score(score)
        assert text.count(r"\repeat volta 2") == 2 and r"\bar" not in text

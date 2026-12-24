"""Y-offsets fitted so that each line's staff stands where a file's layout asks."""

from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.letters import width_of
from euterpes.core.importers import placing
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.placing import DEFAULT_WIDTH, Printed, line_width, placed_as_printed
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Barline, SystemPlace


def _score():
    score = parse(r"{ \time 2/4 c''4 d'' | e'' f'' | \break g''4 a'' | b'' c''' }").score
    places = (SystemPlace(Fraction(0), None, (), ()), SystemPlace(Fraction(1), 7.0, (), ()))
    return replace(score, system_places=places)


def test_a_lines_y_offset_is_its_staffs_place_less_what_its_ink_reaches_over_the_staff():
    score = _score()
    fitted = placed_as_printed(score, Printed({Fraction(0): 30.0}, {}))
    layout = layout_score(fitted, LayoutOptions(width=DEFAULT_WIDTH))
    reach = layout.systems[0].staff_tops[0] - layout.systems[0].top
    assert 0 < reach < 6
    assert fitted.system_places[0].y_offset == round(30 - reach, 2)
    assert fitted.system_places[1].y_offset == 7.0, "a line not placed keeps its own"
    assert placed_as_printed(score, Printed({}, {})).system_places[1].y_offset == 7.0


def test_a_bar_line_is_told_where_it_begins_and_measured_at_the_middle_of_its_strokes():
    """The dots of a repeat sign do not count for the middle, and are where it begins."""
    source = r"""{ \repeat volta 2 { c'1 } \repeat volta 2 { c' } c' \break
      \repeat volta 2 { c' } \repeat volta 2 { c' | } c' \break c' }"""
    first, second, last = ((20.0, 40.0, 60.0), (30.0, 50.0, 60.0), (10.0, 20.0))
    score = parse(source).score
    places = tuple(
        SystemPlace(Fraction(at), None, (), edges)
        for at, edges in ((0, first), (3, second), (6, last))
    )
    begun = placed_as_printed(replace(score, system_places=places), Printed({}, {})).system_places
    signs = [bar.barline.name for bar in score.bars]
    assert signs[:6] == [
        "REPEAT_END_START_THICK",
        "REPEAT_END",
        "REPEAT_START",
        "REPEAT_END_START_THICK",
        "REPEAT_END",
        "NORMAL",
    ]
    assert begun[0].bar_edges == (18.74, 38.91, 59.92)
    assert begun[1].bar_edges == (28.74, 48.91, 59.92)
    assert begun[2].bar_edges == last, "a line of other bars is left as it is"


def test_the_fit_measures_the_score_as_its_file_is_read_back():
    """The staff of a fitted score stands, once its file is read back, where the layout asked.

    A second voice is spelt only in the bars that have one, so the other bars' stems fall as
    the pitches say. The file written from the fitted score, read back and engraved, has its
    staff where the layout asked, to the hundredth of a space.
    """
    source = r"""\score { \new Staff << { \time 2/4 g''4^"descending" g''-5 | g''4-4 g'' }
      \\ { s2 | c'4 c' } >> }"""
    score = replace(parse(source).score, system_places=(SystemPlace(Fraction(0), None, (), ()),))
    fitted = placed_as_printed(score, Printed({Fraction(0): 30.0}, {}))
    back = parse(write_score(fitted)).score
    options = LayoutOptions(width=DEFAULT_WIDTH, text_width=width_of)
    (line,) = layout_score(back, options).systems
    assert line.staff_tops[0] - line.page_top() == pytest.approx(30.0, abs=0.01)


def test_a_beam_across_the_staves_does_not_count_for_the_fitted_offset(monkeypatch):
    """The engraver stands such a line by the ink that counts, so the fit measures that ink.

    The score is measured as it is here: the writer does not yet spell a beam across the
    staves, so the file read back would have none.
    """
    monkeypatch.setattr(placing, "_as_written", lambda score, _tops: score)
    source = r"""\score { \new PianoStaff << \new Staff = "upper" { \clef treble \stemUp
      g''8[-5 \change Staff = "lower" c'-1 \change Staff = "upper" g''-5
      \change Staff = "lower" c'-1] \change Staff = "upper" }
      \new Staff = "lower" { \clef bass s2 } >> }"""
    score = replace(parse(source).score, system_places=(SystemPlace(Fraction(0), None, (), ()),))
    fitted = placed_as_printed(score, Printed({Fraction(0): 30.0}, {}))
    (line,) = layout_score(fitted, LayoutOptions(width=DEFAULT_WIDTH)).systems
    assert line.skyline is not None and line.top < line.skyline[0]
    assert line.staff_tops[0] - line.page_top() == pytest.approx(30.0, abs=0.01)


def _columns(source, edges, notes, score=None):
    """The places of a line's notes, those of ``notes`` told by the order of the events."""
    score = score or parse(source).score
    events = [e for s in score.staves for v in s.voices for e in v.events]
    place = SystemPlace(Fraction(0), None, (), edges)
    told = {events[index].id: x for index, x in notes.items()}
    fitted = placed_as_printed(
        replace(score, system_places=(place,)), Printed({Fraction(0): 30.0}, told)
    )
    return fitted, fitted.system_places[0].columns


def test_the_notes_of_a_line_stand_where_they_are_printed_bar_by_bar():
    source = r"{ \time 2/4 c''4 d'' | e''8 f'' g''4 | r2 }"
    notes = {0: 8.04, 1: 15.0, 2: 24.0, 3: 26.5, 4: 33.0}
    fitted, columns = _columns(source, (20.0, 40.0, 50.0), notes)
    assert columns == ((8.0, 15.0), (24.0, 26.5, 33.0), ()), "of the last bar nothing is told"
    text = write_score(fitted)
    assert '\\euterpes-places "8 15 | 24 26.5 33 | "' in text
    back = parse(text)
    assert not [d for d in back.diagnostics if d.severity.name != "INFO"]
    assert back.score.system_places[0].columns == columns
    (line,) = layout_score(back.score, LayoutOptions(width=DEFAULT_WIDTH)).systems
    along = [stop.x - line.left for stop in line.stops[:5]]
    assert along == pytest.approx([8.0, 15.0, 24.0, 26.5, 33.0])
    # The staff stands where it is asked with its notes there.
    assert line.staff_tops[0] - line.page_top() == pytest.approx(30.0, abs=0.01)


def test_a_rest_of_several_bars_is_one_bar_among_the_places():
    source = r"{ \compressEmptyMeasures c''2 d'' | R1*12 | e''1 }"
    rest = 12  # of the events: each of its bars has one
    fitted, columns = _columns(source, (20.0, 40.0, 60.0), {0: 8.0, 1: 14.0, rest + 2: 45.0})
    assert columns == ((8.0, 14.0), (), (45.0,))
    back = parse(write_score(fitted))
    assert not back.diagnostics, "the file has a place for each bar that is printed"
    assert back.score.system_places[0].bar_edges == (19.92, 39.92, 59.92)
    assert back.score.system_places[0].columns == columns


def test_the_bar_lines_of_a_line_are_counted_as_they_are_printed():
    """A rest of several bars has one, so three numbers are right for this line, not fourteen."""
    source = r"{ \compressEmptyMeasures c''1 | R1*12 | e''1 | \break g''1 }"
    score = parse(source).score
    for edges, wrong in (((20.0, 40.0, 60.0), 0), ((20.0, 40.0), 1)):
        places = (SystemPlace(Fraction(0), 5.0, (), edges),)
        assert len(parse(write_score(replace(score, system_places=places))).diagnostics) == wrong


def test_a_line_is_fitted_as_it_is_engraved_with_its_notes_where_they_are_printed():
    """Words over two notes that are printed close stand one over the other: the ink is higher."""
    source = r"""{ \time 2/4 c''4^"descending" d''^"ascending" }"""
    for places in ({0: 8.0, 1: 40.0}, {0: 8.0, 1: 10.0}):
        fitted, _places = _columns(source, (60.0,), places)
        back = parse(write_score(fitted)).score
        (line,) = layout_score(back, LayoutOptions(width=DEFAULT_WIDTH)).systems
        assert line.staff_tops[0] - line.page_top() == pytest.approx(30.0, abs=0.01)


def test_a_moment_stands_where_most_of_its_notes_do():
    """One of two voices stands aside where their heads would be over one another."""
    source = r"""<< \new Staff << { c''4 d'' e'' f'' } \\ { b'4 c'' d'' e'' } >>
      \new Staff { c'4 d' e' f' } >>"""
    along = {0: 8.0, 1: 14.0, 2: 20.0, 3: 26.0}
    aside = {4 + index: x + 1.2 for index, x in along.items()}
    below = {8 + index: x + 0.1 for index, x in along.items()}
    assert _columns(source, (30.0,), along | aside | below)[1] == ((8.0, 14.0, 20.0, 26.0),)
    assert _columns(source, (30.0,), along | aside)[1] == ((8.0, 14.0, 20.0, 26.0),)
    before = {index: x - 2.4 for index, x in aside.items()}
    assert _columns(source, (30.0,), along | before | below)[1] == ((8.0, 14.0, 20.0, 26.0),)


def test_a_moment_of_which_nothing_is_told_is_placed_by_its_time_between_the_two_around_it():
    source = "{ c''4 d'' e'' f'' }"
    assert _columns(source, (40.0,), {0: 8.0, 1: 14.0, 3: 30.0})[1] == ((8.0, 14.0, 22.0, 30.0),)
    assert _columns(source, (40.0,), {0: 8.0, 1: 20.0})[1] == ((8.0, 20.0, 26.6, 33.3),)
    assert _columns(source, (40.0,), {1: 14.0})[1] == ((1.0, 14.0, 22.6, 31.3),)


def test_places_out_of_order_or_past_the_bar_lines_are_not_believed():
    source = "{ c''4 d'' e'' f'' | c''4 d'' e'' f'' }"
    good = {4: 48.0, 5: 56.0, 6: 64.0, 7: 72.0}
    for bad in ({0: 8.0, 1: 7.0}, {0: 8.0, 3: 41.0}):
        assert _columns(source, (40.0, 80.0), bad | good)[1] == ((), (48.0, 56.0, 64.0, 72.0))


def test_the_room_for_a_line_is_the_sheet_less_its_margins_in_staff_spaces():
    score = replace(
        _score(),
        paper_mm=(210.0, 297.0),
        margins_mm=(10.0, 10.0, 20.0, 20.0, False),
        staff_size=20.0,  # a space is 5 points: 1.7639 mm
    )
    assert round(line_width(score), 1) == 96.7
    assert line_width(_score()) == DEFAULT_WIDTH


def _with_a_break(upper, lower):
    """Two staves whose second bar begins a line; how it is written, and read again."""
    place = r"\once \override Score.NonMusicalPaperColumn.line-break-system-details"
    marks = rf"\break {place} = #'((Y-offset . 60))"
    score = parse(
        f"<< \\new Staff {{ {upper} }} \\new Staff {{ {lower.replace('BREAK', marks)} }} >>"
    ).score
    text = write_score(score)
    again = parse(text).score
    assert again.breaks == score.breaks == (1,)
    assert again.system_places == score.system_places
    return text.split("\\new Staff")[1:]


def test_a_line_that_begins_under_a_note_that_rings_on_is_said_by_another_staff():
    """LilyPond and Euterpes break where the command stands, which no note has inside it."""
    upper, lower = _with_a_break("c'2 d'2. e'4 f'2", "c'1 | BREAK c'1")
    assert "\\break" in lower and "Y-offset" in lower
    assert "\\break" not in upper and "Y-offset" not in upper


def test_a_line_is_said_by_the_first_voice_that_begins_something_there():
    upper, lower = _with_a_break("c'1 | d'1", "c'1 | BREAK c'1")
    assert "\\break" in upper and "\\break" not in lower
    upper, _ = _with_a_break(r"<< { c'2 d'2. e'4 f'2 } \\ { g1 g1 } >>", "c'1 | BREAK c'1")
    first, second = upper.split("\\new Voice")[1:]
    assert "\\break" in second and "\\break" not in first


def test_a_line_that_begins_inside_a_note_of_every_voice_is_said_by_the_first():
    score = parse("<< { c'2 d'2. e'4 f'2 } { s1 \\break s1 } >>").score
    text = write_score(
        replace(score, staves=(replace(score.staves[0], voices=score.staves[0].voices[:1]),))
    )
    assert text.count("\\break") == 1


def _measured(*measures):
    """Music in 2/4 read from a scan: each measure its eighths, width and bar line.

    A measure without a bar line begins a line of music.
    """
    text = ""
    for at, (count, width, line) in enumerate(measures):
        head = ""
        if at == 0:
            head = (
                "<attributes><divisions>2</divisions><time><beats>2</beats><beat-type>4"
                "</beat-type></time></attributes>"
            )
        printed = ""
        if at == 0 or line is None:
            printed = (
                "<print new-system='yes'><system-layout><top-system-distance>99"
                "</top-system-distance></system-layout></print>"
            )
        notes = "".join(
            f"<note default-x='{20 + 25 * n}'><pitch><step>C</step><octave>5</octave></pitch>"
            "<duration>1</duration><type>eighth</type></note>"
            for n in range(count)
        )
        said = printed + head + notes + (line or "")
        text += f"<measure number='{at + 1}' width='{width}'>{said}</measure>"
    layout = (
        "<defaults><scaling><millimeters>8</millimeters><tenths>40</tenths></scaling>"
        "<page-layout><page-height>1400</page-height><page-width>1000</page-width></page-layout>"
        "</defaults>"
    )
    page = f"{layout}<part-list/><part id='P1'>{text}</part>"
    return read_musicxml(f"<score-partwise>{page}</score-partwise>".encode(), fit_bars=True)


AGAIN = "<barline location='right'><repeat direction='backward'/></barline>"


def test_two_measures_a_repeat_sign_parts_are_one_bar_with_the_sign_inside():
    """The line keeps its places: a bar line is told for each bar, and none for the sign."""
    score = _measured((4, 150, ""), (3, 110, AGAIN), (1, 60, ""), (4, 150, ""))
    (place,) = score.system_places
    assert [bar.length for bar in score.bars] == [Fraction(1, 2)] * 3
    assert place.bar_edges == (14.92, 31.92, 46.92)
    assert [len(bar) for bar in place.columns] == [4, 4, 4]
    back = parse(write_score(score)).score
    assert back.system_places[0].bar_edges == place.bar_edges
    assert [sign for _at, sign in back.inner_signs] == [Barline.REPEAT_END]


def test_a_bar_whose_repeat_sign_ends_a_line_has_a_part_on_each_line():
    score = _measured((4, 150, ""), (3, 110, AGAIN), (1, 60, None), (4, 150, ""))
    first, second = score.system_places
    assert [len(bar) for bar in first.columns] == [4, 3]
    assert [len(bar) for bar in second.columns] == [1, 4]
    assert second.bar_edges == (5.92, 20.92)

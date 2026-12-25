"""Writing records as partwise MusicXML, and reading them back."""

from fractions import Fraction
from xml.etree import ElementTree

import pytest

from euterpes.core.duration import Duration
from euterpes.core.importers import partwise, read_musicxml, write_score
from euterpes.core.lilypond.document import parse
from euterpes.core.model import Clef
from euterpes.core.pitch import Pitch


def test_a_hidden_rest_is_written_as_not_printed():
    bar = partwise.Bar(
        voices={
            "1": [
                partwise.Sounding(Fraction(1, 4), hidden=True),
                partwise.Sounding(Fraction(3, 4), (Pitch(0, 0, 4),)),
            ]
        }
    )
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {})
    assert b'print-object="no"' in data
    score = read_musicxml(data)
    notes = [event for event in score.events() if event.notes]
    assert [event.onset for event in notes] == [Fraction(1, 4)]


def _one_bar(*notes):
    bar = partwise.Bar(voices={"1": list(notes)})
    return read_musicxml(partwise.to_musicxml([partwise.Part(bars=[bar])], {}))


def test_a_finger_is_written_on_its_own_note_of_a_chord():
    chord = partwise.Sounding(
        Fraction(1), (Pitch(0, 0, 4), Pitch(2, 0, 4)), fingers=(None, (3, False))
    )
    event = next(event for event in _one_bar(chord).events() if event.notes)
    fingers = {note.pitch.midi: note.finger for note in event.notes}
    assert fingers == {60: None, 64: 3}


def test_a_pedal_is_written_and_read_back():
    score = _one_bar(
        partwise.Sounding(Fraction(1, 2), (Pitch(0, 0, 4),), pedal="start"),
        partwise.Sounding(Fraction(1, 2), (Pitch(0, 0, 4),), pedal="stop"),
    )
    events = [event for event in score.events() if event.notes]
    assert events[0].pedal == ("down",) and events[1].pedal == ("up",)


def test_an_octave_sign_is_written_and_read_back():
    quarter = Fraction(1, 4)
    score = _one_bar(
        partwise.Sounding(quarter, (Pitch(0, 0, 4),)),
        partwise.Sounding(quarter, (Pitch(0, 0, 5),), octave=1),
        partwise.Sounding(quarter, (Pitch(0, 0, 5),), octave=0),
    )
    events = [event for event in score.events() if event.notes]
    assert [event.ottava for event in events] == [0, 1, 0]
    assert events[1].notes[0].pitch.midi == 72


def test_an_italic_word_is_written_italic():
    score = _one_bar(
        partwise.Sounding(
            Fraction(1),
            (Pitch(0, 0, 4),),
            words=(("dolce", False),),
            word_looks=(partwise.WordLook(italic=True),),
        )
    )
    event = next(event for event in score.events() if event.notes)
    assert event.texts[0].italic


@pytest.mark.parametrize(("resting", "right"), [(False, "15.0"), (True, "-5.0")])
def test_words_are_written_with_their_size_and_place(resting, right):
    """From the left of a note, and by the middle of a whole bar of rest."""
    look = partwise.WordLook(bold=True, size=9.5, beside=1.5, across=-0.5, under=7.25)
    pitches = () if resting else (Pitch(0, 0, 4),)
    note = partwise.Sounding(
        Fraction(1),
        pitches,
        whole_bar=resting,
        words=(("dolce", True), ("plain", False)),
        word_looks=(look,),
    )
    bars = [partwise.Bar(voices={"1": [note]}, time=(4, 4, ""))]
    root = ElementTree.fromstring(partwise.to_musicxml([partwise.Part(bars=bars)], {}))
    told, plain = root.iter("words")
    assert (told.text, plain.text, plain.attrib) == ("dolce", "plain", {})
    assert dict(told.attrib) == {
        "font-weight": "bold",
        "font-size": "9.50",
        "default-y": "-72.5",
        "relative-x": right,
    }


def test_the_marks_over_a_bar_line_are_written_and_read_back():
    marks = (
        partwise.BarMark("B", frame="square", bold=True),
        partwise.BarMark("c", italic=True),
        partwise.BarMark(sign="segno"),
    )
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
    bars = [partwise.Bar(voices={"1": [note]}), partwise.Bar(voices={"1": [note]}, marks=marks)]
    score = read_musicxml(partwise.to_musicxml([partwise.Part(bars=bars)], {}))
    first, second = (event for event in score.events() if event.notes)
    assert not first.texts
    assert all(text.over_bar for text in second.texts)
    assert [(t.text, t.boxed, t.bold, t.italic, t.marks) for t in second.texts] == [
        ("B", True, True, False, ()),
        ("c", False, False, True, ()),
        ("", False, False, False, ("segno",)),
    ]


def test_ties_with_one_end_and_a_trill_line_are_written_and_read_back():
    """A tie that comes from no note is not one whose start another voice or no voice wrote."""
    pitch = (Pitch(0, 0, 4),)
    quarter = Fraction(1, 4)
    score = _one_bar(
        partwise.Sounding(quarter, pitch, marks=("laissez-vibrer",), trill_line="start"),
        partwise.Sounding(quarter, (Pitch(1, 0, 4),), trill_line="stop start"),
        partwise.Sounding(quarter, pitch, marks=("repeat-tie",), ties=(True,), trill_line="stop"),
        partwise.Sounding(quarter, pitch),
    )
    events = [event for event in score.events() if event.notes]
    assert [e.articulations for e in events] == [("laissez-vibrer",), (), ("repeat-tie",), ()]
    assert [e.trill_span for e in events] == [("start",), ("stop", "start"), ("stop",), ()]
    assert [e.notes[0].tie for e in events] == [False, False, True, False]


def test_a_tie_is_over_at_the_next_note_of_its_pitch_and_one_from_nowhere_may_follow():
    pitch, quarter = (Pitch(0, 0, 4),), Fraction(1, 4)
    score = _one_bar(
        partwise.Sounding(quarter, pitch, ties=(True,)),
        partwise.Sounding(quarter, pitch),
        partwise.Sounding(quarter, pitch, marks=("repeat-tie",)),
        partwise.Sounding(quarter, pitch),
    )
    assert [event.articulations for event in score.events()] == [(), (), ("repeat-tie",), ()]


@pytest.mark.parametrize(
    ("first", "sounds", "marks"),
    [("start", "", ()), ("", "stop", ()), ("", "", ("repeat-tie",))],
)
def test_a_tie_comes_from_no_note_when_none_begins_and_it_does_not_sound(first, sounds, marks):
    note = "<note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration>{}</note>"
    begun = '<notations><tied type="start"/></notations>' if first else ""
    ended = '<tie type="stop"/>' if sounds else ""
    notes = note.format(begun) + note.format(ended + '<notations><tied type="stop"/></notations>')
    head = "<attributes><divisions>1</divisions></attributes>"
    score = read_musicxml(
        '<score-partwise><part-list><score-part id="P1"/></part-list><part id="P1">'
        f'<measure number="1">{head}{notes}</measure></part></score-partwise>'.encode()
    )
    assert [e.articulations for e in score.events() if e.notes][-1] == marks


def test_a_dedication_is_written_as_a_credit():
    bar = partwise.Bar(voices={"1": [partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))]})
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {"dedication": "To X"})
    assert b"<credit-type>dedication</credit-type>" in data


def _whole_bars(count, each=None):
    bars = []
    for number in range(count):
        extra = (each or {}).get(number, {})
        note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
        bars.append(partwise.Bar(voices={"1": [note]}, **extra))
    return bars


def test_a_sheet_is_written_and_read_back():
    sheet = partwise.Sheet(148, 210, 1.5875, (8, 10, 12, 12))
    data = partwise.to_musicxml([partwise.Part(bars=_whole_bars(1))], {}, sheet)
    score = read_musicxml(data)
    assert score.paper_mm == (148.0, 210.0) or all(
        abs(a - b) < 0.05 for a, b in zip(score.paper_mm, (148.0, 210.0), strict=True)
    )
    assert abs(score.staff_size - 18) < 0.1
    assert all(
        abs(a - b) < 0.05 for a, b in zip(score.margins_mm[:4], (8, 10, 12, 12), strict=True)
    )


def test_a_new_line_and_a_new_page_are_written_and_read_back():
    sheet = partwise.Sheet(148, 210, 1.5875, (8, 10, 12, 12))
    bars = _whole_bars(3, {1: {"new_line": True}, 2: {"new_page": True}})
    score = read_musicxml(partwise.to_musicxml([partwise.Part(bars=bars)], {}, sheet))
    assert sorted(score.breaks) == [Fraction(1), Fraction(2)]
    assert sorted(score.page_breaks) == [Fraction(2)]


def test_bar_widths_become_the_lines_bar_edges():
    sheet = partwise.Sheet(148, 210, 2.0, (8, 10, 12, 12))
    place = partwise.LinePlace(left=0, top=20)
    bars = _whole_bars(2, {0: {"width": 40, "place": place}, 1: {"width": 30}})
    score = read_musicxml(partwise.to_musicxml([partwise.Part(bars=bars)], {}, sheet))
    assert score.system_places[0].bar_edges == (19.92, 34.92), "where they begin"


def test_the_notes_stand_where_the_page_has_them_by_the_middle_of_their_heads():
    sheet, space = partwise.Sheet(148, 210, 2.0, (8, 10, 12, 12)), 2.0
    notes = [
        partwise.Sounding(Fraction(1, 4), (Pitch.parse("C4"), Pitch.parse("E4")), at=9.0 * space),
        partwise.Sounding(Fraction(1, 6), (), tuplet=(3, 2), tuplet_start=True, at=12.0 * space),
        partwise.Sounding(Fraction(1, 12), (Pitch.parse("C4"),), tuplet=(3, 2), at=14.0 * space),
        partwise.Sounding(Fraction(1, 2), (Pitch.parse("C4"),), at=17.0 * space),
    ]
    later = [
        partwise.Sounding(Fraction(1, 2), (Pitch.parse("C4"),), at=3.0 * space),
        partwise.Sounding(Fraction(1, 2), (Pitch.parse("C4"),), shown=Duration(2), at=5 * space),
    ]
    bars = [partwise.Bar({"1": notes}, time=(4, 4, ""), width=20.0 * space, new_line=True)]
    bars.append(partwise.Bar({"1": later}, width=10.0 * space))
    silent = partwise.Sounding(Fraction(1), whole_bar=True, at=5.0 * space)
    bars.append(partwise.Bar({"1": [silent]}, width=10.0 * space))
    bars[0].place = partwise.LinePlace(left=0, top=20)
    score = read_musicxml(partwise.to_musicxml([partwise.Part(bars=bars)], {}, sheet))
    assert score.system_places[0].columns == ((9.0, 12.0, 14.0, 17.0), (23.0, 25.0), ())


def test_without_a_sheet_no_layout_is_written():
    note = partwise.Sounding(Fraction(1), (Pitch.parse("C4"),), at=5.0)
    bars = [*_whole_bars(1, {}), partwise.Bar({"1": [note]}, new_line=True, width=30)]
    data = partwise.to_musicxml([partwise.Part(bars=bars)], {})
    assert b"<print" not in data and b"<defaults" not in data and b"width=" not in data
    assert b"default-x" not in data


def test_a_note_trembled_on_its_own_is_written_with_its_strokes():
    bar = partwise.Bar(
        voices={"1": [partwise.Sounding(Fraction(3, 4), (Pitch.parse("C4"),), strokes=1)]}
    )
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {})
    assert b'<tremolo type="single">1</tremolo>' in data


def test_a_beam_is_written_and_read_back_as_the_page_reader_saw_it():
    eighth = Fraction(1, 8)
    pitch = (Pitch(0, 0, 4),)
    score = _one_bar(
        partwise.Sounding(eighth, pitch, beam="begin"),
        partwise.Sounding(eighth, pitch, beam="end"),
        partwise.Sounding(eighth, pitch),
    )
    marks = [event.beam.name for event in score.events() if event.notes]
    assert marks == ["START", "END", "AUTO"]


def test_a_hairpin_set_as_words_is_written_dashed_and_read_back_as_words():
    quarter = Fraction(1, 4)
    score = _one_bar(
        partwise.Sounding(quarter, (Pitch(0, 0, 4),), hairpin="crescendo text"),
        partwise.Sounding(quarter, (Pitch(0, 0, 4),), hairpin="stop"),
        partwise.Sounding(quarter, (Pitch(0, 0, 4),), hairpin="diminuendo"),
        partwise.Sounding(quarter, (Pitch(0, 0, 4),), hairpin="stop"),
    )
    events = [event for event in score.events() if event.notes]
    assert [(e.hairpin_start, e.hairpin_text) for e in events] == [
        ("cresc", True),
        ("", False),
        ("dim", False),
        ("", False),
    ]


def test_where_a_dynamic_and_a_hairpin_are_printed_is_written_in_tenths():
    pitch = (Pitch(0, 0, 4),)
    data = partwise.to_musicxml(
        [
            partwise.Part(
                bars=[
                    partwise.Bar(
                        voices={
                            "1": [
                                partwise.Sounding(
                                    Fraction(1, 2),
                                    pitch,
                                    dynamic="p",
                                    dynamic_at=(-0.3, 7.25),
                                    hairpin="crescendo",
                                    hairpin_at=6.5,
                                ),
                                partwise.Sounding(Fraction(1, 2), pitch, dynamic="f"),
                            ]
                        }
                    )
                ]
            )
        ],
        {},
    )
    assert data.count(b"default-y") == 2
    assert b'<dynamics relative-x="-3.0" default-y="-72.5" halign="center"><p />' in data
    assert b'<wedge type="crescendo" default-y="-65.0" />' in data


def test_a_dynamic_and_a_hairpin_keep_their_side_of_the_staff():
    half, pitch = Fraction(1, 2), (Pitch(0, 0, 4),)
    score = _one_bar(
        partwise.Sounding(half, pitch, dynamic="p", dynamic_above=True, hairpin="crescendo"),
        partwise.Sounding(half, pitch, dynamic="f", hairpin="diminuendo", hairpin_above=True),
    )
    events = [event for event in score.events() if event.notes]
    assert [(e.dynamic_above, e.hairpin_above) for e in events] == [(True, False), (False, True)]


def test_a_mark_with_no_element_of_its_own_is_written_as_an_other_ornament_and_read_back():
    score = _one_bar(
        partwise.Sounding(
            Fraction(1), (Pitch(0, 0, 4),), marks=("prallmordent", "arpeggio", "longfermata")
        )
    )
    event = next(event for event in score.events() if event.notes)
    assert set(event.articulations) == {"prallmordent", "arpeggio", "longfermata"}


def _lilypond(*notes, time=(4, 4, "")):
    bar = partwise.Bar(voices={"1": list(notes)}, time=time)
    return write_score(_one_bar_of(bar))


def _one_bar_of(bar):
    return read_musicxml(partwise.to_musicxml([partwise.Part(bars=[bar])], {}))


def _triplet(printed):
    ratio = (3, 2) if printed else partwise.Unprinted((3, 2))
    pitch = (Pitch(0, 0, 4),)
    return [
        partwise.Sounding(
            Fraction(1, 12),
            pitch,
            tuplet=ratio,
            tuplet_start=place == 0,
            tuplet_stop=place == 2,
        )
        for place in range(3)
    ]


def test_a_tuplet_the_page_prints_no_figure_for_is_written_with_none():
    rest = partwise.Sounding(Fraction(3, 4), hidden=True)
    text = _lilypond(*_triplet(False), rest)
    assert "\\once \\omit TupletNumber \\once \\omit TupletBracket \\tuplet 3/2" in text
    assert "omit" not in _lilypond(*_triplet(True), rest)


def test_a_tuplet_inside_another_is_written_with_the_count_of_both():
    """Five in the time of four inside three in the time of two: fifteen in the time of eight."""
    pitch, three = (Pitch(0, 0, 4),), (3, 2)

    def fives(**ends):
        for place in range(5):
            here = {name: place == at for name, at in ends.items()}
            yield partwise.Sounding(Fraction(1, 30), pitch, tuplet=(5, 4), around=three, **here)

    def third(**ends):
        return partwise.Sounding(Fraction(1, 6), pitch, tuplet=three, **ends)

    first = *fives(around_start=0, tuplet_start=0, tuplet_stop=4), third(), third(tuplet_stop=True)
    last = third(tuplet_start=True), third(), *fives(tuplet_start=0, tuplet_stop=4, around_stop=4)
    bar = partwise.Bar(voices={"1": [*first, *last]})
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {})
    assert data.count(b"<actual-notes>15</actual-notes><normal-notes>8</normal-notes>") == 10
    assert data.count(b'type="start"') == data.count(b'type="stop"') == 4
    levels = [[each.numerator for each in event.tuplets] for event in read_musicxml(data).events()]
    assert levels == [[3, 5]] * 5 + [[3]] * 4 + [[3, 5]] * 5


def test_two_notes_with_tremolo_beams_are_written_as_a_tremolo_repeat():
    low, high = Pitch(0, 0, 4), Pitch(4, 0, 4)
    first = partwise.Sounding(Fraction(1, 4), (low,), strokes=2, tremolo_pair=1)
    second = partwise.Sounding(Fraction(1, 4), (high,), strokes=2, tremolo_pair=2)
    rest = partwise.Sounding(Fraction(1, 2), hidden=True)
    text = _lilypond(first, second, rest)
    assert "\\repeat tremolo 4 { c16 g }" in text


@pytest.mark.parametrize(
    ("halves", "written"),
    [
        ((1, 0, 0, 0), "c4:16 g c g"),
        ((0, 2, 0, 0), "c4 g:16 c g"),
        ((1, 1, 2, 0), "c4:16 \\repeat tremolo 4 { g16 c } g4"),
        ((1, 0, 2, 0), "c4:16 g c:16 g"),
        ((0, 0, 0, 1), "c4 g c g:16"),
    ],
)
def test_half_a_tremolo_pair_is_a_note_with_a_tremolo_of_its_own(halves, written):
    pitches = [Pitch(0, 0, 4), Pitch(4, 0, 4)] * 2
    notes = [
        partwise.Sounding(Fraction(1, 4), (pitch,), strokes=2 if half else 0, tremolo_pair=half)
        for pitch, half in zip(pitches, halves, strict=True)
    ]
    text = _lilypond(*notes)
    assert written in text
    assert not parse(text).diagnostics


def test_a_tremolo_pair_across_a_bar_line_is_two_tremolos():
    halves = [
        partwise.Sounding(Fraction(1), (Pitch(step, 0, 4),), strokes=2, tremolo_pair=half)
        for step, half in ((0, 1), (4, 2))
    ]
    part = partwise.Part(bars=[partwise.Bar(voices={"1": [half]}) for half in halves])
    text = write_score(read_musicxml(partwise.to_musicxml([part], {})))
    assert "c1:16 |" in text
    assert "g:16 |" in text
    assert not parse(text).diagnostics


def test_a_slur_from_a_grace_note_to_the_next_note_is_the_grace_notes_own():
    pitch = (Pitch(0, 0, 4),)
    grace = partwise.Sounding(
        Fraction(0), pitch, shown=Duration(3), grace=True, grace_slash=True, slur_starts=1
    )
    main = partwise.Sounding(Fraction(1), pitch, slur_stops=1)
    text = _lilypond(grace, main)
    assert "\\acciaccatura" in text and "(" not in text


def test_the_silence_a_second_voice_has_inside_a_tuplet_shows_no_figure():
    """The voice stops after a triplet's first note: over the skips after it stands no 3."""
    from dataclasses import replace

    from euterpes.core.importers import write_score

    third = partwise.Sounding(
        Fraction(1, 6), (Pitch(0, 0, 4),), tuplet=(3, 2), tuplet_start=True, tuplet_stop=True
    )
    whole = partwise.Sounding(Fraction(1), (Pitch(4, 0, 5),))
    quarter = partwise.Sounding(Fraction(1, 4), (Pitch(0, 0, 4),))
    silent = partwise.Sounding(Fraction(7, 12), hidden=True)
    bar = partwise.Bar(voices={"1": [whole], "2": [third, silent, quarter]}, time=(4, 4, ""))
    score = _one_bar_of(bar)
    staff = score.staves[0]
    voices = tuple(
        replace(voice, events=tuple(event for event in voice.events if event.notes))
        for voice in staff.voices
    )
    score = replace(score, staves=(replace(staff, voices=voices),), blank_gaps=True)
    text = write_score(score)
    hidden = "\\once \\omit TupletNumber \\once \\omit TupletBracket \\tuplet 3/2 { s"
    assert "\\tuplet 3/2 { c" in text and text.count("\\tuplet 3/2 { s") == text.count(hidden) == 1


def test_a_grace_note_among_a_tuplets_notes_does_not_break_it():
    first, second, third = _triplet(True)
    grace = partwise.Sounding(
        Fraction(0), (Pitch(1, 0, 4),), shown=Duration(3), grace=True, tuplet=(3, 2)
    )
    rest = partwise.Sounding(Fraction(3, 4), hidden=True)
    assert _lilypond(first, grace, second, third, rest).count("\\tuplet") == 1


def test_a_grace_note_that_begins_a_longer_slur_too_keeps_both_slurs():
    # LilyPond draws no slur of \acciaccatura's own when another begins at its grace note.
    pitch = (Pitch(0, 0, 4),)
    text = _lilypond(
        partwise.Sounding(Fraction(0), pitch, shown=Duration(3), grace=True, slur_starts=2),
        partwise.Sounding(Fraction(1, 2), pitch, slur_stops=1),
        partwise.Sounding(Fraction(1, 2), pitch, slur_stops=1),
    )
    assert "\\grace c8(\\(" in text
    assert text.count("\\)") == 1 and text.count("(") == 2


def test_a_clef_that_changes_under_a_held_note_is_written_by_the_other_voice():
    r"""``\clef`` after the held note would only take effect at the note's end."""
    pitch, quarter = (Pitch(0, 0, 4),), Fraction(1, 4)
    low = [partwise.Sounding(quarter, pitch) for _ in range(4)]
    low[2] = partwise.Sounding(quarter, pitch, clef=Clef.BASS)
    bar = partwise.Bar(voices={"1": [partwise.Sounding(Fraction(1), pitch)], "2": low})
    text = write_score(read_musicxml(partwise.to_musicxml([partwise.Part(bars=[bar])], {})))
    (staff,) = parse(text).score.staves
    assert [(change.position, change.clef) for change in staff.clefs] == [
        (Fraction(0), Clef.TREBLE),
        (Fraction(1, 2), Clef.BASS),
    ]


def test_a_hidden_rest_is_a_skip_and_a_printed_one_a_rest():
    """The page shows nothing there, whatever the voice, so nothing is to be printed."""
    note = partwise.Sounding(Fraction(1, 4), (Pitch(0, 0, 4),))
    hidden = partwise.Sounding(Fraction(1, 4), hidden=True, words=(("wait", False),))
    text = _lilypond(note, hidden, partwise.Sounding(Fraction(1, 2)))
    assert 'c4 s^"wait" r2' in text


def test_a_silence_with_nothing_written_is_left_blank():
    whole = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
    bars = [partwise.Bar(voices={"1": [whole]}, time=(4, 4, "")), partwise.Bar(voices={"1": []})]
    bars.append(partwise.Bar(voices={"1": [whole]}))
    data = partwise.to_musicxml([partwise.Part(bars=bars)], {})
    text = write_score(read_musicxml(data))
    assert "c1 |" in text and " s |" in text and " r" not in text


@pytest.mark.parametrize("per_minute", [0, 96])
def test_the_words_of_a_tempo_are_one_with_a_metronome_mark_or_without(per_minute):
    bar = partwise.Bar({"1": [partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))]})
    bar.tempo = partwise.Tempo(Fraction(1, 4), per_minute, "Vivace")
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {})
    (mark,) = read_musicxml(data).tempos
    assert (mark.text, mark.per_minute or 0) == ("Vivace", per_minute)


def test_slurs_and_ties_are_written_with_the_side_of_their_notes_they_are_on():
    chord = (Pitch(0, 0, 4), Pitch(4, 0, 4))
    first = partwise.Sounding(
        Fraction(1), chord, ties=(True, True), tie_sides=(-1, 0), slur_starts=1, slur_side=1
    )
    last = partwise.Sounding(Fraction(1), chord, slur_stops=1)
    part = partwise.Part(bars=[partwise.Bar(voices={"1": [first]}), partwise.Bar({"1": [last]})])
    root = ElementTree.fromstring(partwise.to_musicxml([part], {}))
    said = [(each.tag, each.get("placement")) for each in root.iter() if each.tag in _CURVES]
    assert said == [("tied", "below"), ("slur", "above"), ("tied", None), ("slur", None)]
    first.tie_sides, first.slur_side = (), 0
    root = ElementTree.fromstring(partwise.to_musicxml([part], {}))
    assert not [each for each in root.iter() if each.tag in _CURVES and each.get("placement")]


_CURVES = ("slur", "tied")

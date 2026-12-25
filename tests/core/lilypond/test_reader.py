"""Reading LilyPond: pitches, durations, voices, staves and the commands real scores use."""

from fractions import Fraction

from hypothesis import example, given, settings
from hypothesis import strategies as st

from euterpes.core.lilypond import Severity, parse, tokenize
from euterpes.core.model import EventKind


def _notes(text, staff=0):
    score = parse(text).score
    found = []
    for voice in score.staves[staff].voices:
        found += [(e.onset, "+".join(n.pitch.name() for n in e.notes)) for e in voice.events]
    return [names for _onset, names in sorted(found) if names]


def _problems(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


def test_relative_pitches_stay_within_a_fourth_and_marks_move_octaves():
    assert _notes(r"\relative c' { c4 e g c | b, d' }") == ["C4", "E4", "G4", "C5", "B3", "D5"]


def test_a_chord_is_measured_note_by_note_and_the_next_note_from_its_first():
    assert _notes(r"\relative c' { <c e g>4 f }") == ["C4+E4+G4", "F4"]


def test_absolute_and_fixed_pitches():
    assert _notes(r"{ c4 c' c'' c, }") == ["C3", "C4", "C5", "C2"]
    assert _notes(r"\fixed c' { c4 e' g, }") == ["C4", "E5", "G3"]


def test_a_note_inherits_the_duration_before_it():
    score = parse(r"{ c'8 d' e'4 f' }").score
    assert [e.length for e in score.events()] == [Fraction(1, 8)] * 2 + [Fraction(1, 4)] * 2


def test_tuplets_ties_and_grace_notes():
    score = parse(r"{ \tuplet 3/2 { c'8 d' e' } f'4~ f'4 \grace g'16 a'2 }").score
    events = list(score.events())
    assert [e.length for e in events[:3]] == [Fraction(1, 12)] * 3
    assert events[3].notes[0].tie
    grace = next(e for e in events if e.grace)
    assert grace.length == 0


def test_two_voices_on_one_staff_and_a_piano_staff():
    text = r"""\new PianoStaff <<
      \new Staff = "up" << { c''2 } \\ { e'2 } >>
      \new Staff = "down" { \clef bass c2 }
    >>"""
    score = parse(text).score
    assert [staff.name for staff in score.staves] == ["up", "down"]
    assert len(score.staves[0].voices) == 2
    assert len(score.groups) == 1


def test_repeats_with_alternatives_are_played_in_order():
    text = r"\relative c' { \repeat volta 2 { c4 d e f } \alternative { { g1 } { a1 } } }"
    score = parse(text).score
    # the body and the first ending, the body again, then the second ending
    assert [(s.start, s.end) for s in score.play_order] == [(0, 2), (0, 1), (2, 3)]
    assert [volta.label for volta in score.voltas] == ["1.", "2."]


def test_include_english_switches_the_note_names():
    text = r"""\include "english.ly" \relative c'' { bf4 cs ef }"""
    assert _notes(text) == ["Bb4", "C#5", "Eb5"]
    assert _problems(r'\language "deutsch" { b4 h }') == []
    assert _notes(r'\language "deutsch" { b4 h }') == ["Bb3", "B3"]


def test_settings_with_hyphenated_properties_are_kept_without_problems():
    text = r"{ \override Score.RehearsalMark.break-visibility = #begin-of-line-invisible c'4 }"
    assert _problems(text) == []
    assert _problems(r"{ \accidentalStyle modern-cautionary c'4 }") == []


def test_parallel_music_deals_bars_in_turn_to_each_variable():
    text = r"""\parallelMusic #'(upper lower) {
      c''4 d'' e'' f'' | c4 d e f |
      g''1 | g1 |
    }
    \new PianoStaff << \new Staff \upper \new Staff \lower >>"""
    assert _problems(text) == []
    assert _notes(text, 0) == ["C5", "D5", "E5", "F5", "G5"]
    assert _notes(text, 1) == ["C3", "D3", "E3", "F3", "G3"]


def test_a_variable_of_marks_is_attached_to_a_note():
    text = r"""ped = _\markup { Ped. }
    quick = -.
    { c'4\ped d'\quick }"""
    assert _problems(text) == []
    assert list(parse(text).score.events())[1].articulations == ("staccato",)


def test_a_staff_change_holds_for_the_voice_even_from_a_shortcut_in_braces():
    text = r"""cl = { \change Staff = "lower" }
    \new PianoStaff <<
      \new Staff = "upper" { c''4 \cl c4 c4 d4 }
      \new Staff = "lower" { \clef bass s1 }
    >>"""
    assert _problems(text) == []
    assert _notes(text, 0) == ["C5"]
    assert _notes(text, 1) == ["C3", "C3", "D3"]


def test_a_stem_direction_holds_for_the_voice_across_a_staff_change():
    text = r"""\new PianoStaff <<
      \new Staff = "upper" { \stemDown c''4 \change Staff = "lower" c4 c4
        \change Staff = "upper" d''4 }
      \new Staff = "lower" { \clef bass \stemUp s2 e4 s4 }
    >>"""
    assert _problems(text) == []
    stems = {
        event.notes[0].pitch.name(): event.stem
        for event in parse(text).score.events()
        if event.notes
    }
    assert stems == {"C5": -1, "C3": -1, "D5": -1, "E3": 1}


def test_a_skip_multiplied_by_zero_takes_no_time():
    score = parse(r"{ c'4 s1*0 d'4 }").score
    assert [e.onset for e in score.events() if e.kind is EventKind.NOTE] == [0, Fraction(1, 4)]


def test_a_duration_longer_than_any_piece_is_cut_short_and_reported():
    for text, most, length in (
        (r"{ R1*30000 }", 20_000, 20_000),
        (r"{ c'\breve*30000 }", 10_000, 20_000),
        (r"{ s4*" + "9" * 5000 + " }", 20_000, 5000),
    ):
        said = f"This duration is too long to read; its multiplier is read as {most}"
        assert _problems(text) == [said]
        assert sum(event.length for event in parse(text).score.events()) == length
    assert _problems(r"{ R1*20000 }") == []


def test_music_nested_past_what_can_be_followed_is_reported_not_raised():
    def name(number):
        return "v" + "".join(chr(ord("a") + int(digit)) for digit in str(number))

    chain = f"{name(0)} = {{ c4 }}\n" + "".join(
        f"{name(number)} = {{ \\{name(number - 1)} }}\n" for number in range(1, 1500)
    )
    for text in (
        "{ " * 3000 + "c4" + " }" * 3000,
        "<< " * 3000,
        r"\relative " * 3000 + "c' { c }",
        r"\book { " * 3000,
        "{ c4 }" + r" \addlyrics { a }" * 3000,
        chain + "\\" + name(1499),  # nested through variables, not braces
    ):
        assert "The music is nested too deeply to be read" in _problems(text)
    kept = parse("{ c'4 } " + "{ " * 3000).score
    assert [event.notes[0].pitch.name() for event in kept.events()] == ["C4"]


def test_an_octave_check_resets_the_relative_reference():
    assert _notes(r"\relative c' { c4 \octaveCheck c'' d }") == ["C4", "D5"]


def test_each_note_remembers_where_its_pitch_is_written():
    text = r"{ cis''4 }"
    note = next(parse(text).score.events()).notes[0]
    assert text[note.span.start : note.span.end] == "cis''"


@settings(max_examples=150, deadline=None)
@given(st.text(alphabet=st.sampled_from(list("cdefgab',.~<>{}[]()|\\#\"=-^_ 0123456789rRsq"))))
@example("a\\=")
@example("a\\=1")
def test_reading_never_raises_and_tokens_give_back_the_text(text):
    assert "".join(token.text for token in tokenize(text)) == text
    parse(text)  # never raises, whatever the text


def test_a_hairpin_ends_at_the_stop_on_a_later_note_and_a_stray_stop_is_dropped():
    def ends(text):
        return [(e.hairpin_start, e.hairpin_end) for e in parse(text).score.events()]

    assert ends(r"{ c'4\< d' e'\! f' }") == [("cresc", False), ("", False), ("", True), ("", False)]
    assert ends(r"{ c'4\> \grace d'8\! e'4 }") == [("dim", False), ("", True), ("", False)]
    assert ends(r"{ c'4\! d' }") == [("", False), ("", False)]


def test_a_files_own_name_for_a_mark_wins_over_the_mark_of_that_name():
    text = "sn = \\sustainOn\nsf = \\sustainOff\nsu = \\stemUp\n{ \\su c'4\\sn d'\\sf e'\\sf\\p }"
    events = list(parse(text).score.events())
    assert [(e.dynamic, e.pedal) for e in events] == [
        ("", ("down",)),
        ("", ("up",)),  # the pedal let go, as the file defines it: no sforzando
        ("p", ("up",)),
    ]


def test_the_pedal_names_before_lilypond_2_12_are_pedal_marks():
    events = list(parse(r"{ c'4\sustainDown d'\sustainUp e' }").score.events())
    assert [e.pedal for e in events] == [("down",), ("up",), ()]


def test_a_tag_the_file_removes_takes_its_marks_off_the_page():
    text = r"\removeWithTag #'midi { e'4-\tag #'midi \p g'4-\tag #'print \f }"
    assert [e.dynamic for e in parse(text).score.events()] == ["", "f"]


def test_the_violin_8_clef_is_a_treble_clef_an_octave_down():
    document = parse(r'{ \clef "violin_8" c4 }')
    assert not [d for d in document.diagnostics if d.severity.value != "info"]
    assert document.score.staves[0].clefs[0].clef.value == "treble_8"


def test_words_kept_in_a_string_variable_are_words_wherever_it_is_named():
    text = (
        'ret = "retenir"\nphr = "Sorte de Valse"\nvalse = \\markup { \\upright \\phr }\n'
        r"{ c'4-\ret d'^\valse e'^\markup { \italic \phr } }"
    )
    events = list(parse(text).score.events())
    assert [[m.text for m in e.texts] for e in events] == [
        ["retenir"],
        ["Sorte de Valse"],
        ["Sorte de Valse"],
    ]

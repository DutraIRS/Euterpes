r"""Music functions a file writes in LilyPond code, commands given in part, parts and turns.

Each file plays in LilyPond 2.26 what the plain one beside it does.
"""

from itertools import pairwise

import pytest

from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.parser import MAX_WRITTEN_OUT


def heads(text):
    """The notes: where each begins, how long it is, its number and the voice it is in."""
    return sorted(
        (event.onset, event.length, note.pitch.midi, number)
        for staff in parse(text).score.staves
        for number, voice in enumerate(staff.voices)
        for event in voice.events
        for note in event.notes
    )


def function(names, kinds, code, title="f"):
    return f"{title} = #(define-music-function ({names}) ({kinds}) #{{ {code} #}})\n"


@pytest.mark.parametrize(
    ("written", "plain"),
    [
        (
            function("parser location music", "ly:music?", r"\times 2/3 $music", "trip")
            + r"{ \trip { c'4 d' e' } \trip { c'8 d'4 } }",
            r"{ \times 2/3 { c'4 d' e' } \times 2/3 { c'8 d'4 } }",
        ),
        (
            function("m", "ly:music?", r"\tuplet 3/2 { #m }", "trip")
            + r"\relative c' { \trip { c4 d e } g4 }",
            r"\relative c' { \tuplet 3/2 { c4 d e } g4 }",
        ),
        (
            function("a b", "ly:music? ly:music?", r"<< $a \\ $b >>", "both")
            + r"{ \both { c''4 d'' } { c'2 } e'2 }",
            r"{ << { c''4 d'' } \\ { c'2 } >> e'2 }",
        ),
        (
            function("n m", "integer? ly:music?", r"\repeat unfold $n { $m } g'4", "rep")
            + r"{ \rep #3 { c'8 d' } \rep 2 e'4 }",
            r"{ c'8 d' c' d' c' d' g'4 e' e' g' }",
        ),
        (
            function("p m", "ly:pitch? ly:music?", r"\transpose c $p { $m }", "tr")
            + r"{ \tr d' { c'4 d' } e'2 }",
            r"{ d''4 e'' e'2 }",
        ),
        (
            function("name m", "string? ly:music?", r"\new Staff = $name { \clef bass $m }", "part")
            + r"<< \part a { c4 d } \part b { e4 f } >>",
            r"<< \new Staff { c4 d } \new Staff { e4 f } >>",
        ),
        (
            function("", "", "c'8 d' e' d'", "fig") + r"{ \fig \fig }",
            "{ c'8 d' e' d' c' d' e' d' }",
        ),
        (
            function("m", "ly:music?", r"\times 2/3 { $m }", "one")
            + function("m", "ly:music?", r"\one { $m } \one { $m }", "two")
            + r"{ \two { c'8 d' e' } \two \one { f'8 g' a' } }",
            r"trip = \times 2/3 { \times 2/3 { f'8 g' a' } }"
            r"{ \times 2/3 { c'8 d' e' } \times 2/3 { c'8 d' e' } \trip \trip }",
        ),
        (
            function("m n", "ly:music? ly:music?", "$n", "second")
            + r"{ \second { c'8 d' } { e'4 f' } g'2 }",
            "{ e'4 f' g'2 }",
        ),
        (
            function("m", "ly:music?", r'"what it does" { $m }', "same").replace(
                r'#{ "what it does"', '"what it does" #{'
            )
            + r"{ \same c'4 }",
            "{ c'4 }",
        ),
    ],
)
def test_a_call_reads_as_what_it_stands_for(written, plain):
    assert heads(written) == heads(plain)
    assert not parse(written).diagnostics


@pytest.mark.parametrize(
    ("code", "call"),
    [
        (r"\once \override Beam #'positions = #$a", r"\put #'(1 . 2.5)"),
        (r"\once \override Beam.positions = $a", r"\put #'(1 . 2.5)"),
    ],
)
def test_a_value_given_to_a_function_is_put_in_its_settings(code, call):
    text = function("a", "pair?", code, "put") + "{ " + call + " c'8[ d'] }"
    first, *_rest = parse(text).score.events()
    assert first.places == (("Beam.positions", (1.0, 2.5)),)


@pytest.mark.parametrize("pair", ["(cons $a $b)", "(cons a b)"])
def test_a_pair_is_made_of_the_numbers_given(pair):
    code = r"\once \override Beam #'positions = #" + pair
    text = function("parser location a b", "number? number?", code, "put")
    first, *_rest = parse(text + r"{ \put #1 #-2.5 c'8[ d'] }").score.events()
    assert first.places == (("Beam.positions", (1.0, -2.5)),)


def test_a_function_in_scheme_is_kept_and_the_music_it_is_given_goes_on():
    text = "f = #(define-music-function (m) (ly:music?) (make-music 'EventChord))\n"
    document = parse(text + r"{ \f { c'4 d' } }")
    assert len(list(document.score.events())) == 2
    assert [each.severity for each in document.diagnostics] == [Severity.INFO]


@pytest.mark.parametrize(
    ("names", "kinds", "gives", "call"),
    [
        ("offset whiteout", "number? boolean?", "#{ #}", r"\f 5 ##f \tuplet 3/2 { c'8 d' e' }"),
        ("parser location offset", "number?", "#{ #}", r"\f -2.5 \tuplet 3/2 { c'8 d' e' }"),
        ("shown m", "boolean? ly:music?", "m", r"\f ##t \tuplet 3/2 { c'8 d' e' }"),
        ("barre place str m", "string? ly:music?", "m", r"""\f #"IX" \tuplet 3/2 { c'8 d' e' }"""),
        ("m n", "ly:music? number?", "m", r"\f \tuplet 3/2 { c'8 d' e' } 3"),
    ],
)
def test_a_function_in_scheme_takes_what_its_definition_says_and_its_music_stays(
    names, kinds, gives, call
):
    text = f"f = #(define-music-function ({names}) ({kinds}) (define pos 1) {gives})\n"
    text += f"{{ {call} g'4 }}"
    assert heads(text) == heads(r"{ \tuplet 3/2 { c'8 d' e' } g'4 }")
    assert {each.severity for each in parse(text).diagnostics} == {Severity.INFO}


def test_a_function_with_something_that_may_be_left_out_is_read_as_one_that_says_nothing():
    text = "f = #(define-music-function (n m) ((number? 1) ly:music?) m)\n"
    document = parse(text + r"{ \f { c'4 d' } }")
    assert len(list(document.score.events())) == 2
    assert [each.severity for each in document.diagnostics] == [Severity.INFO]


def test_code_in_scheme_in_the_code_of_a_function_ends_before_it_does():
    code = r"\once \override TextSpanner.bound-details = #`((left (text . ,#{ \markup x #}))) $m"
    text = function("m", "ly:music?", code) + r"{ \f { c'4 d' } e'4 }"
    assert heads(text) == heads("{ c'4 d' e'4 }")
    assert {each.severity for each in parse(text).diagnostics} == {Severity.INFO}


def test_a_function_of_several_notes_is_one_piece_of_music():
    text = function("", "", "c'8 d'", "fig") + r"{ \repeat unfold 2 \fig g'2 }"
    assert heads(text) == heads("{ c'8 d' c' d' g'2 }")
    first, *_rest = parse(text).score.events()
    assert text[first.span.start : first.span.end] == "c'8"


def test_a_function_whose_names_and_kinds_do_not_agree_is_kept():
    text = function("m n", "ly:music?", "$m") + r"{ \f { c'4 d' } }"
    assert len(heads(text)) == 2


def test_what_is_not_understood_in_a_call_is_said_once():
    text = function("m", "ly:music?", r"\times 2/3 { $m }", "trip")
    (said,) = parse(text + r"{ \trip { c'4 \thingummy d' e' } }").diagnostics
    assert dict(said.arguments)["name"] == "thingummy"


def test_a_name_given_something_else_is_a_function_no_more():
    text = function("m", "ly:music?", "$m $m", "x") + "x = { e'4 }\n{ \\x }"
    assert len(heads(text)) == 1


def test_functions_that_call_themselves_or_one_another_come_to_an_end():
    text = function("m", "ly:music?", r"\one $m c'4", "one")
    assert len(heads(text + r"{ d'4 \one e'4 }")) >= 1
    letters = "abcdefghijklmnopqrstuvwxyz"
    chain = function("m", "ly:music?", "$m $m", "xa")
    for before, after in pairwise(letters):
        chain += function("m", "ly:music?", rf"\x{before} {{ $m $m }}", "x" + after)
    assert 1 <= len(heads(chain + r"{ g'4 \xz c'4 }")) <= MAX_WRITTEN_OUT
    # What is written out counts also when the function it is given to leaves it out.
    drop = function("m n", "ly:music? ly:music?", "$n", "drop")
    said = parse(chain + drop + r"{ \drop \xz c'4 d'4 \xa e'4 }").diagnostics
    assert "xa" in {dict(each.arguments).get("what") for each in said}


def test_a_note_in_a_call_is_changed_where_it_is_written():
    text = function("m", "ly:music?", r"\times 2/3 { $m }", "trip") + r"{ \trip { c'4 d' e' } }"
    events = list(parse(text).score.events())
    assert [text[event.span.start : event.span.end] for event in events] == ["c'4", "d'", "e'"]


@pytest.mark.parametrize(
    ("written", "plain"),
    [
        (
            "trip = \\tuplet 3/2 \\etc\n" + r"{ \trip { c'4 d' e' } f'2 }",
            r"{ \tuplet 3/2 { c'4 d' e' } f'2 }",
        ),
        (
            "up = \\transpose c d' \\etc\nlow = { e'4 f' }\n" + r"{ \up { c'4 d' } \low }",
            "{ d''4 e'' e'4 f' }",
        ),
        (
            "low = \\relative c' { e4 f }\nup = \\transpose c d' \\etc\n"
            r"{ \up { c'4 d' } \low }",
            "{ d''4 e'' e'4 f' }",
        ),
        (
            'part = \\new Staff \\with { x = "y" } \\etc\n'
            + r"<< \part { c'4 d' } \part \relative c' { e4 f } >>",
            r"<< \new Staff { c'4 d' } \new Staff { e'4 f' } >>",
        ),
    ],
)
def test_a_command_given_in_part_is_gone_on_with(written, plain):
    assert heads(written) == heads(plain)
    assert not parse(written).diagnostics


@pytest.mark.parametrize(
    "command",
    ["partcombine", "partCombine", "partCombineUp", "partCombine #'(2 . 20)"],
)
def test_two_parts_sound_together(command):
    text = rf"\new Staff {{ \{command} {{ e'4 f' }} {{ c'4 d' }} g'2 }}"
    notes = [each[:3] for each in heads(text)]
    assert notes == [each[:3] for each in heads(r"{ << { e'4 f' } \\ { c'4 d' } >> g'2 }")]
    (said,) = parse(text).diagnostics
    assert dict(said.arguments)["what"] == "\\" + command.split()[0]


@pytest.mark.parametrize("names", ["one,two", "#'(one two)"])
def test_bars_dealt_in_turn_go_to_the_names_given(names):
    text = rf"\parallelMusic {names} {{ c'4 d' e' f' | g1 | g'1 | b1 | }}"
    text += "\n" + r"<< \new Staff \one \new Staff \two >>"
    assert heads(text) == heads(r"<< \new Staff { c'4 d' e' f' g'1 } \new Staff { g1 b } >>")


def test_names_with_hyphens_and_figures_take_their_bars():
    text = r"\parallelMusic #'(voice-a voiceB) { c'1 | g1 | }" + "\n" + r"{ \voice-a \voiceB }"
    assert heads(text) == heads("{ c'1 g1 }")

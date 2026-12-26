"""Lyrics: read from \\addlyrics and \\lyricsto, sung on the notes LilyPond would give them."""

import pytest

from euterpes.core.engraving import LayoutOptions, Text, layout_score
from euterpes.core.lilypond import parse


def _sung(text):
    return [
        (e.notes[0].pitch.name(), [(s.text, s.hyphen, s.extender) for s in e.lyrics])
        for e in parse(text).score.events()
        if e.notes
    ]


def test_addlyrics_sings_on_the_music_before_it_and_a_slur_holds_one_syllable():
    sung = _sung(
        r"\relative c' { c4 d e( f) | g2 g } \addlyrics { Twin -- kle __ twin -- kle star }"
    )
    assert sung == [
        ("C4", [("Twin", True, False)]),
        ("D4", [("kle", False, True)]),
        ("E4", [("twin", True, False)]),
        ("F4", []),  # under the slur: the syllable before goes on
        ("G4", [("kle", False, False)]),
        ("G4", [("star", False, False)]),
    ]


def _by_note(text):
    return [(name, *(s[0] for s in lyrics)) for name, lyrics in _sung(text)]


@pytest.mark.parametrize("off", [r"\autoBeamOff", r"\set autoBeaming = ##f"])
def test_a_beam_written_by_hand_holds_one_syllable_with_automatic_beams_off(off):
    notes = r" c8[ d] \grace { e16[ f] } e4 } \addlyrics { Twin kle star }"
    music = r"\relative c' { " + off + notes
    assert _by_note(music) == [("C4", "Twin"), ("D4",), ("E4",), ("F4",), ("E4", "kle")]


def test_every_note_of_a_beam_written_by_hand_sings_with_automatic_beams_on():
    music = r"\relative c' { c8[ d] e4 } \addlyrics { Twin kle star }"
    assert _by_note(music) == [("C4", "Twin"), ("D4", "kle"), ("E4", "star")]


def test_melisma_holds_a_syllable_until_the_note_of_its_end():
    music = r"\relative c' { c4\melisma d e\melismaEnd f } \addlyrics { Ah men }"
    assert _by_note(music) == [("C4", "Ah"), ("D4",), ("E4",), ("F4", "men")]


def test_an_underscore_in_a_syllable_is_a_space():
    assert _by_note(r"{ c'4 d' } \addlyrics { mid_the _star }") == [
        ("C4", "mid the"),
        ("D4", "star"),
    ]


def test_lyrics_with_lengths_of_their_own_stand_at_their_times():
    music = r"""<< \new Staff { c'4 d'8.( e'16) f'2 }
      \new Lyrics \lyricmode { \skip 4 do8. -- re16 nous.2 } >>"""
    assert _by_note(music) == [("C4",), ("D4", "do"), ("E4", "re"), ("F4", "nous.")]


def test_a_length_apart_from_its_syllable_belongs_to_it():
    music = r"<< { c'2 d'4 e' } \new Lyrics \lyricmode { qu'à 2 un4 deux } >>"
    assert _by_note(music) == [("C4", "qu'à"), ("D4", "un"), ("E4", "deux")]


def test_rests_tied_notes_and_skips_take_no_syllable():
    sung = _sung(r"{ c'4 r d'~ d' e' f' } \addlyrics { one two _ four }")
    assert [words for _name, words in sung] == [
        [("one", False, False)],
        [("two", False, False)],
        [],  # tied over
        [],  # skipped with _
        [("four", False, False)],
    ]


def test_lyricsto_finds_its_voice_by_name_and_reads_a_variable():
    text = r"""
words = \lyricmode { Ὅ -- σον ζῇς, }
\score { \new Staff << \new Voice = "tune" \relative c'' { a8 e'4 e4. }
  \new Lyrics \lyricsto "tune" { \words } >> }"""
    sung = _sung(text)
    assert [words[0][0] for _name, words in sung] == ["Ὅ", "σον", "ζῇς,"]
    assert not parse(text).diagnostics


def test_lyrics_kept_in_braces_with_a_setting_before_them_are_lyrics():
    notes = r"tune = \relative c' { c2 d4 e }" + "\n"
    score = r"\score { << \new Staff \tune \new Lyrics \words >> }"
    braced = r'words = { \set stanza = "1. " \lyricmode { Wie2 ein4 stol4 } }' + "\n"
    plain = r"words = \lyricmode { Wie2 ein4 stol4 }" + "\n"
    assert _by_note(notes + braced + score) == [("C4", "Wie"), ("D4", "ein"), ("E4", "stol")]
    assert _sung(notes + braced + score) == _sung(notes + plain + score)
    said = [d.text() for d in parse(notes + braced + score).diagnostics]
    assert said == ["Kept as written but not shown: set"]


@pytest.mark.parametrize("spelling", ['"tenuto"', "'tenuto"])
def test_an_articulation_made_in_scheme_is_that_articulation(spelling):
    made = f"ten = #(let ((m (make-articulation {spelling}))) m)\n"
    plain = f"plain = #(make-articulation {spelling})\n"
    events = list(parse(made + plain + r"{ c'4\ten d' e'\plain }").score.events())
    assert [event.articulations for event in events] == [("tenuto",), (), ("tenuto",)]
    assert not parse(made + plain + r"{ c'4\ten d' e'\plain }").diagnostics


def test_two_verses_stack_and_a_duration_after_a_syllable_is_not_sung():
    text = r"{ c'4 d' } \addlyrics { one4 two } \addlyrics { un deux }"
    sung = _sung(text)
    assert [[(s[0]) for s in words] for _name, words in sung] == [["one", "un"], ["two", "deux"]]
    score = parse(text).score
    assert [line.verse for line in score.lyrics] == [0, 1]


def test_lyrics_for_a_voice_that_is_not_there_are_reported():
    document = parse(r"""<< { c'4 } \new Lyrics \lyricsto "nowhere" { la } >>""")
    assert any("nowhere" in d.text() for d in document.diagnostics)


def test_the_engraver_sets_each_syllable_under_its_note_with_hyphens_between():
    score = parse(r"\relative c' { c4 d e f } \addlyrics { la -- la la }").score
    layout = layout_score(score, LayoutOptions(width=80, title=False))
    items = layout.systems[0].items
    words = [item for item in items if isinstance(item, Text)]
    assert [word.text for word in words] == ["la", "la", "la"]
    staff_top = layout.systems[0].staff_tops[0]
    assert all(word.y > staff_top + 4 for word in words)  # under the staff
    heads = sorted(
        (box.left + box.right) / 2 for box, event_id, _note in layout.targets if event_id < 3
    )
    assert [round(word.x, 3) for word in words] == [round(x, 3) for x in heads]


# Editing ---------------------------------------------------------------------------------

from euterpes.core.lilypond.lyric_edits import set_syllable  # noqa: E402


def _edit_syllable(text, index, word, hyphen=False):
    document = parse(text)
    notes = [e for e in document.score.events() if e.notes]
    return set_syllable(document, notes[index].id, word, hyphen).apply(text)


def test_a_syllable_is_changed_in_its_line():
    text = r"{ c'4 d' e' } \addlyrics { one two three }"
    assert _edit_syllable(text, 1, "deux") == r"{ c'4 d' e' } \addlyrics { one deux three }"


def test_a_voice_without_lyrics_gets_a_line_with_skips_before_the_note():
    text = r"\relative c' { c4 d e( f) g }"
    edited = _edit_syllable(text, 2, "la", hyphen=True)
    assert edited == r"\relative c' { c4 d e( f) g } \addlyrics { _ _ la -- }"
    sung = _sung(edited)
    assert sung[2][1] == [("la", True, False)]


@pytest.mark.parametrize(
    ("text", "index", "word", "expected"),
    [
        (
            r"""{ c'4 d' e' f' } \addlyrics { \set stanza = "1." one two three four }""",
            1,
            "too",
            r"""{ c'4 d' e' f' } \addlyrics { \set stanza = "1." one too three four }""",
        ),
        (
            "{ c'4 d' e' f' }\n\\addlyrics {\n  one two % first half\n  three four\n}\n",
            0,
            "won",
            "{ c'4 d' e' f' }\n\\addlyrics {\n  won two % first half\n  three four\n}\n",
        ),
        (
            r"{ c'4 d' } \addlyrics { one two three four }",
            0,
            "won",
            r"{ c'4 d' } \addlyrics { won two three four }",
        ),
        (
            r"{ c'4 d' e' f' } \addlyrics { one \skip 1 three four }",
            1,
            "two",
            r"{ c'4 d' e' f' } \addlyrics { one two three four }",
        ),
        (
            r"{ c'4 d' e' } \addlyrics { one4 two2 three }",
            1,
            "deux",
            r"{ c'4 d' e' } \addlyrics { one4 deux2 three }",
        ),
        (
            "{ c'4 d' e' f' } \\addlyrics { one % two\n}",
            2,
            "three",
            "{ c'4 d' e' f' } \\addlyrics { one _ three % two\n}",
        ),
        (
            r"{ c'4 d' e' } \addlyrics { one two __ _ }",
            1,
            "deux",
            r"{ c'4 d' e' } \addlyrics { one deux __ _ }",
        ),
        (
            r"{ c'4 d' e' } \addlyrics { one -- two three }",
            0,
            "won",
            r"{ c'4 d' e' } \addlyrics { won two three }",
        ),
        (
            r"{ c'4 d' e' } \addlyrics { one two three }",
            1,
            "",
            r"{ c'4 d' e' } \addlyrics { one _ three }",
        ),
        (
            r"{ c'4 d' e' } \addlyrics { one two -- three }",
            2,
            "",
            r"{ c'4 d' e' } \addlyrics { one two -- }",
        ),
        (
            r"""words = \lyricmode { \set stanza = "2." la la % la
 la la }
\new Staff << \new Voice = "a" { c'4 d' e' f' } \new Lyrics \lyricsto "a" \words >>""",
            3,
            "lo",
            r"""words = \lyricmode { \set stanza = "2." la la % la
 la lo }
\new Staff << \new Voice = "a" { c'4 d' e' f' } \new Lyrics \lyricsto "a" \words >>""",
        ),
    ],
)
def test_changing_one_syllable_leaves_the_rest_of_the_lyrics_as_written(
    text, index, word, expected
):
    assert _edit_syllable(text, index, word) == expected


def test_a_hyphen_is_added_after_a_syllable_without_touching_what_follows():
    text = "{ c'4 d' }\n\\addlyrics { hel % first\n lo }"
    edited = _edit_syllable(text, 0, "hel", hyphen=True)
    assert edited == "{ c'4 d' }\n\\addlyrics { hel -- % first\n lo }"


def test_a_note_under_a_slur_cannot_take_its_own_syllable():
    import pytest

    from euterpes.core.lilypond.note_edits import EditError

    with pytest.raises(EditError):
        _edit_syllable(r"{ c'4( d') }", 1, "la")


def test_find_singable_note_resolves_slurred_tied_and_rest_events():
    from euterpes.core.lilypond.lyric_edits import find_singable_note

    doc = parse(r"\relative c' { c4 d~ d e( f) | r g }")
    events = list(doc.score.events())
    c4, d4_1, d4_2, e4, f4, rest, g4 = events

    notes, target = find_singable_note(doc, c4.id)
    assert target == c4.id
    assert notes == [c4.id, d4_1.id, e4.id, g4.id]

    # Tied note resolves to first note of tie
    _notes, target = find_singable_note(doc, d4_2.id)
    assert target == d4_1.id

    # Slurred note resolves to first note of slur
    _notes, target = find_singable_note(doc, f4.id)
    assert target == e4.id

    # Rest resolves to closest preceding singable note
    _notes, target = find_singable_note(doc, rest.id)
    assert target == e4.id


def test_a_lyricsto_inside_lyricmode_names_the_voice_and_is_no_syllable():
    r"""``\context Lyrics \lyricmode { \lyricsto "tune" \verse }``: old files write it so."""
    music = r"""verse = \lyricmode { one two }
      << \new Voice = "tune" { c'4 d' } \context Lyrics = "x" %s >>"""
    for lyrics in (
        r'\lyricmode { \lyricsto "tune" \verse }',
        r'\lyricmode { \lyricsto "tune" { one two } }',
    ):
        assert _by_note(music % lyrics) == [("C4", "one"), ("D4", "two")]


def test_marks_made_in_scheme_are_marks_of_a_note():
    """An old file's own ``startTextSpan``: what comes after it on the note is read too."""
    made = "on = #(make-span-event 'TextSpanEvent START)\n" + (
        "off = #(make-span-event 'TextSpanEvent STOP)\n"
    )
    music = r"\relative c' { c4 \on \melisma d \off e \melismaEnd f } \addlyrics { Ah men }"
    assert _by_note(made + music) == [("C4", "Ah"), ("D4",), ("E4",), ("F4", "men")]

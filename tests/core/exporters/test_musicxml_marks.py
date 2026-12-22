"""Through MusicXML and back to LilyPond text: the notes exactly, and the marks around them (D5)."""

from fractions import Fraction

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Event, EventKind, Score
from tests.core.exporters.test_musicxml import CORPUS, corpus_round_trip


def _notes(score: Score) -> list:
    return sorted(
        (
            staff.number,
            event.onset,
            event.length,
            event.grace,
            tuple(sorted((note.pitch.midi, note.tie) for note in event.notes)),
        )
        for staff in score.staves
        for voice in staff.voices
        for event in voice.events
        if event.notes
    )


def _fingerings(event: Event) -> tuple[str, ...]:
    """The fingers at a note: its heads' own, and those written as words, such as ``3-5``."""
    own = [note.finger for note in event.notes if note.finger is not None]
    own += [finger for note in event.notes for finger, _below in note.extra_fingers]
    return tuple(sorted([*map(str, own), *(t.text for t in event.texts if t.fingering)]))


def _marks(score: Score) -> set:
    found = set()
    for staff in score.staves:
        for voice in staff.voices:
            for event in voice.events:
                if event.grace:
                    continue
                mark = (  # MusicXML has one kind of slur: a phrasing slur comes back as one
                    event.slur_starts + event.phrase_starts,
                    event.slur_ends + event.phrase_ends,
                    event.hairpin_start,
                    event.hairpin_end,
                    event.pedal,
                    tuple((s.text, s.verse, s.hyphen, s.extender) for s in event.lyrics),
                    tuple(
                        (" ".join(t.text.split()), t.below)
                        for t in event.texts
                        if t.text.strip() and not t.fingering
                    ),
                    _fingerings(event),
                )
                if any(mark):
                    found.add((staff.number, event.onset, mark))
    return found


def _both_ways(text: str) -> tuple[Score, Score, Score]:
    original = parse(text).score
    through = read_musicxml(write_musicxml(original).encode("utf-8"))
    return original, through, parse(write_score(through)).score


@pytest.mark.parametrize("path", CORPUS, ids=lambda path: path.stem)
def test_every_note_comes_back_through_musicxml_and_through_text(path):
    original, through, back = corpus_round_trip(path)
    assert _notes(original) == _notes(through) == _notes(back.score)


@pytest.mark.parametrize("path", CORPUS, ids=lambda path: path.stem)
def test_the_marks_come_back(path):
    """Slurs, hairpins, pedal, lyrics and words, on spacers too: every mark comes back (D8)."""
    original, through, back = corpus_round_trip(path)
    marks = _marks(original)
    for result in (through, back.score):
        lost = marks - _marks(result)
        assert not lost, sorted(lost)[:5]


def test_lyrics_with_hyphens_extenders_and_two_verses_come_back():
    text = (
        "{ c'4( d') e' f' | g'2 g' }\n"
        '\\addlyrics { Twin -- kle __ star, how }\n\\addlyrics { un deux trois "quatre!" }'
    )
    original, through, back = _both_ways(text)
    assert _marks(original) == _marks(through) == _marks(back)
    assert any(s.extender for e in back.events() for s in e.lyrics)


def test_hairpins_pedal_and_styled_words_come_back():
    text = (
        "{ c'4\\< d' e'\\! f'\\> | g'\\p\\sustainOn a'\\sustainOff\\sustainOn "
        'b\'^\\markup { \\italic "dolce" } c\'\'_"rit."\\sustainOff }'
    )
    original, through, back = _both_ways(text)
    assert _marks(original) == _marks(through) == _marks(back)
    words = [mark for event in back.events() for mark in event.texts]
    assert [(w.text, w.italic, w.below) for w in words] == [
        ("dolce", True, False),
        ("rit.", False, True),
    ]


def test_a_slur_from_one_voice_to_another_is_kept():
    text = "{ c'4( d' << { e' f' } \\\\ { c' d' } >> g'4) a' }"
    original, through, _back = _both_ways(text)
    starts = sum(event.slur_starts for event in through.events())
    assert starts == sum(event.slur_starts for event in original.events()) == 1
    assert sum(event.slur_ends for event in through.events()) == 1


def test_octave_signs_and_trill_spans_come_back():
    text = (
        r"{ c''4\startTrillSpan\ottava #1 d'' e''\stopTrillSpan "
        r"\ottava #0 f'' }"
    )
    original, through, back = _both_ways(text)
    expected = [(e.ottava, e.trill_span) for e in original.events()]
    assert [(e.ottava, e.trill_span) for e in through.events()] == expected
    assert [(e.ottava, e.trill_span) for e in back.events()] == expected
    xml = write_musicxml(original)
    assert '<octave-shift type="down" size="8"' in xml
    assert '<octave-shift type="stop" size="8"' in xml
    assert '<wavy-line type="start"' in xml
    assert '<wavy-line type="stop"' in xml


def test_a_slur_keeps_its_cross_staff_logical_voice():
    text = r"""
    \new PianoStaff <<
      \new Staff = "upper" {
        \change Staff = "lower" c'4(
        \change Staff = "upper" d'2.)
      }
      \new Staff = "lower" { s1 }
    >>
    """
    _original, through, _back = _both_ways(text)
    assert sum(event.slur_starts for event in through.events()) == 1
    assert sum(event.slur_ends for event in through.events()) == 1


def test_every_header_field_and_the_staff_names_come_back():
    text = (
        '\\header { title = "T" subtitle = "S" composer = "C" poet = "P" arranger = "A" '
        'opus = "Op. 1" copyright = "Public domain" dedication = "To you" }\n'
        '<< \\new Staff = "melody" \\with { instrumentName = "Flute" } { c\'1 }\n'
        '\\new Staff = "accompaniment" { c1 } >>'
    )
    original, through, back = _both_ways(text)
    assert dict(through.header) == dict(original.header) == dict(back.header)
    assert [s.instrument for s in through.staves] == ["Flute", ""]
    assert [s.name for s in back.staves][1] == "accompaniment"


def test_a_gap_off_the_beat_between_triplets_is_written_inside_a_bracket():
    text = "{ \\tuplet 3/2 { c'8 r d' } \\tuplet 3/2 { r e' f' } g'2 }"
    original = parse(text).score
    through = read_musicxml(write_musicxml(original).encode("utf-8"))
    written = write_score(through)
    back = parse(written).score
    assert _notes(back) == _notes(original)
    assert [e.onset for e in back.events() if e.notes][-1] == Fraction(1, 2)


def _spaced(score: Score) -> list:
    """Every mark with where it stands, and whether a spacer rest carries it."""
    return sorted(
        (
            str(event.onset),
            event.kind is EventKind.SKIP,
            event.dynamic,
            event.hairpin_start,
            event.hairpin_end,
            event.pedal,
        )
        for event in score.events()
        if event.dynamic or event.hairpin_start or event.hairpin_end or event.pedal
    )


def test_pianists_dynamics_on_spacers_come_back_on_spacers_between_the_notes():
    text = r"\new Staff << { c'2 d' | e'1 } { s4\p s\< s2 | s2\! s\mf } >>"
    _original, through, back = _both_ways(text)
    assert _spaced(through) == _spaced(back)
    assert ("1/4", True, "", "cresc", False, ()) in _spaced(back)
    assert ("1", True, "", "", True, ()) in _spaced(back), "the hairpin ends where it began"
    assert ("3/2", True, "mf", "", False, ()) in _spaced(back)
    written = write_score(through)
    assert "\voiceOne" not in written, "the notes keep their stems beside the spacers"


def test_a_spacer_among_the_notes_stays_in_its_voice():
    text = r"{ c'4\< d' s2\! | e'1 }"
    original, _through, back = _both_ways(text)
    assert _spaced(original) == _spaced(back)
    assert len(back.staves[0].voices) == 1


def test_marks_on_grace_notes_and_the_acciaccatura_slash_come_back():
    text = r"{ c'4\< d' \grace e'8\! f'4 \acciaccatura g'8( a'4) b'1 }"
    _original, through, back = _both_ways(text)
    for result in (through, back):
        graces = [e for e in result.events() if e.grace]
        assert [(e.hairpin_end, e.slur_starts, e.grace_slash) for e in graces] == [
            (True, 0, False),
            (False, 1, True),
        ]


def test_ornaments_bowing_arpeggios_and_dashed_hairpins_come_back():
    from euterpes.core.exporters.musicxml import write_musicxml
    from euterpes.core.importers import read_musicxml

    score = parse(
        r"{ c''4\upbow d''\trill <c' e'>\arpeggio\cresc f''\downbow\! g''\flageolet a''\mordent }"
    ).score
    back = read_musicxml(write_musicxml(score).encode("utf-8")).staves[0].voices[0].events
    assert [e.articulations for e in back] == [
        ("upbow",),
        ("trill",),
        ("arpeggio",),
        ("downbow",),
        ("flageolet",),
        ("mordent",),
    ]
    assert back[2].hairpin_start == "cresc" and back[2].hairpin_text


def test_a_slur_into_another_voice_is_written_as_one_that_ends_in_its_own():
    # LilyPond draws no slur between two voices, and one left open hides the later ones.
    text = r"""\new PianoStaff << \new Staff = "up" { \time 2/4 s2 | s2 } \new Staff = "down" {
      c16( d e \change Staff = "up" f'16) r4 | \change Staff = "down" c4( d) } >>"""
    _original, _through, back = _both_ways(text)
    low = back.staves[1].voices[0].events
    assert [event.slur_starts for event in low if event.notes] == [1, 0, 0, 1, 0]
    assert [event.slur_ends for event in low if event.notes] == [0, 0, 1, 0, 1]

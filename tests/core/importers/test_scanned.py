"""A scanned page put right: its titles read from the words, its dashed lines from tenuto."""

import re
from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.engraving.notation import beam_groups
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.scanned import PageLine, prose, tidy, titles
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import EventKind, FieldLook, KeyChange
from euterpes.core.pitch import C_MAJOR, Key

HEAD = [
    PageLine("flutetunes.com", 10.4, 0.44, 0.56, 0.07),
    PageLine("Badinerie", 16.5, 0.43, 0.57, 0.10),
    PageLine("from Orchestral Suite No. 2 in B minor", 11.7, 0.30, 0.70, 0.12),
    PageLine("Johann Sebastian Bach (1685–1750)", 10.4, 0.66, 0.95, 0.14),
    PageLine("BWV 1067", 10.4, 0.87, 0.95, 0.15),
]


def test_the_head_of_a_page_gives_title_subtitle_composer_and_catalogue_number():
    assert titles(HEAD) == {
        "dedication": "flutetunes.com",
        "title": "Badinerie",
        "subtitle": "from Orchestral Suite No. 2 in B minor",
        "composer": "Johann Sebastian Bach (1685–1750)",
        "opus": "BWV 1067",
    }
    assert titles([PageLine("mf", 18.0, 0.2, 0.23, 0.25)]) == {}


def test_a_line_filling_the_page_from_margin_to_margin_is_a_paragraph_not_a_title():
    instruction = [
        PageLine(
            "(3-4) When this exercise is mastered, recommence the preceding", 9.1, 0.07, 0.92, 0.23
        ),
        PageLine("one, and play both together without interruption.", 9.1, 0.05, 0.92, 0.24),
    ]
    assert titles(instruction) == {}
    assert titles([*HEAD, *instruction]) == titles(HEAD)


def test_music_spelled_as_letters_by_its_font_is_no_line_of_the_titles():
    lines = [
        PageLine("Luther", 17.4, 0.44, 0.56, 0.03),
        PageLine("ZZZZZZ", 40.0, 0.4, 0.6, 0.06),
        PageLine("Z", 20.0, 0.8, 0.9, 0.07),
        PageLine("´Riiiiiiiiiii", 30.0, 0.4, 0.6, 0.05),
    ]
    assert titles(lines) == {"title": "Luther"}


def test_a_poet_read_on_the_page_stays_beside_the_words_of_the_file():
    header = (("title", "Luthcr"), ("poet", "Heine"), ("arranger", "Liszt"))
    score = replace(parse(r"{ c'1 }").score, header=header)
    lines = [PageLine("Luther", 17.4, 0.44, 0.56, 0.03), PageLine("Heine.", 9, 0.1, 0.2, 0.05)]
    kept = {"title": "Luther", "poet": "Heine.", "arranger": "Liszt"}
    assert dict(tidy(score, lines).header) == kept


def test_a_centred_line_level_with_the_composer_says_what_the_music_is_for():
    lines = [
        PageLine("The Three Fishers", 20, 0.4, 0.6, 0.03),
        PageLine("Voice and Piano", 11, 0.44, 0.56, 0.0601),
        PageLine("John Hullah", 9, 0.8, 0.9, 0.0612),
    ]
    found = {"title": "The Three Fishers", "composer": "John Hullah"}
    assert titles(lines) == {**found, "instrument": "Voice and Piano"}
    between = replace(lines[1], top=0.045)
    assert titles([lines[0], between, lines[2]]) == {**found, "subtitle": "Voice and Piano"}
    under = PageLine("legato", 11, 0.44, 0.5, 0.075)
    assert titles([lines[0], lines[2], under]) == found, "it is said at a note"


def test_the_composer_follows_von_and_a_movement_number_is_no_title():
    german = [
        PageLine("FÜNFTE SYMPHONIE", 53, 0.32, 0.67, 0.14),
        PageLine("Serie 1. Nº 5.", 20, 0.79, 0.90, 0.16),
        PageLine("von", 14, 0.48, 0.52, 0.16),
        PageLine("L VAN BEETHOVEN", 48, 0.27, 0.73, 0.19),
        PageLine("Op. 67.", 27, 0.47, 0.54, 0.27),
    ]
    assert titles(german) == {
        "title": "FÜNFTE SYMPHONIE",
        "composer": "L VAN BEETHOVEN",
        "opus": "Op. 67.",
    }
    concerto = [
        PageLine("Second Concerto.", 45, 0.34, 0.66, 0.10),
        PageLine("III.", 46, 0.49, 0.51, 0.17),
        # a Cyrillic letter after the p, as text recognition reads some scans
        PageLine("S. Rachmaninoff, Opр. 18.", 29, 0.75, 0.95, 0.20),
    ]
    assert titles(concerto) == {
        "title": "Second Concerto.",
        "subtitle": "III.",
        "composer": "S. Rachmaninoff",
        "opus": "Op. 18.",
    }


def test_the_fields_an_engine_told_by_their_places_are_spelled_by_the_words_of_the_file():
    """The lines of a file say less of what they are than the picture does: a name's years."""
    header = (
        *(("title", "Luthcr"), ("composer", "J. Hall (1797-1828)"), ("subsubtitle", "Old Dance")),
        *(("dedication", "To Hal"), ("piece", "Nothing here")),
    )
    score = replace(parse(r"{ c'1 }").score, header=header)
    lines = [
        PageLine("Luther", 17.4, 0.44, 0.56, 0.05),
        PageLine("Old Danc", 12.0, 0.44, 0.56, 0.07),
        PageLine("J. Hal1", 11.0, 0.8, 0.9, 0.09),
        PageLine("To Hal", 11.0, 0.44, 0.56, 0.02),
        PageLine("(1797–1828)", 11.0, 0.8, 0.9, 0.11),
        PageLine("Op. 3", 11.0, 0.8, 0.9, 0.13),
        PageLine("Nothing hear", 11.0, 0.1, 0.2, 0.9),
    ]
    looks = (("composer", FieldLook(lines=("J. Hall", "(1797-1828)"))), ("title", FieldLook(2.0)))
    read = tidy(replace(score, header_looks=looks), lines)
    assert read.header_look("composer").lines == ("J. Hal1", "(1797–1828)")
    assert read.header_look("title") == FieldLook(2.0)
    assert dict(read.header) == {
        "title": "Luther",
        "subsubtitle": "Old Dance",  # the file cut it short
        "composer": "J. Hal1 (1797–1828)",
        "dedication": "To Hal",
        "piece": "Nothing here",  # words so far down the page are none of the header's
        "opus": "Op. 3",  # the engine says nothing of it
    }


def test_the_words_of_the_page_replace_what_the_engine_guessed():
    scanned = parse(r'\header { title = "()p.67." poet = "Beethovens" } { c1 }').score
    assert dict(tidy(scanned, HEAD).header)["title"] == "Badinerie"
    assert "poet" not in dict(tidy(scanned, HEAD).header)
    assert dict(tidy(scanned, []).header)["title"] == "()p.67.", "a picture has no words"
    second = parse(r'\new Staff \with { instrumentName = "Violino 11." } { c1 }').score
    assert tidy(second, []).staves[0].instrument == "Violino II."


def test_the_rest_of_a_word_cut_off_a_line_is_no_composer():
    cut = [
        PageLine("The Virtuoso -Pi", 24.7, 0.35, 0.68, 0.069),
        PageLine("anist.", 24.7, 0.68, 0.9, 0.072),
    ]
    assert "composer" not in titles(cut)


def test_a_title_the_text_layer_cut_short_is_completed_by_the_engines_reading():
    scanned = parse(r'\header { title = "The Virtuoso-Pianist." composer = "C.L.HANON." } { c1 }')
    cut = [PageLine("The Virtuoso -Pi", 24.7, 0.35, 0.68, 0.069)]
    header = dict(tidy(scanned.score, cut).header)
    assert header["title"] == "The Virtuoso-Pianist."
    assert header["composer"] == "C.L.HANON."


def test_the_voice_an_engine_guesses_for_a_lone_staff_leaves_no_name_and_no_sound():
    # homr names any single staff "Voice" with Voice Oohs: a guess from the layout alone
    scanned = parse(r'\new Staff \with { instrumentName = "Voice" } { c1 }').score
    voiced = replace(scanned, staves=(replace(scanned.staves[0], program=53),))
    staff = tidy(voiced, []).staves[0]
    assert staff.instrument == "" and staff.program is None
    named = replace(voiced, staves=(replace(voiced.staves[0], instrument="Flute"),))
    assert tidy(named, []).staves[0].program == 53  # a name read from the page keeps its sound


def test_tenuto_marks_in_a_row_stay_whatever_the_page_names():
    scanned = parse("{ c'8-- d'-- e'-- f'-- }").score
    events = (
        tidy(scanned, [*HEAD, PageLine("cresc.", 10.0, 0.2, 0.3, 0.5)]).staves[0].voices[0].events
    )
    assert all(e.articulations == ("tenuto",) for e in events)
    assert not any(e.hairpin_start for e in events)


def _tidied_events(text):
    return tidy(parse(text).score, HEAD).staves[0].voices[0].events


def test_a_tie_between_two_dotted_notes_of_one_pitch_is_a_slur():
    first, second, other = _tidied_events("{ b'8-.~ b'-. g'-. }")
    assert not first.notes[0].tie
    assert (first.slur_starts, second.slur_ends) == (1, 1)
    assert other.slur_ends == 0


def test_a_tie_between_two_notes_with_a_line_each_is_a_slur():
    first, second = _tidied_events("{ b'8--~ b'-- }")
    assert not first.notes[0].tie
    assert (first.slur_starts, second.slur_ends) == (1, 1)


@pytest.mark.parametrize("marks", ["{ b'4-.~ b' }", "{ b'4->~ b'-> }", "{ b'4-!~ b'-> }"])
def test_a_tie_whose_notes_do_not_have_the_same_dot_or_line_stays_a_tie(marks):
    first, second = _tidied_events(marks)
    assert first.notes[0].tie
    assert (first.slur_starts, second.slur_ends) == (0, 0)


def test_a_curve_between_two_dotted_notes_of_different_pitch_is_unchanged():
    first, second = _tidied_events("{ b'8-.( a'-.) }")
    assert (first.slur_starts, second.slur_ends) == (1, 1)


def test_a_guitar_part_sounds_an_octave_below_its_treble_clef():
    scanned = parse(r"""\new Staff \with { instrumentName = "Solo guitar" } { a'4 <e' b'> r2 }""")
    staff = tidy(scanned.score, []).staves[0]
    first, chord = staff.voices[0].events[:2]
    assert staff.clefs[0].clef.value == "treble_8"
    assert [note.pitch.midi for note in first.notes] == [57]
    assert [note.pitch.midi for note in chord.notes] == [52, 59]
    flute = parse(r'\new Staff \with { instrumentName = "Flute" } { a4 }').score
    assert tidy(flute, []).staves[0] == flute.staves[0]


def test_a_name_that_goes_on_from_the_staff_above_is_joined_to_it():
    scanned = parse(
        r"""<< \new Staff \with { instrumentName = "3 Tromboni" } { c'1 }
        \new Staff \with { instrumentName = "e Tuba." } { c1 }
        \new Staff \with { instrumentName = "Timpani" } { c1 } >>"""
    ).score
    names = [staff.instrument for staff in tidy(scanned, []).staves]
    assert names == ["3 Tromboni e Tuba.", "", "Timpani"]


def test_a_key_declared_only_late_is_the_key_from_the_first_bar():
    scanned = parse(r"{ c'1 d'1 }").score
    staff = replace(
        scanned.staves[0],
        keys=(KeyChange(Fraction(0), C_MAJOR), KeyChange(Fraction(8), Key(2, "major"))),
    )
    keys = tidy(replace(scanned, staves=(staff,)), []).staves[0].keys
    assert keys == (KeyChange(Fraction(0), Key(2, "major")),)


def test_the_notes_before_a_late_key_take_its_sharps():
    """An F the engine read in C major is the F sharp of the D major it missed at the start."""
    scanned = parse(r"{ f'4 c'' gis' f' | fis'1 }").score
    staff = replace(
        scanned.staves[0],
        keys=(KeyChange(Fraction(0), C_MAJOR), KeyChange(Fraction(1), Key(2, "major"))),
    )
    tidied = tidy(replace(scanned, staves=(staff,)), [])
    names = [event.notes[0].pitch.name() for event in tidied.events()]
    assert names == ["F#4", "C#5", "G#4", "F#4", "F#4"]


def _scanned_page(first_bar: str) -> bytes:
    """A page whose G major signature the engine missed until the second bar."""
    return (
        '<score-partwise><part-list><score-part id="P1"><part-name>A</part-name></score-part>'
        '</part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions>'
        "<time><beats>4</beats><beat-type>4</beat-type></time></attributes>"
        f'{first_bar}</measure><measure number="2"><attributes><key><fifths>1</fifths></key>'
        "</attributes><note><pitch><step>F</step><alter>1</alter><octave>4</octave></pitch>"
        "<duration>4</duration><type>whole</type></note></measure></part></score-partwise>"
    ).encode()


def _f(accidental: str = "") -> str:
    sign = f"<accidental>{accidental}</accidental>" if accidental else ""
    return (
        "<note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration>"
        f"<type>quarter</type>{sign}</note>"
    )


def test_a_natural_printed_before_a_late_key_stays_natural_to_the_end_of_its_bar():
    """F, F natural, F, F in a G major bar: the first is F sharp, the rest stay natural."""
    read = read_musicxml(_scanned_page(_f() + _f("natural") + _f() + _f()), fit_bars=True)
    tidied = tidy(read, [])
    names = [event.notes[0].pitch.name() for event in tidied.events() if event.notes]
    assert names == ["F#4", "F4", "F4", "F4", "F#4"]
    assert not any(note.forced_accidental for event in tidied.events() for note in event.notes)


def test_a_natural_marks_nothing_in_a_file_that_was_not_scanned():
    read = read_musicxml(_scanned_page(_f("natural") + _f() * 3))
    assert not any(note.forced_accidental for event in read.events() for note in event.notes)


def _headed(**fields):
    return replace(parse(r"{ c'1 }").score, header=tuple(fields.items()))


def test_an_instruction_read_as_title_and_subtitle_is_one_text_of_its_own():
    """Two lines of one sentence, which an engine called title and subtitle, are a paragraph."""
    score = prose(
        _headed(
            title="Chopin, Prelude, Op. 28 No. 7. Do not play this beautiful piece like a",
            subtitle="machine: let the music move you and express yourself.",
            composer="F. Chopin",
        )
    )
    assert [(p.text, p.before) for p in score.paragraphs] == [
        (
            "Chopin, Prelude, Op. 28 No. 7. Do not play this beautiful piece like a "
            "machine: let the music move you and express yourself.",
            True,
        )
    ]
    assert dict(score.header) == {"composer": "F. Chopin"}


def test_a_title_of_a_few_words_stays_the_title():
    score = prose(_headed(title="91. Edward Elgar, Pomp and Circumstance"))
    assert score.paragraphs == ()
    assert score.title == "91. Edward Elgar, Pomp and Circumstance"
    titled = "Nocturne in E-flat major, Op. 9 No. 2"
    assert prose(_headed(title=titled, subtitle="for the piano")).paragraphs == ()


def test_a_long_subtitle_under_a_real_title_is_a_paragraph_and_the_title_stays():
    score = prose(
        _headed(
            title="Etude No. 3",
            subtitle="Keep the wrist loose and let each finger fall with its own weight.",
        )
    )
    assert [p.text for p in score.paragraphs] == [
        "Keep the wrist loose and let each finger fall with its own weight."
    ]
    assert dict(score.header) == {"title": "Etude No. 3"}


def test_an_instruction_in_lines_over_the_first_note_is_a_block_of_words():
    words = "<direction placement='above'><direction-type><words>Herunterstrich.\nDown-bow."
    words += "</words></direction-type></direction>"
    dolce = "<direction placement='above'><direction-type><words>dolce</words>"
    dolce += "</direction-type></direction>"
    read = read_musicxml(_scanned_page(words + dolce + _f() * 4), fit_bars=True)
    score = prose(tidy(read, []))
    assert [(p.text, p.before) for p in score.paragraphs] == [("Herunterstrich.\nDown-bow.", True)]
    assert [mark.text for mark in next(score.events()).texts] == ["dolce"]


def test_an_instruction_the_engine_set_over_the_lower_staffs_first_note_is_lifted_too():
    advice = "Special exercise for the 3rd, 4th and 5th fingers of the hand, lifted high."
    score = parse(
        "\\new PianoStaff << \\new Staff { c'1 } \\new Staff { c1^\"" + advice + '" } >>'
    ).score
    lifted = prose(score)
    assert [(p.text, p.before) for p in lifted.paragraphs] == [(advice, True)]
    assert not any(mark for event in lifted.events() for mark in event.texts)


@pytest.mark.parametrize(
    ("text", "tempo"),
    [("No 2. Allegro moderato.", True), ("Moderato", True), ("dolce", False), ("a tempo", False)],
)
def test_tempo_words_over_a_study_are_its_tempo_mark(text, tempo):
    words = f"<direction placement='above'><direction-type><words>{text}</words>"
    words += "</direction-type></direction>"
    read = read_musicxml(_scanned_page(_f() * 2 + words + _f() * 2), fit_bars=True)
    score = tidy(read, [])
    texts = [mark.text for event in score.events() for mark in event.texts]
    if tempo:
        assert [(mark.position, mark.text, mark.bold) for mark in score.tempos] == [
            (Fraction(0), text, True)  # in the first bar: the piece's tempo, from its start
        ]
        assert texts == []
    else:
        assert score.tempos == ()
        assert texts == [text]


def test_a_real_key_change_stays_where_it_is():
    scanned = parse(r"{ c'1 d'1 }").score
    staff = replace(
        scanned.staves[0],
        keys=(KeyChange(Fraction(0), Key(1, "major")), KeyChange(Fraction(8), Key(2, "major"))),
    )
    keys = tidy(replace(scanned, staves=(staff,)), []).staves[0].keys
    assert keys == (
        KeyChange(Fraction(0), Key(1, "major")),
        KeyChange(Fraction(8), Key(2, "major")),
    )


@pytest.mark.parametrize(
    "music",
    [
        r"{ \time 4/4 f'1 \time 2/4 f'2 }",  # the next study, in a new metre
        r"""{ f'1 \bar "||" f'1 }""",  # a new section after a double bar
        r"""{ f'1 \tempo "Allegro" f'1 }""",  # a new tempo
    ],
)
def test_a_key_that_comes_with_a_new_section_is_not_the_key_from_the_first_bar(music):
    """Two studies on a page, the first in C, the second in G: the first keeps its F naturals."""
    scanned = parse(music).score
    late = scanned.bars[1].start
    staff = replace(
        scanned.staves[0],
        keys=(KeyChange(Fraction(0), C_MAJOR), KeyChange(late, Key(1, "major"))),
    )
    tidied = tidy(replace(scanned, staves=(staff,)), [])
    assert tidied.staves[0].keys == staff.keys
    assert next(tidied.events()).notes[0].pitch.name() == "F4"


@pytest.mark.parametrize(("line", "first"), [(2, 0), (1, 1)])
def test_a_key_in_the_middle_of_a_line_is_not_the_key_from_the_first_bar(line, first):
    """At the start of a line it may be the one that was missed on the first line."""
    scanned = parse(r"{ f'1 f'1 f'1 }").score
    keys = (KeyChange(Fraction(0), C_MAJOR), KeyChange(scanned.bars[1].start, Key(1, "major")))
    staff = replace(scanned.staves[0], keys=keys)
    broken = replace(scanned, staves=(staff,), breaks=(scanned.bars[line].start,))
    assert tidy(broken, []).staves[0].keys[0].key.fifths == first


def _marks(score):
    return [event.articulations for event in score.events() if event.notes]


def test_a_staccato_at_the_end_of_a_slur_stays():
    """The reader has looked for it on the page by then."""
    scanned = parse(r"{ c'4( d' e'-.) f' }").score
    assert _marks(tidy(scanned, [])) == [(), (), ("staccato",), ()]


def test_a_fermata_read_as_a_caesura_is_a_fermata():
    scanned = parse(r"{ c'4 d'4\fermata e'1 }").score
    from dataclasses import replace

    staff = scanned.staves[0]
    events = list(staff.voices[0].events)
    events[2] = replace(events[2], articulations=("caesura",))
    voice = replace(staff.voices[0], events=tuple(events))
    scanned = replace(scanned, staves=(replace(staff, voices=(voice,)),))
    assert _marks(tidy(scanned, [])) == [(), ("fermata",), ("fermata",)]


def test_a_scan_is_written_with_nothing_where_its_page_had_nothing():
    """The upper staff of a bar the page left bare, and a late entry; a printed rest stays."""
    scanned = parse(
        r"""\new PianoStaff << \new Staff { s1 | s4 c''2. | r2 c''2 }
        \new Staff { c1 | c1 | c1 } >>"""
    ).score
    written = write_score(tidy(scanned, []))
    assert written.count("r2") == 1 and not re.search(r"\br[14]", written)
    assert re.search(r"\bs1\b", written) and re.search(r"\bs4 c'2\.", written)


def _sounds(steps: str, length: int = 1) -> str:
    """Notes and rests (``r``) one after another, each of ``length`` eighths."""
    kinds = {1: "<type>eighth</type>", 2: "<type>quarter</type>", 4: "<type>half</type>"}
    kinds[6] = "<type>half</type><dot/>"
    return "".join(
        (
            "<note><rest/>"
            if step == "r"
            else f"<note><pitch><step>{step}</step><octave>4</octave></pitch>"
        )
        + f"<duration>{length}</duration>{kinds[length]}</note>"
        for step in steps
    )


def _bars_of(metre: str, *bars: str) -> bytes:
    beats, unit = metre.split("/")
    first = (
        f"<attributes><divisions>2</divisions><time><beats>{beats}</beats>"
        f"<beat-type>{unit}</beat-type></time></attributes>"
    )
    measures = "".join(
        f'<measure number="{number}">{first if number == 1 else ""}{bar}</measure>'
        for number, bar in enumerate(bars, start=1)
    )
    return (
        '<score-partwise><part-list><score-part id="P1"/></part-list>'
        f'<part id="P1">{measures}</part></score-partwise>'
    ).encode()


@pytest.mark.parametrize(
    ("metre", "notes", "rest", "written"),
    [
        ("2/4", _sounds("CC", 2), _sounds("r", 4), "R2"),
        ("3/4", _sounds("CCC", 2), _sounds("r", 6), "R2."),
        ("6/8", _sounds("CCC", 2), _sounds("r", 6), "R2."),
    ],
)
def test_a_rest_alone_in_its_bar_is_the_whole_rest_a_page_prints_there(metre, notes, rest, written):
    """The engine names the sign by the time it lasts; the page has a whole rest in any metre."""
    page = _bars_of(metre, notes, rest, notes)
    assert f"{written} |" in write_score(read_musicxml(page, fit_bars=True))
    kinds = [event.kind for event in read_musicxml(page).events()]
    assert EventKind.MEASURE_REST not in kinds  # a file that was not scanned means what it says


def test_a_rest_with_others_or_short_of_its_bar_keeps_its_sign():
    beside = _bars_of("2/4", _sounds("CC", 2), _sounds("rr", 2), _sounds("Cr", 2))
    kinds = [event.kind for event in read_musicxml(beside, fit_bars=True).events()]
    assert EventKind.MEASURE_REST not in kinds
    short = _bars_of("4/4", _sounds("CCCC", 2), _sounds("r", 4), _sounds("CCCC", 2))
    kinds = [event.kind for event in read_musicxml(short, fit_bars=True).events()]
    assert EventKind.MEASURE_REST not in kinds


def test_the_rest_of_a_staff_that_waits_through_a_pickup_keeps_its_sign():
    """A bar shorter than the metre says is not a whole bar: its rest is printed by its length."""
    page = _bars_of("2/4", _sounds("r", 2), *[_sounds("CC", 2)] * 3).replace(
        b'number="1"', b'number="1" implicit="yes"'
    )
    first = next(iter(read_musicxml(page, fit_bars=True).events()))
    assert (first.kind, first.length) == (EventKind.REST, Fraction(1, 4))


def _eighths(beams: str) -> bytes:
    """A bar of 2/4 in eighths, beamed as ``beams`` says: ``[ ]`` a beam's ends."""
    words = {"[": "begin", "]": "end", "-": "continue"}
    notes = "".join(
        "<note><pitch><step>C</step><octave>5</octave></pitch><duration>1</duration>"
        "<type>eighth</type>"
        + (f'<beam number="1">{words[mark]}</beam>' if mark in words else "")
        + "</note>"
        for mark in beams
    )
    return (
        '<score-partwise><part-list><score-part id="P1"/></part-list><part id="P1">'
        '<measure number="1"><attributes><divisions>2</divisions><time><beats>2</beats>'
        f"<beat-type>4</beat-type></time></attributes>{notes}</measure></part></score-partwise>"
    ).encode()


@pytest.mark.parametrize(
    ("page", "written"),
    [
        ("[--]", "c'8[ c' c' c']"),  # four under one beam, which the metre would beam in twos
        ("[][]", "c'8 c' c' c'"),  # as the metre beams them: nothing to write
        ("[]..", "c'8 c' c' c'"),
        (".[-]", "c'8 c'[ c' c']"),
    ],
)
def test_a_scans_beams_are_written_where_they_are_not_the_metres_own(page, written):
    score = tidy(read_musicxml(_eighths(page), fit_bars=True), [])
    text = write_score(score)
    assert written in " ".join(text.split())
    assert parse(text).diagnostics == ()


@pytest.mark.parametrize(
    ("lines", "numbered"),
    [
        (HEAD, False),
        ([*HEAD, PageLine("- 12 -", 9.0, 0.48, 0.52, 0.96)], True),
        ([*HEAD, PageLine("12", 9.0, 0.05, 0.08, 0.04)], True),
        ([*HEAD, PageLine("12", 9.0, 0.5, 0.52, 0.5)], False),
    ],
)
def test_a_first_page_without_a_number_is_written_without_one(lines, numbered):
    scanned = read_musicxml(_eighths(""), fit_bars=True)

    written = write_score(tidy(scanned, lines))

    assert ("print-first-page-number = ##f" in written) is not numbered


def test_a_credit_over_the_title_is_the_dedication():
    credit = (
        "<credit><credit-type>dedication</credit-type>"
        "<credit-words>flutetunes.com</credit-words></credit>"
    )
    scanned = read_musicxml(_eighths("").replace(b"<part-list>", credit.encode() + b"<part-list>"))

    assert dict(scanned.header)["dedication"] == "flutetunes.com"


def test_a_score_marked_unnumbered_has_no_number_on_its_first_page():
    field = (
        '<identification><miscellaneous><miscellaneous-field name="euterpes-unnumbered">yes'
        "</miscellaneous-field></miscellaneous></identification>"
    )
    scanned = read_musicxml(_eighths("").replace(b"<part-list>", field.encode() + b"<part-list>"))

    assert scanned.first_page_numbered is False
    assert scanned.header == ()


def test_a_scan_that_shows_no_beam_where_the_metre_beams_is_written_under_autobeamoff():
    text = write_score(tidy(read_musicxml(_eighths("...."), fit_bars=True), []))
    assert r"\autoBeamOff" in text
    score = parse(text).score
    assert beam_groups(score.staves[0].voices[0].events, score) == []
    shown = write_score(tidy(read_musicxml(_eighths("[][]"), fit_bars=True), []))
    assert r"\autoBeamOff" not in shown

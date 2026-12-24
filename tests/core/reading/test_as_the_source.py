"""Pages drawn by LilyPond, read back as the music they were made from."""

import re
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from euterpes.core.importers import read_musicxml, read_musicxml_book, write_book, write_score
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.document import book
from euterpes.core.model import FieldLook
from euterpes.core.reading.build import holds_music, read_score
from euterpes.core.reading.page import Stroke, from_json, scaled

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _read_and_true(name):
    page = from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))
    data, unsolved = read_score([page])
    assert unsolved == ()
    source = (FIXTURES / f"{name}.ly").read_text(encoding="utf-8")
    return read_musicxml(data), parse(source).score


def _notes(score):
    """What sounds: each pitch, when it begins, how long it lasts and how it is trembled."""
    return Counter(
        (event.onset, note.pitch.midi, event.length, event.tremolo, event.tremolo_pair)
        for event in score.events()
        for note in event.notes
    )


def _rests(score):
    return sorted((e.onset, e.length) for e in score.events() if e.kind.name == "REST")


def _marks(score):
    """The dynamics, hairpins and pedals: when, on which staff, and on which side of it."""
    return sorted(
        (number, event.onset, *mark)
        for number, staff in enumerate(score.staves)
        for voice in staff.voices
        for event in voice.events
        for mark in (
            (event.dynamic, event.dynamic_above),
            (event.hairpin_start, event.hairpin_above),
            ("end" if event.hairpin_end else "", False),
            (" ".join(event.pedal), False),
        )
        if mark[0]
    )


def _fingers(score):
    return sorted(
        (event.onset, note.pitch.midi, note.finger)
        for event in score.events()
        for note in event.notes
        if note.finger is not None
    )


def _tuplets(score):
    """The tuplets each note or rest is in, the outer one first."""
    return [
        (event.onset, [(tuplet.numerator, tuplet.denominator) for tuplet in event.tuplets])
        for event in score.events()
    ]


def test_a_tuplet_inside_another_is_read_as_one():
    """In a bracket or by its beam, at the end of the other, in its middle and at its start."""
    read, truth = _read_and_true("nested")
    assert _notes(read) == _notes(truth)
    assert _tuplets(read) == _tuplets(truth)


@pytest.mark.parametrize("name", ["tremolos", "fourvoices", "sides", "rhythm", "strings", "longa"])
def test_every_note_and_rest_is_read(name):
    r"""Tremolos of notes with no stem, four voices in one place, a line of rhythm alone.

    ``longa`` is a choir in old values, whose tenors read an octave lower than they are written:
    the 8 under their clef stands just over the clef of the basses.

    ``strings`` has clefs on other lines and with an 8, harmonics, long rests, and double
    sharps taken back by a natural and a sharp.
    """
    read, truth = _read_and_true(name)
    assert _notes(read) == _notes(truth)
    assert _rests(read) == _rests(truth)


def test_an_octave_sign_that_goes_on_over_a_line_end_has_its_side_from_the_hook_there():
    """The low notes of the line before stand nearer to it than its own, or its own are lower."""
    read, truth = _read_and_true("ottavaline")
    assert _notes(read) == _notes(truth)


def test_what_a_page_does_not_print_of_its_bars_is_left_out_of_the_score_too():
    """A piece with no time signature, its bars of three lengths, and one with no bar lines."""
    page = from_json((FIXTURES / "nometre.page.json").read_text(encoding="utf-8"))
    scores = read_musicxml_book(read_score([page])[0])
    truth = book((FIXTURES / "nometre.ly").read_text(encoding="utf-8"))
    for read in (scores, book(write_book(scores))):
        assert [_notes(score) for score in read] == [_notes(score) for score in truth]
        assert [_rests(score) for score in read] == [_rests(score) for score in truth]
        assert [score.time_signatures for score in read] == [False, True]
        assert [score.bar_lines for score in read] == [True, False]
        ends = [[bar.end - bar.start for bar in score.bars] for score in read]
        assert ends[0] == [1, 1, Fraction(3, 4), Fraction(5, 4), 1]
    assert [len(score.groups) for score in scores] == [1, 0], "one staff is in no brace"


def test_a_chant_without_a_metre_has_no_triplets_that_no_figure_tells():
    """Heads with no stems, five quarters between two bar lines: not four with a triplet."""
    read, truth = _read_and_true("chant")
    assert _notes(read) == _notes(truth)


def test_heads_with_the_names_of_their_notes_in_them_are_heads():
    """Discs and rings with a letter in each, a small one too, and slashes with stems down.

    The letter in the larger ring over the staff is a rehearsal letter.
    """
    page = from_json((FIXTURES / "beginner.page.json").read_text(encoding="utf-8"))
    assert holds_music(page), "though no head is a sign of a font"
    read, truth = _read_and_true("beginner")
    assert _notes(read) == _notes(truth)
    assert _fingers(read) == _fingers(truth)
    assert [n.pitch.midi for e in read.events() if e.grace for n in e.notes] == [50]
    marks = [mark for event in read.events() for mark in event.texts]
    assert [mark.text for mark in marks] == ["A"]


def test_a_whole_rest_in_a_longer_bar_may_last_what_it_shows():
    """In 3/2, 4/2 and 5/4 one that shares its bar is a whole note long, one alone the bar's.

    Beside them a voice that enters late with nothing printed before it, a rest of a bar under
    another voice, and seconds in whole notes, whose ledger line is as wide as both heads.
    """
    read, truth = _read_and_true("longbars")
    assert _notes(read) == _notes(truth)
    assert _rests(read) == _rests(truth)
    assert _rests(parse(write_score(read)).score) == _rests(truth)


def test_a_solo_part_on_a_smaller_staff_reads_like_the_others():
    """A violin at half the size over a piano: its key, metre, marks and beams are as small."""
    read, truth = _read_and_true("smallstaff")
    assert _notes(read) == _notes(truth) and _rests(read) == _rests(truth)
    assert _marks(read) == _marks(truth) and _fingers(read) == _fingers(truth)
    graces = [
        [[n.pitch.midi for n in e.notes] for e in score.events() if e.grace]
        for score in (read, truth)
    ]
    assert graces[0] == graces[1] != []
    assert [staff.keys for staff in read.staves] == [staff.keys for staff in truth.staves]
    assert read.times == truth.times and read.bars == truth.bars


def _said(score):
    """The words at the notes: on which staff, when and on which side of it."""
    return [
        (number, event.onset, text.text, text.below)
        for number, staff in enumerate(score.staves)
        for voice in staff.voices
        for event in voice.events
        for text in event.texts
    ]


def test_the_players_of_an_orchestra_have_their_names_keys_and_trembled_notes():
    """The flat of ``Clarinet in B♭`` is no key signature; the violins share a brace alone.

    The strokes of a trembled note under a slanting beam are slanted like it, ends and all.
    """
    read, truth = _read_and_true("players")
    again = parse(write_score(read)).score
    names = ["2 Clarinets in B♭", "Horn", "Violin I", "Violin II", "Double Bass"]
    for score in (read, again):
        assert [staff.instrument for staff in score.staves] == names
        assert [staff.keys for staff in score.staves] == [staff.keys for staff in truth.staves]
        assert _notes(score) == _notes(truth)
        assert [mark.text for mark in score.tempos] == ["Allegro ma non troppo"]
        assert "title" not in dict(score.header)


@pytest.mark.parametrize("name", ["players", "crowded", "songbook"])
def test_a_miniature_score_reads_like_a_large_one(name):
    """The same page at 45 in a hundred: the same music on a smaller sheet, in smaller print."""
    page = from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))
    sizes = r"set-global-staff-size (\S+)\)|paper-width = ([\d.]+)|fontsize #(\S+)"
    layout = (
        r"(?m)^.*(?:staff-size|-(?:width|height|margin)|indent).*$|\d+(?:\.\d+)?(?=[ \")]*[ \")])"
    )
    large, small = (
        write_book(read_musicxml_book(read_score([scaled(page, by)])[0])) for by in (1, 0.45)
    )
    assert re.sub(layout, "", large) == re.sub(layout, "", small)
    (staff, width, *letters), little = (
        [float(n) for found in re.findall(sizes, text) for n in found if n]
        for text in (large, small)
    )
    assert little == pytest.approx([0.45 * staff, 0.45 * width, *letters], rel=0.02)


def test_words_and_a_tempo_far_from_their_notes_are_still_theirs():
    """Words over a staff that is silent there, and a tempo over an octave sign: no title."""
    read, truth = _read_and_true("threestaves")
    assert _said(read) == _said(truth) == [(1, Fraction(21, 8), "m.g.", True)]
    assert [mark.text for mark in read.tempos] == ["Lent et doux"]
    assert "title" not in dict(read.header) and _notes(read) == _notes(truth)


def test_a_tablature_between_two_staves_is_left_out():
    """Its numbers are no fingers and no words, and its rests and ties are the guitar's own."""
    read, truth = _read_and_true("tablature")
    guitar, _tablature, bass = truth.staves
    true = replace(truth, staves=(guitar, bass))
    assert [s.instrument for s in read.staves] == ["Guitar", "Bass"]
    assert _notes(read) == _notes(true) and _rests(read) == _rests(true)
    assert _fingers(read) == _fingers(true) and read.bars == truth.bars
    ties = [sum(n.tie for e in score.events() for n in e.notes) for score in (read, true)]
    assert ties == [1, 1]
    assert not [text for event in read.events() for text in event.texts]
    assert not [event for event in read.events() if event.slur_starts or event.slur_ends]


def test_a_mark_between_two_staves_is_of_the_one_it_stands_close_to():
    """Dynamics and hairpins over a lower staff, and the pedal by its bracket."""
    read, truth = _read_and_true("sides")
    assert _marks(read) == _marks(truth)


def test_a_finger_between_two_lines_is_of_the_note_it_is_set_at():
    """Lines so close that the fingers under one and those over the next stand side by side."""
    read, truth = _read_and_true("crowded")
    assert _fingers(read) == _fingers(truth)


def test_the_staves_of_an_ensemble_are_joined_and_named_as_printed():
    """Two staves with their names and a harp in its brace, all four within a bracket."""
    read, truth = _read_and_true("ensemble")
    again = parse(write_score(read)).score
    for score in (read, again):
        assert [(g.kind, g.staves) for g in score.groups] == [
            (g.kind, g.staves) for g in truth.groups
        ]
        assert [(s.instrument, s.short_instrument) for s in score.staves] == [
            (s.instrument, s.short_instrument) for s in truth.staves
        ]


def test_the_staves_that_a_line_leaves_out_are_told_by_name_clef_and_bracket():
    """A flute alone, an oboe alone, the bass with either: each line shows who plays in it."""
    read, true = _read_and_true("french")
    for own, meant in zip(read.staves, true.staves, strict=True):
        assert _notes(replace(read, staves=(own,))) == _notes(replace(true, staves=(meant,)))
        assert own.instrument == meant.instrument
        assert own.short_instrument == meant.short_instrument
    # A slur over the end of a line goes on in the next, though that begins with another staff.
    assert [event.onset for event in read.events() if event.slur_ends] == [Fraction(9, 2)]


def test_the_8_of_a_clef_is_no_word():
    read, _ = _read_and_true("strings")
    assert not [text for event in read.events() for text in event.texts]


def _over_bars(score):
    """The marks over the bar lines: the word or the sign with its look, and where it stands."""
    return Counter(
        (event.onset, text.text, text.marks, text.bold, text.boxed, text.circled)
        for event in score.events()
        for text in event.texts
        if text.over_bar
    )


def test_a_letter_a_segno_and_a_coda_over_a_bar_line_are_marks_of_the_bar():
    """The last bar has a bold letter over its note, which is a word like any other."""
    read, truth = _read_and_true("barmarks")
    again = parse(write_score(read)).score
    assert _over_bars(read) == _over_bars(again) == _over_bars(truth)
    assert [t.text for e in read.events() for t in e.texts if not t.over_bar] == ["D"]
    signs = [
        [(e.onset, *e.articulations) for e in s.events() if e.articulations] for s in (read, truth)
    ]
    assert signs[0] == signs[1] == [(Fraction(9, 4), "segno")]


def test_the_names_of_chords_are_read_with_their_raised_and_drawn_parts():
    """``B♭7``, ``G7♭9``, ``E♭/G``: flats of the music font, raised numbers, a triangle."""
    read, truth = _read_and_true("chordnames")
    named, true = (
        [(event.onset, text.text) for event in score.events() for text in event.texts]
        for score in (read, truth)
    )
    assert named == true
    assert read.title == truth.title
    assert "E♭/G" in dict(named).values()


def test_a_slur_or_tie_in_dashes_or_dots_is_one():
    """Dashed, dotted, half dashed; ties of a chord; a slur after another from the same note."""
    read, truth = _read_and_true("dashslur")

    def slurs(score):
        starts = [e.onset for e in score.events() for _ in range(e.slur_starts + e.phrase_starts)]
        ends = [e.onset for e in score.events() for _ in range(e.slur_ends + e.phrase_ends)]
        return sorted(starts), sorted(ends)

    def ties(score):
        return sorted((e.onset, n.pitch.midi) for e in score.events() for n in e.notes if n.tie)

    assert slurs(read) == slurs(truth)
    assert ties(read) == ties(truth)
    assert (len(slurs(read)[0]), len(ties(read))) == (9, 7)


def test_the_frames_of_a_guitars_chords_are_left_out_and_their_names_kept():
    """Six strings and four frets, with the fingers under them and which fret is the first."""
    read, truth = _read_and_true("frets")
    names = [
        (str(event.onset), text.text)
        for event in read.events()
        for text in event.texts
        if not text.below
    ]
    assert names == [
        *(("0", "C"), ("1", "Am"), ("2", "F"), ("3", "G7")),
        *(("4", "C"), ("5", "Gm"), ("6", "F"), ("13/2", "G7"), ("7", "C")),
    ]
    assert not _fingers(read)
    assert _notes(read) == _notes(truth)
    assert [mark.text for mark in read.tempos] == ["Brightly"]


def test_ties_with_one_end_and_trill_lines_and_a_caesura_are_read():
    """Notes left to ring, one that a tie comes to from none, and trills to a later note.

    One of the trill lines ends at the end of its line of music, and one goes on over a page's
    edge; the curves at the last notes are open too, and no ties to a next line.
    """

    def signs(score):
        return Counter(
            (event.onset, event.notes[0].pitch.midi if event.notes else 0, mark)
            for event in score.events()
            for mark in (*event.articulations, *(f"trill {end}" for end in event.trill_span))
        )

    read, truth = _read_and_true("openties")
    assert signs(read) == signs(parse(write_score(read)).score) == signs(truth)
    assert _marks(read) == _marks(truth)
    assert _notes(read) == _notes(truth)


def test_long_runs_are_read_by_their_figures():
    """22 notes in the time of 16, 13 of 12 and 35 of 32, and 10 in the time of 6."""
    read, truth = _read_and_true("runs")
    assert _notes(read) == _notes(truth)
    assert _tuplets(read) == _tuplets(truth)


def test_the_figure_of_a_tuplet_may_say_in_the_time_of_how_many():
    """``3:2``, ``7:4`` or ``11:8``, and with a small note after it."""
    read, truth = _read_and_true("ratios")
    assert _notes(read) == _notes(truth)
    assert _tuplets(read) == _tuplets(truth)
    assert not any(event.texts for event in read.events())


def test_a_slur_from_a_group_of_grace_notes_ends_at_the_last_or_at_the_note_after_them():
    read, truth = _read_and_true("gracing")
    graces = [event for event in read.events() if event.grace]
    assert len(graces) == sum(1 for event in truth.events() if event.grace)
    assert sum(1 for event in graces if event.grace_slur) == 8
    assert sum(event.slur_starts for event in graces) == 3
    text = write_score(read)  # LilyPond ends a command's slur with all that it is given
    assert "\\appoggiatura { d'16 e'16 f'16 } g'2 " in text
    assert "\\grace d'16( \\grace e'16) f'2" in text
    assert _notes(parse(text).score) == _notes(read)


def test_the_rarer_signs_over_notes_are_read():
    read, truth = _read_and_true("signs")

    def signs(score):
        return [(event.onset, event.articulations) for event in score.events()]

    twelfth = Fraction(11)  # the program has no \varcoda: it is read as the \coda it is
    assert [each for each in signs(read) if each[0] != twelfth] == [
        each for each in signs(truth) if each[0] != twelfth
    ]
    assert dict(signs(read))[twelfth] == ("coda",)


def test_the_pieces_under_one_another_on_a_page_are_read_each_with_its_heading():
    """None of them is indented: the metre printed after an end tells where the next begins."""
    page = from_json((FIXTURES / "songs.page.json").read_text(encoding="utf-8"))
    read = read_musicxml_book(read_score([page])[0])
    truth = book((FIXTURES / "songs.ly").read_text(encoding="utf-8"))
    assert [_notes(score) for score in read] == [_notes(score) for score in truth]
    assert [score.times for score in read] == [score.times for score in truth]
    said = [[(p.text, p.bold, p.italic, p.size) for p in score.paragraphs] for score in read]
    menuet = [("Menuet", True, False, 3.0)]
    air = [("Air", True, False, 3.0), ("for the left hand", False, True, 0.0)]
    assert said == [[], menuet, air, []]
    names = [dict(score.header) for score in read[1:]]
    assert names == [{"opus": "B. Other"}, {}, {"piece": "4. Air", "opus": "Op. 4"}]
    assert read[1].header_look("opus") == FieldLook(italic=True)
    assert read[3].header_look("piece") == FieldLook(bold=True)
    again = book(write_book(read))
    assert [dict(score.header).get("piece") for score in again] == ["I", None, None, "4. Air"]
    assert again[1].paragraphs == read[1].paragraphs


def test_the_headings_of_short_pieces_may_begin_left_of_all_their_music():
    """Exercises of one line each, all indented: the headings stand at the margin."""
    page = from_json((FIXTURES / "exer.page.json").read_text(encoding="utf-8"))
    read = read_musicxml_book(read_score([page])[0])
    truth = book((FIXTURES / "exer.ly").read_text(encoding="utf-8"))
    assert [_notes(score) for score in read] == [_notes(score) for score in truth]
    assert [_fingers(score) for score in read] == [_fingers(score) for score in truth]
    names = [dict(score.header).get("piece") for score in read]
    assert names == ["1. Thirds", "2. Changing fingers", "3. Arpeggios"]
    assert [[t.text for e in score.events() for t in e.texts] for score in read] == [
        *([], ["m.s."], [])
    ]


def test_exercises_two_in_a_row_are_each_read_with_what_is_theirs():
    """The title reaches over the right one, and the left one's sharp is no name of the right."""
    page = from_json((FIXTURES / "tworow.page.json").read_text(encoding="utf-8"))
    read = read_musicxml_book(read_score([page])[0])
    truth = book((FIXTURES / "tworow.ly").read_text(encoding="utf-8"))
    assert [_notes(score) for score in read] == [_notes(score) for score in truth]
    assert [dict(score.header).get("title") for score in read] == [
        "Short and Easy Exercises for Young Beginners",
        None,
        None,
        None,
    ]
    assert not any(event.texts for score in read for event in score.events())

    assert [staff.instrument for score in read for staff in score.staves] == [""] * 4


def test_a_heading_after_a_final_bar_line_begins_a_piece_though_no_metre_is_printed():
    """A page of theory: a scale, a line of intervals with their names under them, a cadence."""
    page = from_json((FIXTURES / "theory.page.json").read_text(encoding="utf-8"))
    read = read_musicxml_book(read_score([page])[0])
    truth = book((FIXTURES / "theory.ly").read_text(encoding="utf-8"))
    assert [_notes(score) for score in read] == [_notes(score) for score in truth]
    names = [dict(score.header).get("piece") for score in read]
    assert names == ["1. The major scale", "2. Intervals", "3. A cadence"]
    assert [score.time_signatures for score in read] == [False, False, True]
    said = [t.text for event in read[1].events() for t in event.texts]
    assert said == ["M3", "m3", "P5", "d5", "M6", "m6", "M7", "m7"]
    assert all(score.paragraphs == () for score in read)


def test_the_text_of_an_article_stands_around_its_examples():
    """What an example shows stands under it in the middle, the last line at the margin."""
    page = from_json((FIXTURES / "article.page.json").read_text(encoding="utf-8"))
    read = read_musicxml_book(read_score([page])[0])
    truth = book((FIXTURES / "article.ly").read_text(encoding="utf-8"))
    assert [_notes(score) for score in read] == [_notes(score) for score in truth]
    said = [[(p.text[:14], p.before) for p in score.paragraphs if p.text] for score in read]
    assert said[1][-2:] == [("Ex. 2: bars 16", False), ("Nothing of thi", False)]
    assert [text for text, before in said[1] if before] == ["Ex. 1: bars 41", "In the recapit"]
    assert not any(event.texts for score in read for event in score.events())


def test_a_worksheet_has_rows_to_fill_in():
    """Blanks and counts under the notes, a line of rhythm, a line of empty bars, all short."""
    page = from_json((FIXTURES / "worksheet.page.json").read_text(encoding="utf-8"))
    read = read_musicxml_book(read_score([page])[0])
    names = [dict(score.header).get("piece") for score in read]
    assert [name[:9] for name in names] == ["1. Write ", "2. Count ", "3. Write ", "4. Add th"]
    assert dict(read[0].header)["poet"] == "Name: " + 22 * "_"
    assert [score.staves[0].rhythm for score in read] == [False, True, False, False]
    sung = [[s.text for e in score.events() for s in e.lyrics] for score in read]
    assert sung == [["___"] * 16, ["1", "2", "+", "1", "+", "2", "1", "e", "2", "1"], [], []]
    assert [(len(score.bars), score.time_signatures) for score in read] == [
        *((4, False), (4, True), (4, True), (4, True))
    ]


def test_a_line_without_music_keeps_its_bars_and_signatures():
    """Empty bars after some notes, on one staff and on two; then a line that is one long rest."""
    page = from_json((FIXTURES / "empty.page.json").read_text(encoding="utf-8"))
    read = read_musicxml_book(read_score([page])[0])
    truth = book((FIXTURES / "empty.ly").read_text(encoding="utf-8"))
    for one, other in zip(read, truth, strict=True):
        assert _notes(one) == _notes(other)
        assert [bar.start for bar in one.bars] == [bar.start for bar in other.bars]
        assert one.times == other.times
        signs = [[(staff.clefs, staff.keys) for staff in each.staves] for each in (one, other)]
        assert signs[0] == signs[1]


def test_the_signatures_before_a_long_rest_and_the_clef_after_it_are_read():
    """A horn that waits: the metre changes before a rest of 11 bars, the clef at its end."""
    read, truth = _read_and_true("partlong")
    assert _notes(read) == _notes(truth)
    assert [bar.start for bar in read.bars] == [bar.start for bar in truth.bars]
    assert read.times == truth.times
    assert read.staves[0].clefs == truth.staves[0].clefs


def test_what_is_said_over_a_rest_of_several_bars_is_kept():
    """The cues of a horn that counts: who plays, and the pause over the last of its rests."""
    read, truth = _read_and_true("partwords")
    assert _notes(read) == _notes(truth)
    said = [
        (read.joined.index(joined), [text.text for text in event.texts], event.articulations)
        for event in read.events()
        for joined in read.joined
        if event.onset == read.bars[joined[0]].start
    ]
    assert said == [(0, ["Viol. I"], ()), (1, ["Solo Oboe"], ()), (2, [], ("fermata",))]
    assert read.joined == truth.joined == ((1, 7), (9, 24), (34, 3))


def _printed_anew(page):
    """The page as Cairo prints it: thick lines as boxes, and each curve closed by a last side."""

    def drawn(stroke):
        (x0, y0), (x1, y1) = stroke.points[0], stroke.points[-1]
        half = stroke.width / 2
        if stroke.codes == "ML" and half > 0.13 and not stroke.dashed and 0 in (x1 - x0, y1 - y0):
            across, down = (half, 0) if x0 == x1 else (0, half)
            corners = (x0 - across, y0 - down), (x1 - across, y1 - down)
            corners += (x1 + across, y1 + down), (x0 + across, y0 + down)
            return Stroke("MLLLL", (*corners, corners[0]), filled=True)
        if stroke.shape == "curve" and stroke.filled:
            return replace(
                stroke, codes=stroke.codes + "L", points=(*stroke.points, stroke.points[0])
            )
        return stroke

    return replace(page, strokes=tuple(map(drawn, page.strokes)))


@pytest.mark.parametrize("name", ["partwords", "dashslur", "joins"])
def test_a_page_printed_anew_is_the_same_music(name):
    page = from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))
    anew = _printed_anew(page)
    assert anew != page
    first, second = (read_musicxml(read_score([each])[0]) for each in (page, anew))
    assert _notes(first) == _notes(second)
    curves = [
        [(e.slur_starts, e.slur_ends, [n.tie for n in e.notes]) for e in score.events()]
        for score in (first, second)
    ]
    assert curves[0] == curves[1]


def test_drums_of_one_line_in_a_group_of_staves_are_read():
    """The bar lines go through the whole group; the title stands close over the first drum."""
    read, truth = _read_and_true("drumline")
    assert _notes(read) == _notes(truth)
    assert _rests(read) == _rests(truth)
    assert read.title == "Procession"
    assert not [t.text for event in read.events() for t in event.texts] and not read.tempos


def test_accents_on_the_line_of_the_dynamics_are_of_the_upper_staff():
    """Midway between the staves of a piano they hug no note; those on the bass's notes are its."""
    read, _truth = _read_and_true("midway")
    signs = [
        [(e.onset, a) for voice in staff.voices for e in voice.events for a in e.articulations]
        for staff in read.staves
    ]
    quarters = [1, 4, 5, 7, 9]
    assert signs[0] == [(Fraction(n, 4), "accent") for n in quarters]
    dots = [(Fraction(n, 4), "staccato") for n in (1, 2, 4, 5)]
    assert signs[1] == [*dots, (2, "accent")]


def test_the_small_notes_of_a_cue_are_played_in_time_and_no_grace_notes():
    """Over the rest of the player's own bar or alone in it; their beams are as thin as they."""
    read, truth = _read_and_true("cues")
    assert _notes(read) == _notes(truth)
    assert _rests(read) == _rests(truth)
    graces = [[e.onset for e in score.events() if e.grace] for score in (read, truth)]
    assert graces[0] == graces[1] and len(graces[0]) == 4


def test_the_equation_of_a_swing_is_no_part_of_the_tempo():
    """Its small notes are not music, nor its sign and brackets words at a note."""
    read, truth = _read_and_true("swing")
    lengths = [
        [(e.onset, e.length) for e in score.staves[-1].voices[0].events] for score in (read, truth)
    ]
    assert lengths[0] == lengths[1]
    tempo = [(mark.position, mark.text, mark.per_minute) for mark in read.tempos]
    assert tempo == [(0, "Medium Swing", None)]
    assert "=" not in [t.text for event in read.events() for t in event.texts]


def test_the_verses_and_the_remarks_of_a_song_book_are_kept_as_texts():
    """A remark over the first song, two verses side by side under it, more under the last."""
    page = from_json((FIXTURES / "songbook.page.json").read_text(encoding="utf-8"))
    scores = read_musicxml_book(read_score([page])[0])
    for read in (scores, book(write_book(scores))):
        first, last = read
        assert dict(first.header) == {"title": "Songs", "piece": "1. Evening"}
        assert dict(last.header) == {"piece": "2. Morning"}
        said = [[p.text.split("\n") for p in score.paragraphs if p.text] for score in read]
        assert [len(lines) for lines in said[0]] == [2]
        assert [lines[0][:9] for lines in said[1][:2]] == ["2. The st", "3. The la"]
        assert [len(lines) for lines in said[1][:2]] == [3, 3]
        assert [p.before for p in last.paragraphs] == [True, True, *[False] * 5]
        verses = [lines[0].split()[0] for lines in said[1]]
        assert verses == ["2.", "3.", "2.", "3.", "4.", "5.", "6."], "down each column"
    under = scores[1].paragraphs[2]
    assert (under.text.count("\n"), under.italic) == (2, True) and under.indent > 10
    assert '_"' not in write_book(scores), "no verse is said at a note"
    syllables = [s.text for e in scores[0].events() for s in e.lyrics]
    assert syllables == ["The", "sun", "is", "low,", "the", "day", "is", "done", "and"]
    first, second, *_ = scores[1].staves[0].voices[0].events
    assert [mark.text for event in (first, second) for mark in event.texts] == ["1.", "2."]
    assert "The" in [s.text for s in second.lyrics]


def test_the_number_of_a_string_in_its_circle_is_no_finger():
    read, truth = ([(onset, n) for onset, _, n in _fingers(s)] for s in _read_and_true("guitar"))
    assert read == truth

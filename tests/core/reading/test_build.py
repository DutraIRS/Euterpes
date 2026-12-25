"""A page of symbols written out as a score."""

import re
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree

import pytest

from euterpes.core.engraving.analysis import BARLINE_WIDTHS, turned
from euterpes.core.engraving.notation import has_stem
from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_book, write_score
from euterpes.core.importers.musicxml import read_musicxml_book
from euterpes.core.importers.partwise import Bar, Sounding
from euterpes.core.lilypond import parse
from euterpes.core.model import Barline, Clef, EventKind, LyricLook
from euterpes.core.pitch import Pitch
from euterpes.core.reading import again, build
from euterpes.core.reading.build import (
    _early,
    _end_of_rest,
    _keys_at_the_start,
    _open_clef,
    _shown_metre,
    _State,
    _write_octaves,
    holds_music,
    read_score,
)
from euterpes.core.reading.curves import Joins
from euterpes.core.reading.endings import Ending
from euterpes.core.reading.grid import CUT_BAR, GUESSED_BAR, SHORT_BAR
from euterpes.core.reading.lanes import Gap, Lane
from euterpes.core.reading.marks import Marks
from euterpes.core.reading.notes import Chord, Head, read_chords
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word, from_json
from euterpes.core.reading.phrases import Phrase
from euterpes.core.reading.sheet import sheet_of
from euterpes.core.reading.signatures import ClefSign, KeySign, Signs, TimeSign
from euterpes.core.reading.staves import Boundary, Staff, System, find_systems
from euterpes.core.reading.timing import FLAGGED
from euterpes.core.reading.timing import Bar as TimedBar
from euterpes.core.reading.words import SystemWords

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _page(name: str) -> Page:
    return from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))


def _truth(name: str):
    return parse((FIXTURES / f"{name}.ly").read_text(encoding="utf-8")).score


def _bars(score):
    """Per bar, how often each (MIDI pitch, length) stands, grace notes left out."""
    bars = [Counter() for _ in score.bars]
    for event in score.events():
        bar = score.bar_at(event.onset)
        if bar is not None and not event.grace:
            for note in event.notes:
                bars[bar.index][note.pitch.midi, event.length] += 1
    return bars


def test_the_fixture_reads_as_its_source():
    data, unsolved = read_score([_page("glyphs")])
    assert unsolved == ()
    assert _bars(read_musicxml(data)) == _bars(_truth("glyphs"))


def test_the_piano_fixture_reads_as_its_source():
    data, unsolved = read_score([_page("piano")])
    assert unsolved == ()
    assert _bars(read_musicxml(data)) == _bars(_truth("piano"))


def test_the_piano_fixture_keeps_its_two_voices_in_time():
    score = read_musicxml(read_score([_page("piano")])[0])
    second = score.bars[1].start
    here = sorted(
        (note.pitch.midi, event.length)
        for event in score.events()
        if event.onset == second
        for note in event.notes
    )
    assert [midi for midi, _ in here] == [48, 64, 72]
    assert dict(here)[72] == pytest.approx(0.75)


def test_key_time_and_clefs_are_written():
    score = read_musicxml(read_score([_page("piano")])[0])
    assert len(score.staves) == 2
    assert score.times[0].time.numerator == 3
    assert score.staves[0].keys[0].key.fifths == -1
    assert score.staves[1].clefs[0].clef.value == "bass"


def test_the_titles_are_written_with_their_size_and_the_line_they_stand_on():
    base, size = 15.0, 24.0
    foot = base + 0.2 * size * 25.4 / 72  # its g hangs under the line
    title = Word("Song", Box(90, 9, 120, foot), size, "C059-Italic", italic=True)
    page = replace(_page("piano"), words=(title,))
    data, _unsolved = read_score([page])
    (credit,) = ElementTree.fromstring(data).iterfind("credit/credit-words")
    said = {name: credit.get(name) for name in ("font-size", "font-weight", "font-style")}
    assert credit.text == "Song"
    assert said == {"font-size": "24", "font-weight": None, "font-style": "italic"}
    space = find_systems(page)[0].space
    assert float(credit.get("default-y")) == pytest.approx((page.height - base) / space * 10, abs=1)


def test_the_final_bar_line_is_written():
    score = read_musicxml(read_score([_page("glyphs")])[0])
    assert score.bars[-1].barline is Barline.FINAL


def test_a_page_without_staves_is_skipped_and_no_music_at_all_is_refused():
    data, _unsolved = read_score([Page(0, 210, 297), _page("glyphs")])
    assert len(read_musicxml(data).bars) == 4
    with pytest.raises(ValueError):
        read_score([Page(0, 210, 297)])


def test_systems_of_different_staves_are_two_scores_one_after_another():
    """A staff count that changes for good is another score, as a part printed after a score."""
    data, _unsolved = read_score([_page("glyphs"), _page("piano")])
    first, second = read_musicxml_book(data)
    assert [len(first.staves), len(second.staves)] == [1, 2]
    assert _bars(first) == _bars(_truth("glyphs"))
    assert _bars(second) == _bars(_truth("piano"))


def test_two_pages_follow_one_another():
    page = _page("glyphs")
    signs = tuple(glyph for glyph in page.glyphs if glyph.name not in ("two", "four"))
    data, _unsolved = read_score([page, replace(page, number=1, glyphs=signs)])
    score = read_musicxml(data)
    assert len(score.bars) == 8
    assert len(score.staves[0].keys) == 1


def test_a_page_that_prints_its_metre_after_the_end_is_another_piece():
    page = _page("glyphs")
    first, second = read_musicxml_book(read_score([page, replace(page, number=1)])[0])
    assert _bars(first) == _bars(second) == _bars(_truth("glyphs"))
    assert (first.opens_page, second.opens_page) == (False, True)
    pages = write_book((first, second)).split("\\pageBreak")
    assert [text.count("\\score {") for text in pages] == [1, 1]


@pytest.mark.parametrize(("size", "apart"), [(9.0, True), (14.0, False)])
def test_lines_of_a_title_set_in_two_ways_are_told_apart(size, apart):
    name = Phrase("Nobody", Box(150, 20, 180, 24), 14.0, False, False, 24.0)
    years = Phrase("1685", Box(160, 30, 180, 34), size, False, False, 34.0)
    line = build._as_set([name, years])
    assert (line.size, line.lines) == (14.0, ("Nobody", "1685"))
    assert line.faces == (((14.0, False, False), (size, False, False)) if apart else ())


def _lines_of_music(*ends, words=()):
    """A page of lines of music, each from one place across the sheet to another."""
    staves = [
        Staff(tuple(60.0 + 30 * number + 1.75 * line for line in range(5)), left, right)
        for number, (left, right) in enumerate(ends)
    ]
    systems = [System((staff,), ()) for staff in staves]
    return Page(0, 210, 297, (), words), systems


def test_a_line_alone_or_lines_that_end_with_their_music_tell_no_margin():
    """The other side does, where a line begins or a name is set."""
    title = Word("Song", Box(95, 10, 115, 16), 18.0, "Bold", bold=True)
    maker = Word("Nobody", Box(175, 20, 195, 24), 10.0, "Roman")

    def sides(laid):
        return sheet_of(laid).margins[2:]

    assert sides([_lines_of_music((25, 195), (15, 195), (15, 120))]) == (15, 15)
    assert sides([_lines_of_music((25, 190), (15, 190))]) == (15, 20)
    assert sides([_lines_of_music((15, 120), (15, 90))]) == (15, 15)
    assert sides([_lines_of_music((30, 120), words=(title, maker))]) == (15, 15)
    assert sides([_lines_of_music((30, 120))]) == (30, 30)


def test_the_raised_letters_of_a_number_are_said_with_it():
    page = _page("glyphs")
    system = find_systems(page)[0]
    left, foot = system.left + 40, system.staves[0].bottom + 9

    def word(text, start, rise=0.0, size=11.0):
        box = Box(left + start, foot - rise - 0.23 * size, left + start + 2, foot - rise)
        return Word(text, box, size, "C059-Italic", italic=True)

    words = (word("the", -3), word("3", 0), word("rd", 2.1, 1.4, 7.0), word("time", 5))
    said = ElementTree.fromstring(read_score([replace(page, words=words)])[0]).iter("words")
    assert "the 3rd time" in [text.text for text in said]


def test_the_title_over_a_later_piece_is_not_the_files():
    page = _page("glyphs")
    middle, top = page.width / 2, find_systems(page)[0].staves[0].top
    title = Word("Song", Box(middle - 9, top - 14, middle + 9, top - 8), 18.0, "Bold", bold=True)
    named = replace(page, number=1, words=(title,))
    first, second = read_musicxml_book(read_score([replace(page, words=()), named])[0])
    assert first.header == () and second.header == ()
    assert [(p.text, p.bold, p.centred) for p in second.paragraphs] == [("Song", True, True)]
    whole = read_musicxml(read_score([replace(named, number=0)])[0])
    assert dict(whole.header) == {"title": "Song"} and whole.paragraphs == ()


def test_a_page_holds_music_when_it_has_note_heads():
    assert holds_music(_page("glyphs"))
    assert not holds_music(Page(0, 210, 297))


def _joins_scores():
    data, unsolved = read_score([_page("joins")])
    return unsolved, read_musicxml(data), _truth("joins")


def test_the_joins_fixture_reads_as_its_source():
    unsolved, read, truth = _joins_scores()
    assert unsolved == ()
    assert _bars(read) == _bars(truth)


def test_its_notes_begin_when_the_source_says():
    _, read, truth = _joins_scores()

    def onsets(score):
        return sorted(
            (event.onset, note.pitch.midi)
            for event in score.events()
            if not event.grace
            for note in event.notes
        )

    assert onsets(read) == onsets(truth)


def test_ties_slurs_tuplets_and_grace_notes_are_as_in_the_source():
    _, read, truth = _joins_scores()

    def counts(score):
        events = list(score.events())
        return (
            sum(1 for event in events for note in event.notes if note.tie),
            sum(event.slur_starts for event in events),
            sum(event.slur_ends for event in events),
            sum(1 for event in events if event.tuplets),
            sum(1 for event in events if event.grace),
            sum(1 for event in events if event.grace_slash),
        )

    assert counts(read) == counts(truth)
    assert counts(read)[:3] == (3, 1, 1)


def _marks_scores():
    data, unsolved = read_score([_page("marks")])
    return unsolved, read_musicxml(data), _truth("marks")


def test_the_marks_fixture_reads_as_its_source():
    unsolved, read, truth = _marks_scores()
    assert unsolved == ()
    assert _bars(read) == _bars(truth)


def test_its_dynamics_and_hairpins_are_told_where_they_are_printed():
    data, _unsolved = read_score([_page("marks")])
    marks = [
        mark for kind in ("dynamics", "wedge") for mark in ElementTree.fromstring(data).iter(kind)
    ]
    placed = [mark for mark in marks if mark.get("type") != "stop"]
    assert placed and all(mark.get("default-y") for mark in placed)


def test_its_marks_are_those_of_the_source():
    _, read, truth = _marks_scores()

    def marks(score):
        events = list(score.events())
        return (
            sorted((e.onset, tuple(e.articulations)) for e in events if e.articulations),
            sorted((e.onset, e.dynamic) for e in events if e.dynamic),
            sorted((e.onset, e.hairpin_start) for e in events if e.hairpin_start),
            sorted(
                (e.onset, e.ottava) for v in score.staves[0].voices for e in v.events if e.notes
            ),
            sorted((e.onset, n.pitch.midi, n.finger) for e in events for n in e.notes if n.finger),
            sorted((e.onset, e.pedal) for e in events if e.pedal),
        )

    assert marks(read) == marks(truth)


def _song_scores():
    data, unsolved = read_score([_page("song")])
    return unsolved, read_musicxml(data), _truth("song")


def test_the_song_reads_as_its_source():
    unsolved, read, truth = _song_scores()
    assert unsolved == ()
    assert _bars(read) == _bars(truth)


def test_its_title_composer_and_tempo_are_read():
    _, read, truth = _song_scores()
    for score in (read, truth):
        header = dict(score.header)
        assert header["title"] == "Song" and header["composer"] == "Nobody"
    assert [(t.text, t.beat, t.per_minute) for t in read.tempos] == [
        (t.text, t.beat, t.per_minute) for t in truth.tempos
    ]
    assert read.tempos[0].text == "Andante" and read.tempos[0].per_minute == 72


def _moved(box, right, down):
    return Box(box.left + right, box.top + down, box.right + right, box.bottom + down)


def test_a_tempo_lilypond_placed_is_not_moved_and_one_the_page_has_elsewhere_is():
    page = _page("song")
    assert read_musicxml(read_score([page])[0]).tempos[0].shift == (0, 0)
    space = find_systems(page)[0].space
    (word,) = (word for word in page.words if word.text == "Andante")
    over = [each for each in page.words if abs(each.box.middle_y - word.box.middle_y) < 3]
    lifted = {each: replace(each, box=_moved(each.box, 2 * space, -space)) for each in over}
    higher = replace(page, words=tuple(lifted.get(each, each) for each in page.words))
    (mark,) = read_musicxml(read_score([higher])[0]).tempos
    assert mark.shift == pytest.approx((2, -1), abs=0.11)


def test_its_syllables_are_as_large_and_as_low_as_the_page_has_them():
    _, read, _ = _song_scores()
    assert read.lyric_look == LyricLook()


def test_its_lyrics_are_those_of_the_source():
    _, read, truth = _song_scores()

    def lyrics(score):
        return sorted(
            (event.onset, syllable.text) for event in score.events() for syllable in event.lyrics
        )

    assert lyrics(read) == lyrics(truth)


def test_its_words_at_notes_are_read():
    _, read, truth = _song_scores()

    def texts(score):
        return sorted((event.onset, mark.text) for event in score.events() for mark in event.texts)

    assert texts(read) == texts(truth) and len(texts(read)) == 2


def _pages_scores():
    data, unsolved = read_score([_page("pages.1"), _page("pages.2")])
    return unsolved, read_musicxml(data), _truth("pages")


def test_the_two_pages_read_as_their_source():
    unsolved, read, truth = _pages_scores()
    assert unsolved == () and len(read.bars) == 7
    assert _bars(read) == _bars(truth)


def test_lines_and_pages_begin_where_the_source_breaks_them():
    _, read, truth = _pages_scores()
    assert tuple(read.breaks) == tuple(truth.breaks)
    assert tuple(read.page_breaks) == tuple(truth.page_breaks)
    assert len(read.breaks) == 2 and len(read.page_breaks) == 1


def test_the_sheet_is_the_sources():
    _, read, _ = _pages_scores()
    assert read.paper_mm == pytest.approx((148.0, 210.0), abs=0.2)
    assert read.staff_size == pytest.approx(18, abs=0.3)
    assert read.margins_mm[2] == pytest.approx(12, abs=0.3)
    assert read.margins_mm[3] == pytest.approx(12, abs=0.3)


def test_the_keys_that_begin_the_lines_are_told_where_they_begin():
    """At LilyPond's own place, which the file does not have to say."""
    written, _unsolved = read_score([_page("piano")])
    key = ElementTree.fromstring(written).find("part/measure/attributes/key")
    assert float(key.get("default-x")) == pytest.approx(41.5, abs=1.3)


def test_a_key_that_changes_along_a_line_tells_nothing_of_its_start():
    system = find_systems(_page("piano"))[0]
    keys = [KeySign(0.0, 2, 0, system.left + spaces * system.space) for spaces in (4.75, 30.0)]
    signs = Signs((), (*keys, KeySign(0.0, 0, 0, system.left)), ())
    assert _keys_at_the_start(signs, system) == [pytest.approx(4.75)]


def test_the_first_line_is_indented():
    _, read, _ = _pages_scores()
    assert read.indents_mm[0] == pytest.approx(10, abs=0.3)


def test_every_line_knows_where_its_bar_lines_stand():
    _, read, _ = _pages_scores()
    places = read.system_places
    assert [len(place.bar_edges) for place in places] == [2, 3, 2]
    space = read.staff_size * 25.4 / 72 / 4
    widths = [113.8, 123.8, 123.8]
    for place, width, last in zip(places, widths, (1, 4, 6), strict=True):
        line = BARLINE_WIDTHS[read.bars[last].barline]
        assert (place.bar_edges[-1] + line) * space == pytest.approx(width, abs=1.0)


def test_the_notes_of_a_line_stand_where_the_page_has_them():
    page = _page("piano")
    (system,) = find_systems(page)
    read = read_musicxml(read_score([page])[0])
    chords = read_chords(page, [system], 0).chords
    middles = {round((chord.stands_at - system.left) / system.space, 1) for chord in chords}
    (place,) = read.system_places
    along = [x for bar in place.columns for x in bar]
    assert len(along) == len({event.onset for event in read.events()})
    assert all(min(abs(x - middle) for middle in middles) < 0.11 for x in along)


def test_a_part_in_another_key_is_read_in_its_own_key():
    data, unsolved = read_score([_page("staffkeys")])
    assert unsolved == ()
    assert _bars(read_musicxml(data)) == _bars(_truth("staffkeys"))
    keys = [staff.keys[0].key.fifths for staff in read_musicxml(data).staves]
    assert keys == [-1, -3, -3]


def test_a_line_with_a_time_signature_and_no_bar_lines_is_cut_by_the_metre():
    data, unsolved = read_score([_page("barless")])
    assert unsolved == ()
    score = read_musicxml(data)
    assert len(score.bars) == 8
    assert {bar.length for bar in score.bars} == {Fraction(3, 4)}
    assert _bars(score) == _bars(_truth("barless"))


def _chord(x, value=3, group=-1, rest=False, staff=0):
    box = Box(x, 44.0, x + 2.3, 46.0)
    glyph = Glyph("rests.3" if rest else "noteheads.s2", box, x, 45.0, 20.0, "Emmentaler-20")
    heads = () if rest else (Head(glyph, 0),)
    return Chord(x, staff, heads, glyph if rest else None, value, 0, 0 if rest else 1, group=group)


def test_a_natural_is_carried_over_the_bar_line_by_a_tie_like_a_sharp():
    """The first note is tied inside the bar only; the last on its line is tied out of it."""
    chords = [(0, _chord(10)), (1, _chord(20)), (2, _chord(30))]
    sharp, natural = Pitch(0, 1, 5), Pitch(1, 0, 5)
    pitches = {0: ((sharp, 0),), 1: ((sharp, 0), (natural, 1)), 2: ()}
    ties = frozenset({(0, 0), (1, 1)})
    line = 5 * 7 + 1
    assert build._tied_alterations([chords], pitches, ties) == {0: {line: 0}}


def _voices_of(monkeypatch, bar, chords):
    monkeypatch.setattr(build, "timed_bar", lambda *_, **__: bar)
    system = System((Staff((40, 42, 44, 46, 48), 10, 200),), ())
    extras = SimpleNamespace(figures=[])
    return build._timed(build._State(), [chords], extras, system, (0.0, 100.0, Fraction(1)))


def test_a_bar_is_flagged_when_its_best_reading_asks_too_much_on_trust(monkeypatch):
    for cost, sure in ((FLAGGED, True), (FLAGGED + 0.1, False)):
        bar = TimedBar([[]], Fraction(1), cost)
        assert _voices_of(monkeypatch, bar, [(0, _chord(10))]) == ([[]], 1, sure)


def test_a_bar_that_cannot_be_timed_keeps_its_notes_and_is_flagged(monkeypatch):
    chords = [(0, _chord(10)), (1, _chord(20))]
    staves, _length, sure = _voices_of(monkeypatch, None, chords)
    assert [lane.entries for lane in staves[0]] == [chords] and not sure
    rest = [(0, replace(_chord(40, rest=True), value=0))]
    staves, _length, sure = _voices_of(monkeypatch, None, rest)
    assert [lane.entries for lane in staves[0]] == [rest] and sure


def test_an_unprinted_rest_inside_a_tuplet_opens_or_closes_it():
    gaps = [Gap(Fraction(1, 12), (3, 2), opens=True), Gap(Fraction(1, 4))]
    first, second = build._hidden(gaps)
    assert (first.tuplet, first.tuplet_start, first.tuplet_stop) == ((3, 2), True, False)
    assert first.hidden and second.hidden and second.tuplet is None


def test_a_grace_note_before_a_later_note_of_a_tuplet_is_in_the_tuplet(monkeypatch):
    """Between the two notes of a duplet stands a grace note: the figure is one for both."""
    monkeypatch.setattr(build, "_grace", lambda *_: Sounding(Fraction(0), grace=True))
    monkeypatch.setattr(
        build, "_sounding", lambda chord, *_: Sounding(chord.length, tuplet=chord.ratio)
    )
    first = replace(_chord(10, group=1), ratio=(2, 3), opens=True)
    second = replace(_chord(30, group=1), ratio=(2, 3), closes=True)
    lane = Lane([(0, first), (2, second)], [[], [], []])
    staff = build._Staff(0, [lane], [(1, replace(_chord(25), small=True))], True)
    bar = Bar()
    where = (Page(0, 210, 297), None, bar)
    build._write_staff(build._State(), where, staff, ({}, None), Fraction(3, 8))
    assert [sound.tuplet for sound in bar.voices["1"]] == [(2, 3)] * 3


def test_a_tuplet_number_half_way_to_another_system_is_for_the_beam_it_stands_at():
    def lines(top):
        return System((Staff((top, top + 2, top + 4, top + 6, top + 8), 10, 200),), ())

    systems = [lines(40), lines(70)]
    beam = Stroke("MLLL", ((20, 62), (32, 62), (32, 63), (20, 63)), filled=True)
    number = Word("3", Box(25, 57, 27, 60), 8.0, "Serif", False, True)  # nearer the upper staff
    alone = Page(0, 210, 297, words=(number,))
    assert build._tuplet_words(alone, systems, 0, 20.0, Outlines(alone, systems)) == {0: [number]}
    stems = tuple(Stroke("ML", ((x, 62), (x, 74)), width=0.2) for x in (20, 26, 32))
    heads = tuple(
        Glyph("noteheads.s2", Box(x - 2.4, 73, x, 75), x - 2.4, 74, 20.0, "Emmentaler-20")
        for x in (20, 26, 32)
    )
    page = replace(alone, strokes=(beam, *stems), glyphs=heads)
    assert build._tuplet_words(page, systems, 0, 20.0, Outlines(page, systems)) == {}
    assert build._tuplet_words(page, systems, 1, 20.0, Outlines(page, systems)) == {0: [number]}


def test_a_bracket_number_near_another_system_is_for_the_notes_its_hooks_turn_to():
    def lines(top):
        return System((Staff((top, top + 2, top + 4, top + 6, top + 8), 10, 200),), ())

    systems = [lines(40), lines(60)]
    number = Word("5", Box(25, 54, 27, 57), 8.0, "Serif", False, True)  # nearer the lower one
    bracket = (((20, 55.5), (24, 55.5)), ((28, 55.5), (32, 55.5)))
    for hook, system in ((54.0, 0), (57.0, 1)):
        ends = (((20, 55.5), (20, hook)), ((32, 55.5), (32, hook)))
        strokes = tuple(Stroke("ML", line) for line in (*bracket, *ends))
        page = Page(0, 210, 297, words=(number,), strokes=strokes)
        outlines = Outlines(page, systems)
        found = [build._tuplet_words(page, systems, n, 20.0, outlines) for n in (0, 1)]
        assert found[system] == {0: [number]} and found[1 - system] == {}


def test_the_rest_of_a_bar_longer_than_a_whole_note_fills_it_and_no_more():
    rest = replace(_chord(40, rest=True), value=0)
    lane = Lane([(0, rest)], [[], [Gap(Fraction(1, 4))]], whole=True)
    bar = Bar()
    joins, marks = Joins(frozenset(), ()), Marks((), (), (), (), (), (), ())
    extras = build._Extras(joins, {}, marks, {}, SystemWords((), (), (), frozenset()), {})
    where = (Page(0, 210, 297), System((), ()), bar)
    staff = build._Staff(0, [lane], [], True)
    build._write_staff(build._State(), where, staff, ({}, extras), Fraction(5, 4))
    (sounds,) = bar.voices.values()
    assert [(sound.length, sound.whole_bar) for sound in sounds] == [(Fraction(5, 4), True)]


def test_a_tie_keeps_the_pitch_whatever_another_voice_prints_since():
    """A sign before a head that two voices share is that of the voice with no tie to it."""
    first, second = _chord(10), _chord(20)
    signed = replace(second, heads=(replace(second.heads[0], alter=-1),))
    pitches = {0: ((Pitch(4, -2, 4), 0),)}
    joins = Joins(frozenset({(0, 0)}), (), {(1, 0): (0, 0)})
    alter = build._held_alter
    assert alter(joins, (1, 0), [(0, first), (1, second)], pitches) == -2
    assert alter(joins, (1, 0), [(0, first), (1, signed)], pitches) is None
    assert alter(joins, (1, 0), [(0, first), (1, signed), (2, second)], pitches) == -2
    assert alter(joins, (2, 0), [(0, first), (1, signed), (2, second)], pitches) is None


def test_the_brackets_of_endings_are_told_to_their_bars():
    """A first ending of two bars; a second one that goes on into the next line of music."""
    state = _State()
    bars = [Bar() for _ in range(6)]
    spans = [(20.0 + 30 * n, 50.0 + 30 * n) for n in range(4)]
    state.part.bars.extend(bars[:4])
    first = Ending("1", 50.2, 109.0, closed=True)
    second = Ending("2", 110.5, 139.8, closed=False)
    build._mark_endings(state, [first, second], spans, bars[:4])
    assert [bar.ending for bar in bars[:4]] == ["", "1", "", "2"]
    assert [bar.ending_stop for bar in bars[:4]] == [False, False, True, False]
    state.part.bars.extend(bars[4:])
    build._mark_endings(state, [Ending("", 25.0, 49.0, closed=False)], spans[:2], bars[4:])
    assert [bar.ending_stop for bar in bars[3:]] == [False, True, False]


def test_an_ending_with_no_bracket_over_the_next_line_stops_with_its_own():
    state = _State()
    bars = [Bar(), Bar()]
    state.part.bars.append(bars[0])
    build._mark_endings(state, [Ending("2", 20.0, 50.0, closed=False)], [(20.0, 50.0)], bars[:1])
    assert not bars[0].ending_stop
    state.part.bars.append(bars[1])
    build._mark_endings(state, [], [(20.0, 50.0)], bars[1:])
    assert bars[0].ending_stop and not bars[1].ending_stop


def _lines(score):
    """Each bar as its number, length and closing line, and the signs that stand inside one."""
    bars = [(bar.number, bar.length, bar.barline) for bar in score.bars]
    return bars, list(score.inner_signs)


def test_a_bar_that_a_sign_cuts_in_two_is_one_bar():
    r"""A repeat or a double bar inside a bar, and a line that ends in one with no bar line.

    The empty bar after the double bar makes room for the upbeat that follows it, and two
    repeats back to back show their two thick lines.
    """
    data, unsolved = read_score([_page("cuts")])
    assert unsolved == ()
    truth, read = _truth("cuts"), read_musicxml(data)
    assert _bars(read) == _bars(truth)
    assert _lines(read) == _lines(truth)
    signs = [sign for _at, sign in read.inner_signs]
    assert signs == [Barline.REPEAT_END, Barline.REPEAT_END_START_THICK, Barline.DOUBLE]
    assert _lines(parse(write_score(read)).score) == _lines(truth)


def test_a_staff_of_one_line_is_read_as_a_rhythm():
    """A tambourine's line between two staves, each in a key of its own."""
    data, unsolved = read_score([_page("oneline")])
    assert unsolved == ()
    truth, read = _truth("oneline"), read_musicxml(data)
    assert _bars(read) == _bars(truth)
    written = parse(write_score(read)).score
    exported = read_musicxml(write_musicxml(read).encode())
    for score in (truth, read, written, exported):
        assert [staff.rhythm for staff in score.staves] == [False, True, False]
        assert [staff.key_at(Fraction(0)).fifths for staff in score.staves] == [-1, 0, -3]


def test_c_clefs_and_a_clef_inside_a_bar_are_read():
    data, _unsolved = read_score([_page("cuts")])
    truth = _truth("cuts")
    assert [staff.clefs for staff in parse(write_score(read_musicxml(data))).score.staves] == [
        staff.clefs for staff in truth.staves
    ]
    assert truth.staves[0].clefs[0].clef is Clef.SOPRANO


def test_an_octave_sign_ends_though_the_next_note_follows_a_gap():
    gap = Sounding(Fraction(1, 4), hidden=True)
    notes = [
        Sounding(Fraction(1, 4), (Pitch(0, 0, 5),), octave=octave, staff=1) for octave in (1, 0, 0)
    ]
    bar = Bar()
    bar.voices["1"] = [notes[0], gap, notes[1], notes[2]]
    _write_octaves([bar])
    assert [sound.octave for sound in bar.voices["1"]] == [1, None, 0, None]


def test_a_page_of_rests_holds_music_when_it_has_a_clef():
    box = Box(20, 40, 24, 50)
    clef, rest = (
        Glyph(name, box, 20, 45, 20.0, "Emmentaler-20") for name in ("clefs.G", "rests.0")
    )
    assert holds_music(Page(0, 210, 297, (clef, rest)))
    assert not holds_music(Page(0, 210, 297, (rest,)))
    assert not holds_music(Page(0, 210, 297, (clef,)))


def _bars_of(*quarters):
    """What was read of a piece whose bars hold so many quarter notes."""
    state = _State(barred=True)
    for count in quarters:
        sounds = [Sounding(Fraction(1, 4), (Pitch(0, 0, 4),)) for _ in range(count)]
        state.part.bars.append(Bar(voices={"1": sounds}))
    return state


def test_a_piece_that_prints_no_metre_has_that_of_its_bars():
    assert _shown_metre(_bars_of(*[3] * 10)) == (3, 4, "")
    assert _shown_metre(_bars_of(*[3] * 9, 5)) == (3, 4, "")
    assert _shown_metre(_bars_of(3, 3, 3, 5)) is None  # its bars do not agree
    assert _shown_metre(_bars_of(*[4] * 10)) is None  # what is read when nothing is printed
    printed = _bars_of(*[3] * 10)
    printed.printed_time = True
    assert _shown_metre(printed) is None


def test_a_bar_costs_least_to_be_short_where_no_metre_is_printed():
    """Then where a line of the page ends in it, or at a repeat sign; most at a plain bar line."""
    plain, double = Boundary(80, 80, False, 1), Boundary(120, 121, False, 2)
    system = System((Staff((40, 42, 44, 46, 48), 10, 200),), (plain, double))
    state = _bars_of(4, 4)
    state.closed = True
    assert _early(state, system, 80) == GUESSED_BAR
    state.printed_time = True
    assert _early(state, system, 80) == SHORT_BAR
    assert _early(state, system, 120.5) == _early(state, system, 200) == CUT_BAR
    assert _early(_State(printed_time=True), system, 80) == CUT_BAR


def test_a_clef_at_the_end_of_a_bar_with_no_notes_is_of_the_bar_after_it():
    signs = Signs((ClefSign(22, 0, Clef.TREBLE, 34), ClefSign(76, 0, Clef.BASS, 22)), (), ())
    assert _end_of_rest(signs, 20, 80) == 76
    assert _end_of_rest(signs, 20, 60) == 60


def test_a_piece_that_prints_no_bar_line_has_the_metre_that_its_lines_tell():
    """Each line is read as one bar; the last may end inside a bar of its own."""
    lines = _bars_of(18, 15, 21, 18, 4)
    lines.barred = False
    assert _shown_metre(lines) == (3, 4, "")


def test_a_time_signature_printed_again_is_told_again():
    system = System((Staff((40, 42, 44, 46, 48), 10, 200),), ())
    signs = Signs((), (), (TimeSign(12.0, 3, 4), TimeSign(90.0, 3, 4)))
    state = _State()
    regions = (0.0, 50.0), (50.0, 80.0), (80.0, 120.0)
    bars = [build._signed_bar(state, signs, system, region) for region in regions]
    assert [bar.time for bar in bars] == [(3, 4, ""), None, (3, 4, "")]


def test_a_staff_whose_bars_are_empty_has_its_clef():
    """A staff hidden on the first lines has, from the start, the clef that it first shows."""
    state = _State(begun=Bar())
    bar = Bar()
    _open_clef(state, 1, [ClefSign(20.0, 1, Clef.BASS, 22)], 30.0, bar)
    assert (state.begun.clefs, bar.clefs) == ({2: Clef.BASS}, {})
    _open_clef(state, 1, [ClefSign(40.0, 1, Clef.ALTO, 28)], 50.0, bar)
    assert bar.clefs == {2: Clef.ALTO}


def test_a_word_in_another_font_beside_a_tuplet_number_does_not_undo_it():
    staff = Staff((40, 42, 44, 46, 48), 10, 200)
    number = Word("5", Box(35, 36, 37, 38), 7.8, "Serif-Italic", False, True)
    for word, count in (
        (Word("pizz.", Box(38, 36, 46, 38.5), 9.9, "Serif", False, False), 1),
        (Word("Ped.", Box(38, 36, 46, 38.5), 7.8, "Serif-Italic", False, True), 0),
    ):
        page = Page(0, 210, 297, words=(number, word))
        systems = [System((staff,), ())]
        found = build._tuplet_words(page, systems, 0, 20.0, Outlines(page, systems))
        assert sum(map(len, found.values())) == count


@pytest.mark.parametrize("name", ["again", "hymn", "slashes"])
def test_the_fixtures_of_repeat_signs_and_of_shared_staves_read_as_their_sources(name):
    """Beats and bars said again by a sign; chords whose stem crosses the staves; two voices."""
    data, unsolved = read_score([_page(name)])
    assert unsolved == ()
    assert _bars(read_musicxml(data)) == _bars(_truth(name))


def test_all_that_a_leaf_of_a_book_says_around_its_music_is_read():
    """Titles, texts, margins, a range of tempo, a sign that reminds, a rest for a whole bar."""
    data, unsolved = read_score([_page("leaf")])
    score, truth = parse(write_score(read_musicxml(data))).score, _truth("leaf")
    assert unsolved == () and _bars(score) == _bars(truth)
    fields = ("dedication", "title", "subtitle", "subsubtitle", "composer", "poet", "piece")
    assert [score.header_field(name) for name in fields] == [
        truth.header_field(name) for name in fields
    ]
    for name in ("first_page", "first_page_numbered", "page_number_place"):
        assert getattr(score, name) == getattr(truth, name), name
    for name in ("head", "footer"):
        lines = [
            [(line.text, line.side, line.style, line.beside) for line in getattr(each, name)]
            for each in (score, truth)
        ]
        assert lines[0] == lines[1], name
    assert [(p.text, p.italic) for p in score.paragraphs] == [
        (p.text, p.italic) for p in truth.paragraphs
    ]
    marks = [[(m.text, m.beat, m.per_minute, m.up_to) for m in s.tempos] for s in (score, truth)]
    assert marks[0] == marks[1] == [("Andante", Fraction(3, 8), 44, 52)]
    forced = [note for event in score.events() for note in event.notes if note.forced_accidental]
    assert [note.pitch.alter for note in forced] == [-1]
    assert not any(event.texts for event in score.events()), "no number or footer at a note"


def _sung(score):
    return [(e.onset, s.verse, s.text) for e in score.events() for s in e.lyrics]


def test_the_lyrics_of_the_lower_voice_are_read_and_written_for_it():
    """The slur of the upper voice holds no syllable of the lower one's."""
    score = read_musicxml(read_score([_page("hymn")])[0])
    assert _sung(score) == _sung(_truth("hymn"))
    written = write_score(score)
    assert written.count('\\lyricsto "staff1voice2"') == 2
    assert _sung(parse(written).score) == _sung(score)


def test_the_slashes_page_has_its_slurs_octave_signs_metres_and_tempos():
    """Slurs after a repeated beat, an 8va that ends after a repeated bar, 3+2 over 8."""
    data, truth = read_score([_page("slashes")])[0], _truth("slashes")
    score = read_musicxml(data)
    for side in ("slur_starts", "slur_ends"):
        begun = [[e.onset for e in each.events() if getattr(e, side)] for each in (score, truth)]
        assert begun[0] == begun[1] != [], side
    assert re.findall(r'octave-shift type="(\w+)"', data.decode()) == ["down", "stop"] * 2
    metres = [
        [(c.position, c.time.numerator, c.time.denominator) for c in s.times]
        for s in (score, truth)
    ]
    assert metres[0] == metres[1] and len(metres[0]) == 3
    marks = [[(m.text, m.beat, m.per_minute) for m in s.tempos] for s in (score, truth)]
    assert (
        marks[0]
        == marks[1]
        == [
            ("Andante", Fraction(1, 4), 60),
            ("Allegro", Fraction(1, 4), 120),
            ("", Fraction(2), 60),
        ]
    )


def test_a_repeat_sign_with_nothing_to_repeat_takes_no_slur_of_the_next_line(monkeypatch):
    monkeypatch.setattr(again, "_last", lambda *_: [])
    score, truth = read_musicxml(read_score([_page("slashes")])[0]), _truth("slashes")
    begun = [[e.onset for e in each.events() if e.slur_starts] for each in (score, truth)]
    assert begun[0] == begun[1]


def test_a_slur_over_a_repeated_beat_is_on_every_time_it_is_played():
    score = read_musicxml(read_score([_page("again")])[0])
    begun = [e.onset for e in score.events() if e.slur_starts]
    assert begun == [e.onset for e in _truth("again").events() if e.slur_starts]
    assert len(begun) == 2


def _way(score):
    """How each note's stem goes, and the height each rest is set at, staff by staff in time."""
    ups = turned(score).up
    return sorted(
        (
            staff.number,
            event.onset,
            [note.pitch.midi for note in event.notes],
            event.rest_pitch.diatonic if event.rest_pitch else 0,
            bool(event.notes) and has_stem(event.duration) and ups[event.id],
        )
        for staff in score.staves
        for voice in staff.voices
        for event in voice.events
        if event.kind is not EventKind.SKIP
    )


def test_stems_voices_and_rests_are_written_as_the_page_turns_them():
    """Stems turned against the pitch, voices that change sides, rests set at a height."""
    data, unsolved = read_score([_page("turned")])
    text, truth = write_score(read_musicxml(data)), _truth("turned")
    assert unsolved == () and _way(parse(text).score) == _way(truth)
    assert len({height for *_, height, _up in _way(truth) if height}) == 3
    commands = re.findall(r"\\(stem\w+|\w+Voice|voice\w+|rest)", text)
    assert Counter(commands) == {
        "stemUp": 2,
        "stemNeutral": 1,
        "stemDown": 2,
        "rest": 3,
        "voiceOne": 2,
        "voiceTwo": 2,
        "oneVoice": 2,
    }


def test_a_chord_is_told_the_side_of_each_of_its_ties():
    joins = Joins(frozenset({(0, 0), (0, 1)}), (), tie_sides={(0, 0): -1, (0, 1): 1})
    marks = Marks((), (), (), (), (), (), ())
    extras = build._Extras(joins, {}, marks, {}, SystemWords((), (), (), frozenset()), {})
    pitches = {0: ((Pitch(0, 0, 4), 1), (Pitch(4, 0, 4), 0), (Pitch(0, 0, 5), 2))}
    sound = build._sounding(_chord(10), 0, (pitches, extras), 1)
    assert (sound.ties, sound.tie_sides) == ((True, True, False), (1, -1, 0))

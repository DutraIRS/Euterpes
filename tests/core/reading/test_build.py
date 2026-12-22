"""A page of symbols written out as a score."""

from collections import Counter
from pathlib import Path

import pytest

from euterpes.core.importers import read_musicxml
from euterpes.core.lilypond import parse
from euterpes.core.model import Barline
from euterpes.core.reading.build import _offsets, holds_music, read_score
from euterpes.core.reading.page import Box, Glyph, Page, from_json
from euterpes.core.reading.staves import Staff, System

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


def test_the_final_bar_line_is_written():
    score = read_musicxml(read_score([_page("glyphs")])[0])
    assert score.bars[-1].barline is Barline.FINAL


def test_a_page_without_staves_is_skipped_and_no_music_at_all_is_refused():
    data, _unsolved = read_score([Page(0, 210, 297), _page("glyphs")])
    assert len(read_musicxml(data).bars) == 4
    with pytest.raises(ValueError):
        read_score([Page(0, 210, 297)])


def test_systems_of_different_staves_are_refused():
    with pytest.raises(ValueError):
        read_score([_page("glyphs"), _page("piano")])


def _clefs_page(signs, top=40.0):
    """A page whose staves, one under another, open with the clefs ``signs`` (G, F or C)."""
    staves, glyphs = [], []
    for number, sign in enumerate(signs):
        line = top + 20.0 * number
        staves.append(Staff(tuple(line + 1.75 * n for n in range(5)), 20.0, 180.0))
        box = Box(21.0, line, 25.0, line + 7.0)
        glyphs.append(Glyph(f"clefs.{sign}", box, 21.0, line + 3.5, 20.0, "Emmentaler-20"))
    return Page(0, 210, 297, tuple(glyphs)), System(tuple(staves), ())


def test_a_system_of_the_staves_that_play_is_a_window_of_the_widest_systems_staves():
    """A song's piano alone, while the voice rests, is its last two staves, by their clefs."""
    full = _clefs_page("GGF")
    piano = _clefs_page("GF")
    assert _offsets([piano, full, full]) == [1, 0, 0]
    organ = _clefs_page("GFF")
    assert _offsets([organ, _clefs_page("GF"), organ]) == [0, 0, 0]


def test_fewer_staves_are_refused_unless_the_clefs_name_one_window_and_the_full_system_follows():
    full = _clefs_page("GGG")
    with pytest.raises(ValueError):  # three clefs alike: no window is the one
        _offsets([_clefs_page("GG"), full])
    assert _offsets([_clefs_page("GGF"), _clefs_page("GF")]) == [0, 1]  # the last system
    with pytest.raises(ValueError):  # a part printed after the score
        _offsets([_clefs_page("GGF"), _clefs_page("GF"), _clefs_page("GF")])
    with pytest.raises(ValueError):  # a lone staff is no window
        _offsets([_clefs_page("G"), _clefs_page("GGF")])


def test_two_pages_follow_one_another():
    data, _unsolved = read_score([_page("glyphs"), _page("glyphs")])
    score = read_musicxml(data)
    assert len(score.bars) == 8
    assert len(score.staves[0].keys) == 1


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


def test_the_first_line_is_indented():
    _, read, _ = _pages_scores()
    assert read.indents_mm[0] == pytest.approx(10, abs=0.3)


def test_every_line_knows_where_its_bar_lines_stand():
    _, read, _ = _pages_scores()
    places = read.system_places
    assert [len(place.bar_edges) for place in places] == [2, 3, 2]
    space = read.staff_size * 25.4 / 72 / 4
    widths = [113.8, 123.8, 123.8]
    for place, width in zip(places, widths, strict=True):
        assert place.bar_edges[-1] * space == pytest.approx(width, abs=1.0)

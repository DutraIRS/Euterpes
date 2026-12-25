"""Importing ABC and MEI, both read through the MusicXML reader."""

from fractions import Fraction

import pytest

from euterpes.core.importers import read_abc, read_mei, write_score
from euterpes.core.importers.abc import AbcError
from euterpes.core.importers.mei import MeiError
from euterpes.core.lilypond import parse
from euterpes.core.model import Barline, Clef, EventKind, GroupKind
from euterpes.core.pitch import Key

F = Fraction

REEL = """X:1
T:Speed the Plough
T:A reel
C:Trad.
M:4/4
L:1/8
Q:1/4=120
K:G
|:GABc dedB|dedB dedB|c2ec B2dB|1 c2A2 A2BA:|2 c2A2 A4|]
"""


def pitches(score):
    return [
        (event.onset, event.length, [note.pitch.name() for note in event.notes])
        for event in score.events()
        if event.kind is EventKind.NOTE
    ]


def reads_back(score):
    """The score written as LilyPond and read again, with nothing the reader cannot follow."""
    document = parse(write_score(score))
    assert [d.text() for d in document.diagnostics] == []
    return document.score


# ABC ------------------------------------------------------------------------------------------


def test_an_abc_tune_brings_its_header_metre_key_and_tempo():
    (score,) = read_abc(REEL)
    assert dict(score.header) == {
        "title": "Speed the Plough",
        "subtitle": "A reel",
        "composer": "Trad.",
    }
    assert score.times[0].time.numerator == 4
    assert score.staves[0].keys[0].key == Key(1)
    assert score.tempos[0].per_minute == 120


def test_abc_letters_and_marks_give_octaves_and_the_key_gives_sharps():
    (score,) = read_abc("X:1\nL:1/4\nK:D\nC c c' C, f F|\n")
    names = [notes for _onset, _length, notes in pitches(score)]
    assert names == [["C#4"], ["C#5"], ["C#6"], ["C#3"], ["F#5"], ["F#4"]]


def test_an_abc_accidental_holds_to_the_end_of_its_bar():
    (score,) = read_abc("X:1\nM:4/4\nL:1/4\nK:C\n^F F =F F|F4|\n")
    names = [notes[0] for _onset, _length, notes in pitches(score)]
    assert names == ["F#4", "F#4", "F4", "F4", "F4"]


@pytest.mark.parametrize(
    ("body", "names"),
    [
        ("^F4-|F2 F2|", [["F#4"], ["F#4"], ["F4"]]),
        ("^F4-|F4-|F4|", [["F#4"], ["F#4"], ["F#4"]]),
        ("[^C_e]4-|[Ce]2 [Ce]2|", [["C#4", "Eb5"], ["C#4", "Eb5"], ["C4", "E5"]]),
        ("^F4-|{g}F4|", [["F#4"], ["G5"], ["F#4"]]),
        ("^F4-|=F4|", [["F#4"], ["F4"]]),
        ("^F4|F4|", [["F#4"], ["F4"]]),
    ],
)
def test_an_abc_accidental_goes_with_its_tie_over_the_bar_line(body, names):
    (score,) = read_abc(f"X:1\nM:4/4\nL:1/4\nK:C\n{body}\n")
    assert [notes for _onset, _length, notes in pitches(score)] == names


def test_abc_lengths_broken_rhythm_rests_and_chords():
    (score,) = read_abc("X:1\nM:4/4\nL:1/8\nK:C\nC2 D/E/ F>G z2 [CEG]2|\n")
    found = [(e.length, len(e.notes)) for e in score.events()]
    assert found == [
        (F(1, 4), 1),
        (F(1, 16), 1),
        (F(1, 16), 1),
        (F(3, 16), 1),
        (F(1, 16), 1),
        (F(1, 4), 0),
        (F(1, 4), 3),
    ]


def test_a_length_no_note_value_makes_is_tied_notes():
    (score,) = read_abc("X:1\nM:4/4\nL:1/8\nK:C\nC5 D3|\n")
    first, second, third = list(score.events())[:3]
    assert (first.length, second.length) == (F(1, 2), F(1, 8))
    assert first.notes[0].tie and not second.notes[0].tie
    assert third.notes[0].pitch.name() == "D4"


def test_abc_ties_slurs_triplets_and_decorations():
    (score,) = read_abc("X:1\nM:2/4\nL:1/8\nK:C\n(3cde !p!.f2- | (f2 Hg2) |\n")
    events = list(score.events())
    assert [e.length for e in events[:3]] == [F(1, 12)] * 3
    assert events[0].tuplets and events[0].tuplets[0].numerator == 3
    assert events[3].dynamic == "p" and "staccato" in events[3].articulations
    assert events[3].notes[0].tie
    assert events[4].slur_starts == 1 and events[5].slur_ends == 1
    assert "fermata" in events[5].articulations
    reads_back(score)


def test_abc_repeats_and_numbered_endings_become_voltas():
    (score,) = read_abc(REEL)
    assert [volta.label for volta in score.voltas] == ["1.", "2."]
    assert any(bar.barline is Barline.REPEAT_END for bar in score.bars)
    text = write_score(score)
    assert "\\repeat volta 2" in text and "\\alternative" in text
    reads_back(score)


@pytest.mark.parametrize(
    "body",
    [
        "|:abcd:|[1 efga:|[2 gabc'|]",
        "|:abcd:|1 efga:|2 gabc'|]",
        "abcd :| [1 efga :| [2 gabc'|]",
        "|:abcd::[1 efga:|[2 gabc'|]",
        "|:abcd:|\n[1 efga:|\n[2 gabc'|]",
    ],
)
def test_a_repeat_marked_again_before_the_first_ending_is_the_same_repeat(body):
    (score,) = read_abc(f"X:1\nM:4/4\nL:1/4\nK:C\n{body}\n")
    assert "\\repeat volta 2" in write_score(score)
    played = reads_back(score).play_order
    assert [(section.start, section.end) for section in played] == [(0, 2), (0, 1), (2, 3)]


def test_abc_voices_become_staves_with_their_clefs_and_names():
    text = """X:2
T:Duet
M:3/4
L:1/4
V:1 name="Flute"
V:2 clef=bass
K:Dm
V:1
d e f|a3|]
V:2
D, E, F,|A,3|]
"""
    (score,) = read_abc(text)
    assert len(score.staves) == 2
    assert score.staves[0].instrument == "Flute"
    assert score.staves[1].clefs[0].clef is Clef.BASS
    assert score.staves[1].keys[0].key == Key(-1, "minor")
    reads_back(score)


def test_abc_lyrics_go_under_the_notes_of_the_line_above():
    (score,) = read_abc("X:1\nM:3/4\nL:1/4\nK:C\nC D E|G3|\nw:Hel-lo my love\n")
    sung = [(e.lyrics[0].text, e.lyrics[0].hyphen) for e in score.events() if e.lyrics]
    assert sung == [("Hel", True), ("lo", False), ("my", False), ("love", False)]


def test_an_abc_pickup_and_every_tune_of_a_book():
    book = "X:1\nT:One\nM:3/4\nL:1/4\nK:C\nC|D E F|\n\nX:2\nT:Two\nK:G\nG4|\n"
    first, second = read_abc(book)
    assert first.bars[0].end - first.bars[0].start == F(1, 4)
    assert dict(second.header)["title"] == "Two"


def test_abc_without_tunes_is_refused():
    with pytest.raises(AbcError):
        read_abc("just some words")
    with pytest.raises(AbcError):
        read_abc("X:1\nT:Empty\nK:C\n")


# MEI ------------------------------------------------------------------------------------------

MEI = b"""<?xml version="1.0" encoding="UTF-8"?>
<mei xmlns="http://www.music-encoding.org/ns/mei" meiversion="5.0">
 <meiHead><fileDesc><titleStmt><title>Little Piece</title>
  <title type="subordinate">for piano</title>
  <respStmt><persName role="composer">Anon.</persName></respStmt></titleStmt></fileDesc></meiHead>
 <music><body><mdiv><score>
  <scoreDef meter.count="3" meter.unit="4" key.sig="1s" key.mode="major">
   <staffGrp symbol="brace">
    <staffDef n="1" lines="5" clef.shape="G" clef.line="2"/>
    <staffDef n="2" lines="5"><clef shape="F" line="4"/></staffDef>
   </staffGrp>
  </scoreDef>
  <section>
   <measure n="1" left="rptstart">
    <staff n="1"><layer n="1">
     <note xml:id="n1" pname="g" oct="4" dur="4" dots="1" artic="stacc"/>
     <note xml:id="n2" pname="f" oct="4" dur="8" accid="n"/>
     <chord xml:id="c1" dur="4"><note pname="e" oct="4"/><note pname="g" oct="4" tie="i"/></chord>
    </layer></staff>
    <staff n="2"><layer n="1"><note pname="g" oct="2" dur="2" dots="1"/></layer></staff>
    <slur startid="#n1" endid="#c1"/>
    <dynam staff="1" tstamp="1">p</dynam>
    <tempo staff="1" tstamp="1" mm="96" mm.unit="4">Andante</tempo>
   </measure>
   <ending n="1">
   <measure n="2" right="rptend">
    <staff n="1"><layer n="1">
     <note pname="g" oct="4" dur="4"/>
     <tuplet num="3" numbase="2"><note xml:id="t1" pname="a" oct="4" dur="8"/>
      <note pname="b" oct="4" dur="8"/><note xml:id="t3" pname="c" oct="5" dur="8"/></tuplet>
     <rest dur="4"/>
    </layer></staff>
    <staff n="2"><layer n="1"><mRest/></layer></staff>
    <hairpin form="cres" startid="#t1" endid="#t3"/>
   </measure>
   </ending>
   <ending n="2">
   <measure n="3" right="end">
    <staff n="1"><layer n="1"><note pname="g" oct="4" dur="2" dots="1" fermata="above">
     <verse n="1"><syl>la</syl></verse></note></layer></staff>
    <staff n="2"><layer n="1"><note pname="f" oct="2" dur="2" dots="1" accid.ges="s"/>
    </layer></staff>
   </measure>
   </ending>
  </section>
 </score></mdiv></body></music>
</mei>
"""


def test_an_mei_score_brings_its_header_staves_key_and_metre():
    (score,) = read_mei(MEI)
    assert dict(score.header) == {
        "title": "Little Piece",
        "subtitle": "for piano",
        "composer": "Anon.",
    }
    assert len(score.staves) == 2
    assert score.groups[0].kind is GroupKind.BRACE
    assert score.staves[1].clefs[0].clef is Clef.BASS
    assert score.staves[0].keys[0].key == Key(1)
    assert score.times[0].time.numerator == 3
    assert score.tempos[0].per_minute == 96 and score.tempos[0].text == "Andante"


def test_mei_notes_chords_accidentals_and_ties():
    (score,) = read_mei(MEI)
    upper = [e for e in score.staves[0].voices[0].events]
    assert [e.length for e in upper[:3]] == [F(3, 8), F(1, 8), F(1, 4)]
    assert upper[1].notes[0].pitch.name() == "F4"  # the natural against the key's sharp
    assert [n.pitch.name() for n in upper[2].notes] == ["E4", "G4"]
    assert upper[2].notes[1].tie and not upper[2].notes[0].tie
    lower = list(score.staves[1].voices[0].events)
    assert lower[-1].notes[0].pitch.name() == "F#2"  # sounding accidental
    assert lower[1].kind is EventKind.MEASURE_REST


def test_mei_marks_slurs_tuplets_and_lyrics():
    (score,) = read_mei(MEI)
    upper = list(score.staves[0].voices[0].events)
    assert "staccato" in upper[0].articulations and upper[0].dynamic == "p"
    assert upper[0].slur_starts == 1 and upper[2].slur_ends == 1
    triplet = upper[4:7]
    assert [e.length for e in triplet] == [F(1, 12)] * 3
    assert triplet[0].tuplets[0].numerator == 3
    assert triplet[0].hairpin_start == "cresc" and triplet[2].hairpin_end
    assert "fermata" in upper[-1].articulations and upper[-1].lyrics[0].text == "la"


def test_mei_dynamics_and_hairpins_keep_their_side_of_the_staff():
    over = MEI.replace(b"<dynam ", b'<dynam place="above" ')
    over = over.replace(b"<hairpin ", b'<hairpin place="above" ')
    for text, above in ((MEI, False), (over, True)):
        (score,) = read_mei(text)
        upper = score.staves[0].voices[0].events
        assert upper[0].dynamic_above is above and upper[4].hairpin_above is above


def test_mei_repeats_and_endings_become_voltas():
    (score,) = read_mei(MEI)
    assert [volta.label for volta in score.voltas] == ["1.", "2."]
    assert "\\repeat volta 2" in write_score(score)
    reads_back(score)


def test_what_is_not_mei_is_refused():
    with pytest.raises(MeiError, match="not well-formed"):
        read_mei(b"<mei")
    with pytest.raises(MeiError, match="not an MEI"):
        read_mei(b"<score-partwise/>")
    with pytest.raises(MeiError, match="no music"):
        read_mei(b'<mei xmlns="http://www.music-encoding.org/ns/mei"/>')


# Files built oddly or to do harm ---------------------------------------------------------------


def test_an_abc_tuplet_in_the_time_of_no_notes_is_read_as_plain_notes():
    (score,) = read_abc("X:1\nL:1/8\nK:C\n(3:0CDE|\n")
    assert [length for _onset, length, _names in pitches(score)] == [F(1, 8)] * 3


@pytest.mark.parametrize(
    ("tune", "message"),
    [
        ("Z99999999|", "longer than 10000 bars"),
        ("Z9999|Z9999|", "longer than 10000 bars"),
        ("C|" * 10_001, "longer than 10000 bars"),
        ("C99999999|", "longer than 16 whole notes"),
        ("(2:99999999CD|", "longer than 16 whole notes"),
    ],
)
def test_a_few_characters_of_abc_cannot_ask_for_millions_of_bars_or_notes(tune, message):
    with pytest.raises(AbcError, match=message):
        read_abc(f"X:1\nK:C\n{tune}\n")
    with pytest.raises(AbcError, match="longer than 16 whole notes"):
        read_abc("X:1\nL:9999/1\nK:C\nC|\n")


def test_octaves_and_dots_beyond_reason_are_brought_within_it():
    (score,) = read_mei(_mei('<note pname="c" oct="999" dur="4" dots="999"/>'))
    (event,) = [event for event in score.events() if event.notes]
    assert (event.notes[0].pitch.octave, event.duration.dots) == (9, 8)
    (score,) = read_abc("X:1\nL:1/4\nK:C\nc" + "'" * 99 + " C" + "," * 99 + "|\n")
    assert [names for _onset, _length, names in pitches(score)] == [["C9"], ["C-1"]]


def test_a_bar_rest_of_a_metre_longer_than_any_piece_is_refused():
    huge = _mei("<mRest/>").replace(b'meter.count="4"', b'meter.count="100000"')
    with pytest.raises(ValueError, match="longer than 20000 bars"):
        read_mei(huge)
    with pytest.raises(ValueError, match="longer than 20000 bars"):
        read_abc("X:1\nM:100000/4\nK:C\nZ|\n")


def test_long_abc_notes_and_bar_rests_within_reason_are_read():
    (score,) = read_abc("X:1\nM:4/4\nL:1/8\nK:C\nZ4|C64|\n")
    assert len(score.bars) == 5
    assert sum(length for _onset, length, _names in pitches(score)) == 8


def _mei(layer: str, controls: str = "", key: str = "") -> bytes:
    return (
        '<mei xmlns="http://www.music-encoding.org/ns/mei"><music><body><mdiv><score>'
        f'<scoreDef meter.count="4" meter.unit="4" {key}><staffGrp>'
        '<staffDef n="1" lines="5" clef.shape="G" clef.line="2"/></staffGrp></scoreDef>'
        f'<section><measure n="1"><staff n="1"><layer n="1">{layer}</layer></staff>{controls}'
        "</measure></section></score></mdiv></body></music></mei>"
    ).encode()


def _mei_measures(*layers: str, controls: str = "") -> bytes:
    """A piece of one staff, a measure for each layer; ``controls`` go in the first measure."""
    measures = "".join(
        f'<measure n="{number}"><staff n="1"><layer n="1">{layer}</layer></staff>'
        f"{controls if number == 1 else ''}</measure>"
        for number, layer in enumerate(layers, 1)
    )
    one = _mei("").decode()
    start, end = one.index("<section>") + len("<section>"), one.index("</section>")
    return (one[:start] + measures + one[end:]).encode()


@pytest.mark.parametrize("tie", ["attribute", "element"])
def test_an_mei_accidental_goes_with_its_tie_over_the_bar_line(tie):
    first = '<note xml:id="a" pname="f" oct="4" dur="1" accid="s" {}/>'
    second = '<note xml:id="b" pname="f" oct="4" dur="2" {}/><note pname="f" oct="4" dur="2"/>'
    if tie == "attribute":
        data = _mei_measures(first.format('tie="i"'), second.format('tie="t"'))
    else:
        data = _mei_measures(
            first.format(""), second.format(""), controls='<tie startid="#a" endid="#b"/>'
        )
    (score,) = read_mei(data)
    assert [names for _onset, _length, names in pitches(score)] == [["F#4"], ["F#4"], ["F4"]]


def test_an_mei_rest_of_several_bars_lasts_all_of_them():
    data = _mei_measures('<multiRest num="3"/>', '<note pname="c" oct="4" dur="1"/>')
    (score,) = read_mei(data)
    assert len(score.bars) == 4
    assert [onset for onset, _length, _names in pitches(score)] == [3]
    assert sum(event.length for event in score.events() if not event.notes) == 3


def test_an_mei_repeated_measure_sign_plays_the_measure_before():
    bar = "".join(f'<note pname="{name}" oct="4" dur="4"/>' for name in "cdef")
    (score,) = read_mei(_mei_measures(bar, "<mRpt/>", "<mRpt/>"))
    found = [names[0] for _onset, _length, names in pitches(score)]
    assert found == ["C4", "D4", "E4", "F4"] * 3
    assert len(reads_back(score).bars) == 3


def test_an_mei_tuplet_of_no_notes_is_read_as_plain_notes():
    eighths = (
        '<note xml:id="a" pname="c" oct="4" dur="8"/><note xml:id="b" pname="d" oct="4" dur="8"/>'
    )
    for data in (
        _mei(f'<tuplet num="0" numbase="2">{eighths}</tuplet>'),
        _mei(f'<tuplet num="3" numbase="0">{eighths}</tuplet>'),
        _mei(eighths, '<tupletSpan num="0" numbase="2" startid="#a" endid="#b"/>'),
    ):
        (score,) = read_mei(data)
        assert [length for _onset, length, _names in pitches(score)] == [F(1, 8)] * 2


def test_an_mei_mark_at_a_beat_that_divides_by_nought_is_left_out():
    (score,) = read_mei(
        _mei('<note pname="c" oct="4" dur="1"/>', '<dynam staff="1" tstamp="1/0">p</dynam>')
    )
    assert [names for _onset, _length, names in pitches(score)] == [["C4"]]


def test_mei_nested_past_any_real_music_is_refused():
    deep = "<beam>" * 1200 + '<note pname="c" oct="4" dur="8"/>' + "</beam>" * 1200
    with pytest.raises(MeiError, match="nested too deeply"):
        read_mei(_mei(deep))
    shallow = "<beam>" * 5 + '<note pname="c" oct="4" dur="8"/>' + "</beam>" * 5
    assert pitches(read_mei(_mei(shallow))[0])[0][2] == ["C4"]


def test_an_mei_key_of_millions_of_sharps_is_left_out_at_once():
    notes = '<note pname="f" oct="4" dur="4"/>' * 4
    for signature in ("999999999s", "9" * 5000 + "f", "8s"):
        (score,) = read_mei(_mei(notes, key=f'key.sig="{signature}"'))
        assert [names for _onset, _length, names in pitches(score)] == [["F4"]] * 4
    (score,) = read_mei(_mei(notes, key='key.sig="07s"'))
    assert pitches(score)[0][2] == ["F#4"]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
def test_mei_that_declares_entities_is_refused_before_they_are_expanded(encoding):
    laughs = (
        '<?xml version="1.0"?><!DOCTYPE mei [<!ENTITY a "aaaaaaaaaa">'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>'
    )
    data = laughs + _mei('<note pname="c" oct="4" dur="1"/>', "<dir>&b;</dir>").decode()
    if encoding == "utf-16":
        data = data.replace('version="1.0"', 'version="1.0" encoding="UTF-16"')
    with pytest.raises(MeiError, match="declares XML entities"):
        read_mei(data.encode(encoding))

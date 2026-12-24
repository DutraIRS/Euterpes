"""Importing MusicXML, MIDI and LilyPond in TeX, and writing scores back as LilyPond."""

import io
import re
import zipfile
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from euterpes.core.duration import Duration
from euterpes.core.engraving import metrics
from euterpes.core.importers import lilypond_fragments, read_midi, read_musicxml, write_score
from euterpes.core.importers.fit import quintupled
from euterpes.core.importers.midi import MidiError, parse_midi
from euterpes.core.importers.musicxml import MusicXmlError
from euterpes.core.importers.notate import note_values, pieces, silences
from euterpes.core.importers.writing import write_duration, write_key, write_pitch
from euterpes.core.lilypond import parse
from euterpes.core.midifile import write_midi
from euterpes.core.model import Barline, Event, EventKind, GroupKind, Note, Score, TempoMark
from euterpes.core.pitch import Key, Pitch
from euterpes.core.playback import PlayedNote
from tests.builders import melody, score, simple_score, staff

F = Fraction
MINUET = Path(__file__).resolve().parents[2] / "fixtures" / "musicxml" / "minuet.musicxml"


def sounding(text: str) -> list[tuple[Fraction, Fraction, list[str]]]:
    """What a LilyPond text says, as (onset, length, pitches) per event."""
    document = parse(text)
    assert [d.text() for d in document.diagnostics] == []
    return [(e.onset, e.length, [n.pitch.name() for n in e.notes]) for e in document.score.events()]


# Notating lengths -----------------------------------------------------------------------------


def test_lengths_become_plain_or_dotted_values_longest_first():
    assert note_values(F(1)) == [Duration(0)]
    assert note_values(F(3, 8)) == [Duration(2, 1)]
    assert note_values(F(5, 8)) == [Duration(1), Duration(3)]
    assert note_values(F(7, 16)) == [Duration(2, 2)]


def test_a_length_crossing_a_bar_line_is_cut_there():
    found = pieces(F(3, 4), F(1, 2), [F(1), F(2)])
    assert [(p.onset, p.duration) for p in found] == [(F(3, 4), Duration(2)), (F(1), Duration(2))]


@given(st.integers(1, 64), st.integers(0, 63))
def test_pieces_add_up_and_never_cross_a_bar_line(sixteenths, start):
    onset, length = F(start, 16), F(sixteenths, 16)
    bar_lines = [F(n) for n in range(1, 10)]
    found = pieces(onset, length, bar_lines)
    assert sum((p.length for p in found), F(0)) == length
    for piece in found:
        assert not any(piece.onset < line < piece.onset + piece.length for line in bar_lines)


# Writing --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "written"),
    [
        ("C4", "c"),
        ("C5", "c'"),
        ("C3", "c,"),
        ("F#4", "fis"),
        ("Bb2", "bes,,"),
        ("Eb4", "es"),
        ("Ab4", "as"),
        ("Ebb4", "eses"),
        ("C##4", "cisis"),
    ],
)
def test_pitches_are_written_in_dutch_inside_fixed_c(name, written):
    assert write_pitch(Pitch.parse(name)) == written


@pytest.mark.parametrize(
    ("duration", "written"),
    [
        (Duration(2), "4"),
        (Duration(3, 1), "8."),
        (Duration(-1), "\\breve"),
        (Duration(0, 0, F(3, 4)), "1*3/4"),
        (Duration(0, 0, F(3)), "1*3"),
    ],
)
def test_durations(duration, written):
    assert write_duration(duration) == written


@pytest.mark.parametrize(
    ("key", "written"),
    [
        (Key(0), "\\key c \\major"),
        (Key(1), "\\key g \\major"),
        (Key(-3), "\\key es \\major"),
        (Key(0, "minor"), "\\key a \\minor"),
        (Key(-1, "minor"), "\\key d \\minor"),
        (Key(6), "\\key fis \\major"),
    ],
)
def test_keys(key, written):
    assert write_key(key) == written


def test_a_written_score_reads_back_the_same():
    original = score(
        staff(
            melody("C4:1/4 D4:1/8 E4:1/8 r:1/4 G4+B4:1/4~ G4+B4:1/2 A4:1/12 B4:1/12 C5:1/12 D5:1/4")
        ),
        time=(3, 4),
        tempo=90,
        header=(("title", 'The "Test"'),),
    )
    text = write_score(original)
    assert 'title = "The \\"Test\\""' in text
    assert sounding(text) == [
        (e.onset, e.length, [n.pitch.name() for n in e.notes]) for e in original.events()
    ]


def test_two_voices_on_a_staff_are_written_as_voices():
    original = score(
        staff(melody("E5:1/2 F5:1/2", voice=1), melody("C4:1/4 r:1/4 D4:1/2", voice=2))
    )
    text = write_score(original)
    assert "\\voiceOne" in text and "\\voiceTwo" in text
    document = parse(text)
    assert sorted(v.number for v in document.score.staves[0].voices) == [1, 2]


def _voice_words(text):
    """The voices written, each with its bars and what is said of its number between them."""
    voices = re.findall(r"\\new Voice \{(.*?)\n  *\}", text, re.DOTALL)
    return [re.findall(r"\\(?:one|voice)\w+|\|", voice) for voice in voices]


def test_a_voice_alone_on_the_staff_through_a_bar_is_written_there_as_the_only_one():
    """Its stems follow the pitch there, and its rests stand in the middle of the staff."""
    upper = melody("E5:1 r:1/2 F5:1/2 E5:1 E5:1", voice=1)
    lower = melody("C4:1 s:1 s:1 C4:1", voice=2)
    text = write_score(score(staff(upper, lower)))
    one, two = _voice_words(text)
    assert one == ["\\voiceOne", "|", "\\oneVoice", "|", "|", "\\voiceOne", "|"]
    assert two == ["\\voiceTwo", "|", "|", "|", "|"], "nothing is said where it is silent"
    read = parse(text).score.staves[0].voices[0]
    assert [read.number_at(event) for event in read.events] == [1, 0, 0, 0, 1]


def test_a_voice_that_begins_alone_is_not_numbered_until_another_joins_it():
    upper = melody("E5:1 E5:1", voice=1)
    text = write_score(score(staff(upper, melody("s:1 C4:1", voice=2))))
    assert _voice_words(text) == [["|", "\\voiceOne", "|"], ["|", "\\voiceTwo", "|"]]
    # A rest that is printed is another voice's as much as a note is.
    text = write_score(score(staff(upper, melody("r:1 C4:1", voice=2))))
    assert _voice_words(text) == [["\\voiceOne", "|", "|"], ["\\voiceTwo", "|", "|"]]
    # And a note that sounds on from the bar before is heard in this one.
    text = write_score(score(staff(upper, melody("C4:2", voice=2))))
    assert _voice_words(text)[0] == ["\\voiceOne", "|", "|"]


def test_writing_a_long_score_does_not_look_through_every_bar_line_for_every_note(monkeypatch):
    """Comparisons, not seconds, are counted: twice the bars should cost about twice as many."""
    equal = Fraction.__eq__
    count = 0

    def counted(self, other):
        nonlocal count
        count += 1
        return equal(self, other)

    found = {}
    for bars in (100, 200):
        long = simple_score("C4:1/4 " * 4 * bars)
        count = 0
        with monkeypatch.context() as patch:
            patch.setattr(Fraction, "__eq__", counted)
            text = write_score(long)
        found[bars] = count
        assert text.count("|\n") == bars
    assert found[200] < 3 * found[100]


def test_a_pickup_bar_is_written_as_partial():
    text = write_score(simple_score("G4:1/4 C5:3/4", time=(3, 4), partial=F(1, 4)))
    assert "\\partial 4" in text
    assert parse(text).score.bars[0].number == 0


# MusicXML ---------------------------------------------------------------------------------------


def _bar(notes: str, number: int) -> str:
    return f'<measure number="{number}">{notes}</measure>'


def _sixteenth(step: str, duration: int = 1, dot: bool = False) -> str:
    dotted = "<dot/>" if dot else ""
    return (
        f"<note><pitch><step>{step}</step><octave>5</octave></pitch>"
        f"<duration>{duration}</duration><type>16th</type>{dotted}</note>"
    )


def test_a_note_lasting_other_than_it_looks_keeps_the_staves_together():
    """Written by other programs: a dotted sixteenth that lasts two sixteenths, because four
    divisions per crotchet cannot say one and a half. The file's durations place the music."""
    first = "".join(_sixteenth("C") for _ in range(9)) + _sixteenth("D", 2, dot=True)
    first += _sixteenth("E")
    second = "<note><pitch><step>G</step><octave>5</octave></pitch><duration>12</duration>"
    second += "<type>half</type><dot/></note>"
    attributes = (
        "<attributes><divisions>4</divisions><time><beats>3</beats>"
        "<beat-type>4</beat-type></time></attributes>"
    )
    xml = (
        '<?xml version="1.0"?><score-partwise><part-list><score-part id="P1"/></part-list>'
        f'<part id="P1">{_bar(attributes + first, 1)}{_bar(second, 2)}</part></score-partwise>'
    )
    events = sounding(write_score(read_musicxml(xml.encode())))  # no failed bar check
    assert events[-1] == (F(3, 4), F(3, 4), ["G5"])  # the second bar starts on time


def test_the_minuet_fixture_reads_with_everything_in_place():
    found = read_musicxml(MINUET.read_bytes())
    assert found.title == "Little Minuet"
    assert found.header_field("composer") == "Anon."
    assert found.groups[0].kind is GroupKind.BRACE
    assert [change.time.numerator for change in found.times] == [3]
    assert found.tempos[0].per_minute == 100
    assert found.bars[-1].barline is Barline.FINAL
    upper = found.staves[0].voices[0].events
    assert [n.pitch.name() for e in upper[:5] for n in e.notes] == ["D5", "G4", "A4", "B4", "C5"]
    assert upper[0].dynamic == "mf"
    assert upper[5].articulations == ("staccato",) and upper[5].notes[0].tie
    assert [e.tuplets[0].numerator for e in upper[7:10]] == [3, 3, 3]
    lower = found.staves[1].voices[0].events
    assert [n.pitch.name() for n in lower[0].notes] == ["G3", "B3"]
    assert lower[-1].kind is EventKind.MEASURE_REST
    assert found.staves[1].keys[0].key == Key(1)


def test_the_minuet_writes_and_reads_back():
    text = write_score(read_musicxml(MINUET.read_bytes()))
    events = sounding(text)
    assert events[7] == (F(5, 4), F(1, 12), ["F#4"])
    assert (F(0), F(1, 2), ["G3", "B3"]) in events


def test_compressed_musicxml_is_read_through_its_container():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            '<container><rootfiles><rootfile full-path="score.xml"/></rootfiles></container>',
        )
        archive.writestr("score.xml", MINUET.read_bytes())
    assert read_musicxml(buffer.getvalue()).title == "Little Minuet"


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"<score-timewise/>", "timewise"),
        (b"<html/>", "not a MusicXML"),
        (b"<score-partwise>", "well-formed"),
        (b"PK\x03\x04broken", "compressed"),
    ],
)
def test_unreadable_musicxml_is_refused_with_a_reason(data, message):
    with pytest.raises(MusicXmlError, match=message):
        read_musicxml(data)


def test_a_file_that_keeps_no_time_is_refused_with_a_reason():
    hostile = (
        b'<score-partwise><part-list/><part id="P1"><measure number="1"><attributes>'
        b"<divisions>0</divisions></attributes>"
        b"<note><pitch><step>C</step><octave>4</octave></pitch>"
        b"<duration>1</duration></note></measure></part></score-partwise>"
    )
    with pytest.raises(MusicXmlError, match="0 divisions"):
        read_musicxml(hostile)


def test_entities_are_never_expanded():
    hostile = b'<?xml version="1.0"?><!DOCTYPE s [<!ENTITY e SYSTEM "file:///c:/windows/win.ini">]><score-partwise>&e;</score-partwise>'
    with pytest.raises(MusicXmlError):
        read_musicxml(hostile)


def _laughs(root: str) -> bytes:
    """A document whose entities, each of ten of the one before, grow a hundredfold."""
    return (
        f'<?xml version="1.0"?><!DOCTYPE {root} [<!ENTITY a "aaaaaaaaaa">'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">'
        '<!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;">]>'
        f"<{root}><work><work-title>&c;</work-title></work></{root}>"
    ).encode()


def test_a_file_declaring_entities_is_refused_before_they_are_expanded():
    with pytest.raises(MusicXmlError, match="declares XML entities"):
        read_musicxml(_laughs("score-partwise"))
    with pytest.raises(MusicXmlError, match="declares XML entities"):
        read_musicxml(_laughs("score-partwise").decode().encode("utf-16"))
    latin = _laughs("score-partwise").replace(b'"1.0"', b'"1.0" encoding="ISO-8859-1"', 1)
    with pytest.raises(MusicXmlError, match="declares XML entities"):
        read_musicxml(latin)


@pytest.mark.parametrize(
    ("container", "message"),
    [(_laughs("container").decode(), "declares XML entities"), ("<container", "well-formed")],
)
def test_a_compressed_file_s_container_is_parsed_as_warily_as_its_score(container, message):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("META-INF/container.xml", container)
        archive.writestr("score.xml", MINUET.read_bytes())
    with pytest.raises(MusicXmlError, match=message):
        read_musicxml(buffer.getvalue())


def test_a_tuplet_of_no_notes_is_read_as_a_plain_note():
    notes = "".join(
        "<note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration>"
        f"<type>quarter</type><time-modification><actual-notes>{actual}</actual-notes>"
        f"<normal-notes>{normal}</normal-notes></time-modification></note>"
        for actual, normal in ((0, 2), (3, 0))
    )
    score = read_musicxml(_page("", notes))
    assert all(not event.tuplets for event in score.events())


@pytest.mark.parametrize("lower", [(30, 1, 1), (20, 3, 2)], ids=["plain", "a triplet"])
def test_two_voices_written_by_turns_end_none_of_each_others_tuplets(lower):
    """Five semiquavers over quavers of the other hand, each of these after one of the five."""

    def note(voice: int, index: int, length: int, actual: int, normal: int) -> str:
        mark = {0: "start", actual - 1: "stop"}.get(index) if actual > 1 else None
        value = {1: "16th", 2: "eighth"}[voice]
        return (
            f"<note><pitch><step>C</step><octave>{6 - voice}</octave></pitch>"
            f"<duration>{length}</duration><voice>{voice}</voice><type>{value}</type>"
            + (
                f"<time-modification><actual-notes>{actual}</actual-notes>"
                f"<normal-notes>{normal}</normal-notes></time-modification>"
                if actual > 1
                else ""
            )
            + (f'<notations><tuplet type="{mark}"/></notations>' if mark else "")
            + "</note>"
        )

    def move(place: int, to: int) -> str:
        way = "backup" if to < place else "forward"
        return f"<{way}><duration>{abs(to - place)}</duration></{way}>" if to != place else ""

    length, actual, _normal = lower
    notes, count = "", 60 // length
    for index in range(5):
        notes += note(1, index, 12, 5, 4)
        if index < count:
            notes += move(12 * index + 12, length * index) + note(2, index, *lower)
            notes += move(length * index + length, 12 * index + 12)
    page = _page("", notes).replace(b"<divisions>1<", b"<divisions>60<")
    tuplets: dict[int, list[int]] = {}
    for event in read_musicxml(page).events():
        for tuplet in event.tuplets:
            tuplets.setdefault(tuplet.id, []).append(tuplet.numerator)
    assert sorted(tuplets.values()) == ([[3] * 3] if actual == 3 else []) + [[5] * 5]


def _triplets(*bars: str) -> bytes:
    """Bars of 2/4 in triplet quavers: ``[`` before one begins a tuplet, ``]`` ends it."""
    measures = ""
    for number, bar in enumerate(bars, 1):
        notes = ""
        for sign in bar.split():
            marks = [("start", "[" in sign), ("stop", "]" in sign)]
            said = "".join(f'<tuplet type="{kind}"/>' for kind, there in marks if there)
            notes += (
                "<note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration>"
                "<type>eighth</type><time-modification><actual-notes>3</actual-notes>"
                "<normal-notes>2</normal-notes></time-modification>"
                f"<notations>{said}</notations></note>"
            )
        measures += f'<measure number="{number}">'
        if number == 1:
            measures += (
                "<attributes><divisions>12</divisions>"
                "<time><beats>2</beats><beat-type>4</beat-type></time></attributes>"
            )
        measures += f"{notes}</measure>"
    page = f'<score-partwise><part-list/><part id="P1">{measures}</part></score-partwise>'
    return page.encode()


def _in_tuplets(score: Score) -> list[list[Fraction]]:
    """Where the notes of each tuplet begin; one inside another tells of itself again."""
    tuplets: dict[int, list[Fraction]] = {}
    for event in score.events():
        for tuplet in event.tuplets:
            tuplets.setdefault(tuplet.id, []).append(event.onset * 12)
    return sorted(tuplets.values())


@pytest.mark.parametrize("said", [True, False])
def test_a_tuplet_inside_another_has_its_own_count(said):
    """Five in the time of four within three in the time of two, whether each mark says its own."""

    def note(kind, lasts, actual, normal, marks=""):
        return (
            "<note><pitch><step>C</step><octave>4</octave></pitch>"
            f"<duration>{lasts}</duration><type>{kind}</type><time-modification>"
            f"<actual-notes>{actual}</actual-notes><normal-notes>{normal}</normal-notes>"
            f"</time-modification><notations>{marks}</notations></note>"
        )

    def start(number, actual, normal):
        parts = (("actual", actual), ("normal", normal)) if said else ()
        counts = "".join(
            f"<tuplet-{part}><tuplet-number>{count}</tuplet-number></tuplet-{part}>"
            for part, count in parts
        )
        return f'<tuplet type="start" number="{number}">{counts}</tuplet>'

    stop = '<tuplet type="stop" number="{}"/>'
    notes = [
        note("quarter", 40, 3, 2, start(1, 3, 2)),
        note("16th", 8, 15, 8, start(2, 5, 4)),
        *(note("16th", 8, 15, 8) for _ in range(3)),
        note("16th", 8, 15, 8, stop.format(2)),
        note("quarter", 40, 3, 2, stop.format(1)),
    ]
    page = (
        '<score-partwise><part-list/><part id="P1"><measure number="1"><attributes>'
        "<divisions>60</divisions><time><beats>2</beats><beat-type>4</beat-type></time>"
        f"</attributes>{''.join(notes)}</measure></part></score-partwise>"
    )
    events = list(read_musicxml(page.encode()).events())
    levels = [[(each.numerator, each.denominator) for each in event.tuplets] for event in events]
    assert levels == [[(3, 2)], *[[(3, 2), (5, 4)]] * 5, [(3, 2)]]
    assert [event.length for event in events] == [
        Fraction(1, 6),
        *[Fraction(1, 30)] * 5,
        Fraction(1, 6),
    ]


def test_a_tuplet_that_begins_ends_the_one_nobody_ended():
    score = read_musicxml(_triplets("[c c c [c c c]", "[c c c] [c c c]"))
    assert _in_tuplets(score) == [[k, k + 1, k + 2] for k in (0, 3, 6, 9)]


def test_no_tuplet_of_a_page_read_by_an_engine_goes_on_past_its_bar():
    score = read_musicxml(_triplets("[c c c] [c c c", "c c c] [c c c]"), fit_bars=True)
    assert _in_tuplets(score) == [[k, k + 1, k + 2] for k in (0, 3, 6, 9)]


@pytest.mark.parametrize("brackets", [False, True])
def test_a_tuplet_no_note_value_spans_is_a_figure_read_over_plain_notes(brackets):
    # eight semiquavers in 2/4, the first four as a "triplet": a fingering read as its figure;
    # an engine may open a bracket on one note after another and close none, nesting them
    notes = "".join(
        "<note><pitch><step>C</step><octave>4</octave></pitch>"
        f"<duration>{2 if index < 4 else 3}</duration><type>16th</type>"
        + (
            "<time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes>"
            "</time-modification>"
            + ('<notations><tuplet type="start"/></notations>' if brackets and index < 2 else "")
            if index < 4
            else ""
        )
        + "</note>"
        for index in range(8)
    )
    score = read_musicxml(
        (
            '<score-partwise><part-list/><part id="P1"><measure number="1"><attributes>'
            "<divisions>12</divisions><time><beats>2</beats><beat-type>4</beat-type></time>"
            f"</attributes>{notes}</measure></part></score-partwise>"
        ).encode(),
        fit_bars=True,
    )
    events = list(score.events())
    assert len(events) == 8 and all(not event.tuplets for event in events)
    assert {str(event.length) for event in events} == {"1/16"}


def _page(head: str, before_the_note: str = "") -> bytes:
    return (
        "<score-partwise><part-list/>"
        f"{head}"
        '<part id="P1"><measure number="1"><attributes><divisions>1</divisions>'
        "<time><beats>1</beats><beat-type>4</beat-type></time></attributes>"
        f"{before_the_note}"
        "<note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration>"
        "<type>quarter</type></note></measure></part></score-partwise>"
    ).encode()


@pytest.mark.parametrize(
    ("written", "damaged"),
    [
        (b"<duration>1</duration>", b"<duration>400000</duration>"),
        (b"<beat-type>4</beat-type>", b"<beat-type>100000</beat-type>"),
        (b"<note>", b"<forward><duration>400000</duration></forward><note>"),
    ],
)
def test_music_longer_than_any_piece_is_refused_before_its_bars_are_made(written, damaged):
    with pytest.raises(MusicXmlError, match="longer than 20000 bars"):
        read_musicxml(_page("").replace(written, damaged))


def test_an_octave_or_a_staff_no_instrument_has_is_brought_within_reach():
    data = (
        _page("")
        .replace(b"<octave>4</octave>", b"<octave>999</octave>")
        .replace(b"</divisions>", b"</divisions><staves>999</staves>")
        .replace(b"<type>quarter</type>", b"<type>quarter</type><staff>999</staff>")
    )
    score = read_musicxml(data)
    assert len(score.staves) == 64
    assert next(score.events()).notes[0].pitch.octave == 9


FIRST_LINE = "Chopin, Préludio, Op. 28, Nº 7 - Não faça essa bela peça de forma mecânica"
SECOND_LINE = "procure se expressar de forma sentimental. Fique atento à correta leitura."


def test_the_credit_lines_of_a_page_are_its_title_and_subtitle():
    head = (
        f"<movement-title>{SECOND_LINE}</movement-title>"
        f'<credit page="1"><credit-words default-y="401">{SECOND_LINE}</credit-words></credit>'
        f'<credit page="1"><credit-words default-y="427">{FIRST_LINE}</credit-words></credit>'
    )
    header = dict(read_musicxml(_page(head)).header)
    assert header["title"] == FIRST_LINE
    assert header["subtitle"] == SECOND_LINE


def test_a_caption_standing_before_the_first_note_is_the_title_not_a_mark_on_the_note():
    caption = (
        "<direction><direction-type>"
        "<words>91. Edward Elgar, Pomp and Circumstance</words>"
        "</direction-type></direction>"
    )
    score = read_musicxml(_page("", caption))
    assert dict(score.header)["title"] == "91. Edward Elgar, Pomp and Circumstance"
    assert "markup" not in write_score(score)


def test_words_in_several_lines_at_a_note_are_written_as_a_column():
    note = (
        '<direction placement="above"><direction-type>'
        "<words>As soon as Ex.\n1 is mastered,\ngo on to Ex. 2</words>"
        "</direction-type></direction>"
    )
    text = write_score(read_musicxml(_page("", note)))
    assert '^\\markup \\column { "As soon as Ex." "1 is mastered," "go on to Ex. 2" }' in text


def test_a_tempo_before_the_first_note_stays_a_tempo():
    tempo = (
        "<direction><direction-type><words>Allegro con brio</words></direction-type>"
        '<sound tempo="132"/></direction>'
    )
    score = read_musicxml(_page("", tempo))
    assert "title" not in dict(score.header)
    assert score.tempos


# MIDI ---------------------------------------------------------------------------------------------


def midi_bytes(notes):
    buffer = io.BytesIO()
    write_midi(notes, buffer)
    return buffer.getvalue()


def played(start, end, pitch, staff_number=0):
    return PlayedNote(start, end, pitch, 80, staff_number, 0, 0)


def test_a_recording_is_placed_on_the_grid_and_in_bars():
    notes = [
        played(0.02, 0.48, 60),
        played(0.51, 0.74, 62),
        played(0.76, 1.01, 64),
        played(1.0, 2.9, 65),
    ]
    found = read_midi(midi_bytes(notes))
    events = [(e.onset, e.length, [n.pitch.name() for n in e.notes]) for e in found.events()]
    assert events[:3] == [
        (F(0), F(1, 4), ["C4"]),
        (F(1, 4), F(1, 8), ["D4"]),
        (F(3, 8), F(1, 8), ["E4"]),
    ]
    assert found.tempos[0].per_minute == 120


def test_a_long_note_is_tied_across_the_bar_line():
    found = read_midi(midi_bytes([played(1.5, 2.5, 67)]))
    tied = [e for e in found.events() if e.notes]
    assert [(e.onset, e.length, e.notes[0].tie) for e in tied] == [
        (F(3, 4), F(1, 4), True),
        (F(1), F(1, 4), False),
    ]


def test_both_hands_at_once_make_a_piano_staff():
    notes = [played(i * 0.5, i * 0.5 + 0.45, 72 - i) for i in range(4)] + [played(0.0, 1.9, 48)]
    found = read_midi(midi_bytes(notes))
    assert len(found.staves) == 2 and found.groups[0].kind is GroupKind.BRACE
    assert found.staves[1].clefs[0].clef.value == "bass"


def test_one_line_crossing_middle_c_stays_on_one_staff():
    notes = [played(i * 0.5, i * 0.5 + 0.4, pitch) for i, pitch in enumerate((64, 62, 59, 57))]
    assert len(read_midi(midi_bytes(notes)).staves) == 1


def test_a_flat_key_spells_with_flats():
    data = bytearray(midi_bytes([played(0.0, 0.5, 70)]))
    tempo_track_end = data.index(b"\x00\xff\x2f\x00")
    data[tempo_track_end:tempo_track_end] = b"\x00\xff\x59\x02\xfe\x00"  # two flats, major
    track_length = int.from_bytes(data[18:22], "big") + 6
    data[18:22] = track_length.to_bytes(4, "big")
    found = read_midi(bytes(data))
    assert found.staves[0].keys[0].key == Key(-2)
    assert next(found.events()).notes[0].pitch.name() == "Bb4"


def test_a_recording_round_trips_through_lilypond():
    notes = [
        played(i * 0.25, i * 0.25 + 0.2, 60 + step)
        for i, step in enumerate((0, 2, 4, 5, 7, 9, 11, 12))
    ]
    text = write_score(read_midi(midi_bytes(notes)))
    assert [pitches for _, _, pitches in sounding(text) if pitches] == [
        [n] for n in ("C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5")
    ]


@settings(max_examples=30, deadline=None)
@given(
    st.lists(
        st.tuples(st.integers(0, 31), st.integers(1, 8), st.integers(48, 84)),
        min_size=1,
        max_size=20,
    )
)
def test_any_recording_imports_into_something_the_reader_accepts(raw):
    notes = [
        played(start * 0.125, start * 0.125 + length * 0.125, pitch) for start, length, pitch in raw
    ]
    text = write_score(read_midi(midi_bytes(notes)))
    assert parse(text).diagnostics == ()


@pytest.mark.parametrize(
    "data", [b"", b"RIFF....", b"MThd\x00\x00\x00\x06\x00\x01\x00\x01\xe7\x28"]
)
def test_unreadable_midi_is_refused(data):
    with pytest.raises(MidiError):
        parse_midi(data)


def _one_track(track: bytes) -> bytes:
    """A MIDI file of one track, 96 ticks to the quarter note."""
    track += b"\x00\xff\x2f\x00"
    header = b"MThd\x00\x00\x00\x06\x00\x00\x00\x01\x00\x60"
    return header + b"MTrk" + len(track).to_bytes(4, "big") + track


def test_a_midi_note_held_longer_than_any_piece_is_refused():
    held = _one_track(b"\x00\x90\x3c\x40\x83\xff\xff\x7f\x80\x3c\x00")
    with pytest.raises(MidiError, match="longer than 20000 bars"):
        read_midi(held)


def test_a_midi_time_signature_no_music_has_is_left_out():
    sixty_five_thousandths = b"\x00\xff\x58\x04\x04\x10\x18\x08"
    found = read_midi(_one_track(sixty_five_thousandths + b"\x00\x90\x3c\x40\x60\x80\x3c\x00"))
    assert (found.times[0].time.numerator, found.times[0].time.denominator) == (4, 4)
    assert len(found.bars) == 1


def test_running_status_and_note_on_with_velocity_zero_end_notes():
    track = (
        b"\x00\x90\x3c\x40"
        + b"\x60\x3c\x00"
        + b"\x00\x3e\x40"
        + b"\x60\x3e\x00"
        + b"\x00\xff\x2f\x00"
    )
    data = (
        b"MThd"
        + (6).to_bytes(4, "big")
        + (0).to_bytes(2, "big")
        + (1).to_bytes(2, "big")
        + (96).to_bytes(2, "big")
    )
    data += b"MTrk" + len(track).to_bytes(4, "big") + track
    found = parse_midi(data)
    assert [(n.start, n.end, n.pitch) for n in found.notes] == [(0, 96, 60), (96, 192, 62)]


# TeX ----------------------------------------------------------------------------------------------


def test_lilypond_fragments_are_found_in_tex_in_order():
    tex = r"""
    \documentclass{article}
    Inline \lilypond[fragment]{ c'4 d' e' } here.
    \begin{lilypond}[quote]
    \relative { g'4 a b c }
    \end{lilypond}
    \lilypond{ { e f } }
    \begin{lilypond}  \end{lilypond}
    """
    assert lilypond_fragments(tex) == ["c'4 d' e'", r"\relative { g'4 a b c }", "{ e f }"]


def test_an_unclosed_inline_fragment_is_skipped():
    assert lilypond_fragments(r"\lilypond{ c d e") == []


def test_footnote_credits_are_paragraphs_set_after_the_music_and_other_credits_are_not():
    score = read_musicxml(
        b"<score-partwise><work><work-title>Study</work-title></work>"
        b"<credit page='1'><credit-type>subtitle</credit-type><credit-words>Sub"
        b"</credit-words></credit>"
        b"<credit page='1'><credit-type>footnote</credit-type><credit-words>(1) Lift the "
        b"fingers high.</credit-words></credit>"
        b"<credit page='2'><credit-type>footnote</credit-type><credit-words>(2) Slowly."
        b"</credit-words></credit>"
        b"<part-list/><part id='P1'><measure number='1'><attributes><divisions>1</divisions>"
        b"</attributes><note><pitch><step>C</step><octave>4</octave></pitch><duration>4"
        b"</duration><type>whole</type></note></measure></part></score-partwise>"
    )
    assert [(p.text, p.before, p.justified) for p in score.paragraphs] == [
        ("(1) Lift the fingers high.", False, True),
        ("(2) Slowly.", False, True),
    ]
    assert dict(score.header) == {"title": "Study", "subtitle": "Sub"}


def test_a_programs_layout_is_the_scores_sheet_staff_size_margins_and_places_of_its_lines():
    from euterpes.core.lilypond import parse

    note = (
        "<note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration>"
        "<type>whole</type></note>"
    )
    print_1 = (
        "<print><system-layout><system-margins><left-margin>50</left-margin>"
        "<right-margin>0</right-margin></system-margins>"
        "<top-system-distance>400</top-system-distance></system-layout>"
        "<staff-layout number='2'><staff-distance>80</staff-distance></staff-layout></print>"
    )
    print_2 = (
        "<print new-system='yes'><system-layout><system-margins><left-margin>0</left-margin>"
        "<right-margin>0</right-margin></system-margins>"
        "<system-distance>440</system-distance></system-layout>"
        "<staff-layout number='2'><staff-distance>60</staff-distance></staff-layout></print>"
    )
    score = read_musicxml(
        (
            "<score-partwise><defaults><scaling><millimeters>4</millimeters><tenths>40</tenths>"
            "</scaling><page-layout><page-height>1600</page-height><page-width>1600</page-width>"
            "<page-margins type='both'><left-margin>100</left-margin>"
            "<right-margin>200</right-margin><top-margin>100</top-margin>"
            "<bottom-margin>100</bottom-margin></page-margins></page-layout></defaults>"
            "<part-list/><part id='P1'>"
            f"<measure number='1' width='600'><attributes><divisions>1</divisions></attributes>"
            f"{print_1}{note}</measure>"
            f"<measure number='2' width='700'>{note}</measure>"
            f"<measure number='3' width='400'>{print_2}{note}</measure>"
            f"<measure number='4'>{note}</measure>"
            "</part></score-partwise>"
        ).encode()
    )
    assert (score.paper_mm, score.staff_size) == ((160.0, 160.0), 11.38), "4 mm is 11.38 pt"
    assert score.margins_mm == (10.0, 10.0, 10.0, 20.0, False)
    assert score.indents_mm == (5.0, 0.0)
    from euterpes.core.engraving import LayoutOptions, layout_score
    from euterpes.core.importers.placing import line_width

    reaches = [
        system.staff_tops[0] - system.top
        for system in layout_score(score, LayoutOptions(width=line_width(score))).systems
    ]
    assert [(p.position, p.distances, p.bar_edges) for p in score.system_places] == [
        (Fraction(0), (12.0,), (59.92, 129.92)),
        (Fraction(2), (10.0,), ()),  # the last measure has no width
    ]
    # The staff's top line 40 spaces below the top margin; 400 + 40 + 80 + 40 = 560 to the
    # first line's bottom and 440 further for the second: less what the line's ink reaches
    # over the staff, as Euterpes engraves it, which is where LilyPond's Y-offset points.
    assert [p.y_offset for p in score.system_places] == [
        round(40 - reaches[0], 2),
        round(100 - reaches[1], 2),
    ]
    assert all(0 < reach < 6 for reach in reaches)
    text = write_score(score)
    assert "#(set-global-staff-size 11.38)" in text
    assert "paper-width = 160\\mm" in text and "indent = 5\\mm" in text
    assert "short-indent = 0\\mm" in text and "left-margin = 10\\mm" in text
    assert text.count("line-break-system-details = #'((Y-offset . ") == 2
    assert '\\euterpes-bars "59.92 129.92"' in text and "euterpes-commands: begin" in text
    assert text.count("\\autoBreaksOff") == 1, "every line has its place: the page is laid out"
    document = parse(text)
    assert not [d for d in document.diagnostics if d.severity.name != "INFO"]
    parsed = document.score
    assert parsed.system_places == score.system_places
    assert parsed.fixed_lines == parsed.fixed_pages == ((Fraction(0), Fraction(4)),)
    assert (parsed.paper_mm, parsed.staff_size, parsed.margins_mm, parsed.indents_mm) == (
        score.paper_mm,
        score.staff_size,
        score.margins_mm,
        score.indents_mm,
    )


def test_a_programs_line_and_page_breaks_are_where_its_lines_and_pages_begin():
    from euterpes.core.lilypond import parse

    note = (
        "<note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration>"
        "<type>whole</type></note>"
    )
    score = read_musicxml(
        (
            "<score-partwise><part-list/><part id='P1'>"
            f"<measure number='1'><attributes><divisions>1</divisions></attributes>{note}</measure>"
            f"<measure number='2'><print new-system='yes'/>{note}</measure>"
            f"<measure number='3'><print new-page='yes'/>{note}</measure>"
            f"<measure number='4'><print/>{note}</measure>"
            "</part></score-partwise>"
        ).encode()
    )
    assert (score.breaks, score.page_breaks) == ((Fraction(1), Fraction(2)), (Fraction(2),))
    text = write_score(score)
    assert text.count("\\break") == 1 and text.count("\\pageBreak") == 1
    assert "\\autoBreaksOff" not in text, "where its lines stand is not told"
    document = parse(text)
    assert not [d for d in document.diagnostics if d.severity.name != "INFO"]
    assert (document.score.breaks, document.score.page_breaks) == (score.breaks, score.page_breaks)


def test_a_page_with_a_margin_of_its_own_has_its_lines_where_they_are_printed():
    """A LilyPond file has one top margin: what a page's own is more or less, its first line is."""
    note = (
        "<note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration>"
        "<type>whole</type></note>"
    )

    def margins(top):
        return (
            "<page-layout><page-margins type='both'><left-margin>50</left-margin><right-margin>50"
            f"</right-margin><top-margin>{top}</top-margin><bottom-margin>50</bottom-margin>"
            "</page-margins></page-layout>"
        )

    def page(own):
        placed = (
            "<system-layout><top-system-distance>200</top-system-distance></system-layout></print>"
        )
        return read_musicxml(
            (
                "<score-partwise><defaults><scaling><millimeters>8</millimeters><tenths>40"
                f"</tenths></scaling>{margins(80)}</defaults><part-list/><part id='P1'>"
                "<measure number='1'><print>"
                f"{placed}<attributes><divisions>1</divisions></attributes>{note}</measure>"
                f"<measure number='2'><print new-page='yes'>{own}{placed}{note}</measure>"
                "</part></score-partwise>"
            ).encode()
        )

    usual = [place.y_offset for place in page("").system_places]
    for own in (30, 95):
        read = page(margins(own))
        assert read.margins_mm[0] == 16, "the file's"
        first, second = (place.y_offset for place in read.system_places)
        assert (first, second - usual[1]) == (usual[0], pytest.approx((own - 80) / 10, abs=0.01))


def test_the_notes_of_a_program_stand_where_its_file_has_them():
    """``default-x`` is where a note's left is, from the left of its measure, in tenths."""

    def note(x, kind="", step="C", value="half", more=""):
        what = (
            "<rest/>" if kind == "rest" else f"<pitch><step>{step}</step><octave>5</octave></pitch>"
        )
        chord = "<chord/>" if kind == "chord" else ""
        return (
            f"<note default-x='{x}'>{chord}{what}<duration>2</duration><type>{value}</type>"
            f"{more}</note>"
        )

    up, down = "<stem>up</stem>", "<stem>down</stem>"
    score = read_musicxml(
        (
            "<score-partwise><part-list/><part id='P1'>"
            "<measure number='1' width='300'><print><system-layout><top-system-distance>100"
            "</top-system-distance></system-layout></print>"
            "<attributes><divisions>1</divisions></attributes>"
            # A second: its heads are on either side of the stem, the lower one by the note's place.
            f"{note(80, more=up)}{note(92, 'chord', 'D', more=up)}"
            f"{note(199.8, 'rest')}</measure>"
            "<measure number='2' width='400'>"
            f"{note(50, more=down)}{note(38, 'chord', 'B', more=down)}{note(120)}</measure>"
            "</part></score-partwise>"
        ).encode()
    )
    half, rest = metrics.box("noteheadHalf").width / 2, metrics.box("restHalf").width / 2
    (place,) = score.system_places
    assert place.columns == (
        (round(8 + half, 1), round(19.98 + rest, 1)),
        (round(35 + half, 1), round(42 + half, 1)),
    )


@pytest.mark.parametrize(
    ("lines", "pages", "written"),
    [
        (((0, 2),), ((0, 2),), [r"\autoBreaksOff"]),
        (((0, 1),), ((0, 1),), [r"\autoBreaksOff", r"\autoBreaksOn"]),
        (((1, 2),), (), [r"\autoLineBreaksOff"]),
        ((), ((0, 1),), [r"\autoPageBreaksOff", r"\autoPageBreaksOn"]),
    ],
)
def test_where_lines_and_pages_break_only_by_hand_is_written_and_read_back(lines, pages, written):
    from euterpes.core.lilypond import parse

    score = parse("{ c'1 | d'1 }").score
    fixed = replace(
        score,
        fixed_lines=tuple((F(a), F(b)) for a, b in lines),
        fixed_pages=tuple((F(a), F(b)) for a, b in pages),
    )
    text = write_score(fixed)
    assert re.findall(r"\\auto\w*Breaks\w+", text) == written
    read = parse(text).score
    assert (read.fixed_lines, read.fixed_pages) == (fixed.fixed_lines, fixed.fixed_pages)


def _marked_by_its_number(number, score):
    return replace(score, tempos=(TempoMark(F(0), F(1, 4), None, f"Slow {number}"),))


def test_a_file_marking_where_a_piece_begins_is_read_and_written_as_a_book_of_scores():
    from euterpes.core.engraving import LayoutOptions, layout_score
    from euterpes.core.importers import read_musicxml_book, write_book
    from euterpes.core.importers.musicxml import PIECE
    from euterpes.core.importers.placing import line_width
    from euterpes.core.lilypond.document import book
    from euterpes.core.model import Paragraph

    note = (
        "<note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration>"
        "<type>half</type></note>"
    )
    head = (
        "<work><work-title>Studies</work-title></work>"
        "<credit page='1'><credit-type>footnote</credit-type>"
        "<credit-words>(1) Lift the fingers.</credit-words></credit>"
    )
    first_line = (
        "<print><system-layout><system-margins><left-margin>0</left-margin>"
        "<right-margin>0</right-margin></system-margins>"
        "<top-system-distance>400</top-system-distance></system-layout>"
        "<staff-layout number='2'><staff-distance>80</staff-distance></staff-layout></print>"
    )
    next_line = (  # indented 10 mm, as a book's exercise after the first is for its number
        "<print new-system='yes'><system-layout><system-margins><left-margin>100</left-margin>"
        "<right-margin>0</right-margin></system-margins><system-distance>440</system-distance>"
        "</system-layout></print>"
    )
    mark = (
        f"<direction placement='above'><direction-type><other-direction>{PIECE}"
        "</other-direction></direction-type><direction-type>"
        "<words font-weight='bold' justify='center'>N. 2.</words></direction-type>"
        "<direction-type><words>Slowly.</words></direction-type></direction>"
    )
    data = (
        f"<score-partwise>{head}<defaults><scaling><millimeters>4</millimeters>"
        "<tenths>40</tenths></scaling></defaults><part-list/><part id='P1'>"
        "<measure number='1'><attributes><divisions>1</divisions>"
        "<key><fifths>-1</fifths></key><time><beats>2</beats><beat-type>4</beat-type></time>"
        f"<clef><sign>F</sign><line>4</line></clef></attributes>{first_line}{note}</measure>"
        f"<measure number='2'>{note}</measure>"
        f"<measure number='3'>{next_line}{mark}{note}</measure>"
        f"<measure number='4'>{note}</measure>"
        "</part></score-partwise>"
    ).encode()
    one, two = read_musicxml_book(data)
    assert (len(one.bars), len(two.bars)) == (2, 2)
    assert dict(one.header) == {"title": "Studies"} and one.paragraphs == ()
    assert two.header == ()
    assert two.paragraphs == (
        Paragraph("N. 2.", bold=True, centred=True, before=True),
        Paragraph("Slowly.", justified=True, before=True),
        Paragraph("(1) Lift the fingers.", justified=True),
    )
    assert (two.times[0].time, two.staves[0].keys[0].key, two.staves[0].clefs[0].clef) == (
        one.times[0].time,
        one.staves[0].keys[0].key,
        one.staves[0].clefs[0].clef,
    )
    # The second piece's line stands where the chain of lines put it: 400 + 40 + 80 + 40 + 440
    # tenths below the top margin, less what its ink reaches over the staff.
    system = layout_score(two, LayoutOptions(width=line_width(two))).systems[0]
    assert two.system_places[0].y_offset == round(100 - (system.staff_tops[0] - system.top), 2)
    # What is still done to a score is done first: its staff stands there all the same.
    marked = read_musicxml_book(data, finish=_marked_by_its_number)[1]
    assert marked.tempos[0].text == "Slow 1"
    line = layout_score(marked, LayoutOptions(width=line_width(marked))).systems[0]
    assert line.staff_tops[0] - line.top > system.staff_tops[0] - system.top
    assert marked.system_places[0].y_offset == round(100 - (line.staff_tops[0] - line.top), 2)
    assert (one.indents_mm, two.indents_mm) == ((0.0, None), (10.0, 10.0))
    text = write_book((one, two))
    assert text.count("\\score {") == 2 and text.count("\\header {") == 1
    assert "  indent = 0\\mm\n" in text[: text.index("\\score {")], "else LilyPond sets it in"
    assert "\\layout { indent = 10\\mm short-indent = 10\\mm }" in text[text.rindex("\\score {") :]
    assert text.index("\\score {") < text.index('\\markup \\fill-line { \\bold "N. 2." }')
    assert text.index('\\fill-line { \\bold "N. 2." }') < text.index('\\justify { "Slowly." }')
    assert text.index('\\justify { "Slowly." }') < text.rindex("\\score {")
    read_back = book(text)
    assert [len(score.bars) for score in read_back] == [2, 2]
    assert [(p.text, p.bold, p.centred, p.before) for p in read_back[1].paragraphs] == [
        ("N. 2.", True, True, True),
        ("Slowly.", False, False, True),
        ("(1) Lift the fingers.", False, False, False),
    ]
    assert read_musicxml_book(data.replace(PIECE.encode(), b"other")) == (read_musicxml(data),)


def test_a_heading_with_the_places_of_its_lines_keeps_their_sides_and_sizes():
    """Right over the music stand the name of the piece and its number, over them other lines."""
    from euterpes.core.importers import read_musicxml_book, write_book
    from euterpes.core.importers.musicxml import PIECE
    from euterpes.core.lilypond.document import book
    from euterpes.core.model import FieldLook

    def line(text, side, over, **look):
        said = " ".join(f"font-{name}='{value}'" for name, value in look.items())
        words = f"<words justify='{side}' default-y='{over}' {said}>{text}</words>"
        return f"<direction-type>{words}</direction-type>"

    def heading(*lines):
        note = "<note><rest/><duration>4</duration><type>whole</type></note>"
        opens = f"<direction-type><other-direction>{PIECE}</other-direction></direction-type>"
        return read_musicxml_book(
            (
                "<score-partwise><defaults><scaling><millimeters>7.0288</millimeters>"
                "<tenths>40</tenths></scaling></defaults><part-list/><part id='P1'><measure "
                f"number='1'><attributes><divisions>1</divisions></attributes>{note}</measure>"
                f"<measure number='2'><direction>{opens}{''.join(lines)}</direction>{note}"
                "</measure></part></score-partwise>"
            ).encode()
        )

    title = line("Air", "center", 90, size=22, weight="bold")
    maker = line("B. Other", "right", 60, size=11, style="italic")
    read = heading(title, maker, line("4.", "left", 30, size=11), line("Op. 2", "right", 32))
    text = write_book(read)
    for later in (read[1], book(text)[1]):
        over = [(p.text, p.size, p.centred, p.side) for p in later.paragraphs]
        assert over == [("Air", 6.0, True, ""), ("B. Other", 0.0, False, "right")]
        assert [(p.bold, p.italic) for p in later.paragraphs] == [(True, False), (False, True)]
        assert dict(later.header) == {"piece": "4.", "opus": "Op. 2"}
    under = heading(line("4.", "left", 30, weight="bold"), line("Slowly", "center", 30))
    assert under[1].header == () and [p.text for p in under[1].paragraphs] == ["4.", "Slowly"]
    alone = heading(line("4.", "left", 30, weight="bold"))
    assert alone[1].header_look("piece") == FieldLook(bold=True)


def test_the_paragraphs_are_written_before_and_after_the_score_and_read_back():
    from euterpes.core.lilypond import parse
    from euterpes.core.model import Paragraph

    score = read_musicxml(
        b"<score-partwise><part-list/><part id='P1'><measure number='1'><attributes>"
        b"<divisions>1</divisions></attributes><note><pitch><step>C</step><octave>4</octave>"
        b"</pitch><duration>4</duration><type>whole</type></note></measure></part>"
        b"</score-partwise>"
    )
    paragraphs = (
        Paragraph(
            'Die Finger möglichst lange liegen lassen.\nSay "legato" \\ softly.', before=True
        ),
        Paragraph("(1) A footnote, justified under the music.", justified=True),
    )
    text = write_score(replace(score, paragraphs=paragraphs))
    assert text.index("\\markup \\column") < text.index("\\score") < text.index("\\justify")
    document = parse(text)
    assert not [d for d in document.diagnostics if d.severity.name != "INFO"]
    assert [(p.text, p.before, p.justified) for p in document.score.paragraphs] == [
        (paragraphs[0].text, True, False),
        (paragraphs[1].text, False, True),
    ]


def test_a_pickup_stays_one_and_an_empty_measure_at_a_repeat_sign_is_no_bar():
    def note(beats):
        return (
            "<note><pitch><step>C</step><octave>4</octave></pitch>"
            f"<duration>{beats}</duration></note>"
        )

    repeat = '<barline location="right"><repeat direction="backward"/></barline>'
    measures = [
        "<attributes><divisions>1</divisions><time><beats>3</beats><beat-type>4</beat-type>"
        f"</time></attributes>{note(1)}",  # a pickup, not marked as one
        note(3) + repeat,
        "",  # read between the two halves of a repeat sign
        note(1),  # the pickup of what follows
        note(3),
        note(3),
    ]
    score = read_musicxml(
        (
            '<score-partwise><part-list/><part id="P1">'
            + "".join(f'<measure number="{n}">{m}</measure>' for n, m in enumerate(measures, 1))
            + "</part></score-partwise>"
        ).encode(),
        fit_bars=True,
    )

    assert [bar.length * 4 for bar in score.bars] == [1, 3, 1, 3, 3]
    assert [event.kind.value for event in score.events()] == ["note"] * 5


def test_bars_of_five_quavers_to_four_with_a_figure_read_somewhere_are_quintuplets():
    def measure(number, tupled):
        def note(index):
            figure = (
                "<time-modification><actual-notes>3</actual-notes>"
                "<normal-notes>2</normal-notes></time-modification>"
                if tupled and index < 3
                else ""
            )
            duration = 4 if figure else 6
            return (
                "<note><pitch><step>C</step><octave>4</octave></pitch>"
                f"<duration>{duration}</duration><type>eighth</type>{figure}</note>"
            )

        notes = "".join(note(index) for index in range(10))
        return f'<measure number="{number}">{notes}</measure>'

    def read(*tupled):
        start = (
            "<attributes><divisions>12</divisions><time><beats>2</beats>"
            "<beat-type>2</beat-type></time></attributes>"
        )
        measures = "".join(measure(n, each) for n, each in enumerate(tupled, 1))
        measures = measures.replace('<measure number="1">', f'<measure number="1">{start}')
        part = f'<part id="P1">{measures}</part>'
        xml = f"<score-partwise><part-list/>{part}</score-partwise>"
        return read_musicxml(xml.encode(), fit_bars=True)

    fives = read(True, False, False)

    assert [bar.length for bar in fives.bars] == [1, 1, 1]
    assert {event.length for event in fives.events()} == {Fraction(1, 10)}
    tuplets = [t for event in fives.events() for t in event.tuplets]
    assert {(t.numerator, t.denominator) for t in tuplets} == {(5, 4)}
    # with no figure read anywhere, ten quavers are a bar of 5/4
    assert [bar.length for bar in read(False, False, False).bars] == [Fraction(5, 4)] * 3


def test_the_marks_and_slurs_on_any_note_of_a_chord_are_the_chords():
    def note(step, marks="", chord=False):
        return (
            f"<note>{'<chord/>' if chord else ''}<pitch><step>{step}</step><octave>4</octave>"
            f"</pitch><duration>1</duration><notations>{marks}</notations></note>"
        )

    def marked(*names, slur=""):
        slurs = f'<slur type="{slur}" number="1"/>' if slur else ""
        return slurs + f"<articulations>{''.join(f'<{name}/>' for name in names)}</articulations>"

    music = (
        note("C", marked("staccato"))
        + note("E", marked("accent", "staccato", slur="start"), chord=True)
        + note("D", '<slur type="stop" number="1"/>')
        + note("F", '<slur type="stop" number="1"/>', chord=True)
    )
    part = f'<part id="P1"><measure number="1">{music}</measure></part>'
    xml = f"<score-partwise><part-list/>{part}</score-partwise>"
    first, second = (e for e in read_musicxml(xml.encode()).events() if e.kind.value == "note")

    assert sorted(first.articulations) == ["accent", "staccato"]
    assert (first.slur_starts, first.slur_ends) == (1, 0)
    assert (second.slur_starts, second.slur_ends) == (0, 1), "one slur, on two notes of the chord"


def test_two_slurs_that_start_on_one_chord_and_end_on_different_ones_are_two():
    def note(step, *slurs, chord=False):
        marks = "".join(f'<slur type="{kind}" number="{number}"/>' for kind, number in slurs)
        return (
            f"<note>{'<chord/>' if chord else ''}<pitch><step>{step}</step><octave>4</octave>"
            f"</pitch><duration>1</duration><notations>{marks}</notations></note>"
        )

    music = (
        note("C", ("start", 1))
        + note("E", ("start", 1), ("start", 2), chord=True)
        + note("D", ("stop", 1))
        + note("F", ("stop", 1), chord=True)
        + note("E")
        + note("G", ("stop", 2), chord=True)
    )
    part = f'<part id="P1"><measure number="1">{music}</measure></part>'
    score = read_musicxml(f"<score-partwise><part-list/>{part}</score-partwise>".encode())
    ends = [(e.slur_starts, e.slur_ends) for e in score.events() if e.kind.value == "note"]

    assert ends == [(2, 0), (0, 1), (0, 1)]


def test_a_voice_with_gaps_in_a_bar_of_quintuplets_keeps_the_notes_at_its_end():
    """Two voices share the lower staff: neither fills the bar, and both end past it as read."""
    triplet = "<actual-notes>3</actual-notes><normal-notes>2</normal-notes>"

    def note(step, quavers, voice, staff, figure=False):
        kind = {1: "eighth", 2: "quarter"}[quavers]
        return (
            f"<note><pitch><step>{step}</step><octave>4</octave></pitch>"
            f"<duration>{4 if figure else 6 * quavers}</duration><voice>{voice}</voice>"
            f"<type>{kind}</type>"
            + (f"<time-modification>{triplet}</time-modification>" if figure else "")
            + f"<staff>{staff}</staff></note>"
        )

    def move(way, quavers):
        return f"<{way}><duration>{6 * quavers}</duration></{way}>"

    head = (
        "<attributes><divisions>12</divisions><staves>2</staves>"
        "<time><beats>2</beats><beat-type>2</beat-type></time></attributes>"
    )
    tens = note("C", 1, 1, 1) * 10
    figured = "".join(note("C", 1, 1, 1, figure=index < 3) for index in range(10))
    lower = (
        "".join(note(step, 1, 5, 2) for step in "FBF")
        + note("B", 2, 5, 2)
        + move("forward", 1)
        + note("G", 2, 5, 2)
        + move("forward", 1)
        + note("A", 1, 5, 2)
        + move("backup", 5)
        + note("F", 2, 6, 2)
        + move("forward", 1)
        + note("C", 1, 6, 2)
    )
    bars = [head + figured, figured, figured, tens + move("backup", 10) + lower]
    measures = "".join(f'<measure number="{n}">{bar}</measure>' for n, bar in enumerate(bars, 1))
    part = f'<part id="P1">{measures}</part>'
    xml = f"<score-partwise><part-list/>{part}</score-partwise>"
    score = read_musicxml(xml.encode(), fit_bars=True)

    voices = score.staves[1].voices
    under = [each for voice in voices for each in voice.events if each.kind.value == "note"]
    fifths = sorted((event.onset - 3) * 10 for event in under)
    assert [bar.length for bar in score.bars] == [1, 1, 1, 1]
    assert fifths == [0, 1, 2, 3, 5, 6, 8, 9]


def test_a_mark_a_fifth_into_a_bar_is_written_with_its_spacers_coming_to_the_whole_bar():
    spaces = silences(Fraction(0), Fraction(4, 5), [])
    spaces += silences(Fraction(4, 5), Fraction(1, 5), [])

    assert [piece.length for piece in spaces] == [Fraction(4, 5), Fraction(1, 5)]


@pytest.mark.parametrize("count", [0, 4, 8])
def test_a_grace_note_at_a_bars_end_makes_no_quintuplets(count):
    """It begins where the bar ends, and leads into the next one."""

    def note(number, onset, length, grace=False):
        value = Duration.from_length(Fraction(1, 8))
        notes = (Note(Pitch(0, 0, 4)),)
        return Event(number, EventKind.NOTE, onset, length, value, notes=notes, grace=grace)

    bar = [note(number, Fraction(number, 8), Fraction(1, 8)) for number in range(count)]
    grace = note(9, Fraction(1), Fraction(0), grace=True)
    assert quintupled([*bar, grace], Fraction(0), Fraction(1), 1) is None


def test_bars_of_a_triplet_and_two_quavers_add_up_and_are_no_quintuplets():
    def note(duration, figure=False, staff=1):
        triplet = "<actual-notes>3</actual-notes><normal-notes>2</normal-notes>"
        return (
            "<note><pitch><step>C</step><octave>4</octave></pitch>"
            f"<duration>{duration}</duration><voice>{staff}</voice>"
            f"<type>{'half' if duration == 24 else 'eighth'}</type>"
            + (f"<time-modification>{triplet}</time-modification>" if figure else "")
            + f"<staff>{staff}</staff></note>"
        )

    bar = note(4, figure=True) * 3 + note(6) * 2
    bar += "<backup><duration>24</duration></backup>" + note(24, staff=2)
    head = (
        "<attributes><divisions>12</divisions><staves>2</staves>"
        "<time><beats>2</beats><beat-type>4</beat-type></time></attributes>"
    )
    measures = "".join(
        f'<measure number="{n}">{head if n == 1 else ""}{bar}</measure>' for n in range(1, 5)
    )
    xml = f'<score-partwise><part-list/><part id="P1">{measures}</part></score-partwise>'

    score = read_musicxml(xml.encode(), fit_bars=True)

    assert {event.length for event in score.events()} == {
        Fraction(1, 12),
        Fraction(1, 8),
        Fraction(1, 2),
    }


def _bars_of_quavers(*counts: int) -> bytes:
    """Bars of 4/4 with so many quavers each, one after the other."""
    quaver = (
        "<note><pitch><step>C</step><octave>4</octave></pitch>"
        "<duration>1</duration><type>eighth</type></note>"
    )
    start = (
        "<attributes><divisions>2</divisions>"
        "<time><beats>4</beats><beat-type>4</beat-type></time></attributes>"
    )
    bars = "".join(
        f'<measure number="{number}">{start if number == 1 else ""}{quaver * count}</measure>'
        for number, count in enumerate(counts, 1)
    )
    return f'<score-partwise><part-list/><part id="P1">{bars}</part></score-partwise>'.encode()


def test_a_read_bar_with_notes_past_its_end_keeps_them_and_is_as_long_as_it_holds():
    """A note left out is lost without a word; a bar too long is seen."""
    score = read_musicxml(_bars_of_quavers(8, 8, 10, 8, 8), fit_bars=True)
    assert [bar.length for bar in score.bars] == [1, 1, Fraction(5, 4), 1, 1]
    assert sum(bool(event.notes) for event in score.staves[0].voices[0].events) == 42


def test_a_read_note_that_only_runs_over_its_bar_is_cut_short():
    long = _bars_of_quavers(8, 8, 8, 8).replace(
        b"<duration>1</duration><type>eighth</type></note></measure>",
        b"<duration>4</duration><type>half</type></note></measure>",
        1,
    )
    score = read_musicxml(long, fit_bars=True)
    assert [bar.length for bar in score.bars] == [1, 1, 1, 1]

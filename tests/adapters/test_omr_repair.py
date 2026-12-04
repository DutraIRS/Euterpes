"""The notes Audiveris leaves out of a measure it calls abnormal are put back from its sheet."""

import io
import zipfile
from xml.etree import ElementTree

from euterpes.adapters.omr_repair import repaired, repaired_archive

DIVISIONS = 12
EIGHTH = DIVISIONS // 2


def _sheet(places: list[tuple[int, int]]) -> str:
    """A one-staff, one-measure sheet: a chord of one head, stem and beam for each (x, pitch)."""
    inters, relations, chords = [], [], []
    for index, (x, pitch) in enumerate(places):
        head, stem, chord = 100 + index, 200 + index, 300 + index
        inters += [
            f'<head pitch="{pitch}" shape="NOTEHEAD_BLACK" staff="1" id="{head}">'
            f'<bounds x="{x}" y="0" w="24" h="20"/></head>',
            f'<stem id="{stem}"><bounds x="{x}" y="0" w="3" h="60"/></stem>',
            f'<head-chord staff="1" id="{chord}">'
            f'<bounds x="{x}" y="0" w="24" h="60"/></head-chord>',
        ]
        relations += [
            f'<relation source="{chord}" target="{head}"><containment/></relation>',
            f'<relation source="{chord}" target="{stem}"><chord-stem/></relation>',
            f'<relation source="{900 + index // 3}" target="{stem}"><beam-stem/></relation>',
        ]
        chords.append(str(chord))
    return (
        '<sheet><page id="1" measure-count="1"><system id="1">'
        f'<part id="1"><staff id="1"/><measure abnormal="true" id="1">'
        f"<head-chords>{' '.join(chords)}</head-chords></measure></part>"
        f"<sig><inters>{''.join(inters)}</inters><relations>{''.join(relations)}</relations></sig>"
        "</system></page></sheet>"
    )


def _book(places: list[tuple[int, int]]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as book:
        book.writestr("sheet#1/sheet#1.xml", _sheet(places))
    return out.getvalue()


def _note(step: str, octave: int) -> str:
    return (
        f"<note><pitch><step>{step}</step><octave>{octave}</octave></pitch>"
        f"<duration>{EIGHTH}</duration><voice>1</voice><type>eighth</type></note>"
    )


def _musicxml(notes: str, beats: int = 3, unit: int = 4) -> bytes:
    return (
        '<score-partwise><part-list/><part id="P1"><measure number="1"><attributes>'
        f"<divisions>{DIVISIONS}</divisions><key><fifths>1</fifths></key>"
        f"<time><beats>{beats}</beats><beat-type>{unit}</beat-type></time>"
        f"<clef><sign>G</sign><line>2</line></clef></attributes>{notes}</measure></part>"
        "</score-partwise>"
    ).encode()


# Treble clef: pitch 0 is B4, 2 is G4, -1 is C5 (positive goes down the staff).
NINE = [(100 + 60 * i, pitch) for i, pitch in enumerate([2, 1, 0, -2, -1, -1, 4, 3, 2])]


def test_the_last_three_of_nine_eighths_in_three_four_come_back_as_triplets():
    six = _musicxml(
        _note("G", 4)
        + _note("A", 4)
        + _note("B", 4)
        + _note("D", 5)
        + _note("C", 5)
        + _note("C", 5)
    )
    fixed = repaired(six, _book(NINE))
    assert fixed is not None
    notes = ElementTree.fromstring(fixed).findall("part/measure/note")
    assert [n.findtext("pitch/step") for n in notes] == list("GABDCCEFG")  # E4, F4, G4
    assert {n.findtext("duration") for n in notes} == {str(EIGHTH * 2 // 3)}
    assert all(n.find("time-modification/actual-notes").text == "3" for n in notes)
    assert [t.get("type") for n in notes for t in n.findall("notations/tuplet")] == [
        "start",
        "stop",
    ] * 3


def test_the_key_signature_marks_a_dropped_note_sharp():
    six = _musicxml("".join(_note(*p) for p in [("G", 4)] * 6))
    places = [(100 + 60 * i, pitch) for i, pitch in enumerate([2, 2, 2, 2, 2, 2, 3, 3, 3])]
    notes = ElementTree.fromstring(repaired(six, _book(places)) or b"").findall("part/measure/note")
    assert [n.findtext("pitch/step") for n in notes[6:]] == ["F", "F", "F"]
    assert [n.findtext("pitch/alter") for n in notes[6:]] == ["1", "1", "1"]  # G major: F sharp


def test_a_measure_that_is_not_abnormal_or_has_nothing_dropped_is_left_alone():
    full = _musicxml("".join(_note(*p) for p in [("G", 4)] * 6))
    places = [(100 + 60 * i, 2) for i in range(6)]
    assert repaired(full, _book(places)) is None


def test_an_abnormal_measure_numbered_with_a_letter_is_followed_all_the_same():
    six = _musicxml("".join(_note(*p) for p in [("G", 4)] * 6))
    places = [(100 + 60 * i, pitch) for i, pitch in enumerate([2, 2, 2, 2, 2, 2, 3, 3, 3])]
    sheet = _sheet(places).replace('abnormal="true" id="1"', 'abnormal="true" id="1C"')
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as book:
        book.writestr("sheet#1/sheet#1.xml", sheet)
    fixed = repaired(six, out.getvalue())
    assert fixed is not None
    notes = ElementTree.fromstring(fixed).findall("part/measure/note")
    assert [n.findtext("pitch/step") for n in notes] == list("GGGGGGFFF")


def test_notes_that_are_not_where_the_sheet_has_them_are_left_alone():
    six = _musicxml("".join(_note("C", 4) for _ in range(6)))
    assert repaired(six, _book(NINE)) is None


def test_a_compressed_file_is_repaired_whole():
    six = _musicxml(
        _note("G", 4)
        + _note("A", 4)
        + _note("B", 4)
        + _note("D", 5)
        + _note("C", 5)
        + _note("C", 5)
    )
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            '<container><rootfiles><rootfile full-path="score.xml"/></rootfiles></container>',
        )
        archive.writestr("score.xml", six)
    fixed = repaired_archive(out.getvalue(), _book(NINE))
    assert fixed is not None
    with zipfile.ZipFile(io.BytesIO(fixed)) as archive:
        assert (
            len(ElementTree.fromstring(archive.read("score.xml")).findall("part/measure/note")) == 9
        )


def _score(first: str, second: str, first_key: bool) -> bytes:
    return (
        '<score-partwise><part-list/><part id="P1">'
        '<measure number="1"><attributes>'
        f"<divisions>{DIVISIONS}</divisions>"
        + ("<key><fifths>2</fifths></key>" if first_key else "")
        + '<time><beats>2</beats><beat-type>4</beat-type></time>'
        f"<clef><sign>G</sign><line>2</line></clef></attributes>{first}</measure>"
        '<measure number="2"><attributes>'
        '<key><fifths>2</fifths></key></attributes>'
        f"{second}</measure></part></score-partwise>"
    ).encode()


GRACE_CHORD = (
    "<note><grace/><pitch><step>B</step><octave>4</octave></pitch>"
    "<voice>1</voice><type>quarter</type></note>"
    "<note><chord/><pitch><step>C</step><alter>1</alter><octave>5</octave></pitch>"
    f"<duration>{EIGHTH}</duration><voice>1</voice><type>quarter</type>"
    "<accidental>sharp</accidental></note>"
)


def test_a_grace_chord_standing_for_a_key_signature_the_engine_missed_is_dropped():
    bar = GRACE_CHORD + _note("F", 4) + _note("D", 5) + _note("D", 5)
    score = _score(bar, _note("B", 4), False)
    fixed = repaired(score, _book([]))
    assert fixed is not None
    root = ElementTree.fromstring(fixed)
    assert root.findall(".//grace") == []
    assert [n.findtext("pitch/step") for n in root.findall("part/measure/note")] == [
        "F",
        "D",
        "D",
        "B",
    ]


def test_an_opening_grace_chord_keeps_its_place_when_the_first_bar_has_a_key():
    score = _score(GRACE_CHORD + _note("F", 4) + _note("D", 5) + _note("D", 5), _note("B", 4), True)
    assert repaired(score, _book([])) is None


def test_an_opening_grace_chord_keeps_its_place_when_no_key_is_declared():
    score = (
        '<score-partwise><part-list/><part id="P1">'
        '<measure number="1"><attributes>'
        f"<divisions>{DIVISIONS}</divisions>"
        '<time><beats>2</beats><beat-type>4</beat-type></time>'
        f"<clef><sign>G</sign><line>2</line></clef></attributes>"
        f"{GRACE_CHORD}{_note('F', 4)}{_note('D', 5)}{_note('D', 5)}"
        "</measure></part></score-partwise>"
    ).encode()
    assert repaired(score, _book([])) is None

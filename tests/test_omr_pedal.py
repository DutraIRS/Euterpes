"""The sustain pedal of a scanned page: picked from what the reader of words read, then written."""

from xml.etree import ElementTree

from euterpes.core.importers.musicxml import read_musicxml
from euterpes.omr_pedal import pedal_signs, place_pedal, write_pedal
from euterpes.omr_words import Line, Staff
from tests.test_omr_wedges import _measure

STAVES = [Staff(100, 100, 1400, 140), Staff(100, 400, 1400, 440)]
"""Two lines of music, one staff each."""


def sign(text, left, top=160, width=50, score=0.8):
    return Line(text, left, top, left + width, top + 30, score)


def test_the_pedal_signs_as_the_reader_reads_them_and_the_stars_level_with_them():
    lines = [
        sign("Sed.", 200),
        sign("崇", 400, width=25, score=0.55),
        sign("Eed.", 600),
        sign("*", 800, top=220, width=25),  # not level with a Ped.: no star
        sign("3", 700, width=20),  # a fingering
        sign("Ped.", 900, score=0.3),  # the reader doubts it
        sign("Ped.", 900, top=900),  # far from every staff
        sign("dolce", 1000),
    ]
    assert [line.text for line in pedal_signs(lines, STAVES)] == ["Sed.", "Eed.", "崇"]


def test_the_pedal_goes_down_at_its_sign_comes_up_at_the_star_and_changes_at_a_sign_while_down():
    notes = [(210, 120), (420, 120), (610, 120), (1300, 120), (300, 420)]
    signs = [
        sign("Ped.", 600),
        sign("*", 410, width=20),
        sign("Ped.", 195),
        sign("Ped.", 1290),
        sign("*", 280, top=460, width=20),  # on the next line: the pedal held over the line's end
        sign("*", 1350, top=460, width=20),  # while the pedal is up: a misreading
    ]
    assert place_pedal(signs, STAVES, notes) == [
        (0, "start"),
        (1, "stop"),
        (2, "start"),
        (3, "change"),
        (4, "stop"),
    ]


def test_the_pedal_is_written_below_its_notes_and_the_importer_takes_it():
    score = _measure(("C", "", False), ("D", "", False), ("E", "", False), ("F", "", False))
    notes = score.findall("part/measure/note")
    write_pedal([(notes[0], "start"), (notes[1], "change"), (notes[2], "stop")], score)
    assert {each.get("placement") for each in score.iter("direction")} == {"below"}
    events = list(read_musicxml(ElementTree.tostring(score)).events())
    assert [event.pedal for event in events] == [("down",), ("up", "down"), ("up",), ()]
    write_pedal([(notes[3], "start")], score)
    assert len(list(score.iter("pedal"))) == 3, "a score with pedal marks is left as it is"

"""A triplet's printed 3, where the bar gives homr no reason to read a triplet."""

from xml.etree import ElementTree

from euterpes.omr_fingers import write_triplets


def _eighth(step: str = "C") -> str:
    return (
        f"<note><pitch><step>{step}</step><octave>4</octave></pitch><duration>6</duration>"
        "<type>eighth</type><notations/></note>"
    )


def _score(notes: str, beats: int = 3) -> ElementTree.Element:
    return ElementTree.fromstring(
        "<score-partwise><part><measure number='1'><attributes><divisions>12</divisions>"
        f"<time><beats>{beats}</beats><beat-type>4</beat-type></time></attributes>{notes}"
        "</measure></part></score-partwise>"
    )


def test_three_eighths_of_a_pickup_with_a_figure_over_the_middle_one_are_a_triplet():
    score = _score(_eighth("G") + _eighth("A") + _eighth("B"))
    notes = score.findall(".//note")
    write_triplets([notes[1]], score)
    assert [note.findtext("duration") for note in notes] == ["4", "4", "4"]
    assert [note.findtext("time-modification/actual-notes") for note in notes] == ["3"] * 3
    assert notes[0].find("notations/tuplet").get("type") == "start"
    assert notes[2].find("notations/tuplet").get("type") == "stop"
    assert notes[1].find("notations/tuplet") is None


def test_a_figure_over_a_full_bar_is_left_to_the_bar_to_explain():
    score = _score(_eighth() * 6)
    notes = score.findall(".//note")
    write_triplets([notes[1]], score)
    assert all(note.find("time-modification") is None for note in notes)


def test_a_figure_over_the_end_of_a_run_is_no_triplets_figure():
    score = _score(_eighth() * 3)
    notes = score.findall(".//note")
    write_triplets([notes[0]], score)
    assert all(note.find("time-modification") is None for note in notes)


def test_a_figure_over_notes_of_different_values_makes_no_triplet():
    quarter = _eighth().replace("eighth", "quarter").replace(">6<", ">12<")
    score = _score(_eighth() + quarter + _eighth())
    notes = score.findall(".//note")
    write_triplets([notes[1]], score)
    assert all(note.find("time-modification") is None for note in notes)


def test_the_notes_of_a_chord_in_a_triplet_take_its_length_too():
    chord = _eighth("E").replace("<note>", "<note><chord/>")
    score = _score(_eighth("G") + _eighth("A") + chord + _eighth("B"))
    notes = score.findall(".//note")
    write_triplets([notes[1]], score)
    assert [note.findtext("duration") for note in notes] == ["4"] * 4
    assert [note.findtext("time-modification/actual-notes") for note in notes] == ["3"] * 4
    assert notes[2].find("notations/tuplet") is None


def test_the_triplets_bracket_stands_before_the_lyric_and_takes_a_free_number():
    lyric = "<lyric number='1'><text>la</text></lyric>"
    first = _eighth("G").replace("<notations/>", "<notations><tuplet type='stop' number='1'/>")
    first = first.replace("</note>", f"</notations>{lyric}</note>")
    score = _score(first + _eighth("A") + _eighth("B"))
    notes = score.findall(".//note")
    write_triplets([notes[1]], score)
    assert [child.tag for child in notes[0]][-2:] == ["notations", "lyric"]
    assert [tuplet.get("number") for tuplet in notes[0].iter("tuplet")] == ["1", "2"]
    assert notes[2].find("notations/tuplet").get("number") == "2"


def test_a_note_without_a_readable_length_leaves_the_run_as_it_is():
    score = _score(_eighth("G") + _eighth("A") + _eighth("B"))
    notes = score.findall(".//note")
    notes[0].find("duration").text = "6.0"
    write_triplets([notes[1]], score)
    assert all(note.find("time-modification") is None for note in notes)

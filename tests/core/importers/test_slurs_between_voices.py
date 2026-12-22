"""A slur that a page's reader begins in one voice and ends in another is written in one."""

from dataclasses import replace

from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Syllable, slur_pairs

REST = "rest"


def _notes(voice: int, staff: int, *notes: str) -> str:
    """Eighths of a voice: ``C4``, with ``(1`` or ``)1`` after it for a slur of that number."""
    written = ""
    for note in notes:
        name, *slurs = note.split()
        pitch = f"<pitch><step>{name[0]}</step><octave>{name[1:]}</octave></pitch>"
        marks = "".join(
            f'<slur type="{"start" if slur[0] == "(" else "stop"}" number="{slur[1:]}"/>'
            for slur in slurs
        )
        written += (
            f"<note>{'<rest/>' if name == REST else pitch}<duration>1</duration>"
            f"<voice>{voice}</voice><type>eighth</type><staff>{staff}</staff>"
            f"<notations>{marks}</notations></note>"
        )
    return written


def _back(eighths: int) -> str:
    return f"<backup><duration>{eighths}</duration></backup>"


def _on(eighths: int) -> str:
    return f"<forward><duration>{eighths}</duration></forward>"


def _xml(*measures: str, staves: int = 1) -> str:
    head = (
        "<attributes><divisions>2</divisions><time><beats>2</beats><beat-type>4</beat-type>"
        f"</time><staves>{staves}</staves></attributes>"
    )
    written = "".join(
        f'<measure number="{number}">{"" if number > 1 else head}{content}</measure>'
        for number, content in enumerate(measures, start=1)
    )
    return (
        '<score-partwise><part-list><score-part id="P0"/></part-list>'
        f'<part id="P0">{written}</part></score-partwise>'
    )


def _slurs(*measures: str, staves: int = 1) -> tuple[list[str], str]:
    """The slurs LilyPond draws for a page read, as it is written, each by its notes; the text."""
    xml = _xml(*measures, staves=staves)
    text = write_score(read_musicxml(xml.encode("utf-8"), fit_bars=True))
    lanes: dict[int, list] = {}
    for staff in parse(text).score.staves:
        for voice in staff.voices:
            for event in voice.events:
                lanes.setdefault(event.slur_voice, []).append(event)
    found = [
        (begin.onset, "".join("CDEFGAB"[each.notes[0].pitch.step] for each in (begin, end)))
        for lane in lanes.values()
        for begin, end, _phrase in slur_pairs(sorted(lane, key=lambda each: each.onset))
    ]
    return [names for _onset, names in sorted(found)], text


def test_the_slur_goes_to_the_voice_with_a_note_at_both_its_ends():
    upper = _notes(1, 1, "C5 (1", "D5", "E5 (1", "F5 )1")
    lower = _notes(2, 1, "G4", "A4 )1", "G4", "A4")
    assert _slurs(upper + _back(4) + lower)[0] == ["GA", "EF"]


def test_a_slur_whose_other_voice_was_silent_ends_before_the_next_one():
    upper = _notes(1, 1, "C5 (1", "D5", "E5 (1", "F5 )1")
    lower = _on(1) + _notes(2, 1, "A4 )1", "G4", "A4")
    assert _slurs(upper + _back(4) + lower)[0] == ["CD", "EF"]


def test_an_end_from_another_voice_closes_no_slur_of_this_one():
    """The first slur ends before a silence, though an end with no beginning comes much later."""
    first = _notes(1, 1, "C5 (2", "D5", REST, REST)
    assert _slurs(first, _notes(1, 1, "E5 (1", "F5 )1", REST, "G5 )1"))[0] == ["CD", "EF"]


def test_slurs_with_no_end_meet_where_the_next_begins():
    upper = _notes(1, 1, "C5 (1", "D5 (1", "E5 (1", "F5")
    assert _slurs(upper)[0] == ["CD", "DE", "EF"]


def test_a_file_that_is_no_page_read_keeps_the_slurs_it_wrote():
    upper = _notes(1, 1, "C5 (1", "D5", "E5", "F5")
    lower = _notes(2, 1, "G4", "A4 )1", "G4", "A4")
    voices = read_musicxml(_xml(upper + _back(4) + lower).encode("utf-8")).staves[0].voices
    assert [event.slur_starts for event in voices[0].events] == [1, 0, 0, 0]
    assert [event.slur_ends for event in voices[1].events] == [0, 1, 0, 0]


def test_a_run_that_the_other_hand_ends_is_one_voice_across_the_staves():
    r"""Its slur has the number of each staff at each end, as the engine sees them there."""
    left = _notes(5, 2, "C3 (2", "E3")
    right = _on(2) + _notes(2, 1, "G4", "C5 )1")
    slurs, text = _slurs(left + _back(2) + right, left + _back(2) + right, staves=2)
    assert slurs == ["CC", "CC"]
    assert text.count(r"\change Staff") >= 3


def test_hands_that_play_together_are_not_joined():
    left = _notes(5, 2, "C3 (2", "E3", "G3")
    right = _on(2) + _notes(2, 1, "G4", "C5 )1")
    slurs, text = _slurs(left + _back(3) + right, staves=2)
    assert r"\change Staff" not in text and slurs == ["CG"]


def test_two_slurs_without_a_number_may_begin_at_one_note():
    notes = _notes(1, 1, "C5 (1 (1", "D5 )1", "E5", "F5 )1")
    assert sorted(_slurs(notes)[0]) == ["CD", "CF"]


def test_a_slur_over_notes_sung_each_on_its_syllable_is_a_phrasing_slur():
    """One verse holds a syllable over the slur, the other has one at each note."""
    score = parse("{ c'4( d') e'( f') }").score
    voice = score.staves[0].voices[0]
    sung = [("How", "The"), (None, "moss"), ("dear", "co"), (None, None)]
    events = tuple(
        replace(
            event,
            lyrics=tuple(Syllable(text, verse=n) for n, text in enumerate(verses) if text),
        )
        for event, verses in zip(voice.events, sung, strict=True)
    )
    staff = replace(score.staves[0], voices=(replace(voice, events=events),))
    text = write_score(replace(score, staves=(staff,)))
    assert r"c4\( d\) e( f)" in text
    read = parse(text).score.staves[0].voices[0].events
    assert [{s.verse: s.text for s in event.lyrics} for event in read] == [
        {0: "How", 1: "The"},
        {1: "moss"},
        {0: "dear", 1: "co"},
        {},
    ]


def test_a_slur_that_nothing_follows_is_left_out():
    """LilyPond would draw none, and none of those after it."""
    first = _notes(1, 1, "C5", "D5", "E5 (1", REST)
    assert _slurs(first, _notes(1, 1, "E5 (1", "F5 )1", "G5", "A5"))[0] == ["EF"]

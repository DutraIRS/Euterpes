r"""Stems and rests turned as the page has them: ``\voiceOne``, ``\stemUp`` and ``\rest``."""

import re
from dataclasses import replace
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.engraving.analysis import turned
from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Score, Voice
from euterpes.core.pitch import Pitch

_TURNS = re.compile(r"\\(?:stem(?:Up|Down|Neutral)|voice\w+|oneVoice)|\b[a-g][',]*\d*\\rest")


def _printed(source: str, *stems: str) -> Score:
    """A score whose voices' notes have their stems as told: ``u`` up, ``d`` down, ``.`` unknown."""
    score = parse(source).score
    (staff,) = score.staves
    voices = []
    for voice, ways in zip(staff.voices, stems, strict=True):
        told = iter({"u": 1, "d": -1, ".": 0}[way] for way in ways)
        events = tuple(
            replace(event, stem=next(told) if event.notes else 0) for event in voice.events
        )
        assert next(told, None) is None
        voices.append(Voice(voice.number, events))
    return replace(score, staves=(replace(staff, voices=tuple(voices)),))


def _turns(score: Score) -> list[str]:
    """What the file of a score says of how its notes and rests are turned."""
    return _TURNS.findall(write_score(score))


def _ups(score: Score) -> list[bool]:
    """Which stems of a score go up when its file is read back and engraved, voice by voice."""
    back = parse(write_score(score)).score
    ways = turned(back).up
    return [
        ways[event.id]
        for staff in back.staves
        for voice in staff.voices
        for event in voice.events
        if event.notes
    ]


def test_stems_that_go_as_the_notes_fall_are_not_written():
    score = _printed("{ c'4 d' c'' d'' }", "uudd")
    assert _turns(score) == []
    assert _ups(score) == [True, True, False, False]


def test_a_stem_turned_the_other_way_is_written_and_the_next_one_freed():
    score = _printed("{ c'4 d' c'' d'' }", "uddd")
    assert _turns(score) == ["\\stemDown", "\\stemNeutral"]
    assert _ups(score) == [True, False, False, False]


def test_stems_turned_alike_are_told_once_through_the_notes_that_fall_that_way_too():
    score = _printed("{ c'4 c'' d' d'' }", "dddd")
    assert _turns(score) == ["\\stemDown", "\\stemNeutral"]
    assert _ups(score) == [False] * 4


def test_the_stems_of_two_notes_under_one_tremolo_are_told_before_it():
    """A command between them would make of the two notes as many as the strokes say."""
    for stems, way in (("ddd", "\\stemDown"), ("uud", "\\stemUp")):
        score = _printed("{ \\repeat tremolo 4 { c'16 c''' } c''2 }", stems)
        text = write_score(score)
        assert f"{way} \\repeat tremolo 4 {{ c16 c'' }}" in text
        assert [event.tremolo_pair for event in parse(text).score.events()] == [1, 2, 0]
    assert _turns(_printed("{ \\repeat tremolo 4 { c'16 e' } c''2 }", "uud")) == []


def test_a_note_whose_tremolo_goes_on_to_no_note_is_written():
    """A page read wrongly, or a file: the second of the two notes is not there."""
    score = _printed("{ c'4 r c''2 }", "dd")
    ((voice,),) = [staff.voices for staff in score.staves]
    first, *others = voice.events
    alone = Voice(voice.number, (replace(first, tremolo=16, tremolo_pair=1), *others))
    score = replace(score, staves=(replace(score.staves[0], voices=(alone,)),))
    assert "\\stemDown" in write_score(score)


def test_a_stem_that_is_not_known_is_left_to_the_notes():
    assert _turns(_printed("{ c'4 d' c'' d'' }", "....")) == []


def test_two_voices_with_their_stems_as_their_numbers_say_need_nothing_more():
    score = _printed("<< { c''4 d'' e'' f'' } \\\\ { c'4 d' e' f' } >>", "uuuu", "dddd")
    assert _turns(score) == ["\\voiceOne", "\\voiceTwo"]


def test_voices_whose_stems_are_the_other_way_round_change_numbers():
    score = _printed("<< { c''4 d'' e'' f'' } \\\\ { c'4 d' e' f' } >>", "dddd", "uuuu")
    assert _turns(score) == ["\\voiceTwo", "\\voiceOne"]
    assert _ups(score) == [False] * 4 + [True] * 4


def test_a_stem_of_a_voice_is_turned_back_as_its_number_says():
    score = _printed("<< { c''4 d'' e'' f'' } \\\\ { c'4 d' e' f' } >>", "uduu", "dddd")
    assert _turns(score) == ["\\voiceOne", "\\stemDown", "\\stemUp", "\\voiceTwo"]
    assert _ups(score) == [True, False, True, True] + [False] * 4


def test_a_voices_command_frees_the_stems_of_the_bar_before():
    source = "<< { c''4 d'' e'' f'' | c''2 d'' } \\\\ { s1 | c'4 d' e' f' } >>"
    score = _printed(source, "uuuuuu", "dddd")
    assert _turns(score) == ["\\stemUp", "\\voiceOne", "\\voiceTwo"]


def test_a_stem_is_freed_in_the_bar_that_turned_it():
    score = _printed("{ \\time 2/4 c''4 c' | c''4 c' }", "uuuu")
    assert _turns(score) == ["\\stemUp", "\\stemNeutral"] * 2


def _bar(*notes: partwise.Sounding, more: tuple[partwise.Sounding, ...] = ()) -> Score:
    """A bar of one voice, or two, whose notes are placed as a page has them."""
    voices = {"1": list(notes)} | ({"2": list(more)} if more else {})
    placed = {
        name: [replace(note, at=5.0 + 9 * place) for place, note in enumerate(voice)]
        for name, voice in voices.items()
    }
    sheet = partwise.Sheet(148, 210, 2.0, (8, 10, 12, 12))
    part = partwise.Part(bars=[partwise.Bar(placed, width=50.0)])
    return read_musicxml(partwise.to_musicxml([part], {}, sheet))


_QUARTER = Fraction(1, 4)
_LOW, _HIGH = Pitch(0, 0, 4), Pitch(0, 0, 5)


def test_stems_are_written_as_musicxml_and_read_back():
    score = _bar(
        partwise.Sounding(_QUARTER, (_LOW,), stem=-1),
        partwise.Sounding(_QUARTER, (_LOW,), stem=1),
        partwise.Sounding(Fraction(1, 2), (_LOW,)),
    )
    assert [event.stem for event in score.events()] == [-1, 1, 0]


def test_a_rest_at_another_height_is_written_as_a_note_at_rest():
    middle, high = Pitch(6, 0, 4), Pitch(3, 0, 5)
    score = _bar(
        partwise.Sounding(_QUARTER, height=high),
        partwise.Sounding(_QUARTER, height=middle),
        partwise.Sounding(Fraction(1, 2), (_HIGH,), stem=-1),
    )
    assert _turns(score) == ["f'4\\rest"]
    back = [event for event in parse(write_score(score)).score.events() if not event.notes]
    assert [event.rest_pitch for event in back] == [high, None]


def test_a_rest_where_its_voice_has_it_is_written_as_a_rest():
    """The rests of an upper voice stand over the middle line, those of a lower one under it."""
    over, under = Pitch(3, 0, 5), Pitch(2, 0, 4)
    half = Fraction(1, 2)
    score = _bar(
        partwise.Sounding(half, height=over),
        partwise.Sounding(half, (_HIGH,), stem=1),
        more=(
            partwise.Sounding(half, height=under),
            partwise.Sounding(half, (_LOW,), stem=-1),
        ),
    )
    assert _turns(score) == ["\\voiceOne", "\\voiceTwo"]


def test_a_chord_told_its_stem_on_its_first_note_only_keeps_it():
    """MusicXML gives a chord's stem on each of its notes or on the first."""
    sheet = partwise.Sheet(148, 210, 2.0, (8, 10, 12, 12))
    chord = partwise.Sounding(Fraction(1, 2), (_LOW, Pitch(2, 0, 4)), stem=-1, at=5.0)
    data = partwise.to_musicxml(
        [partwise.Part(bars=[partwise.Bar({"1": [chord]}, width=50.0)])], {}, sheet
    )
    first, stem, rest = data.partition(b"<stem>down</stem>")
    (event,) = read_musicxml(first + stem + rest.replace(stem, b"")).events()
    assert len(event.notes) == 2 and event.stem == -1


def test_a_file_that_places_no_notes_leaves_its_stems_to_the_engraver():
    note = partwise.Sounding(Fraction(1), (_LOW,), stem=-1)
    data = partwise.to_musicxml([partwise.Part(bars=[partwise.Bar({"1": [note]})])], {})
    assert b"<stem>" in data
    assert [event.stem for event in read_musicxml(data).events()] == [0]


def test_a_rest_that_gives_way_to_the_notes_beside_it_is_written_as_a_rest():
    """Over the f'' of a lower voice LilyPond sets the half rest of the upper one at b''."""
    half = Fraction(1, 2)
    low = partwise.Sounding(half, (Pitch(3, 0, 5),), stem=-1)

    def turns(height: Pitch) -> list[str]:
        upper = partwise.Sounding(half, height=height)
        return _turns(_bar(upper, partwise.Sounding(half, (_HIGH,), stem=1), more=(low, low)))

    assert turns(Pitch(3, 0, 5)) == ["\\voiceOne", "f'2\\rest", "\\voiceTwo"]
    assert turns(Pitch(6, 0, 5)) == ["\\voiceOne", "\\voiceTwo"]


def test_a_voice_that_visits_a_staff_leaves_the_voices_there_their_numbers():
    r"""The lower staff's own two voices are ``\\voiceOne`` and ``\\voiceTwo`` beside a visitor."""
    eighth, half = Fraction(1, 8), Fraction(1, 2)
    beams = ("begin", "", "", "end")
    run = [
        partwise.Sounding(eighth, (_LOW,), staff=2 if place else 1, beam=beam, group=0)
        for place, beam in enumerate(beams)
    ]
    run.append(partwise.Sounding(half, (_HIGH,)))
    upper = [partwise.Sounding(half, (Pitch(0, 0, 3),), staff=2)] * 2
    lower = [partwise.Sounding(half, (Pitch(0, 0, 2),), staff=2)] * 2
    bar = partwise.Bar({"1": run, "2": upper, "3": lower})
    text = write_score(
        read_musicxml(partwise.to_musicxml([partwise.Part(bars=[bar], staves=2)], {}))
    )
    lower_staff = text[text.rindex("\\new Staff") :]
    assert _TURNS.findall(lower_staff) == ["\\voiceOne", "\\voiceTwo"]


def test_stems_that_a_file_says_it_does_not_know_are_not_read():
    note = partwise.Sounding(Fraction(1, 2), (_LOW,), stem=-1, at=5.0)
    sheet = partwise.Sheet(148, 210, 2.0, (8, 10, 12, 12))
    bar = partwise.Bar({"1": [note]}, width=50.0)
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {}, sheet)
    said = b'<identification><encoding><supports element="stem" type="no"/></encoding>'
    assert [event.stem for event in read_musicxml(data).events()] == [-1]
    unknown = data.replace(b"<identification>", said)
    assert [event.stem for event in read_musicxml(unknown).events()] == [0]


def _figured(source: str, *sides: int) -> Score:
    """A score whose tuplets have their figures as told: 1 over the notes, -1 under, 0 unknown."""
    score = parse(source).score
    ids = sorted({tuplet.id for event in score.events() for tuplet in event.tuplets})
    side = dict(zip(ids, sides, strict=True))

    def told(voice: Voice) -> Voice:
        events = (
            replace(event, tuplets=tuple(replace(t, side=side[t.id]) for t in event.tuplets))
            for event in voice.events
        )
        return Voice(voice.number, tuple(events))

    staves = (
        replace(staff, voices=tuple(told(voice) for voice in staff.voices))
        for staff in score.staves
    )
    return replace(score, staves=tuple(staves))


def _figures(score: Score) -> list[str]:
    """What the file of a score says of the sides of its tuplets, with its voices' numbers."""
    return re.findall(r"\\(tuplet(?:Up|Down|Neutral)|voice\w+|oneVoice)", write_score(score))


_THREES = r"\tuplet 3/2 { c'8 d' e' } "
_HIGH_THREES = r"\tuplet 3/2 { c''8 d'' e'' } "


def test_a_figure_on_the_side_of_the_stems_is_not_said():
    score = _figured("{ " + 2 * _THREES + 2 * _HIGH_THREES + "}", 1, 0, -1, 0)
    assert _figures(score) == []


def test_figures_across_from_the_stems_are_said_once_and_the_next_one_is_freed():
    score = _figured("{ " + 3 * _THREES + _HIGH_THREES + "}", -1, -1, 1, -1)
    assert _figures(score) == ["tupletDown", "tupletNeutral"]
    back = parse(write_score(score)).score
    sides = {tuplet.id: tuplet.side for event in back.events() for tuplet in event.tuplets}
    assert list(sides.values()) == [-1, -1, 0, 0]


def test_the_figures_of_a_voice_beside_another_go_back_to_its_own_side():
    upper, lower = 2 * (_HIGH_THREES + "c''4 "), _THREES + "c'4 c'2"
    score = _figured(f"{{ << {{ {upper}}} \\\\ {{ {lower} }} >> }}", -1, 0, -1)
    assert _figures(score) == ["voiceOne", "tupletDown", "tupletUp", "voiceTwo"]


def test_a_voices_command_frees_its_figures():
    r"""``\oneVoice`` undoes ``\tupletDown``, which is said again where the figure is under."""
    upper = f"{_THREES}c'4 c'2 c'1 {_THREES}c'4 c'2"
    score = _figured(f"{{ << {{ {upper} }} \\\\ {{ c'1 s1 c'1 }} >> }}", -1, -1)
    said = ["voiceOne", "tupletDown", "oneVoice", "voiceOne", "tupletDown", "voiceTwo"]
    assert _figures(score) == said
    text = "{ \\tupletDown \\voiceOne " + _THREES + "\\tupletDown \\oneVoice " + _THREES + "}"
    assert {t.side for event in parse(text).score.events() for t in event.tuplets} == {0}


def test_a_figure_that_is_not_shown_has_no_side_to_say():
    hidden = r"\omit TupletNumber \omit TupletBracket " + _THREES
    assert _figures(_figured("{ " + hidden + "}", -1)) == []


def test_a_file_may_say_on_which_side_of_its_notes_a_tuplets_figure_is():
    eighth = partwise.Sounding(Fraction(1, 12), (_LOW,), shown=Duration(3))
    for ratio, side in ((partwise.Over((3, 2)), 1), (partwise.Under((3, 2)), -1), ((3, 2), 0)):
        notes = [replace(eighth, tuplet=ratio, tuplet_start=at == 0) for at in range(3)]
        notes[-1] = replace(notes[-1], tuplet_stop=True)
        score = _bar(*notes, partwise.Sounding(Fraction(3, 4), (_LOW,)))
        assert {tuplet.side for event in score.events() for tuplet in event.tuplets} == {side}

r"""Which way each voice of a staff goes, and where its file has to turn a stem.

LilyPond points the stems of a staff's upper voice up and those of the lower down
(``\voiceOne``, ``\voiceTwo``), and those of a voice that has the staff to itself as the notes
fall (``\oneVoice``). A page may do otherwise: a score that knows its stems is written so that
they come out as they are, with ``\stemUp`` and ``\stemDown`` where nothing else gives them.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction

from euterpes.core.engraving.analysis import Analysis, turned
from euterpes.core.engraving.beams import tuplet_side
from euterpes.core.engraving.dynamic_lines import DYNAMIC_LINE
from euterpes.core.engraving.notation import has_stem, staff_position
from euterpes.core.engraving.rest_places import rest_place
from euterpes.core.engraving.rests import hung
from euterpes.core.engraving.scripts import is_above, is_script
from euterpes.core.engraving.slurs import hangs
from euterpes.core.engraving.ties import among, own_sides, tie_target
from euterpes.core.importers.mark_places import moved_lines
from euterpes.core.model import Event, EventKind, Score, Voice, grace_slurs, slur_pairs

_VOICE_COMMANDS = ("\\oneVoice", "\\voiceOne", "\\voiceTwo", "\\voiceThree", "\\voiceFour")
_STEMS = {1: "\\stemUp", -1: "\\stemDown", 0: "\\stemNeutral"}
_TUPLETS = {1: "\\tupletUp", -1: "\\tupletDown", 0: "\\tupletNeutral"}

type Numbers = dict[int, int]
"""The number a voice has in each bar where it has something on the page: 0 alone, or 1 to 4."""


def numbers_of(score: Score, voices: Sequence[Voice]) -> list[Numbers]:
    r"""The number each of a staff's voices has, bar by bar.

    A voice that has the staff to itself through a bar is written there as the only one, as
    editions set it: its stems follow the pitch and its rests stand in the middle. Where the
    stems of two voices are the other way round than their numbers would turn them, the voices
    change numbers.
    """
    starts = [bar.start for bar in score.bars]
    heard = [_bars_heard(starts, voice) for voice in voices]
    turned = [_turns(starts, voice) for voice in voices]
    found: list[Numbers] = [{} for _ in voices]
    for bar in sorted({bar for bars in heard for bar in bars}):
        here = [index for index, bars in enumerate(heard) if bar in bars]
        if len(here) == 1:
            found[here[0]][bar] = 0
            continue
        own = [min(voices[index].number or index + 1, 4) for index in here]
        ways = [turned[index].get(bar, 0) for index in here]
        for index, number in zip(here, _as_turned(own, ways), strict=True):
            found[index][bar] = number
    return found


def _as_turned(numbers: list[int], ways: list[int]) -> list[int]:
    """The numbers of voices dealt so that those with their stems up have the odd ones."""
    known = [place for place, way in enumerate(ways) if way]
    up = [place for place in known if ways[place] > 0]
    down = [place for place in known if ways[place] < 0]
    dealt = sorted(numbers[place] for place in known)
    odd = [number for number in dealt if number % 2]
    even = [number for number in dealt if not number % 2]
    if (len(up), len(down)) != (len(odd), len(even)):
        return numbers
    for places, own in ((up, odd), (down, even)):
        for place, number in zip(places, own, strict=True):
            numbers[place] = number
    return numbers


def _turns(starts: Sequence[Fraction], voice: Voice) -> dict[int, int]:
    """Which way most of the stems of a voice go in each bar that tells: 1 up, -1 down."""
    ways: dict[int, int] = {}
    for event in voice.events:
        if event.stem and not event.grace:
            bar = bisect_right(starts, event.onset) - 1
            ways[bar] = ways.get(bar, 0) + event.stem
    return {bar: (way > 0) - (way < 0) for bar, way in ways.items()}


def _bars_heard(starts: Sequence[Fraction], voice: Voice) -> set[int]:
    """The bars in which a voice has a note or a rest on the page."""
    return {
        bar
        for event in voice.events
        if event.kind is not EventKind.SKIP
        for bar in range(
            max(bisect_right(starts, event.onset) - 1, 0), bisect_left(starts, event.end)
        )
    }


def side_commands(score: Score, numbers: Numbers) -> list[tuple[Fraction, str]]:
    r"""Where a voice takes its number, as LilyPond's commands.

    Nothing is said of a bar where the voice is silent, or of what holds already.
    """
    found = []
    last = 0
    for bar, number in sorted(numbers.items()):
        if number != last:
            found.append((score.bars[bar].start, _VOICE_COMMANDS[number]))
        last = number
    return found


def _left_to(score: Score, numbers: Mapping[int, Numbers], stems: bool) -> Analysis:
    """The notes of a score as they are turned by the numbers of their voices, bar by bar.

    ``numbers`` are those of each event's voice, by the event's id. The heights of the rests are
    left out, and the stems printed unless ``stems``.
    """
    starts = [bar.start for bar in score.bars]

    def told(event: Event) -> Event:
        number = numbers.get(event.id, {}).get(bisect_right(starts, event.onset) - 1, 0)
        stem = event.stem if stems else 0
        return replace(event, stem=stem, voice_number=number, rest_pitch=None)

    staves = []
    for staff in score.staves:
        voices = (Voice(v.number, tuple(told(event) for event in v.events)) for v in staff.voices)
        staves.append(replace(staff, voices=tuple(voices)))
    return turned(replace(score, staves=tuple(staves)))


@dataclass(frozen=True, slots=True)
class AsPrinted:
    r"""What a file has to say for its notes and rests to be turned as the page has them.

    Attributes:
        stems: The ``\stemUp``, ``\stemDown`` or ``\stemNeutral`` to write before a note, by its
            event's id.
        rests: The rests, by id, that stand at another height than their voice gives them.
        dynamics: How high the line of the dynamic or hairpin of an event stands over the middle
            of the staff, where LilyPond would set it elsewhere.
        marks: The marks that stand on the other side of their note than they would by
            themselves, by the event's id: each with ``^`` for over it, or ``_``.
        tuplets: The ``\tupletUp``, ``\tupletDown`` or ``\tupletNeutral`` to write before a
            tuplet, by its id.
        slurs: ``^`` or ``_`` for the slurs that begin at an event, where they are on the other
            side of their notes than they would be by themselves.
        ties: The same for the ties, by the event and the number of the note in it.
    """

    stems: Mapping[int, str]
    rests: Collection[int]
    dynamics: Mapping[int, float] = field(default_factory=dict)
    marks: Mapping[int, Mapping[str, str]] = field(default_factory=dict)
    tuplets: Mapping[int, str] = field(default_factory=dict)
    slurs: Mapping[int, str] = field(default_factory=dict)
    ties: Mapping[tuple[int, int], str] = field(default_factory=dict)


def as_printed(score: Score, gathered: Score) -> AsPrinted:
    """What the file of a score has to say of the way its stems and rests are turned.

    ``gathered`` is the score with each voice whole on one staff, as it is written; ``score`` has
    each note on the staff it is printed on.
    """
    placed = score.places_lines and any(event.place(DYNAMIC_LINE) for event in score.events())
    sided = any(event.forced_above or event.forced_below for event in score.events())
    figured = any(tuplet.side for event in score.events() for tuplet in event.tuplets)
    turned = any(event.stem or event.rest_pitch for event in score.events())
    slurred = any(event.slur_side for event in score.events())
    tied = any(note.tie_up is not None for event in score.events() for note in event.notes)
    if not (placed or sided or figured or turned or slurred or tied):
        return AsPrinted({}, ())
    lanes: list[tuple[Voice, Numbers]] = []
    for staff in gathered.staves:
        voices = [voice for voice in staff.voices if voice.events]
        lanes += zip(voices, numbers_of(gathered, voices), strict=True)
    own = {event.id: numbers for voice, numbers in lanes for event in voice.events}
    natural = _left_to(score, own, stems=False).up
    starts = [bar.start for bar in score.bars]
    found: dict[int, str] = {}
    for voice, numbers in lanes:
        stems = [
            (event.id, bisect_right(starts, event.onset) - 1, event.stem or side, side)
            for event, after in zip(voice.events, [*voice.events[1:], None], strict=True)
            if event.kind is EventKind.NOTE and not event.grace and has_stem(event.duration)
            if event.tremolo_pair != 2
            for side in [_own_side(event, after, natural)]
        ]
        found |= _turned(stems, numbers, _STEMS)
    raised = any(event.rest_pitch for event in score.events())
    if not (placed or raised or sided or figured or slurred or tied):
        return AsPrinted(found, ())
    told = _left_to(score, own, stems=True)
    lines = moved_lines(told) if placed else {}
    tuplets: dict[int, str] = {}
    for voice, numbers in lanes if figured else ():
        tuplets |= _turned(_tuplet_sides(voice, numbers, told, starts), numbers, _TUPLETS)
    slurs: dict[int, str] = {}
    for voice, numbers in lanes if slurred else ():
        slurs |= _slur_sides(voice, numbers, told, starts)
    marks, ties = _on_other_sides(told), _tie_sides(told) if tied else {}
    return AsPrinted(found, _raised(score, told), lines, marks, tuplets, slurs, ties)


def _tie_sides(analysis: Analysis) -> dict[tuple[int, int], str]:
    """The ties whose side has to be said, by the event and the number of the note in it."""
    after = {item.event.id: item for item in analysis.placed}
    found = {}
    for item in analysis.placed:
        event, clef = item.event, item.staff.clef_at(item.event.onset)
        ties = []
        for index, note in enumerate(event.notes if not event.grace else ()):
            to = tie_target(item.voice.events, item.index, note.pitch.midi) if note.tie else None
            if to is not None and to[0] in after:
                stems = _stem_of(analysis, event), _stem_of(analysis, after[to[0]].event)
                ties.append((staff_position(note.pitch, clef), stems, index))
        ties.sort()
        own = own_sides([tie[0] for tie in ties], [tie[1] for tie in ties], among(analysis, item))
        for (_place, _stems, index), below in zip(ties, own, strict=True):
            up = event.notes[index].tie_up
            if up is not None and up == below:
                found[event.id, index] = "^" if up else "_"
    return found


def _stem_of(analysis: Analysis, event: Event) -> int:
    """Which way the stem of a note goes: 1 up, -1 down, 0 without one."""
    if not has_stem(event.duration):
        return 0
    return 1 if analysis.up.get(event.id, True) else -1


def _slur_sides(
    voice: Voice, numbers: Numbers, analysis: Analysis, starts: Sequence[Fraction]
) -> dict[int, str]:
    """The slurs of a voice whose side has to be said, by the event they begin at.

    A voice with a number has its slurs on the side its stems are on.
    """
    events = sorted(voice.events, key=lambda event: (event.onset, event.id))
    place = {event.id: index for index, event in enumerate(events)}
    pairs = [(first, last.id) for first, last, _phrase in slur_pairs(events)]
    graces = dict(grace_slurs(events))
    pairs += [(event, graces[event.id]) for event in events if event.id in graces]
    found = {}
    for first, last in pairs:
        under = events[place[first.id] : place[last] + 1]
        number = numbers.get(bisect_right(starts, first.onset) - 1, 0)
        ids = (event.id for event in under)
        above = number % 2 > 0 if number else not hangs(analysis, ids, first.grace)
        if first.slur_side and (first.slur_side > 0) != above:
            found[first.id] = "^" if first.slur_side > 0 else "_"
    return found


def _on_other_sides(analysis: Analysis) -> dict[int, dict[str, str]]:
    """The marks whose side has to be said, by the event they are at."""
    found: dict[int, dict[str, str]] = {}
    for item in analysis.placed:
        event = item.event
        if not (event.forced_above or event.forced_below):
            continue
        free = replace(item, event=replace(event, forced_above=(), forced_below=()))
        up = analysis.up.get(event.id, True)
        for names, above in ((event.forced_above, True), (event.forced_below, False)):
            for name in names:
                if is_script(name) and is_above(free, name, up) != above:
                    found.setdefault(event.id, {})[name] = "^" if above else "_"
    return found


def _own_side(event: Event, after: Event | None, ups: Mapping[int, bool]) -> int:
    """Which way a stem goes by itself, up being 1.

    The two notes of a tremolo go one way, and nothing can be said between them: where they
    would part, the first says the way of both.
    """
    up = ups[event.id]
    if event.stem and event.tremolo_pair == 1 and after and ups.get(after.id, up) != up:
        return -event.stem
    return 1 if up else -1


def _raised(score: Score, analysis: Analysis) -> set[int]:
    """The rests that stand elsewhere than their voices and the notes beside them put them."""
    heights = {
        event.id: event.rest_pitch
        for event in score.events()
        if event.rest_pitch is not None and event.kind is EventKind.REST
    }
    found = set()
    for item in analysis.placed:
        event, height = item.event, heights.get(item.event.id)
        if height is not None:
            place = staff_position(height, item.staff.clef_at(event.onset))
            if hung(place, event.duration.log2) != rest_place(analysis, item):
                found.add(event.id)
    return found


type _Stem = tuple[int, int, int, int]
"""A note's id and bar, which way its stem goes and which way it would go by itself."""


def _turned(
    stems: Sequence[_Stem], numbers: Numbers, commands: Mapping[int, str]
) -> dict[int, str]:
    """The commands of one voice, each before the first note it is for.

    A stem is freed as soon as the rest of its bar has none to turn the same way. So it is with
    the tuplets, each by its own id, which have ``commands`` of their own.
    """
    found: dict[int, str] = {}
    forced, last, before = 0, 0, -1
    for place, (note, bar, way, side) in enumerate(stems):
        number = numbers.get(bar, 0)
        if any(numbers.get(each, last) != last for each in range(before + 1, bar + 1)):
            forced = 0  # the voice's own command frees the stems
        last, before = number, bar
        if way == forced and (way != side or _asked_again(stems[place:], bar)):
            continue
        if way != side:
            found[note], forced = commands[way], way
        elif forced:
            found[note], forced = commands[side if number else 0], 0
    return found


def _tuplet_sides(
    voice: Voice, numbers: Numbers, analysis: Analysis, starts: Sequence[Fraction]
) -> list[_Stem]:
    """The tuplets of a voice that show, each by its id, and on which side its figure is.

    One of which that is not known stands where it would by itself.
    """
    placed = {item.event.id: item for item in analysis.placed}
    members: dict[int, list[Event]] = {}
    tuplets = {}
    for event in voice.events:
        for tuplet in event.tuplets if not event.grace else ():
            if tuplet.number or tuplet.bracket:
                tuplets[tuplet.id] = tuplet
                members.setdefault(tuplet.id, []).append(event)
    found = []
    for tuplet in tuplets.values():
        own = members[tuplet.id]
        bar = bisect_right(starts, own[0].onset) - 1
        notes = [placed[event.id] for event in own if event.kind is EventKind.NOTE]
        side = tuplet_side(analysis, notes, numbers.get(bar, 0))
        found.append((tuplet.id, bar, tuplet.side or side, side))
    return found


def _asked_again(stems: Sequence[_Stem], bar: int) -> bool:
    """Whether one of the next stems of a bar has to be turned as the first of them goes."""
    way = stems[0][2]
    for _note, own, each, side in stems:
        if own != bar or each != way:
            return False
        if each != side:
            return True
    return False

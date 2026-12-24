"""Triplets the recogniser makes up over notes the page prints plain, and bars of nothing.

homr's model says of each note how long it is, and over a long run of even notes it may take
every one for a triplet's: sixteen semiquavers of a 4/4 bar, beamed in fours and with no figure,
all come out as triplet semiquavers. Its notes are right, but the bar then comes to two thirds of
a semibreve. As homr works a metre out from the bars where the page prints none, enough such bars
give the whole page a wrong one, and every bar that was read well is cut to it.

The bars tell. Most of the bars around one come to one length, and a bar that does not as it
was read, and does once its triplets are read as the plain notes they are drawn as, has none.

Where every bar is misread no plain one is left to tell, but the page may: the metre it prints
(see ``omr_metre``), and its beams. A beam
that joins four or eight notes of one length has no triplets under it. And a metre that counts
quavers counts them in threes: twelve semiquavers of a 6/8 bar taken for triplets come to four
quavers, and to six as they are drawn.

It also reads one bar line as two signs: the end of a repeat, and a bar line. Its writer ends a bar
at each, so that an empty one follows, in that part alone, and every later note of it comes a bar
after those of the other parts.
"""

from __future__ import annotations

import copy
from collections import Counter
from collections.abc import Container, Mapping, Sequence
from fractions import Fraction
from typing import Any

FEWEST = 3
"""The fewest bars of one length that say how long the bars around them are."""
AROUND = 6
"""How many bars before and after one are asked: another piece may begin on the page."""
THREE_QUAVERS = Fraction(3, 8)
"""What the bars of a metre that counts quavers are made of."""

_SOUNDS = ("note", "rest", "measureRest")
"""How the symbols begin that fill a bar."""

FOURS = (4, 8, 16)
"""How many notes a beam joins that has none in threes under it."""

Beams = Mapping[int, tuple[int, int]]
"""By a note's ``id``, its place in its beam and how many notes the beam joins."""

Chord = list[Any]
"""homr's symbols that begin together."""


_CLOSES = frozenset({"repeatEnd", "repeatEndStart", "doublebarline", "bolddoublebarline"})
"""The signs that end a bar as a bar line does, and say more."""
_JOINED = {
    ("repeatEnd", "repeatStart"): "repeatEndStart",
    ("barline", "repeatStart"): "repeatStart",
}
"""Two signs with nothing between them that are one bar line, and what that is."""


def with_bars_ended_once(voice: Sequence[Any]) -> list[Any]:
    """The symbols of one part, no bar line of them read as two signs.

    Two plain bar lines stay two: a bar whose rest was not read may stand between them.
    """
    signs = list(voice)
    gone: set[int] = set()
    ended: int | None = None  # where the last bar line stands, if nothing has sounded since
    for at, symbol in enumerate(voice):
        rhythm = symbol.rhythm
        if rhythm.startswith(_SOUNDS):
            ended = None
        elif rhythm == "barline" or rhythm == "repeatStart" or rhythm in _CLOSES:
            before = signs[ended].rhythm if ended is not None else ""
            if rhythm == "barline" and before in _CLOSES:
                gone.add(at)
            elif ended is not None and (before, rhythm) in _JOINED:
                signs[ended] = copy.copy(signs[ended])
                signs[ended].rhythm = _JOINED[before, rhythm]
                gone.add(at)
            else:
                ended = at
    return without(signs, gone)


def without(voice: Sequence[Any], gone: Container[int]) -> list[Any]:
    """The symbols of one part but those at some places, and what joined them to those beside them.

    homr writes ``chord`` between two symbols that stand together. Left behind, it would join the
    notes beside it to something else; but two that stood together with one between them still do.
    """
    out: list[Any] = []
    join, is_begun = None, False
    for at, symbol in enumerate(voice):
        if symbol.rhythm == "chord":
            join = symbol
            continue
        is_begun = is_begun and join is not None
        if at not in gone:
            out += [join, symbol] if is_begun else [symbol]
            is_begun = True
        join = None
    return out


def without_made_up_triplets(
    voice: Sequence[Any],
    chords: Sequence[Chord],
    beams: Beams | None = None,
    printed: Sequence[Fraction | None] = (),
) -> list[Any]:
    """A page's symbols of one part, each bar's triplets plain where the bars say they are.

    Args:
        voice: The symbols as homr read them, in its order.
        chords: The same symbols, those that begin together in one list.
        beams: The beams found on the page over them.
        printed: How long the metre on the page says each bar is as drawn; None where it does not.
    """
    plain: dict[int, Any] = {}
    bars = bars_of(chords)
    lengths = [(length_of(bar), length_of(bar, plain=True)) for bar in bars]
    beaten = counting_beats(chords)
    said = [
        drawn if drawn == metre or _speaks_as_drawn(bar, read, drawn, beats, beams or {}) else read
        for bar, (read, drawn), beats, metre in zip(
            bars, lengths, beaten, printed or [None] * len(bars), strict=True
        )
    ]
    for index, (bar, (read, drawn)) in enumerate(zip(bars, lengths, strict=True)):
        usual = _usual(said[max(index - AROUND, 0) : index + AROUND + 1])
        if read != usual and drawn == usual:
            plain.update((id(symbol), symbol.remove_tuplet()) for chord in bar for symbol in chord)
    return [plain.get(id(symbol), symbol) for symbol in voice]


def of_rhythm(symbol: Any, rhythm: str) -> Any:
    """A symbol of homr's with another rhythm; its own stays as it is."""
    changed = copy.copy(symbol)
    changed.rhythm = rhythm
    changed._duration = None  # homr keeps what it worked out from the rhythm
    return changed


def with_chords_of_one_length(voice: Sequence[Any], chords: Sequence[Chord]) -> list[Any]:
    """A page's symbols of one part, no chord of one voice partly in a triplet.

    homr may say of a chord's upper note that it is a triplet's and of its lower one, printed
    alike, that it is not. The bar is timed by the shorter of the two: both have its length.
    """
    same: dict[int, Any] = {}
    for chord in chords:
        for staff in ("upper", "lower"):  # homr's upper2 and lower2 are a staff's second voice
            notes = [
                each for each in chord if each.rhythm.startswith("note") and each.position == staff
            ]
            drawn = {each.remove_tuplet().rhythm for each in notes}
            tripled = [each.rhythm for each in notes if each.rhythm not in drawn]
            if len(drawn) == 1 and tripled:
                for note in notes:
                    if note.rhythm in drawn:
                        same[id(note)] = of_rhythm(note, tripled[0])
    return [same.get(id(symbol), symbol) for symbol in voice]


def _speaks_as_drawn(
    bar: Sequence[Chord], read: Fraction, drawn: Fraction, beats: bool, beams: Beams
) -> bool:
    """Whether a bar tells the bars around it the length it is drawn as, not the one read.

    One that keeps a third of a note value in its length is not made of whole triplets. Nor is
    one beamed in fours, nor one whose metre counts quavers where only as drawn it is made of
    threes of them.
    """
    if not _is_whole(read) or _in_fours(bar, beams):
        return True
    return not beats and read % THREE_QUAVERS != 0 and drawn % THREE_QUAVERS == 0


def _in_fours(bar: Sequence[Chord], beams: Beams) -> bool:
    """Whether beams join a bar's triplets in fours: at least half of those a beam is seen over.

    A triplet of unlike notes may have four of them, so only notes of one length tell.
    """
    tripled = [
        note
        for chord in bar
        for note in chord
        if note.rhythm.startswith("note") and note.remove_tuplet().rhythm != note.rhythm
    ]
    sizes = [beams[id(note)][1] for note in tripled if id(note) in beams]
    fours = sum(size in FOURS for size in sizes)
    return len({note.rhythm for note in tripled}) == 1 and fours > 0 and 2 * fours >= len(sizes)


def bars_of(chords: Sequence[Chord]) -> list[list[Chord]]:
    """The notes and rests of each bar that has any, those that begin together in one list."""
    bars: list[list[Chord]] = [[]]
    for chord in chords:
        rhythm = chord[0].rhythm
        if rhythm.startswith(("note", "rest")) and not rhythm.endswith("m"):
            bars[-1].append([each for each in chord if each.rhythm.startswith(("note", "rest"))])
        elif "barline" in rhythm or rhythm.startswith("repeat"):
            bars.append([])
    return [bar for bar in bars if bar]


def metres_over(chords: Sequence[Chord]) -> list[Any]:
    """The time signature that each bar with notes stands under; None before the page's first."""
    over: list[Any] = []
    sign, sounded = None, False
    for chord in chords:
        rhythm = chord[0].rhythm
        if rhythm.startswith("timeSignature"):
            sign = chord[0]
        elif rhythm.startswith(("note", "rest")) and not rhythm.endswith("m"):
            sounded = True
        elif ("barline" in rhythm or rhythm.startswith("repeat")) and sounded:
            over.append(sign)
            sounded = False
    return [*over, sign] if sounded else over


def counting_beats(chords: Sequence[Chord]) -> list[bool]:
    """Whether each bar's metre counts crotchets or longer, as far as the page has said."""
    return [sign is None or int(sign.rhythm.split("/")[1]) <= 4 for sign in metres_over(chords)]


def length_of(bar: Sequence[Chord], plain: bool = False) -> Fraction:
    """How long a bar is, in semibreves, as homr times it, or with its triplets as plain notes.

    A chord begins where the first of the notes still sounding ends.
    """
    now = end = Fraction(0)
    sounding: list[Fraction] = []
    for chord in bar:
        held = [
            (symbol.remove_tuplet() if plain else symbol).get_duration().fraction
            for symbol in chord
        ]
        sounding += [now + length for length in held if length > 0]
        sounding = [each for each in sounding if each > now]
        if not sounding:
            continue
        end = max(end, *sounding)
        now = min(sounding)
    return end


def _usual(said: Sequence[Fraction]) -> Fraction | None:
    """The length most of these bars say theirs is; None where too few agree to tell."""
    most = Counter(said).most_common(2)
    if not most or most[0][1] < FEWEST or (len(most) > 1 and most[1][1] == most[0][1]):
        return None
    return most[0][0]


def _is_whole(length: Fraction) -> bool:
    """Whether a length is made of halves only, as every bar's is."""
    return length.denominator & (length.denominator - 1) == 0

"""The verses sung under the staves of a scanned page, each syllable at its note.

The reader of words gives whole lines of text, and where along the page each letter of them is.
A verse is a row of them under a staff, cut here into syllables at its spaces and hyphens. A
syllable is set at a note, centred under it or flush with its left; a row is taken for a verse
where more of its syllables are than would be by chance, and for words for the player where no
more are. The syllables go to the notes in order, all at once: where two words are sung on one
note, they stand at it together.

This module knows nothing of the reader or of homr: it is given the lines read, the staves and
where each note is, in the picture's pixels.
"""

from __future__ import annotations

import itertools
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from math import sqrt
from statistics import mean, median
from types import MappingProxyType
from xml.etree import ElementTree

import numpy

from euterpes.omr_letter_places import HYPHENS
from euterpes.omr_words import PEDAL, Line, Staff, dynamic_of, footer_top, in_words

SURE = 0.6
"""The least confidence of the reader that a line is part of a verse, where others stand by it."""
FEW = 3
"""How many syllables, at least, a row has that says something of whether it is sung."""
TELLING = 5
"""How many syllables say enough, in one row or in all those of a staff."""
MORE = 0.2
"""How many more of its syllables, in all of them, stand at notes than would by chance."""
LUCK = 2.0
"""How many times what luck commonly adds to or takes from chance is no luck any more."""
ASIDE = (1.4, 2.1, 2.8, 3.5, 4.2, 4.9, 5.6, 6.3, 7.0, 7.7, 8.4)
"""How far aside a row is set to see how many would by chance, in staff spaces."""
AT = 0.8
"""How far from being set at a note a syllable is at most, in staff spaces."""
REACH = 3.0
"""How far from a note a syllable may still be sung on it, in staff spaces."""
LOST = 4.0
"""What it costs to leave a syllable out, against how many staff spaces it is off its note."""
TOGETHER = 1.0
"""What it costs to have two words on one note, the same way."""
APART = 2.0
"""How far apart two words on one note stand at most, in staff spaces."""
CUT = 0.6
"""What it costs to cut a word between its notes where no hyphen is read, the same way."""
PART_AT = 0.6
"""How far from its note each part of a word so cut is at most: its letters' places are known no
nearer than to half a letter."""
OPEN = 0.4
"""What it costs, in staff spaces, to cut a word after a consonant and before a vowel."""
DOUBLE = 1.0
"""What it costs to cut a word between two of the same vowel, as in *see*: they are one sound."""
OVER = 1.0
"""What it costs to sing on one note what reaches over another that nothing holds, the same way.
One word may be held over many: those on one side of its own count once. Two words are not."""
TIE = "‿"
"""The small tie under two words sung on one note, as it is written in a text."""
HELD_ON = "＿"
"""The line after a syllable held over several notes, as it is set in a line's text here."""
JOINED = "‧"
"""A hyphen that was seen after a syllable and not read, the same way."""
TIED = 0.5
"""How far from its middle the room between the letters it joins is at most, in the heights of
their line."""
HELD = 1.5
"""What it costs to sing on a note the one before is held over to, the same way."""
HALF_A_HEAD = 0.6
"""From the middle of a note's head to its left, in staff spaces."""
CAPITAL = 0.46
"""How tall a letter is at least, in the heights of the lines level with it, to be a capital."""
VOWELS = frozenset("aeiouyàáâãäåæèéêëìíîïòóôõöøœùúûüýÿ")
_FOR_THE_PLAYER = re.compile(
    r"(rit|ritard|riten|rall|dim|dimin|cresc|decresc|accel|string|sost|espr|marc|legg)[.:]"
    r"|d\.\s?[cs]\.",
    re.IGNORECASE,
)
"""What is written short for the player, and is nowhere sung."""
_NO_SYLLABLE = re.compile(r"[b-df-hj-np-tv-xz]{1,2}|[^\W\d_A-Za-zÀ-ɏ]+")
"""Small letters without a vowel by themselves, and what is in no Latin letters: signs of the music
that are read as letters, as heads, flats, a dynamic, or a marcato as the Greek *Λ*."""
_BEGIN_A_WORD = re.compile(
    r"[bcdfghjklmnpqrstvwxzçñß]|[bcfgkp][lr]|[dtvw]r|ch[rl]?|gn|kn|ph[lr]?|ps|qu|rh|sh[r]?|th[r]?"
    r"|gh|wh|zw|tz|s[bdfgklmnpqtvw]|s[cpt]r|spl|sch[lmnrw]?"
)
"""The consonants that a word, and so a syllable, begins with in the languages music is sung in."""
_OPENING = re.compile(rf"(?:{_BEGIN_A_WORD.pattern})(?![bcdfghjklmnpqrstvwxzçñß])|[^a-z]")
"""The consonants a syllable begins with, to its vowel."""
_PARTED = frozenset(f"s{letter}" for letter in "bdfgklmnpqtvw")
"""What a word may begin with and yet is cut as often as not: *ro-sta*, *ros-ta*."""
ROOMY = 1.5
"""How far apart the words of a line of text stand at most, in its height."""


@dataclass(frozen=True, slots=True)
class Note:
    """Where a note, or a chord's first, is: the middle of its head."""

    x: float
    y: float
    held: bool = False
    """Whether what is sung before goes on over it: another is tied or slurred to it."""


@dataclass(frozen=True, slots=True)
class Syllable:
    """What is sung on one note, or a word or a part of one as it stands in a row."""

    text: str
    left: float
    right: float
    hyphen: bool = False
    """Whether a hyphen follows: the word goes on."""
    drawn: bool = False
    """Whether a line follows: it is held over the notes after its own."""
    letters: tuple[tuple[float, float], ...] = ()
    """From where to where each of its letters stands."""

    @property
    def middle(self) -> float:
        """Its middle along the page."""
        return (self.left + self.right) / 2


@dataclass(frozen=True, slots=True)
class Verse:
    """A row of words sung under a staff.

    Attributes:
        lines: The lines it was read as.
        size: How many staves its line of music has.
        staff: Its staff's place among them, from 0.
        number: Which verse it is, from 1.
        sung: What is sung on which note, by the note's place among those given.
    """

    lines: tuple[Line, ...]
    size: int
    staff: int
    number: int
    sung: tuple[tuple[int, Syllable], ...]


_Sung = tuple[tuple[int, Syllable], ...]
"""What is sung on which note."""
_Way = tuple[float, _Sung]
"""One way to set words to notes, and what it costs."""


@dataclass(frozen=True, slots=True)
class _Row:
    lines: tuple[Line, ...]
    syllables: tuple[Syllable, ...]
    size: int
    staff: int
    notes: tuple[int, ...]


def beside_syllables(top: float, bottom: float, lines: Iterable[Line]) -> bool:
    """Whether a box stands level with syllables: three or more, or some joined by hyphens."""
    middle = (top + bottom) / 2
    level = [line for line in lines if line.places and line.top <= middle <= line.bottom]
    beside = [syllable for line in level for syllable in _cut([line])]
    return len(beside) >= FEW or any(each.hyphen for each in beside)


def is_a_syllable(line: Line) -> bool:
    """Whether what was read in a narrow box may be sung, or the hyphen after what is."""
    text = line.text.strip()
    return line.score >= SURE and bool(text) and all(c.isalpha() or c in "-'’,.;:!?" for c in text)


def with_short_syllables(lines: Sequence[Line], letters: Iterable[Line]) -> list[Line]:
    """The lines read, with the syllables that were read by themselves.

    A syllable has a vowel, as no dynamic has. A piece of one that was read as a line before, the
    *l* of *lu*, goes.
    """
    new = [
        line
        for line in (_with_an_o(each, lines) for each in letters)
        if is_a_syllable(line) and any(letter in VOWELS for letter in line.text.lower())
    ]
    return [line for line in lines if not in_words(line.middle, new)] + new


def _with_an_o(line: Line, lines: Sequence[Line]) -> Line:
    """What was read by itself: a 0 level with syllables is an *o*, or an *O* where it is as tall.

    The reader cannot tell them apart alone, and is half as sure of each as of the ring it sees.
    """
    if line.text not in ("0", "O", "o") or not beside_syllables(line.top, line.bottom, lines):
        return line
    middle = (line.top + line.bottom) / 2
    level = median(each.height for each in lines if each.top <= middle <= each.bottom)
    return replace(
        line,
        text="O" if line.height >= CAPITAL * level else "o",
        score=line.score if line.text == "0" else min(2 * line.score, 1.0),
    )


Sung = Mapping[tuple[int, int], tuple[float, int]]
"""The staves that are sung, each with how tall the letters of its verses are, in staff spaces,
and with how many verses it has. A staff is known by how many a line of music has, and by its
place among them."""


def sung_on(found: Iterable[Verse], space: float) -> Sung:
    """The staves that verses are sung on."""
    by_place: dict[tuple[int, int], list[Verse]] = defaultdict(list)
    for verse in found:
        by_place[verse.size, verse.staff].append(verse)
    return {
        place: (
            median(line.height / space for verse in own for line in verse.lines),
            max(verse.number for verse in own),
        )
        for place, own in by_place.items()
    }


def verses(
    lines: Iterable[Line],
    systems: Sequence[Sequence[Staff]],
    notes: Sequence[Note],
    space: float,
    sung: Sung = MappingProxyType({}),
) -> list[Verse]:
    """The verses under the staves of a page, the page's top line of music first.

    The rows under the staff in one place, in all the page's lines of music, say together whether
    it is sung: their syllables stand at notes more often than they would by chance. A line of
    text under close notes has them near too, but no more than if it stood a little aside. Under
    a sung staff a row that does not say it for itself is in letters as large, and one of as many
    as another line has there: the words over the next staff are no verse more. A staff that is
    ``sung`` on the page before (:func:`sung_on`) is sung on this one.

    A line of music whose first staff is sung may have words over it too, as where two voices
    sing apart on one staff. The words for the player stand there as well, so that such a row
    has to say for itself that it is sung.
    """
    rows = _rows(list(lines), systems, notes)
    itself, singers = _telling([row for under in rows for row in under], notes, space)
    singers |= sung.keys()
    if not singers:
        return []
    large = [line.height for row in itself for line in row.lines]
    letters = median(large or [space * height for height, _count in sung.values()])
    most = {place: count for place, (_height, count) in sung.items()}
    for under in rows:
        for place, count in Counter((r.size, r.staff) for r in under if r in itself).items():
            most[place] = max(count, most.get(place, 1))
    found = []
    for under in rows:
        may_be = [
            (row in itself, len(row.syllables) * _at_notes(row, notes, space), row)
            for row in under
            if (row.size, row.staff) in singers
            and (row in itself or _is_alike(row, letters, notes, space))
        ]
        may_be.sort(key=lambda each: each[:2], reverse=True)
        kept = [row for _itself, _at, row in may_be]
        kept = kept[: most.get((kept[0].size, kept[0].staff), 1)] if kept else []
        for number, row in enumerate((row for row in under if row in kept), 1):
            placed = _placed(row, notes, space)
            found.append(Verse(row.lines, row.size, row.staff, number, tuple(placed)))
    known = {line for verse in found for line in verse.lines}
    over = _rows_over([line for line in lines if line not in known], systems, notes)
    plain = _telling(over, notes, space)[0]
    for upper in over:
        if upper in plain and (upper.size, 0) in singers and len(upper.syllables) >= TELLING:
            mine = set(upper.notes)
            number = 1 + sum(any(at in mine for at, _said in verse.sung) for verse in found)
            placed = _placed(upper, notes, space)
            found.append(Verse(upper.lines, upper.size, 0, number, tuple(placed)))
    return sorted(found, key=lambda verse: min(line.top for line in verse.lines))


def _is_alike(row: _Row, letters: float, notes: Sequence[Note], space: float) -> bool:
    """Whether a row under a sung staff is a verse too: in its letters, and at the notes.

    Words that stand as evenly as in a line of text are one where so many are at notes as so
    many words are not by luck: where the notes are close, a verse is printed so.
    """
    at = _at_notes(row, notes, space)
    if at <= 0.5 or abs(median(line.height for line in row.lines) - letters) > 0.25 * letters:
        return False
    if not _a_sentence(row):
        return True
    chance = _by_chance(row, notes, space)
    return at - chance > LUCK * sqrt(chance * (1 - chance) / len(row.syllables))


def _rows(
    lines: Sequence[Line], systems: Sequence[Sequence[Staff]], notes: Sequence[Note]
) -> list[list[_Row]]:
    """The rows of words under each staff of a page, that may be its verses."""
    staves = [staff for system in systems for staff in system]
    own, words = _own_notes(staves, notes), _maybe_sung(lines, staves)
    tops = sorted(staff.top for staff in staves)
    rows: list[list[_Row]] = []
    for system in systems:
        for place, staff in enumerate(system):
            foot = next((top for top in tops if top > staff.bottom), float("inf"))
            rows.append(
                [
                    _Row(tuple(row), tuple(cut), len(system), place, own[staff])
                    for row in map(_without_abbreviations, _rows_under(words, staff, foot))
                    if not all(PEDAL.match(line.text.strip()) for line in row)
                    and (cut := _cut(row))
                ]
            )
    return rows


def _rows_over(
    lines: Sequence[Line], systems: Sequence[Sequence[Staff]], notes: Sequence[Note]
) -> list[_Row]:
    """The rows of words over the first staff of each line of music, the page's top first."""
    staves = [staff for system in systems for staff in system]
    own, words = _own_notes(staves, notes), _maybe_sung(lines, staves)
    turned = {_turned(line): line for line in words}
    rows = []
    for first, size in ((system[0], len(system)) for system in systems if system):
        foot = min((-staff.bottom for staff in staves if staff.bottom < first.top), default=0.0)
        for row in _rows_under(list(turned), _turned(first), foot):
            own_lines = [turned[line] for line in row]
            if cut := _cut(_without_abbreviations(own_lines)):
                rows.append(_Row(tuple(own_lines), tuple(cut), size, 0, own[first]))
    return rows


def _turned[Boxed: (Line, Staff)](box: Boxed) -> Boxed:
    """A box with the page turned over: what stood over it is under it."""
    return replace(box, top=-box.bottom, bottom=-box.top)


def _own_notes(staves: Sequence[Staff], notes: Sequence[Note]) -> dict[Staff, tuple[int, ...]]:
    """The notes of each staff, from the left, by their places among those given."""
    own: dict[Staff, list[int]] = {staff: [] for staff in staves}
    for index, note in enumerate(notes):
        own[min(staves, key=lambda staff: _off_staff(note.y, staff))].append(index)
    return {
        staff: tuple(sorted(mine, key=lambda index: notes[index].x)) for staff, mine in own.items()
    }


def _maybe_sung(lines: Sequence[Line], staves: list[Staff]) -> list[Line]:
    """The lines read that may be sung: sure ones, over the page's foot, that are no dynamics."""
    foot_of_page = footer_top(list(lines), staves)
    return [
        line
        for line in lines
        if line.score >= SURE
        and line.places
        and line.bottom < foot_of_page
        and dynamic_of(line.text) is None
        and not _NO_SYLLABLE.fullmatch(line.text.strip())
    ]


def _without_abbreviations(row: Sequence[Line]) -> list[Line]:
    """A row without what is short for the player, as ``rit.``, but where it ends a word."""
    return [
        line
        for before, line in zip([None, *row], row, strict=False)
        if not _FOR_THE_PLAYER.fullmatch(line.text.strip())
        or (before is not None and before.text.rstrip()[-1:] in HYPHENS)
    ]


def _telling(
    rows: Iterable[_Row], notes: Sequence[Note], space: float
) -> tuple[set[_Row], set[tuple[int, int]]]:
    """The rows whose syllables stand at notes as sung ones do, and the staves that are sung.

    A staff is known by how many a line of music has, and by its place among them.
    """
    more: dict[tuple[int, int], list[float]] = defaultdict(list)
    itself: set[_Row] = set()
    for row in rows:
        if len(row.syllables) < FEW or _a_sentence(row):
            continue
        above = _at_notes(row, notes, space) - _by_chance(row, notes, space)
        more[row.size, row.staff] += [above] * len(row.syllables)
        if above >= MORE:
            itself.add(row)
    singers = {place for place, each in more.items() if len(each) >= TELLING and mean(each) >= MORE}
    return itself, singers


def _off_staff(y: float, staff: Staff) -> float:
    return max(staff.top - y, y - staff.bottom, 0.0)


def _rows_under(words: Sequence[Line], staff: Staff, foot: float) -> list[list[Line]]:
    """The rows of words from a staff down to ``foot``, each from the left.

    A line of text goes to the row whose last line is level with it. The rows stand close to one
    another: what is far below the last is no verse, but the page's foot.
    """
    rows: list[list[Line]] = []
    for line in sorted(words, key=lambda word: word.left):
        middle = (line.top + line.bottom) / 2
        if not staff.bottom < middle < foot or not staff.left < line.right < 2 * staff.right:
            continue
        level = [
            (abs(middle - (row[-1].top + row[-1].bottom) / 2), row)
            for row in rows
            if abs(middle - (row[-1].top + row[-1].bottom) / 2)
            <= 0.5 * min(line.height, row[-1].height)
        ]
        if level:
            min(level, key=lambda each: each[0])[1].append(line)
        else:
            rows.append([line])
    rows.sort(key=lambda row: median(line.top for line in row))
    near: list[list[Line]] = []
    for row in rows:
        last = near[-1] if near else None
        gap = median(line.top for line in row) - (
            median(line.bottom for line in last) if last else staff.bottom
        )
        if gap > (1.5 * row[0].height if last else 2.5 * staff.height):
            break
        near.append(row)
    return near


def _cut(row: Sequence[Line]) -> list[Syllable]:
    """The syllables of a row of lines; a verse's number before them is none.

    Two lines read of one row may both hold the letters where they meet: those of the later one
    that stand no later than the end of the earlier are left out.
    """
    out: list[Syllable] = []
    reached = float("-inf")
    for line in row:
        for text, letters, end in _stretches(line, reached):
            if text:
                out.append(_syllable(text, letters))
            if out and end in HYPHENS + JOINED:
                out[-1] = replace(out[-1], hyphen=True)
            elif out and not end.isspace():
                out[-1] = replace(out[-1], drawn=True)
        reached = max(reached, *(ended for _begun, ended in line.places))
    return [each for each in out if any(letter.isalpha() for letter in each.text)]


def _stretches(line: Line, reached: float) -> Iterator[tuple[str, list[tuple[float, float]], str]]:
    """The letters of a line from ``reached`` on, by what parts them: a space, a hyphen, a line.

    Each comes with where its letters stand and with what follows it.
    """
    places = iter(line.places)
    text = ""
    letters: list[tuple[float, float]] = []
    for letter in _with_signs(line) + " ":
        if letter == TIE:
            if text:
                text += letter
                letters.append(letters[-1])
            continue
        printed = not letter.isspace() and letter not in (HELD_ON, JOINED)
        place = next(places, (reached, reached)) if printed else (reached, reached)
        if printed and sum(place) / 2 < reached:
            continue
        parts = not printed or letter == "_" or letter in HYPHENS
        if parts or _begins_a_word(text, letter):
            yield text, letters, letter if parts else " "
            text, letters = "", []
        if not parts:
            text += letter
            letters.append(place)


def _begins_a_word(before: str, letter: str) -> bool:
    """Whether a letter with no space before it begins a word: a capital, or one after a stop."""
    if before[-1:] in tuple(",;!?"):
        return letter.isalpha()
    return letter.isupper() and before[-1:].islower()


def _with_signs(line: Line) -> str:
    """What a line says, each small tie, hyphen and line of a held syllable set where it stands.

    A tie is set between the two letters it stands under, with no space about it: the two are one
    syllable. A hyphen or a line is set after the letter before it.
    """
    signs = [
        (_letters_before(line, start), sign)
        for sign, starts in ((HELD_ON, line.held), (JOINED, line.hyphens))
        for start in starts
    ]
    text = _with_ties(line)
    for before, sign in sorted(signs, reverse=True):
        at = _after_letters(text, before)
        text = text[:at] + sign + text[at:]
    return text


def _letters_before(line: Line, at: float) -> int:
    """How many letters of a line stand before a hyphen or a held syllable's line.

    Neither is a letter to the reader, who may see one where the ink of either is. That is the
    last of the word before it, or the first of the word after it: it cuts no letter off a word.
    """
    before = sum(sum(place) / 2 < at for place in line.places)
    sizes = [len(word) for word in line.text.split()]
    ends = list(itertools.accumulate(sizes))
    if before + 1 in ends and before not in ends and line.places[before][0] <= at:
        return before + 1
    if before - 1 in (0, *ends) and before not in ends and line.places[before - 1][1] >= at:
        return before - 1
    return before


def _after_letters(text: str, count: int) -> int:
    """Where in a text its first ``count`` letters end, the ties not counted."""
    for at, letter in enumerate(text):
        if count == 0:
            return at
        count -= not letter.isspace() and letter != TIE
    return len(text)


def _with_ties(line: Line) -> str:
    at = [index for index, letter in enumerate(line.text) if not letter.isspace()]
    if len(at) != len(line.places) or len(at) < 2:
        return line.text
    joined: set[int] = set()
    for tie in line.ties:
        off, last = min(
            (abs((before[1] + after[0]) / 2 - tie), number)
            for number, (before, after) in enumerate(itertools.pairwise(line.places))
        )
        if off <= TIED * line.height:
            joined.add(last)
    text = line.text
    for last in sorted(joined, reverse=True):
        text = text[: at[last] + 1] + TIE + text[at[last + 1] :]
    return text


def _syllable(text: str, letters: Sequence[tuple[float, float]], hyphen: bool = False) -> Syllable:
    return Syllable(text, letters[0][0], letters[-1][1], hyphen, letters=tuple(letters))


def _a_sentence(row: _Row) -> bool:
    """Whether one even space stands between all words of a row, as in a line of text."""
    if len(row.syllables) < FEW or any(each.hyphen for each in row.syllables):
        return False
    gaps = [after.left - before.right for before, after in itertools.pairwise(row.syllables)]
    height = row.lines[0].height
    return max(gaps) - min(gaps) <= 0.35 * height and max(gaps) <= ROOMY * height


def _off(syllable: Syllable, note: Note, space: float) -> float:
    """How far a syllable is from being centred under a note or flush with its left, in spaces."""
    flush = abs(syllable.left - (note.x - HALF_A_HEAD * space))
    return min(abs(syllable.middle - note.x), flush) / space


def _at_notes(row: _Row, notes: Sequence[Note], space: float, aside: float = 0.0) -> float:
    """How many of a row's syllables are set at notes of its staff, of them all.

    ``aside`` is how far from where it stands the row is looked at.
    """
    if not row.notes:
        return 0.0
    places = numpy.array([notes[index].x for index in row.notes])
    lefts = numpy.array([[each.left + aside] for each in row.syllables])
    middles = numpy.array([[each.middle + aside] for each in row.syllables])
    off = numpy.minimum(abs(middles - places), abs(lefts - (places - HALF_A_HEAD * space)))
    return float((off.min(axis=1) <= AT * space).mean())


def _by_chance(row: _Row, notes: Sequence[Note], space: float) -> float:
    """How many of a row's syllables would be at notes if it stood elsewhere: a little aside."""
    ways = [step * way * space for step in ASIDE for way in (-1, 1)]
    return sum(_at_notes(row, notes, space, way) for way in ways) / len(ways)


def _placed(row: _Row, notes: Sequence[Note], space: float) -> list[tuple[int, Syllable]]:
    """The syllables of a row on the notes of its staff, in order, each as near as they all can be.

    Of notes that stand one over another, as two voices' do, the first is sung on that is not
    held over from the note before it.
    """
    places: list[int] = []
    for index in row.notes:
        if not places or notes[index].x - notes[places[-1]].x > HALF_A_HEAD * space:
            places.append(index)
        elif notes[places[-1]].held and not notes[index].held:
            places[-1] = index
    words = row.syllables
    best: list[list[_Way]] = [[(0.0, ()) for _place in range(len(places) + 1)]]
    for count in range(1, len(words) + 1):
        ways = [(best[-1][0][0] + LOST, best[-1][0][1])]
        for at in range(1, len(places) + 1):
            cost, sung = best[-1][at]
            choices = [ways[-1], (cost + LOST, sung)]
            for words_before, notes_before, cost, sung in _ends(
                words[:count], places, at, notes, space
            ):
                so_far = best[words_before][notes_before]
                choices.append((so_far[0] + cost, (*so_far[1], *sung)))
            for notes_before, cost, sung in _cut_ends(words[count - 1], places, at, notes, space):
                so_far = best[count - 1][notes_before]
                choices.append((so_far[0] + cost, (*so_far[1], *sung)))
            ways.append(min(choices, key=lambda way: way[0]))
        best.append(ways)
    return list(best[-1][-1][1])


def _ends(
    words: Sequence[Syllable],
    places: Sequence[int],
    count: int,
    notes: Sequence[Note],
    space: float,
) -> Iterator[tuple[int, int, float, _Sung]]:
    """What the last of some words may be on the last of the first ``count`` places.

    It is that word, or it and one or two before it together, on that note. Each way comes with
    how many words and notes are left before it, and with what it costs.
    """
    index = places[count - 1]
    note = notes[index]
    for first in range(len(words) - 1, max(len(words) - 4, -1), -1):
        if first < len(words) - 1 and (
            words[first].hyphen or words[first + 1].left - words[first].right > APART * space
        ):
            break
        whole = _together(words[first:])
        off = _off(whole, note, space)
        if off <= REACH:
            cost = off + TOGETHER * (len(words) - 1 - first) + HELD * note.held
            under = [
                notes[other].x < note.x
                for other in places
                if other != index
                and not notes[other].held
                and whole.left < notes[other].x < whole.right
            ]
            cost += OVER * len(under if first < len(words) - 1 else set(under))
            yield first, count - 1, cost, ((index, whole),)


def _cut_ends(
    word: Syllable, places: Sequence[int], count: int, notes: Sequence[Note], space: float
) -> Iterator[tuple[int, float, _Sung]]:
    """What a word cut between the last of the first ``count`` places may be.

    Each way comes with how many notes are left before it, and with what it costs. No part is
    sung on a note that the one before is held over to.
    """
    if notes[places[count - 1]].held:
        return
    own: list[int] = []
    on: list[tuple[Note, bool]] = []
    for first in range(count - 1, -1, -1):
        note = notes[places[first]]
        if note.x < word.left:
            return
        if note.held:
            continue
        own.insert(0, places[first])
        on.insert(0, (note, first + 1 < count and notes[places[first + 1]].held))
        cut = _cut_between(word, on, space) if own[1:] else None
        if cut is not None:
            parts = tuple(zip(own, cut[1], strict=True))
            over = sum(len(_over(part, index, places, notes)) for index, part in parts)
            yield first, CUT + cut[0] + OVER * over, parts


def _over(word: Syllable, index: int, places: Sequence[int], notes: Sequence[Note]) -> set[bool]:
    """On which sides of its own note a word reaches over another one that nothing holds."""
    return {
        notes[other].x < notes[index].x
        for other in places
        if other != index and not notes[other].held and word.left < notes[other].x < word.right
    }


def _cut_between(
    word: Syllable, on: Sequence[tuple[Note, bool]], space: float
) -> tuple[float, tuple[Syllable, ...]] | None:
    """A word cut so that each part is set at its own note, and how far they are off in all.

    Each note comes with whether what is sung on it is held over the next. Where the notes stand
    close, no room is left for the hyphens: the parts touch, and read as one word. Each has a
    vowel, or it is not sung. What is sung on one note alone is centred under it, and what is
    held over several may begin with the first of them; of the last part that is not told.
    """
    if not any(letter in VOWELS for letter in word.text.lower()):
        return None
    note, held = on[0]
    if len(on) == 1:
        off = _off(word, note, space)
        return (off, (word,)) if off <= PART_AT else None
    best = None
    for at in range(1, len(word.letters)):
        before, after = word.text[:at], word.text[at:]
        part = _syllable(before, word.letters[:at], before[-1].isalpha() or before[-1] in "'’")
        off = _off(part, note, space) if held else abs(part.middle - note.x) / space
        if (
            off > PART_AT
            or TIE in (before[-1], after[0])
            or not any(letter in VOWELS for letter in before.lower())
        ):
            continue
        left = replace(_syllable(after, word.letters[at:], word.hyphen), drawn=word.drawn)
        rest = _cut_between(left, on[1:], space)
        if rest is None:
            continue
        cost = off + _parts_what_belongs_together(before, after) + rest[0]
        if best is None or cost < best[0]:
            best = cost, (part, *rest[1])
    return best


def _parts_what_belongs_together(first: str, second: str) -> float:
    """What it costs to cut a word as *saud-ade*, *se-e*, *swee-tly* or *noc-he*.

    A consonant before a vowel begins a syllable, and the same vowel twice is one sound. Of more
    consonants a syllable begins with as many as a word may.
    """
    last, following = first[-1].lower(), second[0].lower()
    if not last.isalpha():
        return 0.0
    if following not in VOWELS:
        opening = _OPENING.match(second.lower())
        goes_on = _BEGIN_A_WORD.fullmatch(last + following) and last + following not in _PARTED
        return OPEN * ((opening is None) + bool(goes_on))
    if last == following:
        return DOUBLE
    return 0.0 if last in VOWELS else OPEN


def _together(words: Sequence[Syllable]) -> Syllable:
    """Words sung on one note as one syllable, joined as they are printed."""
    text = " ".join(word.text for word in words)
    letters = tuple(letter for word in words for letter in word.letters)
    return replace(words[-1], text=text, left=words[0].left, letters=letters)


def in_a_verse(line: Line, found: Iterable[Verse]) -> bool:
    """Whether what was read as words for the player is a piece of a verse."""
    return any(
        in_words(line.middle, [other]) or in_words(other.middle, [line])
        for verse in found
        for other in verse.lines
    )


def write_lyrics(found: Sequence[Verse], notes: Sequence[ElementTree.Element]) -> None:
    """Write verses at the notes of a score, as MusicXML has them.

    ``notes`` are the notes in the order the verses' places count them.
    """
    goes_on: dict[tuple[int, int], bool] = {}
    for verse in found:
        voice = verse.staff, verse.number
        for index, syllable in verse.sung:
            before, after = goes_on.get(voice, False), syllable.hyphen
            goes_on[voice] = after
            lyric = ElementTree.Element("lyric", number=str(verse.number))
            place = {(False, True): "begin", (True, True): "middle", (True, False): "end"}
            ElementTree.SubElement(lyric, "syllabic").text = place.get((before, after), "single")
            ElementTree.SubElement(lyric, "text").text = syllable.text
            if syllable.drawn:
                ElementTree.SubElement(lyric, "extend")
            _put(lyric, notes[index])


def _put(lyric: ElementTree.Element, note: ElementTree.Element) -> None:
    """Put a lyric where MusicXML has it: after all else of the note but how it is played."""
    later = [i for i, child in enumerate(note) if child.tag in ("play", "listen")]
    note.insert(later[0] if later else len(note), lyric)

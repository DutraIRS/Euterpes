r"""Putting right what a recognition engine gets wrong in a scanned page.

An engine reads the music's symbols, not always the page. What it leaves out or invents
can be put right from the words a PDF holds as text:

- the titles at the head of the page: title, subtitle, composer and catalogue number;
- a fermata under the note, which an engine reads as a caesura.

It also calls a part it cannot name "Voice", which no one wrote, and misses the small 8 under a
guitar's treble clef.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from fractions import Fraction
from itertools import combinations

from euterpes.core.importers.beaming import own_beams
from euterpes.core.model import (
    Bar,
    Barline,
    Clef,
    Event,
    EventKind,
    FieldLook,
    KeyChange,
    Paragraph,
    Score,
    Staff,
    TempoMark,
    Voice,
)
from euterpes.core.pitch import C_MAJOR, Key
from euterpes.core.repeats import OPENING_SIGNS, REPEAT_SIGNS, from_signs, repeat_signs

GUITARS = ("guitar", "guitare", "gitarre", "gitaar", "chitarra", "guitarra", "violão")
"""What a part for guitar is called on a page."""

UNNAMED = frozenset({"Voice"})
"""The names an engine gives a part it knows nothing about."""

HEAD_SHARE = 0.3
"""The titles of a page stand in this share of its height, from the top."""
TITLE_WIDTH = 0.8
"""The widest a centred title is, as a share of the page's width: a line that fills the page
from margin to margin is a line of a paragraph, an instruction to the player, not a title."""

_NUMBERS = r"(?:BWV|Op\.?|Opus|KV|K\.?|Hob\.?|D\.?|RV|WoO|HWV|TWV|BuxWV|S\.|L\.)\s*[0-9IVXL]"
_CATALOGUE = re.compile(_NUMBERS, re.IGNORECASE)
_AFTER_NAME = re.compile(rf",\s*(?={_NUMBERS})", re.IGNORECASE)
"""The comma between a composer and the catalogue number written after the name."""

_BY = frozenset({"by", "von", "de", "di", "da", "par"})
"""A line holding only this word stands between a title and its composer."""

MARGIN = 0.08
"""How much of a page's height, at its head and at its foot, a page number stands in."""

_PAGE_NUMBER = re.compile(r"^[-–—\[( ]*\d{1,4}[-–—\]) .]*$")

_LETTERS = 4
"""The fewest letters of a title: a movement's number, such as III., or a ppp is not one."""

_LEVEL = 0.005
"""How near in height, in the page's, two lines are that stand in one row."""
_ALIKE = 0.8
"""How alike two readings of the same words are at least."""

_TITLES = (
    *("dedication", "title", "subtitle", "subsubtitle", "instrument", "composer", "arranger"),
    *("poet", "opus", "meter", "piece"),
)
"""The fields that the lines over the music say."""
_REPLACED = ("dedication", "title", "subtitle", "instrument", "composer", "poet", "opus")
"""What the words of a page say better than an engine's guess, where they name a title."""

# Cyrillic letters that look like Latin ones, which text recognition mixes up.
_LOOKALIKES = str.maketrans(
    "АВЕКМНОРСТХаеорсух",
    "ABEKMHOPCTXaeopcyx",
)


@dataclass(frozen=True, slots=True)
class PageLine:
    """One line of words on a page.

    Attributes:
        text: The words.
        size: The size of the letters, in points.
        left: Where the line starts, as a share of the page's width.
        right: Where it ends, the same way.
        top: How far down the page it stands, as a share of its height.
    """

    text: str
    size: float
    left: float
    right: float
    top: float


def titles(lines: Sequence[PageLine]) -> dict[str, str]:
    """The header fields the head of a first page holds, as far as they can be told apart.

    The title is the largest centred line, the subtitle the centred line under it, and a
    centred line over it is what LilyPond calls the dedication. The composer is the centred line
    after a "by" or "von", else the line set against the right margin; a centred line level with
    it is what the music is for. The catalogue number is one such as ``BWV 1067`` or ``Op. 9``,
    on a line of its own or after the composer's name. A line as wide as the page
    (:data:`TITLE_WIDTH`) is a line of a paragraph, centred only by filling the width, and is
    none of these.
    """
    head = sorted(
        (
            replace(line, text=_latin(line.text.strip()))
            for line in lines
            if line.top < HEAD_SHARE and line.text.strip() and not _is_of_signs(line.text)
        ),
        key=lambda line: line.top,
    )
    centred = [
        line
        for line in head
        if abs((line.left + line.right) / 2 - 0.5) < 0.08 and line.right - line.left < TITLE_WIDTH
    ]
    named = [line for line in centred if sum(map(str.isalpha, line.text)) >= _LETTERS]
    if not named:
        return {}
    title = max(named, key=lambda line: line.size)
    found = {"title": title.text}
    over = [line for line in named if line.top < title.top and line.text.lower() not in _BY]
    if over:
        found["dedication"] = over[-1].text
    by = [index for index, line in enumerate(centred) if line.text.lower() in _BY]
    author = centred[by[0] + 1] if by and by[0] + 1 < len(centred) else None
    under = [
        line
        for line in centred
        if title.top < line.top < title.top + 0.08
        and line != author
        and any(map(str.isalpha, line.text))  # a page or finger number is none
        and line.text.lower() not in _BY
    ]
    right = [line for line in head if line.right > 0.8 and line.left > 0.45]
    if author is None:
        author = next(
            (x for x in right if x.top > title.top and not _CATALOGUE.match(x.text)), None
        )
    if author is not None and author.text[:1].islower():
        author = None  # a name starts with a capital: this is the rest of a word cut off a line
    found |= _under_the_title(under, author)
    if author is not None:
        name, *number = _AFTER_NAME.split(author.text, maxsplit=1)
        found["composer"] = name
        if number:
            found["opus"] = number[0]
    for line in head:
        if _CATALOGUE.match(line.text):
            found.setdefault("opus", line.text)
    return found


def _is_of_signs(text: str) -> bool:
    """Whether the letters of a line are how its font keeps its signs, and spell nothing.

    One letter alone is, or repeated, unless it is a Roman number, as a movement has; and no word
    has a small letter four times over.
    """
    letters = {letter for letter in text if letter.isalpha()}
    alone = len(letters) == 1 and not letters & {"I", "V", "X"}
    return alone or re.search(r"([^\W\d_A-Z])\1{3}", text) is not None


def _latin(text: str) -> str:
    """Words in Latin letters without the look-alikes a recognition put among them."""
    words = []
    for word in text.split(" "):
        if re.search("[A-Za-z]", word):
            kept = ""
            for char in word:
                latin = char.translate(_LOOKALIKES)
                if latin == char or kept[-1:] != latin:  # else: one letter read twice
                    kept += latin
            word = kept
        words.append(word)
    return " ".join(words)


def _under_the_title(lines: Sequence[PageLine], author: PageLine | None) -> dict[str, str]:
    """The subtitle, and what the music is for: a line between the names of who made it."""
    level = [line for line in lines if author and abs(line.top - author.top) < _LEVEL]
    found = {"instrument": level[0].text} if level else {}
    over = [line for line in lines if author is None or line.top <= author.top - _LEVEL]
    if over:  # what stands under the names is said at the notes
        found["subtitle"] = over[0].text
    return found


def tidy(score: Score, lines: Sequence[PageLine]) -> Score:
    """A scanned score with its titles, without invented names and misread dashes.

    Where it has no note or rest the page shows none, so none is written there.
    """
    header = {
        name: words
        for name, words in score.header
        if not name.startswith("source-")  # the engine's notes: a folder of this computer
    }
    found = titles(lines)
    if found and _same_words(found["title"], header.get("title", "")):
        told = {name: _spelled(header[name], lines) for name in _TITLES if name in header}
        header |= told
        score = replace(score, header_looks=_spelled_looks(score, lines))
        header |= {name: words for name, words in found.items() if _is_untold(name, words, told)}
    elif found:
        engine = {name: header.pop(name) for name in _REPLACED if name in header}
        if "composer" not in found and "composer" in engine:
            found["composer"] = engine["composer"]
        if any(_same_words(line.text, engine.get("poet", "")) for line in lines):
            found["poet"] = engine["poet"]  # the file has the words, not whose they are
        if _cut_short(found.get("title", ""), engine.get("title", "")):
            found["title"] = engine["title"]
        header = {**found, **header}
    score = _tempo_headings(score)
    if lines and not _is_numbered(lines):
        score = replace(score, first_page_numbered=False)
    tidied = tuple(_tidy_staff(staff) for staff in score.staves)
    staves = _opening_keys(_joined_names(tidied), [bar.start for bar in score.bars], score)
    tidied_score = replace(
        score,
        header=tuple(header.items()),
        staves=staves,
        tempos=_opening_tempo(score),
        blank_gaps=True,
    )
    return own_beams(tidied_score)


def _spelled(words: str, lines: Sequence[PageLine]) -> str:
    """What a field of the header says, as the page's own words spell it.

    An engine that has the page's title has told the other lines around it by their places on the
    picture, which say more than the lines of a file do; those are spelled better. A field may be
    printed on two lines, a name and its years.
    """
    head = sorted((each for each in lines if each.top < HEAD_SHARE), key=lambda line: line.top)
    texts = [_latin(line.text.strip()) for line in head]
    texts += [f"{one} {other}" for one, other in combinations(texts, 2)]
    long = [text for text in texts if abs(len(text) - len(words)) <= len(words) / 2]
    known = max(long, key=lambda text: _alike(text, words), default="")
    return known if _same_words(known, words) and not _cut_short(known, words) else words


def _spelled_looks(score: Score, lines: Sequence[PageLine]) -> tuple[tuple[str, FieldLook], ...]:
    """How the fields are printed, those that stand on several lines spelled as the page does."""
    return tuple(
        (name, replace(look, lines=tuple(_spelled(line, lines) for line in look.lines)))
        for name, look in score.header_looks
    )


def _is_untold(name: str, words: str, told: Mapping[str, str]) -> bool:
    """Whether a field that the page's own words make is one the engine told nothing of."""
    return name not in told and not any(words in text for text in told.values())


def _alike(one: str, other: str) -> float:
    return SequenceMatcher(None, one, other).ratio()


def _same_words(one: str, other: str) -> bool:
    """Whether two readings are of the same words, perhaps a letter otherwise."""
    return _alike(one, other) >= _ALIKE


def with_usual_repeats(score: Score) -> Score:
    r"""A scanned score whose repeats are drawn as LilyPond draws them.

    An engine says where a repeat begins and ends, not whether the line between two of them is
    thin or thick, and it misses many a sign at the beginning of a line. None of that is worth a
    ``\bar`` beside the ``\repeat volta`` that prints the sign.
    """
    score = _begun_at_double_bars(score)
    repeats = from_signs(score.bars, score.voltas, score.inner_signs, score.repeat_passes)
    shown = repeat_signs(repeats)
    return replace(
        score,
        bars=tuple(
            replace(bar, barline=shown[bar.end])
            if bar.end in shown and bar.barline in REPEAT_SIGNS
            else bar
            for bar in score.bars
        ),
    )


def _begun_at_double_bars(score: Score) -> Score:
    """The score, each repeat that no sign begins begun at the last double bar before its end.

    A repeat sign with none before it sends the player back to the double bar where the section
    begins, as a trio does, not to the end of the repeat before. Where nothing was repeated yet,
    it sends them back to the beginning.
    """
    signs = {bar.end: bar.barline for bar in score.bars}
    begun = {at for at, sign in (*signs.items(), *score.inner_signs) if sign in OPENING_SIGNS}
    starts = []
    for repeat in from_signs(score.bars, score.voltas, score.inner_signs, score.repeat_passes):
        doubles = [
            at
            for at, sign in signs.items()
            if sign is Barline.DOUBLE and repeat.start < at < repeat.body_end
        ]
        if doubles and repeat.start > 0 and repeat.start not in begun:
            starts.append((max(doubles), Barline.REPEAT_START))
    inner = sorted((*score.inner_signs, *starts), key=lambda each: each[0])
    return replace(score, inner_signs=tuple(inner))


def doubtful_bars(score: Score) -> tuple[int, ...]:
    """The bars of a page read that are worth a look, by their printed numbers.

    One that holds more than its time signature says (:func:`overfull_bars`), and one where a
    staff has a moment with neither a note nor a rest: printed music fills every moment of a
    staff, so something there was not read, or was read with another length. So was a bar with
    nothing in it between two that have something; a staff left out of a whole line has more.
    """
    over = set(overfull_bars(score))
    unread = {at for staff in score.staves for at in _unread(staff, score.bars)}
    return tuple(
        bar.number
        for count, bar in enumerate(score.bars, start=1)
        if count in over | unread or any(_has_a_hole(staff, bar) for staff in score.staves)
    )


def _unread(staff: Staff, bars: Sequence[Bar]) -> list[int]:
    """The bars where a staff has nothing, between two where it has, counted from 1."""
    held = [bool(_said(staff, bar)) for bar in bars]
    around = zip(held, held[1:], held[2:], strict=False)
    return [
        at for at, (before, here, after) in enumerate(around, 2) if before and after and not here
    ]


def _said(staff: Staff, bar: Bar) -> list[Event]:
    """The notes and rests a staff has in a bar, those held into it too."""
    return [
        event
        for voice in staff.voices
        for event in voice.events
        if event.kind is not EventKind.SKIP and event.length
        if bar.start < event.onset + event.length and event.onset < bar.end
    ]


def _has_a_hole(staff: Staff, bar: Bar) -> bool:
    """Whether a staff with music in a bar says nothing for a part of it."""
    events = _said(staff, bar)
    filled = bar.start
    for event in sorted(events, key=lambda each: each.onset):
        if event.onset > filled:
            return True
        filled = max(filled, event.onset + event.length)
    return bool(events) and filled < bar.end


def overfull_bars(score: Score) -> tuple[int, ...]:
    """The bars that hold more than their time signature says, counted from 1 as they are written.

    A scanned bar keeps every note read in it (:mod:`euterpes.core.importers.fit`), so one that
    is too long has a value misread, or a bar line missed: it is one to look at.
    """
    if not score.bar_lines:
        return ()
    over = []
    for number, bar in enumerate(score.bars, start=1):
        metre = [change.time for change in score.times if change.position <= bar.start][-1]
        if bar.length > metre.bar_length:
            over.append(number)
    return tuple(over)


def _cut_short(title: str, whole: str) -> bool:
    """Whether a title is the beginning of the engine's longer one: a text layer cut a line."""
    plain = re.compile(r"[\W_]+")
    short, long = plain.sub("", title).lower(), plain.sub("", whole).lower()
    return len(short) < len(long) and long.startswith(short) and bool(short)


def _is_numbered(lines: Sequence[PageLine]) -> bool:
    """Whether the first page carries a number at its head or its foot."""
    return any(
        _PAGE_NUMBER.match(line.text.strip()) and (line.top < MARGIN or 1 - MARGIN < line.top < 1)
        for line in lines
    )


PROSE_WORDS = 10
"""A heading of this many words or more is a sentence for the reader, not a title: titles
such as "Nocturne in E-flat major, Op. 9 No. 2" stay under it."""

_SENTENCE_END = (".", "!", "?", ":", ";")


def prose(score: Score) -> Score:
    """The score with the sentences an engine took for its titles as paragraphs before it.

    A page cut from a method book often opens with an instruction to the player, two lines
    long, which an engine gives as a title and a subtitle that run off the sheet. They are
    words to set above the music as they stand on the page, as a text block: paragraphs
    written before the music, ahead of any the score has. A subtitle that goes on with the
    sentence of the title goes with it; a title of a few words stays one.
    """
    header = dict(score.header)
    title, subtitle = header.get("title", ""), header.get("subtitle", "")
    found: list[str] = []
    if _is_prose(title):
        del header["title"]
        found.append(title)
        goes_on = subtitle[:1].islower() and not title.rstrip().endswith(_SENTENCE_END)
        if subtitle and (goes_on or _is_prose(subtitle)):
            del header["subtitle"]
            found[-1] = f"{title} {subtitle}" if goes_on else found[-1]
            if not goes_on:
                found.append(subtitle)
    elif _is_prose(subtitle):
        del header["subtitle"]
        found.append(subtitle)
    paragraphs = [Paragraph(text, before=True) for text in found]
    score, lifted = _opening_prose(score)
    if lifted:
        paragraphs.append(Paragraph("\n".join(lifted), before=True))
    if not paragraphs:
        return score
    return replace(score, header=tuple(header.items()), paragraphs=(*paragraphs, *score.paragraphs))


def _opening_prose(score: Score) -> tuple[Score, list[str]]:
    """The score without the instruction set over its first note as a block, and its lines.

    What a page tells the player before the music, in lines or in a sentence, is read as words
    at the first note, whichever staff's and voice's that is: an engine writes a piano's lower
    staff first; it is a block of words above the music, line by line as on the page.
    """
    lines: list[str] = []
    staves = []
    for staff in score.staves:
        voices = []
        for voice in staff.voices:
            if not voice.events or voice.events[0].onset != 0:
                voices.append(voice)
                continue
            first = voice.events[0]
            block = [mark for mark in first.texts if "\n" in mark.text or _is_prose(mark.text)]
            if not block:
                voices.append(voice)
                continue
            kept = tuple(mark for mark in first.texts if mark not in block)
            voices.append(replace(voice, events=(replace(first, texts=kept), *voice.events[1:])))
            lines += [row.strip() for mark in block for row in mark.text.split("\n") if row.strip()]
        staves.append(replace(staff, voices=tuple(voices)))
    if not lines:
        return score, []
    return replace(score, staves=tuple(staves)), lines


def _is_prose(line: str) -> bool:
    return sum(1 for word in line.split() if any(map(str.isalpha, word))) >= PROSE_WORDS


def _opening_keys(
    staves: tuple[Staff, ...], starts: Sequence[Fraction], score: Score
) -> tuple[Staff, ...]:
    """The staves with a key an engine missed at the start put back.

    An engine often misses the key signature at the head of the page and declares it only
    where it finally spots it, mid-page. One such late change on a staff whose first key is
    the plain default is the piece's key from the first bar, and the change itself nothing.
    ``starts`` are where the bars begin.

    A change that comes with a new time signature, a tempo mark, or after a double or final
    bar line is a new section or the next piece on the page, as in a book of studies, and
    stays where it is. So does one in the middle of a line of music, where the lines are known:
    only at the start of a line is the key printed that the music has already.
    """
    sections = _section_starts(score)
    if score.breaks:
        sections |= {*starts} - {*score.breaks}
    return tuple(_opening_key(staff, starts, sections) for staff in staves)


def _section_starts(score: Score) -> set[Fraction]:
    """Where something begins that a key may truly change at: a new metre, tempo or section."""
    found = {change.position for change in score.times if change.position > 0}
    found |= {mark.position for mark in score.tempos if mark.position > 0}
    found |= {bar.end for bar in score.bars if bar.barline is not Barline.NORMAL}
    return found


def _opening_key(staff: Staff, starts: Sequence[Fraction], sections: set[Fraction]) -> Staff:
    if (
        len(staff.keys) == 2
        and staff.keys[0].position == 0
        and staff.keys[0].key == C_MAJOR
        and staff.keys[1].position > 0
        and staff.keys[1].position not in sections
    ):
        late = staff.keys[1]
        voices = tuple(_in_key(voice, late.key, late.position, starts) for voice in staff.voices)
        staff = replace(staff, keys=(KeyChange(Fraction(0), late.key),), voices=voices)
    return replace(staff, voices=tuple(_unforced(voice) for voice in staff.voices))


def _in_key(voice: Voice, key: Key, until: Fraction, starts: Sequence[Fraction]) -> Voice:
    """The voice with the notes before ``until`` raised or lowered as the key says.

    The engine read those notes in C major: an F it saw no sign before is F natural to it, but
    under the key it missed, it is the F sharp the page means. A note that carries a sign of
    its own was read with it and keeps it: a sharp or a flat in its pitch, a natural as the
    forced accidental the MusicXML reader marks it with. A natural holds to the end of its
    bar, so the same note after it in the bar stays natural too.
    """
    naturals: dict[tuple[int, int], int] = {}  # the bar each note was last made natural in
    events: list[Event] = []
    for event in voice.events:
        if event.onset >= until or not event.notes:
            events.append(event)
            continue
        bar = bisect_right(starts, event.onset)
        notes = []
        for note in event.notes:
            place = (note.pitch.step, note.pitch.octave)
            if note.pitch.alter == 0 and note.forced_accidental:
                naturals[place] = bar
            elif note.pitch.alter == 0 and naturals.get(place) != bar:
                alter = key.alteration(note.pitch.step)
                note = replace(note, pitch=replace(note.pitch, alter=alter))
            notes.append(note)
        events.append(replace(event, notes=tuple(notes)))
    return replace(voice, events=tuple(events))


def _unforced(voice: Voice) -> Voice:
    """The voice without the naturals the reader marked as forced.

    They were marked only so that the key put back passes them by: the engraver prints a
    natural wherever the key or a sign before it in the bar asks for one.
    """

    def plain(event: Event) -> Event:
        if not any(note.forced_accidental for note in event.notes):
            return event
        notes = tuple(replace(note, forced_accidental=False) for note in event.notes)
        return replace(event, notes=notes)

    return replace(voice, events=tuple(map(plain, voice.events)))


_HEADING = re.compile(
    r"""^(?:(?:n[o°º]?|nr)\s*\.?\s*\d+\s*[.:)]?\s*)?   # the study's number: No 2.
    (?:tempo\b|grave|largo|larghetto|lento|adagi|andant|moderat|allegr|vivac|presto
      |maestoso|sostenuto|comodo|tranquill|con\s+moto|marcia|tempo\s+di)""",
    re.IGNORECASE | re.VERBOSE,
)
"""Words over the music that set its pace, the number of a study before them or not."""


def _tempo_headings(score: Score) -> Score:
    r"""The score with the tempo words an engine read as words at a note made its tempo marks.

    A text reader finds ``No 2. Allegro moderato.`` over a study's first bar, and it is put at
    that bar's first note as words. It is the study's tempo and heading, printed bold as LilyPond
    prints ``\tempo``.
    """
    if not score.staves:
        return score
    taken = {mark.position for mark in score.tempos}
    found: list[TempoMark] = []
    staff = score.staves[0]
    voices = []
    for voice in staff.voices:
        events = []
        for event in voice.events:
            heading = next(
                (
                    mark
                    for mark in event.texts
                    if not mark.below
                    and _HEADING.match(mark.text.strip())
                    and "\n" not in mark.text
                ),
                None,
            )
            if heading is not None and event.onset not in taken:
                taken.add(event.onset)
                found.append(TempoMark(event.onset, Fraction(1, 4), None, heading.text.strip()))
                event = replace(event, texts=tuple(m for m in event.texts if m is not heading))
            events.append(event)
        voices.append(replace(voice, events=tuple(events)))
    if not found:
        return score
    tempos = tuple(sorted((*score.tempos, *found), key=lambda mark: mark.position))
    staves = (replace(staff, voices=tuple(voices)), *score.staves[1:])
    return replace(score, staves=staves, tempos=tempos)


def _opening_tempo(score: Score) -> tuple[TempoMark, ...]:
    """The tempos, the first one put at the start if it stands inside the first bar.

    A mark above the first bar is the piece's tempo; an engine places it at the note under its
    first letter, which can be after a note or inside a triplet.
    """
    tempos = score.tempos
    if tempos and score.bars and 0 < tempos[0].position < score.bars[0].end:
        return (replace(tempos[0], position=Fraction(0)), *tempos[1:])
    return tempos


_CONJUNCTION = re.compile(r"^(e|and|et|und|y|ed)\s+(\S.*)$", re.IGNORECASE)
"""A name that goes on from the one above: ``e Tuba`` after ``3 Tromboni``."""


def _joined_names(staves: tuple[Staff, ...]) -> tuple[Staff, ...]:
    """Staves whose printed name goes on from the staff above share it: ``3 Tromboni e Tuba``.

    The words printed on two lines are read as two names. The first staff takes them both and
    the second goes unnamed, as a staff sharing its name is.
    """
    joined = list(staves)
    for index in range(1, len(joined)):
        found = _CONJUNCTION.match(joined[index].instrument)
        above = joined[index - 1].instrument
        if found is not None and above:
            joined[index - 1] = replace(
                joined[index - 1], instrument=f"{above.rstrip('. ')} {found[1].lower()} {found[2]}"
            )
            joined[index] = replace(joined[index], instrument="")
    return tuple(joined)


_ON_BOTH = frozenset({"staccato", "staccatissimo", "tenuto"})
"""The marks of a repeated note under a slur: each of the notes has the same one."""


def _slurred_where_marked(voice: Voice) -> Voice:
    """A voice whose ties between two notes that both bear a dot, or a line, are the slurs they are.

    A note repeated in one bow or one breath has the same dot or line at each of its notes, under
    a slur, and an engine that reads a curve over repeated notes as a tie has mistaken it. Accents
    say nothing of the kind: there the curve is what it looks like.
    """
    events = list(voice.events)
    for place in range(len(events) - 1):
        first, second = events[place], events[place + 1]
        if _is_a_marked_tie(first, second):
            events[place] = replace(
                first,
                notes=tuple(replace(note, tie=False) for note in first.notes),
                slur_starts=first.slur_starts + 1,
            )
            events[place + 1] = replace(second, slur_ends=second.slur_ends + 1)
    return replace(voice, events=tuple(events))


def _is_a_marked_tie(first: Event, second: Event) -> bool:
    """Whether two neighbouring events are of the same pitches, tied, and marked alike."""
    return (
        first.kind is EventKind.NOTE
        and second.kind is EventKind.NOTE
        and bool(first.notes)
        and all(note.tie for note in first.notes)
        and [note.pitch for note in first.notes] == [note.pitch for note in second.notes]
        and bool(_ON_BOTH.intersection(first.articulations).intersection(second.articulations))
    )


def _tidy_staff(staff: Staff) -> Staff:
    voices = tuple(_with_fermatas(_slurred_where_marked(voice)) for voice in staff.voices)
    guessed = staff.instrument in UNNAMED  # the name and the sound guessed from the layout
    name = "" if guessed else staff.instrument
    name = re.sub(r" 11(?=\.?$)", " II", name)  # a Roman two read as figures
    program = None if guessed else staff.program
    staff = replace(staff, instrument=name, program=program, voices=voices)
    return _an_octave_down(staff) if _is_guitar(staff) else staff


def _with_fermatas(voice: Voice) -> Voice:
    """A voice whose caesuras are the fermatas they are."""
    events = list(voice.events)
    for index, event in enumerate(events):
        if "caesura" in event.articulations:
            swapped = ("fermata" if mark == "caesura" else mark for mark in event.articulations)
            events[index] = replace(event, articulations=tuple(dict.fromkeys(swapped)))
    return replace(voice, events=tuple(events))


def _is_guitar(staff: Staff) -> bool:
    """Whether a staff named for a guitar stands in a treble clef throughout."""
    named = any(word in staff.instrument.lower() for word in GUITARS)
    return named and all(change.clef is Clef.TREBLE for change in staff.clefs)


def _an_octave_down(staff: Staff) -> Staff:
    """The staff under a treble clef with a small 8: the same places, an octave lower.

    Guitar music is written an octave above its sound, and engines miss the 8 that says so.
    """

    def lowered(event: Event) -> Event:
        notes = tuple(
            replace(note, pitch=replace(note.pitch, octave=note.pitch.octave - 1))
            for note in event.notes
        )
        return replace(event, notes=notes)

    voices = tuple(
        replace(voice, events=tuple(map(lowered, voice.events))) for voice in staff.voices
    )
    clefs = tuple(replace(change, clef=Clef.TREBLE_8VB) for change in staff.clefs)
    return replace(staff, voices=voices, clefs=clefs)

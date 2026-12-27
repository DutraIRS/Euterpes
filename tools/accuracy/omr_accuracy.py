r"""How many notes the import of printed music reads correctly, against pieces whose text is known.

The benchmark is one train set and one test set (``tools/accuracy/benchmark.json``), each of
three kinds of piece: ``scans`` of real printed pages with their reviewed text, ``synthetic``
pieces composed at random, and ``pdf`` pieces of the Mutopia Project with their source. A piece
is a folder ``scratch/benchmark/SET/KIND/NAME`` holding ``NAME.ly`` (the truth) and
``NAME-a4.pdf`` or ``NAME.pdf``. ``--set`` and ``--kind`` choose what is read: the train set's
PDF pieces unless told otherwise. The train set is open and worked on. The test set is closed:
only its totals are told, no piece of it is named and its misses are never listed, so that no
rule can be written to fit it.

By default the current importer reads each piece again without overwriting the benchmark.
``--cached`` instead scores the existing ``NAME.read.ly`` files. ``--reads FOLDER`` keeps the
reads in a folder of their own, so the benchmark is left as it is and the reads of two versions
can be compared. ``--json FILE`` writes every number to a file. A PDF that holds its music as
signs of a font is read from those signs; ``--pictures`` reads every PDF as a picture instead,
as a scan must be read.

``--corpus`` scores any other folder of pieces the same way, each ``NAME/NAME.ly`` with
``NAME.pdf``: a library's reviewed pages against the scan they were read from. A page that
shows the end of one piece and the start of the next has, instead of ``NAME.ly``, a
``NAME.truth.json`` listing the scores on it in order, each ``{"ly": "../01.ly", "bars": [24,
30]}``: the file, relative to the page's folder, and the first and last of its bars shown, all
of them when left out.

A note is correct when its bar, as read, holds a note of the same pitch and exact duration
(including dots and tuplets), whatever the staff, voice or place in the bar. The bars of the
two are first lined up so that a bar missed or read twice costs only itself. The percentages
are recall; precision (of what was read, how much is written) stands beside them. A second
table counts by the bar: how many bars are right in their notes, how many in everything, and
how many things would have to be added, removed or changed in every hundred bars (a note of
the wrong length is one change). A stricter count stands beside them: a note is right in place
when its bar holds a note of the same pitch and length that begins at the same time in the bar.
A piece whose source prints no bar lines (``\hide BarLine``) shows no bars on its page to read,
so its notes are counted over the whole piece instead.

Marks are counted the same way, by bar and by kind: articulations, dynamics, hairpins (a
crescendo or diminuendo begun, as a wedge or as words), the words written at the notes (each
word by its first three letters, so ``rit.`` and ``ritard.`` agree), pedal changes and
fingerings (each by its digit). Also counted: slurs begun, ties (by the tied note's pitch),
tuplets (by the figure printed), clefs, key signatures (by their sharps or flats) and time
signatures wherever they stand, lyrics (each syllable), octave signs begun, beams (each by
how many notes it joins), rests (each by its sign and its time in the bar), grace notes (by
pitch: how long one is written is cosmetic), and metronome marks (by the note and the number
printed, whether the file has them as a tempo or as words). Marks read that match nothing
written are counted as extra.

``--misses`` lists what the reading missed or invented: bar by bar when one piece is scored,
otherwise as tables of the commonest. ``--misses KIND`` keeps to one kind: ``note`` or a kind
of mark.
"""

from __future__ import annotations

import argparse
import functools
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import zip_longest
from pathlib import Path
from typing import Any
from unittest import mock

# The program measured: this repository's, or another folder's (``benchmark.py --tree``).
sys.path.insert(0, os.environ.get("EUTERPES_PROGRAM") or str(Path(__file__).resolve().parents[2]))

from euterpes.core.bars import is_continuation
from euterpes.core.duration import HALF
from euterpes.core.engraving.marks import tempo_words
from euterpes.core.engraving.notation import beam_groups, score_beams
from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.document import book
from euterpes.core.model import Bar, Barline, Event, EventKind, Score, grace_slurs
from euterpes.core.reading import build
from euterpes.core.repeats import volta_numbers

# The tools are this repository's, whatever program is measured.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.accuracy.page_beams import as_engraved

ROOT = Path(__file__).resolve().parents[2]
LeftOut = tuple[tuple[int, str], ...] | None
"""What a read was made without, each a page and what; None where the program does not say."""
BENCHMARK_FILE = Path(__file__).with_name("benchmark.json")
"""The one definition of the benchmark: the names of the pieces of each set and kind."""
BENCHMARK = ROOT / "scratch" / "benchmark"
"""Where the pieces are, ``SET/KIND/NAME``: not in the repository."""
SETS = ("train", "test")
KINDS = ("scans", "synthetic", "pdf")
CLOSED = "test"
"""The set no piece of which is looked at: only its totals are told."""


def parse_score(text: str, source: str) -> Score:
    """Reject incomplete scores rather than silently scoring a parser recovery."""
    document = parse(text)
    for diagnostic in document.diagnostics:
        if diagnostic.severity is Severity.ERROR:
            raise ValueError(f"{source}: {diagnostic.text()}")
    return document.score


def _firsts(score: Score) -> list[int]:
    r"""Which bar each bar is counted with: for the rest of a bar cut in two, its first part.

    A repeat sign or a double bar may stand inside a bar. A file writes that as one bar with
    the sign in it, as two of one number (a ``\break`` at the sign) or as two short bars (a
    ``\partial`` after it). The page is the same, and so must the count be: one bar.
    """
    firsts: list[int] = []
    for bar in score.bars:
        before = score.bars[bar.index - 1] if bar.index else None
        cut = before is not None and before.barline is not Barline.NORMAL and before.number > 0
        if before is not None and (
            is_continuation(score.bars, bar.index)
            or (cut and firsts[-1] == before.index and _make_one(score, before, bar))
        ):
            firsts.append(firsts[-1])
        else:
            firsts.append(bar.index)
    return firsts


def _starts(score: Score) -> list[Fraction]:
    """Where each bar begins, as its notes are placed in it: see :func:`_firsts`.

    The rest of a bar cut in two begins where the first part does; where that is longer than
    its printed notes, only as far back as they last.
    """
    starts: list[Fraction] = []
    for bar, first in zip(score.bars, _firsts(score), strict=True):
        start = score.bars[first].start
        if first < bar.index and bar.end - start > score.time_at(start).bar_length:
            start = bar.start - (_music_end(score, score.bars[first]) - start)
        starts.append(start)
    return starts


def _make_one(score: Score, first: Bar, second: Bar) -> bool:
    """Whether two short bars are together as long as the time signature of both says.

    Where the bar before them is short too, short bars are the rule there and tell nothing.
    """
    time = score.time_at(first.start)
    whole = time.bar_length
    if score.time_at(second.start) != time or second.length >= whole:
        return False
    one, two = ({bar.length, _music_end(score, bar) - bar.start} for bar in (first, second))
    if not any(whole - length in one for length in two):
        return False
    earlier = score.bars[first.index - 1]
    usual = score.time_at(earlier.start).bar_length
    return first.index == 0 or earlier.number == 0 or earlier.length >= usual


def _music_end(score: Score, bar: Bar) -> Fraction:
    """When the last printed note or rest of a bar ends: a silence after it shows nothing."""
    ends = [
        event.end
        for event in score.events()
        if bar.start <= event.onset < bar.end and event.kind is not EventKind.SKIP
    ]
    return max(ends, default=bar.end)


def _uncut(score: Score, counted: list[Counter], shown: slice = slice(None)) -> list[Counter]:
    """What the bars ``shown`` hold, a bar that a sign cuts in two counted as one."""
    whole: dict[int, Counter] = {}
    for first, counter in zip(_firsts(score)[shown], counted[shown], strict=True):
        whole[first] = whole.get(first, Counter()) + counter
    return list(whole.values())


@dataclass(frozen=True)
class Read:
    """What was read: the scores of the file, one after another, as a book holds them.

    A page that shows the end of one piece and the start of the next is read as two scores;
    their bars are counted in turn, as the truth's are.
    """

    scores: tuple[Score, ...]

    def bars(self, of: Callable[[Score], list[Counter]]) -> list[Counter]:
        """The bars read, each score's in turn, as ``of`` counts them."""
        return [bar for score in self.scores for bar in _uncut(score, of(score))]

    @property
    def staves(self) -> int:
        """How many staves were read: the most of any score."""
        return max(len(score.staves) for score in self.scores)


def parse_read(text: str) -> Read:
    """Every score of a recognised file, rejecting an incomplete one as :func:`parse_score`."""
    parse_score(text, "recognised score")
    return Read(book(text))


def read_path(piece: Path, reads: Path | None) -> Path:
    """Where a piece's saved reading is: in ``reads`` when given, else beside the piece."""
    return (reads or piece) / f"{piece.name}.read.ly"


def _struck(event: Event) -> tuple[int, Fraction]:
    """How often a note is struck and how long each time: a slashed stem repeats it."""
    if not event.tremolo or event.tremolo_pair:
        return 1, event.length
    times = max(1, round(event.length * event.tremolo))
    return times, event.length / times


def notes(score: Score, with_length: bool, placed: bool = False) -> list[Counter]:
    r"""What each bar holds, all staves together: how often each pitch (and length) stands.

    A note under ``\hideNotes`` is on no page, and is not counted; grace notes are marks.

    With ``placed`` each note is also keyed by the time it begins in its bar (a struck note
    at each of its strokes), and its length counts whatever ``with_length`` says.
    """
    bars: list[Counter] = [Counter() for _bar in score.bars]
    starts = _starts(score)
    for event in score.events():
        bar = score.bar_at(event.onset)
        if bar is None or event.grace or event.hidden:
            continue
        times, length = _struck(event)
        for note in event.notes:
            if placed:
                begins = event.onset - starts[bar.index]
                for stroke in range(times):
                    at = begins + stroke * length
                    bars[bar.index][note.pitch.midi, length, at] += 1
            else:
                bars[bar.index][note.pitch.midi, length if with_length else 0] += times
    return bars


def _words(text: str) -> list[str]:
    """The words of a text, each by its first three letters, lower case: no number or sign."""
    return [word[:3] for word in re.findall(r"[^\W\d_]{2,}", text.lower())]


def _written_words(event: Event) -> list[str]:
    spans = [span.removeprefix("start:") for span in event.text_span if span.startswith("start:")]
    texts = [mark.text for mark in event.texts]
    if event.hairpin_start and _is_remark(event):
        usual = "cresc." if event.hairpin_start == "cresc" else "dim."
        texts.append(event.hairpin_words or usual)
    return [word for text in [*texts, *spans] for word in _words(text)]


def _is_remark(event: Event) -> bool:
    r"""Whether the hairpin begun here prints as its words alone (see :func:`_printed`)."""
    return event.hairpin_text and not event.hairpin_line


def _printed(score: Score) -> Iterator[Event]:
    r"""The events of a score as the page shows them.

    Two voices of a staff that breathe together have their breath marks one over the other: the
    page shows one.

    The hairpins of words alone are marked as such. The page then shows ``cresc.`` and no more,
    the same as a markup of that word: where the file hides the dashes (``dash-period = -1``),
    and where a hairpin shorter than a quarter note ends on the very next note: that space is
    narrower than the words, and has no dash.
    """
    for staff in score.staves:
        breaths: set[Fraction] = set()
        for voice in staff.voices:
            for event, after in zip_longest(voice.events, voice.events[1:]):
                if "breathe" in event.articulations and event.end in breaths:
                    left = tuple(name for name in event.articulations if name != "breathe")
                    event = replace(event, articulations=left)
                elif "breathe" in event.articulations:
                    breaths.add(event.end)
                short = event.length < Fraction(1, 4) and after is not None and after.hairpin_end
                if event.hairpin_text and short:
                    event = replace(event, hairpin_line=False)
                yield _as_hairpin(event)


def _as_hairpin(event: Event) -> Event:
    r"""An event whose line of words is ``dim. - - -``, as the hairpin that prints the same.

    ``\startTextSpan`` after ``TextSpanner.bound-details.left.text = "dim."`` and ``\dim`` draw
    one thing: the word and a dashed line.
    """
    for mark in event.text_span:
        found = re.fullmatch(r"start:(?:(cresc)|dim|decresc)\w*\.?", mark)
        if found is not None and not event.hairpin_start:
            left = tuple(each for each in event.text_span if each != mark)
            kind = "cresc" if found[1] else "dim"
            return replace(event, hairpin_start=kind, hairpin_text=True, text_span=left)
    return event


def _fingerings(event: Event) -> list[str]:
    """Every fingering printed at a note: the stacked ones, and a change of finger (``3-5``)."""
    fingers = [note.finger for note in event.notes if note.finger is not None]
    fingers += [finger for note in event.notes for finger, _below in note.extra_fingers]
    return [*map(str, fingers), *(text.text for text in event.texts if text.fingering)]


def _articulations(event: Event) -> list[str]:
    r"""An event's articulations, those drawn among words (``\musicglyph "scripts.trill"``) too.

    The ``tr`` that a trill's wavy line begins with (``\startTrillSpan``) is the sign of
    ``\trill``.

    A slashed stem stands for a note struck several times, each with its articulations:
    ``\repeat tremolo 3 c8-.`` and ``c4.:8-.`` are one printed thing, counted as notes are.
    """
    times, _length = _struck(event)
    drawn = [mark for text in event.texts for mark in text.marks]
    lines = ["trill"] * event.trill_span.count("start")
    return [*event.articulations * times, *drawn, *lines]


def _graces(event: Event) -> list[str]:
    """The grace notes an event prints, each by its pitch."""
    return [str(n.pitch.midi) for n in event.notes if event.grace and not event.hidden]


_METRONOME = re.compile(
    "([\u2669\u266a\U0001d15c-\U0001d164])\\s*([.]*)\\s*=\\s*(?:ca?[.]?\\s*)?"
    r"(\d+(?:\.\d+)?)(?:\s*[-\u2013]\s*(\d+))?"
)
"""A metronome mark: the note counted, its dots, and its number, or the two of a range."""


def _metronomes(text: str) -> list[str]:
    """The metronome marks in a text, each as ``\u2669. = 60-70``."""
    one_sign = text.replace(HALF.sign, "\U0001d15e")  # a font has the half note in one piece or two
    return [
        f"{note}{dots} = {number}" + (f"-{up_to}" if up_to else "")
        for note, dots, number, up_to in _METRONOME.findall(one_sign)
    ]


_MARKS: dict[str, Callable[[Event], Iterable[str]]] = {
    "articulation": _articulations,
    "dynamic": lambda event: [event.dynamic] if event.dynamic else [],
    "hairpin": lambda event: (
        [event.hairpin_start] if event.hairpin_start and not _is_remark(event) else []
    ),
    "words": _written_words,
    "pedal": lambda event: event.pedal,
    "fingering": _fingerings,
    "slur": lambda event: ["slur"] * (event.slur_starts + event.phrase_starts),
    "tie": lambda event: [],  # by the tied note's pitch: counted by the bar
    "lyric": lambda event: [
        syllable.text.strip().lower() for syllable in event.lyrics if syllable.text.strip()
    ],
    "line": lambda event: [],  # where a line of the page begins: counted by the bar
    "barline": lambda event: [],  # a bar line other than a plain one: counted by the bar
    "ending": lambda event: [],  # where the bracket of a repeat's ending begins: by the bar
    "tuplet": lambda event: [],  # a tuplet bracket: counted by the bar
    "clef": lambda event: [],  # a clef, the first one too: counted by the bar
    "key": lambda event: [],  # a key signature: counted by the bar
    "time": lambda event: [],  # a time signature: counted by the bar
    "ottava": lambda event: [],  # where an octave sign begins: counted by the bar
    "beam": lambda event: [],  # a beam: counted by the bar
    "rest": lambda event: [],  # a printed rest: counted by the bar
    "grace": _graces,
    "metronome": lambda event: [sign for text in event.texts for sign in _metronomes(text.text)],
}
MARK_KINDS = tuple(_MARKS)
"""The kinds of marks counted, in the order they are reported."""


def marks(score: Score, kind: str) -> list[Counter]:
    """The marks of one kind in each bar, all staves together: how often each stands."""
    bars: list[Counter] = [Counter() for _bar in score.bars]
    for event in _printed(score):
        bar = score.bar_at(event.onset)
        if bar is not None:
            bars[bar.index].update(_MARKS[kind](event))
    for at, mark in _by_the_bar(score, kind):
        bar = score.bar_at(at)
        if bar is not None:
            bars[bar.index][mark] += 1
    return bars


def _tempo_words(score: Score) -> list[tuple[Fraction, str]]:
    r"""A tempo's words, written as ``\tempo`` or as words over the note alike."""
    return [(mark.position, word) for mark in score.tempos for word in _words(mark.text)]


def _tempo_marks(score: Score) -> list[tuple[Fraction, str]]:
    """The metronome marks of the tempos, unless the file hides them."""
    if score.tempo_shown != "all":
        return []
    return [
        (mark.position, sign) for mark in score.tempos for sign in _metronomes(tempo_words(mark))
    ]


def _lines(score: Score) -> list[tuple[Fraction, str]]:
    r"""A bar that begins a line of the page: a score's first, or a ``\break``."""
    return [(Fraction(0), "break"), *((at, "break") for at in score.breaks if at)]


def _bar_lines(score: Score) -> list[tuple[Fraction, str]]:
    """A repeat, double or final bar line, at a bar's end or inside a bar."""
    ends = {bar.end for bar in score.bars}
    inside = [(at, sign.value or "none") for at, sign in score.inner_signs if at not in ends]
    return inside + [
        (bar.start, bar.barline.value or "none")
        for bar in score.bars
        if bar.barline is not Barline.NORMAL
    ]


def _endings(score: Score) -> list[tuple[Fraction, str]]:
    """The brackets of the endings, by the passes each is played on: ``1.–2.`` is ``1, 2.``."""
    return [(volta.start, ",".join(map(str, volta_numbers(volta.label)))) for volta in score.voltas]


def _tuplets(score: Score) -> list[tuple[Fraction, str]]:
    r"""Each printed tuplet once, by its figure, at the first event that carries it.

    The figure is what the page shows: ``\times 5/5`` inside ``\scaleDurations #'(4 . 5)`` and a
    reading's 5 in the time of 4 both print a 5.

    A tuplet shows on the page by its figure or its bracket, and LilyPond draws no bracket over
    notes that one beam joins. One with neither, and a ``\scaleDurations`` passage, print
    nothing: the notes' lengths judge them.
    """
    beam_of = {
        event.id: number
        for number, group in enumerate(
            group
            for staff in score.staves
            for voice in staff.voices
            for group in beam_groups(voice.events, score)
        )
        for event in group
    }
    events = list(score.events())
    joined: dict[int, set[int]] = {}
    for event in events:
        for tuplet in event.tuplets:
            joined.setdefault(tuplet.id, set()).add(beam_of.get(event.id, -1 - event.id))
    found: list[tuple[Fraction, str]] = []
    seen: set[int] = set()
    for event in events:
        for tuplet in event.tuplets:
            if tuplet.id in seen or tuplet.scaled:
                continue
            if tuplet.number or (tuplet.bracket and len(joined[tuplet.id]) > 1):
                seen.add(tuplet.id)
                found.append((event.onset, str(tuplet.numerator)))
    return found


def _grace_slurs(score: Score) -> list[tuple[Fraction, str]]:
    r"""The slur each ``\acciaccatura`` and ``\appoggiatura`` draws, at its first grace note.

    No slur is written for it: the command draws it. It is counted like a written one, so that
    a reading which writes the command and one which writes the slur are both right.

    Where the voice goes on beside others (``\appoggiatura a16 << { c2 } { s2 } >>``), its slur
    ends on their note: a skip stands for the staff's note that begins with it.
    """
    found: list[tuple[Fraction, str]] = []
    for staff in score.staves:
        notes = {
            event.onset: event
            for voice in staff.voices
            for event in voice.events
            if event.kind is EventKind.NOTE and not event.grace
        }
        for voice in staff.voices:
            onsets = {event.id: event.onset for event in voice.events}
            line = [
                notes.get(event.onset, event) if event.kind is EventKind.SKIP else event
                for event in voice.events
            ]
            found += [(onsets[start], "slur") for start, _end in grace_slurs(line)]
    return found


def _ties(score: Score) -> list[tuple[Fraction, str]]:
    r"""Each tie the page prints, by the tied note's pitch.

    A ``~`` after a chord ties the notes the next chord shares with it: LilyPond draws nothing
    at the others, so those are not counted. A note that is tied alone always is.
    """
    begun: dict[Fraction, set[int]] = {}
    for event in score.events():
        begun.setdefault(event.onset, set()).update(note.pitch.midi for note in event.notes)
    found: list[tuple[Fraction, str]] = []
    for event in score.events():
        tied = [note.pitch.midi for note in event.notes if note.tie]
        shared = [midi for midi in tied if midi in begun.get(event.end, ())]
        found += [(event.onset, str(midi)) for midi in shared or tied]
    return found


def _clefs(score: Score) -> list[tuple[Fraction, str]]:
    """Every clef of every staff, the first one too, at the position it takes effect."""
    return [
        (change.position, change.clef.value) for staff in score.staves for change in staff.clefs
    ]


def _keys(score: Score) -> list[tuple[Fraction, str]]:
    """Each key signature once, by its sharps or flats: a key printed on two staves is one."""
    seen: set[tuple[Fraction, int]] = set()
    found: list[tuple[Fraction, str]] = []
    for staff in score.staves:
        for change in staff.keys:
            pair = (change.position, change.key.fifths)
            if pair not in seen:
                seen.add(pair)
                found.append((change.position, str(change.key.fifths)))
    return found


def _times(score: Score) -> list[tuple[Fraction, str]]:
    """Every time signature the score prints, by its numbers, wherever it stands.

    Bars that only change their length print none (an older program, measured here, has no
    such change).
    """
    return [
        (change.position, f"{change.time.numerator}/{change.time.denominator}")
        for change in score.times
        if getattr(change, "printed", True)
    ]


def _octave_signs(score: Score) -> list[tuple[Fraction, str]]:
    """Where an octave sign begins: the staff's octave differs from the one before it.

    A sign is the staff's and is printed once, however many voices play under it.
    """
    found: list[tuple[Fraction, str]] = []
    for staff in score.staves:
        shown = {
            event.onset: event.ottava
            for voice in staff.voices
            for event in voice.events
            if event.kind is not EventKind.SKIP
        }
        before = 0
        for onset, octaves in sorted(shown.items()):
            if octaves and octaves != before:
                found.append((onset, str(octaves)))
            before = octaves
    return found


def _beams(score: Score) -> list[tuple[Fraction, str]]:
    """Each beam of every voice, by how many notes it joins, where its first note stands."""
    return [(beam[0].onset, str(len(beam))) for beam in score_beams(score)]


def _rests(score: Score) -> list[tuple[Fraction, str]]:
    r"""Each rest the page prints, by its sign and its time in the bar.

    The sign is what is seen: ``r2*3/2`` prints a half rest, and the rest of a whole bar prints
    as a whole rest whatever the bar's length. The rests alike that two voices of a staff have
    at one time are one. A silence with no rest (a skip, a hidden rest) prints nothing.
    """
    starts = _starts(score)
    found: set[tuple[int, Fraction, str]] = set()
    for staff in score.staves:
        for voice in staff.voices:
            for event in voice.events:
                bar = score.bar_at(event.onset)
                if event.kind is EventKind.MEASURE_REST:
                    sign = "0"
                elif event.kind is EventKind.REST:
                    sign = f"{event.duration.log2}{'.' * event.duration.dots}"
                else:
                    continue
                if bar is not None and not (event.grace or event.hidden):
                    place = event.onset - starts[bar.index]
                    found.add((staff.number, event.onset, f"{sign} at {place}"))
    return [(onset, mark) for _staff, onset, mark in sorted(found)]


def without_hidden_staves(truth: Truth, read: Read) -> tuple[Truth, Read]:
    r"""Both with the whole-bar rests of the staves that hide while they are empty left out.

    A staff under ``\RemoveEmptyStaves`` is not printed on a line in which it only rests. Which
    lines those are the source does not say, so its bars of rest are not counted on either side.
    """
    away = {
        index
        for score, _shown in truth.parts
        for index, staff in enumerate(score.staves)
        if staff.remove_empty or staff.remove_first
    }
    if not away:
        return truth, read

    def cleared(score: Score) -> Score:
        staves = tuple(
            replace(
                staff,
                voices=tuple(
                    replace(voice, events=tuple(_unseen_bar(e, score) for e in voice.events))
                    for voice in staff.voices
                ),
            )
            if index in away
            else staff
            for index, staff in enumerate(score.staves)
        )
        return replace(score, staves=staves)

    parts = tuple((cleared(score), shown) for score, shown in truth.parts)
    return replace(truth, parts=parts), replace(read, scores=tuple(map(cleared, read.scores)))


def _unseen_bar(event: Event, score: Score) -> Event:
    """An event, hidden when it is the rest of a whole bar."""
    bar = score.bar_at(event.onset)
    whole = event.kind is EventKind.MEASURE_REST or (
        event.kind is EventKind.REST and bar is not None and event.length == bar.length
    )
    return replace(event, hidden=True) if whole else event


_BY_THE_BAR: dict[str, Callable[[Score], list[tuple[Fraction, str]]]] = {
    "words": _tempo_words,
    "metronome": _tempo_marks,
    "slur": _grace_slurs,
    "tie": _ties,
    "line": _lines,
    "barline": _bar_lines,
    "ending": _endings,
    "tuplet": _tuplets,
    "clef": _clefs,
    "key": _keys,
    "time": _times,
    "ottava": _octave_signs,
    "beam": _beams,
    "rest": _rests,
}


def _by_the_bar(score: Score, kind: str) -> list[tuple[Fraction, str]]:
    """The marks of a kind that stand at a position of the score rather than on a note."""
    found = _BY_THE_BAR.get(kind)
    return found(score) if found else []


_HIDDEN_BARS = re.compile(
    r"\\(?:hide|omit)\s+(?:Score\.|Staff\.)?BarLine\b|BarLine\.stencil\s*=\s*##f"
    r"|\\remove\s+\"?Bar_engraver"
)
"""A score that prints no bar lines: its page shows no bars to line up."""


def hides_bar_lines(text: str) -> bool:
    """Whether a LilyPond source prints its music without bar lines."""
    return _HIDDEN_BARS.search(text) is not None


def as_whole(bars: list[Counter], whole: bool) -> list[Counter]:
    """The bars as they are, or, for a page without bar lines, the whole piece as one."""
    return [sum(bars, Counter())] if whole else bars


@dataclass(frozen=True)
class Truth:
    """What a piece's pages show: a reviewed score, or the bars of several scores in turn.

    A scan's page may end one piece and begin the next: its truth is then the last bars of
    the one and the first of the other, as ``NAME.truth.json`` lists them.
    """

    parts: tuple[tuple[Score, slice], ...]
    whole: bool
    """Whether the pages print no bar lines, so that their notes are counted as one bar."""
    beams_untold: str = ""
    """Why the page's beams cannot be told, so that they are not counted; empty when they can."""

    def bars(self, of: Callable[[Score], list[Counter]]) -> list[Counter]:
        """The bars of the truth, each score's shown bars in turn, as ``of`` counts them."""
        return [bar for score, shown in self.parts for bar in _uncut(score, of(score), shown)]

    def tells(self, kind: str) -> bool:
        """Whether marks of a kind can be counted: beams cannot where their rule is unknown."""
        return kind != "beam" or not self.beams_untold

    def one_bar(self, read: Read) -> bool:
        """Whether to count the piece as one bar: it prints no bar lines and the read has none.

        The true file has its bars as it has its metre, so when the read keeps to the metres of
        the truth (it cut its bars by them) both sides are counted bar by bar. A read that
        writes a metre of its own for each line of the page has no bars to line up.
        """
        if not self.whole:
            return False
        true_metres = {_metre(c) for score, _bars in self.parts for c in score.times}
        read_metres = {_metre(c) for score in read.scores for c in score.times}
        return not read_metres <= true_metres

    @property
    def staves(self) -> int:
        """How many staves the pages show: the most of any score on them."""
        return max(len(score.staves) for score, _bars in self.parts)


def _metre(change: Any) -> tuple[int, int]:
    """The numbers of a time signature change."""
    return change.time.numerator, change.time.denominator


def truth_of(piece: Path) -> Truth:
    """The truth of a corpus piece: its ``NAME.ly``, or the scores ``NAME.truth.json`` lists.

    The list names each score on the piece's pages in order, ``{"ly": "../01.ly", "bars":
    [24, 30]}``: the file, relative to the piece's folder, and the first and last of its bars
    shown, all of them when left out.
    """
    manifest = piece / f"{piece.name}.truth.json"
    if not manifest.exists():
        text = (piece / f"{piece.name}.ly").read_text(encoding="utf-8")
        parse_score(text, "reference")
        pdf = piece / f"{piece.name}-a4.pdf"
        engraved = pdf.read_bytes() if pdf.exists() else b""
        scores, untold = as_engraved(book(text), engraved, text)  # as the pages show them
        printed = tuple((score, slice(None)) for score in scores)
        return Truth(printed, hides_bar_lines(text), untold)
    parts, whole = [], False
    for entry in json.loads(manifest.read_text(encoding="utf-8")):
        if not isinstance(entry, dict) or "ly" not in entry:
            raise ValueError(f"{manifest.name}: each score listed must name its 'ly' file")
        text = (piece / entry["ly"]).read_text(encoding="utf-8")
        first, last = entry.get("bars", (1, None))
        parts.append((parse_score(text, entry["ly"]), slice(first - 1, last)))
        whole = whole or hides_bar_lines(text)
    if not parts:
        raise ValueError(f"{manifest.name}: no scores listed")
    return Truth(tuple(parts), whole)


def matched(truth: list[Counter], read: list[Counter]) -> tuple[int, int]:
    """How many of the true notes are found with the bars best lined up, and how many exist."""
    best = [0] * (len(read) + 1)
    for expected in truth:
        row = [0]
        for index, got in enumerate(read):
            paired = best[index] + sum((expected & got).values())
            row.append(max(paired, best[index + 1], row[index]))
        best = row
    return best[-1], sum(sum(bar.values()) for bar in truth)


def lined_up(truth: list[Counter], read: list[Counter]) -> dict[int, int]:
    """Which read bar each true bar is paired with when the bars are best lined up.

    The pairing is the one :func:`matched` counts: a true bar missed, or a bar read twice,
    is paired with nothing. Keys and values count bars from 0.
    """
    table = [[0] * (len(read) + 1)]
    for expected in truth:
        best, row = table[-1], [0]
        for index, got in enumerate(read):
            paired = best[index] + sum((expected & got).values())
            row.append(max(paired, best[index + 1], row[index]))
        table.append(row)
    pairs, true_index, read_index = {}, len(truth), len(read)
    while true_index and read_index:
        if table[true_index][read_index] == table[true_index - 1][read_index - 1] + sum(
            (truth[true_index - 1] & read[read_index - 1]).values()
        ):
            pairs[true_index - 1] = read_index - 1
            true_index, read_index = true_index - 1, read_index - 1
        elif table[true_index][read_index] == table[true_index - 1][read_index]:
            true_index -= 1
        else:
            read_index -= 1
    return pairs


MISS_KINDS = ("note", "place", *MARK_KINDS)
"""What :func:`misses` can list: notes by pitch and length, then each kind of mark."""


@dataclass(frozen=True)
class Miss:
    """One thing a reading lacks or adds, in one bar.

    Attributes:
        piece: The piece's name.
        kind: One of :data:`MISS_KINDS`.
        bar: The true bar, counted from 1; 0 for a read bar paired with no true bar.
        what: ``missed`` (written, not read) or ``invented`` (read, not written).
        mark: What it is: a mark's name, or for a note its MIDI pitch and length as ``60:1/4``.
        count: How many times.
    """

    piece: str
    kind: str
    bar: int
    what: str
    mark: str
    count: int


def misses(truth: Truth, read: Read, piece: str, kinds: Sequence[str] = MISS_KINDS) -> list[Miss]:
    """Everything of these kinds that the reading missed or invented, bar by bar."""
    true_notes = as_whole(truth.bars(lambda score: notes(score, False)), truth.one_bar(read))
    read_notes = as_whole(read.bars(lambda score: notes(score, False)), truth.one_bar(read))
    pairs = lined_up(true_notes, read_notes)
    found: list[Miss] = []
    for kind in filter(truth.tells, kinds):
        if kind in ("note", "place"):
            placed = kind == "place"
            want_bars = as_whole(
                truth.bars(lambda score, placed=placed: notes(score, True, placed=placed)),
                truth.one_bar(read),
            )
            got_bars = as_whole(
                read.bars(lambda score, placed=placed: notes(score, True, placed=placed)),
                truth.one_bar(read),
            )
        else:
            whole = truth.one_bar(read)
            want_bars = as_whole(truth.bars(lambda score, k=kind: marks(score, k)), whole)
            got_bars = as_whole(read.bars(lambda score, k=kind: marks(score, k)), whole)
        for index, want in enumerate(want_bars):
            got = got_bars[pairs[index]] if index in pairs else Counter()
            for mark, count in sorted((want - got).items(), key=lambda item: _label(item[0])):
                found.append(Miss(piece, kind, index + 1, "missed", _label(mark), count))
            for mark, count in sorted((got - want).items(), key=lambda item: _label(item[0])):
                found.append(Miss(piece, kind, index + 1, "invented", _label(mark), count))
        used = set(pairs.values())
        for read_index, got in enumerate(got_bars):
            if read_index in used:
                continue
            for mark, count in sorted(got.items(), key=lambda item: _label(item[0])):
                found.append(Miss(piece, kind, 0, "invented", _label(mark), count))
    return found


def _label(mark: object) -> str:
    """A mark or a note as text: a note's MIDI pitch and length as ``60:1/4``."""
    if isinstance(mark, tuple):
        return ":".join(str(part) for part in mark)
    return str(mark)


@dataclass(frozen=True)
class BarScore:
    """How much correcting a reading needs, counted by the bar.

    Attributes:
        bars: How many bars the truth has.
        right_notes: Bars whose notes, with their lengths, are all read and none invented.
        right: Bars right in their notes and in every kind of mark.
        edits: Things to add, remove or change to make the reading the truth.
    """

    bars: int
    right_notes: int
    right: int
    edits: int


def _edits(
    truth: Truth, read: Read, of: Callable[[Score], list[Counter]], pairs: dict[int, int]
) -> tuple[list[int], int]:
    """For each true bar the edits of one kind, and the edits of read bars with no pair."""
    want_bars = as_whole(truth.bars(of), truth.one_bar(read))
    got_bars = as_whole(read.bars(of), truth.one_bar(read))
    per_bar = []
    for index, want in enumerate(want_bars):
        got = got_bars[pairs[index]] if index in pairs else Counter()
        missed = sum((want - got).values())
        invented = sum((got - want).values())
        per_bar.append(max(missed, invented))
    used = set(pairs.values())
    unpaired = sum(sum(got.values()) for index, got in enumerate(got_bars) if index not in used)
    return per_bar, unpaired


def bars_scored(truth: Truth, read: Read) -> BarScore:
    """The reading's bars against the truth's, lined up as :func:`lined_up` pairs them."""
    pairs = lined_up(
        as_whole(truth.bars(lambda score: notes(score, False)), truth.one_bar(read)),
        as_whole(read.bars(lambda score: notes(score, False)), truth.one_bar(read)),
    )
    note_edits, extra_edits = _edits(truth, read, lambda score: notes(score, True), pairs)
    kind_edits = [
        _edits(truth, read, lambda score, kind=kind: marks(score, kind), pairs)
        for kind in filter(truth.tells, MARK_KINDS)
    ]
    bars = len(note_edits)
    paired = set(pairs)
    right_notes = sum(1 for index in range(bars) if index in paired and note_edits[index] == 0)
    right = sum(
        1
        for index in range(bars)
        if index in paired
        and note_edits[index] == 0
        and all(per_bar[index] == 0 for per_bar, _unpaired in kind_edits)
    )
    edits = sum(note_edits) + extra_edits
    for per_bar, unpaired in kind_edits:
        edits += sum(per_bar) + unpaired
    return BarScore(bars, right_notes, right, edits)


def listed(set_name: str, kind: str) -> list[str]:
    """The names of the pieces of one set and kind, as the benchmark's definition lists them.

    Raises:
        ValueError: If the definition names a piece twice, in one set or in both: a piece of
            the test set that is worked on in the train set would make the test worthless.
    """
    data = json.loads(BENCHMARK_FILE.read_text(encoding="utf-8"))
    every = [name for each in SETS for names in data[each].values() for name in names]
    if not all(isinstance(name, str) and name for name in every) or len(set(every)) != len(every):
        raise ValueError("the benchmark must list distinct nonempty piece names")
    return sorted(data[set_name][kind])


def pieces(
    folder: Path, set_name: str, kind: str = "pdf", selected: list[str] | None = None
) -> list[Path]:
    """The folders of the pieces asked for, of one set and kind of the benchmark.

    Raises:
        ValueError: If the folder of that set and kind does not hold just the pieces listed,
            or a piece asked for is not among them.
    """
    names = listed(set_name, kind)
    home = folder / set_name / kind
    actual = {path.name for path in home.iterdir() if path.is_dir()} if home.is_dir() else set()
    if set(names) != actual:
        missing, unlisted = sorted(set(names) - actual), sorted(actual - set(names))
        closed = set_name == CLOSED  # not a name of it is told
        told = (len(missing), len(unlisted)) if closed else (missing, unlisted)
        raise ValueError(
            f"{home} does not match the benchmark: missing {told[0]}, unlisted {told[1]}"
        )
    if selected:
        unknown = set(selected) - set(names)
        if unknown:
            raise ValueError(f"pieces not in the {set_name} set's {kind}: {sorted(unknown)}")
        names = [name for name in names if name in selected]
    return [home / name for name in names]


def shown_names(set_name: str, kind: str) -> dict[str, str]:
    """What each piece of a set and kind is called in what is printed and written.

    Its own name in the train set; in the closed set a number, the same at every run.
    """
    names = listed(set_name, kind)
    if set_name != CLOSED:
        return {name: name for name in names}
    return {name: f"{CLOSED} {kind} {number:03}" for number, name in enumerate(names, 1)}


def corpus_pieces(folder: Path, selected: list[str] | None = None) -> list[Path]:
    """Every piece of a corpus folder, outside the benchmark: a library's reviewed pages.

    A piece is a folder holding its own ``.ly``, or the ``.truth.json`` that lists the scores
    its pages show; any other folder beside them is passed by.
    """
    names = sorted(
        path.name
        for path in folder.iterdir()
        if path.is_dir()
        and any((path / f"{path.name}{kind}").exists() for kind in (".ly", ".truth.json"))
    )
    if selected:
        unknown = set(selected) - set(names)
        if unknown:
            raise ValueError(f"pieces not in the corpus: {sorted(unknown)}")
        names = [name for name in names if name in selected]
    if not names:
        raise ValueError(f"no pieces in {folder}")
    return [folder / name for name in names]


class _Route:
    """How the importer read the last PDF: from its own signs, or as a picture, and why.

    A PDF made by LilyPond holds its music as signs; one that is read as a picture instead
    (``picture``) is a fault of the reader, not of the piece, so the tables list it.
    """

    def __init__(self, importer: Any) -> None:
        self.importer = importer
        self.route: str | None = None
        self.reason = ""
        self.left_out: LeftOut = None
        """What the last read was made without: a page, from 1, and the reader that broke down."""
        self._said: list[str] = []
        original = getattr(importer, "_from_signs", None)
        if original is not None:
            importer._from_signs = lambda path: self._traced(original, path)

    def _traced(self, original: Callable[[Path], Any], path: Path) -> Any:
        """Read with the importer's own method, noting what it said and whether it succeeded."""
        logger = logging.getLogger("euterpes.services.importing")
        handler = _Said(self._said)
        level = logger.level
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        self._said.clear()
        try:
            found = original(path)
        finally:
            logger.removeHandler(handler)
            logger.setLevel(level)
        self.route = "signs" if found is not None else "picture"
        self.reason = "" if found is not None else self._why_picture(path)
        return found

    def _why_picture(self, path: Path) -> str:
        """Why the signs were not used: what the importer said, else what the pages hold."""
        if self._said:
            return self._said[-1]
        symbols = getattr(self.importer, "_symbols", None)
        if symbols is None:
            return "read as pictures by request"
        try:
            pages = symbols.pages(path)
        except (OSError, RuntimeError, ValueError) as error:
            return f"the pages could not be opened for their signs: {error}"
        if not any(build.holds_music(page) for page in pages):
            return "the pages hold no signs of music (a scan)"
        return "a page holds a picture as well as signs of music"


class _Said(logging.Handler):
    """Keeps what the importer logged while it read one PDF."""

    def __init__(self, into: list[str]) -> None:
        super().__init__(logging.INFO)
        self._into = into

    def emit(self, record: logging.LogRecord) -> None:
        self._into.append(record.getMessage())


def _read_afresh(importer: Any, piece: Path, route: _Route | None = None) -> str:
    """The LilyPond text the importer makes of a piece's PDF, read by recognition."""
    print(f"reading {piece.name}...", file=sys.stderr, flush=True)
    pdf = piece / f"{piece.name}-a4.pdf"
    if not pdf.exists():
        pdf = piece / f"{piece.name}.pdf"
    if route is not None:
        route.route, route.reason, route.left_out = None, "", None
    imported = importer.read(pdf)
    told = getattr(imported, "left_out", None)  # an older program, measured here, has none
    if route is not None and told is not None:
        route.left_out = tuple(told)
    if route is not None and route.route is None:
        route.route, route.reason = "picture", route._why_picture(pdf)
    if imported.exact:
        raise ValueError("PDF contains an embedded score; recognition was bypassed")
    if not imported.texts:
        raise ValueError("import returned no score")
    first, *others = imported.texts  # the parts of a piece, each with a title of its own
    return "\n".join([str(first), *(f"\\bookpart {{\n{text}\n}}" for text in others)])


@dataclass(frozen=True)
class _Scored:
    """One piece scored: what the tables and the JSON file say of it."""

    name: str
    truth: Truth
    read: Read
    seconds: float | None
    notes: tuple[int, int, int, int, int]  # what _notes_scored returns
    marks: dict[str, tuple[int, int, int]]  # what _marks_scored returns
    bars: BarScore
    route: str | None = None
    """How the PDF was read: ``signs`` or ``picture``; None when the read was saved unlabelled."""
    reason: str = ""
    """Why a PDF was read as a picture."""
    left_out: LeftOut = None
    """What a page was read without, because a reader of its words or signs broke down: the
    page, from 1, and what. A read made so is a fault of the reader that no count would show.
    None where the program that made the read does not say."""


def _saved_route(read_file: Path, piece: Path) -> tuple[str | None, str]:
    """The route a saved read was made by: two lines in ``NAME.route.txt`` beside it."""
    file = read_file.parent / f"{piece.name}.route.txt"
    if not file.exists():
        return None, ""
    route, _, reason = file.read_text(encoding="utf-8").partition("\n")
    return route.strip() or None, reason.strip()


def _score_piece(
    piece: Path,
    importer: Any,
    cached: bool,
    save: bool,
    reads: Path | None,
    route: _Route | None = None,
) -> _Scored:
    """Read or load one piece, parse it, and score it against its truth.

    Raises ``ValueError`` where ``main`` prints an error and returns 1.
    """
    read_file = read_path(piece, reads)
    seconds: float | None = None
    truth = truth_of(piece)
    if cached:
        text = read_file.read_text(encoding="utf-8")
        seconds_file = read_file.parent / f"{piece.name}.seconds.txt"
        if seconds_file.exists():
            seconds = float(seconds_file.read_text(encoding="utf-8").strip())
        how, why = _saved_route(read_file, piece)
        left = _saved_left_out(read_file, piece)
    else:
        assert importer is not None
        started = time.perf_counter()
        text = _read_afresh(importer, piece, route)
        seconds = time.perf_counter() - started
        how, why, left = (route.route, route.reason, route.left_out) if route else (None, "", None)
        if save:  # for --cached, to score again without reading again
            read_file.write_text(text, encoding="utf-8")
            seconds_file = read_file.parent / f"{piece.name}.seconds.txt"
            seconds_file.write_text(f"{seconds:.1f}\n", encoding="utf-8")
            _keep_left_out(read_file, piece, left)
            if how:
                route_file = read_file.parent / f"{piece.name}.route.txt"
                route_file.write_text(f"{how}\n{why}\n", encoding="utf-8")
    read = parse_read(text)
    if not read.staves:
        raise ValueError("the recognised score contains no staves")
    truth, read = without_hidden_staves(truth, read)
    scored_notes = _notes_scored(truth, read)
    if not scored_notes[2]:
        raise ValueError("reference contains no measured notes")
    return _Scored(
        piece.name,
        truth,
        read,
        seconds,
        scored_notes,
        _marks_scored(truth, read),
        bars_scored(truth, read),
        how,
        why,
        left,
    )


def _saved_left_out(read_file: Path, piece: Path) -> LeftOut:
    """What a saved read was made without: a line each in ``NAME.left-out.txt`` beside it.

    An empty file: nothing. No file: the program that made the read did not say.
    """
    file = read_file.parent / f"{piece.name}.left-out.txt"
    if not file.exists():
        return None
    lines = (line.partition("\t") for line in file.read_text(encoding="utf-8").splitlines())
    return tuple((int(page), what) for page, _tab, what in lines if page.isdecimal())


def _keep_left_out(read_file: Path, piece: Path, left_out: LeftOut) -> None:
    """Save what a read was made without beside it, in place of what an older read said."""
    file = read_file.parent / f"{piece.name}.left-out.txt"
    if left_out is None:
        file.unlink(missing_ok=True)
    else:
        file.write_text("".join(f"{page}\t{what}\n" for page, what in left_out), encoding="utf-8")


def _piece_line(scored: _Scored) -> str:
    """The piece's line of the notes table: staves, the shares, and the seconds."""
    pitched, full, count, extra, placed = scored.notes
    staves = f"{scored.truth.staves}/{scored.read.staves}"
    shares = f"{pitched / count:>7.1%} {full / count:>8.1%} {placed / count:>8.1%}"
    read_notes = full + extra
    precision = f"{full / read_notes:>8.1%}" if read_notes else f"{'-':>8}"
    seconds = f"{scored.seconds:>8.1f}" if scored.seconds is not None else f"{'-':>8}"
    return f"{scored.name:32} {staves:>7} {count:>6} {shares} {precision} {extra:>6} {seconds}"


def _untold(truth: Truth) -> dict[str, int]:
    """Why a piece's beams are left out, and about how many: as many as today's rule draws."""
    if not truth.beams_untold:
        return {}
    return {truth.beams_untold: sum(bar.total() for bar in truth.bars(_beams_by_bar))}


def _beams_by_bar(score: Score) -> list[Counter]:
    return marks(score, "beam")


def _as_json(scored: _Scored) -> dict[str, Any]:
    """One piece's numbers for the JSON file."""
    pitched, full, count, extra, placed = scored.notes
    return {
        "name": scored.name,
        "staves": [scored.truth.staves, scored.read.staves],
        "notes": count,
        "pitch": pitched,
        "length": full,
        "placed": placed,
        "extra": extra,
        "seconds": scored.seconds,
        "route": scored.route,
        "route_reason": scored.reason,
        "left_out": None if scored.left_out is None else [list(one) for one in scored.left_out],
        "marks": {
            kind: [found, written, invented]
            for kind, (found, written, invented) in scored.marks.items()
        },
        "beams_untold": _untold(scored.truth),
        "bars": {
            "bars": scored.bars.bars,
            "right_notes": scored.bars.right_notes,
            "right": scored.bars.right,
            "edits": scored.bars.edits,
        },
    }


def _source(cached: bool, pictures: bool) -> str:
    """What the reads come from, for the first line of the output."""
    if cached:
        return "saved reads"
    return (
        "current PDF importer (pictures)"
        if pictures
        else "current PDF importer (signs of the file)"
    )


def _importer(cli_tools: Any, pictures: bool) -> Any:
    """The importer to read afresh: of the signs of a PDF too, or of pictures only."""
    return cli_tools.importer(signs=False) if pictures else cli_tools.importer()


def cleaning_up[**P](run: Callable[P, int]) -> Callable[P, int]:
    """Remove the temporary folders this process made while ``run`` ran, however it ends.

    Only its own: several runs go at once, each with folders that are not for another to delete.
    """

    @functools.wraps(run)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> int:
        made: list[str] = []
        original = tempfile.mkdtemp

        def recording(*a: Any, **k: Any) -> str:
            made.append(original(*a, **k))
            return made[-1]

        try:
            with mock.patch.object(tempfile, "mkdtemp", recording):
                return run(*args, **kwargs)
        finally:
            for path in made:
                shutil.rmtree(path, ignore_errors=True)

    return wrapped


@cleaning_up
def main(
    folder: Path,
    set_name: str = "train",
    cached: bool = False,
    selected: list[str] | None = None,
    save: bool = False,
    corpus: bool = False,
    misses_of: str | None = None,
    reads: Path | None = None,
    as_json: Path | None = None,
    pictures: bool = False,
    kind: str = "pdf",
) -> int:
    """Measure the reading of one set and kind, returning nonzero if any piece cannot be scored.

    With ``corpus``, the folder is not the benchmark but any folder of pieces, each a
    sub-folder holding ``NAME.ly`` and ``NAME.pdf`` (or ``NAME-a4.pdf``): a library's reviewed
    pages against their scans.
    """
    from euterpes import cli_tools
    from euterpes.services.importing import ImportFailedError

    try:
        _refuse_misses(misses_of, closed=set_name == CLOSED and not corpus)
        chosen, shown = _chosen(folder, set_name, kind, selected, corpus)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"accuracy: {error}", file=sys.stderr)
        return 1
    save = save or reads is not None
    if save and reads is not None:
        reads.mkdir(parents=True, exist_ok=True)
    importer = None if cached else _importer(cli_tools, pictures)
    route = None if importer is None else _Route(importer)
    totals = [0, 0, 0, 0, 0]
    scored_pieces: list[_Scored] = []
    found_marks: list[tuple[str, dict[str, tuple[int, int, int]]]] = []
    found_misses: list[Miss] = []
    source = _source(cached, pictures)
    what = f"corpus: {folder}" if corpus else f"set: {set_name}; kind: {kind}"
    print(f"{what}; source: {source}", flush=True)
    print(
        f"{'piece':32} {'staves':>7} {'notes':>6} {'pitch':>7} "
        f"{'+length':>8} {'+place':>8} {'precis.':>8} {'extra':>6} {'seconds':>8}"
    )
    for piece in chosen:
        name = shown.get(piece.name, piece.name)
        try:
            scored = replace(_score_piece(piece, importer, cached, save, reads, route), name=name)
        except (OSError, ValueError, ImportFailedError) as error:
            print(f"accuracy: {name}: {error}", file=sys.stderr)
            return 1
        scored_pieces.append(scored)
        totals = [
            totals[0] + scored.notes[0],
            totals[1] + scored.notes[1],
            totals[2] + scored.notes[2],
            totals[3] + scored.notes[3],
            totals[4] + scored.notes[4],
        ]
        found_marks.append((scored.name, scored.marks))
        if misses_of is not None:
            found_misses.extend(misses(scored.truth, scored.read, scored.name, _kinds(misses_of)))
        print(_piece_line(scored), flush=True)
    if totals[2]:
        _print_all(totals, scored_pieces, found_marks)
        if misses_of is not None:
            print()
            _print_misses(found_misses, bar_by_bar=len(chosen) == 1)
    if as_json is not None:
        where = (str(folder), None, None) if corpus else (None, set_name, kind)
        _write_json(as_json, source, where, scored_pieces, totals)
    return 0 if totals[2] else 1


def _print_all(
    totals: list[int],
    scored_pieces: list[_Scored],
    found_marks: list[tuple[str, dict[str, tuple[int, int, int]]]],
) -> None:
    """The line of the totals, and under it every table of the pieces scored."""
    read_notes = totals[1] + totals[3]
    precision = f", note precision {totals[1] / read_notes:.1%}" if read_notes else ""
    print(
        f"all: pitch recall {totals[0] / totals[2]:.1%}, "
        f"pitch and length recall {totals[1] / totals[2]:.1%}, "
        f"in place {totals[4] / totals[2]:.1%}, "
        f"unmatched read notes {totals[3]}"
        f"{precision}"
    )
    _print_seconds(scored_pieces)
    _print_marks(found_marks)
    _print_bars(scored_pieces)
    _print_routes(scored_pieces)
    _print_left_out(scored_pieces)


def _scored(truth: Truth, read: Read, of: Callable[[Score], list[Counter]]) -> tuple[int, int]:
    whole = truth.one_bar(read)
    return matched(as_whole(truth.bars(of), whole), as_whole(read.bars(of), whole))


def _notes_scored(truth: Truth, read: Read) -> tuple[int, int, int, int, int]:
    """The notes found by pitch, by pitch and length, and written; then the extra read.

    The extra notes read match none written.
    The last number is the notes found in place: pitch, length and time in the bar.
    """
    pitched, count = _scored(truth, read, lambda score: notes(score, False))
    full, _count = _scored(truth, read, lambda score: notes(score, True))
    found = sum(sum(bar.values()) for bar in read.bars(lambda score: notes(score, True)))
    placed, _count = _scored(truth, read, lambda score: notes(score, True, placed=True))
    return pitched, full, count, found - full, placed


def _marks_scored(truth: Truth, read: Read) -> dict[str, tuple[int, int, int]]:
    """By kind, the marks found, written, and read but matching none (invented)."""
    out = {}
    for kind in MARK_KINDS:
        got, written = _scored(truth, read, lambda score, kind=kind: marks(score, kind))
        read_count = sum(sum(bar.values()) for bar in read.bars(lambda s, k=kind: marks(s, k)))
        out[kind] = (got, written, read_count - got) if truth.tells(kind) else (0, 0, 0)
    return out


def _refuse_misses(misses_of: str | None, closed: bool) -> None:
    """Refuse a kind of miss that there is not, and any list of the misses of the closed set.

    Raises:
        ValueError: With the reason.
    """
    if misses_of not in (None, "all", *MISS_KINDS):
        raise ValueError(f"unknown kind for --misses: {misses_of}")
    if misses_of is not None and closed:
        raise ValueError("the test set is closed: only its totals are told")


def _chosen(
    folder: Path, set_name: str, kind: str, selected: list[str] | None, corpus: bool
) -> tuple[list[Path], dict[str, str]]:
    """The pieces to score and what each is called: a corpus folder's, or the benchmark's."""
    if corpus:
        return corpus_pieces(folder, selected), {}
    return pieces(folder, set_name, kind, selected), shown_names(set_name, kind)


def _kinds(misses_of: str) -> Sequence[str]:
    """The kinds ``--misses`` asks for: every kind, or the one named."""
    return MISS_KINDS if misses_of == "all" else (misses_of,)


def _print_seconds(scored_pieces: list[_Scored]) -> None:
    """The time the fresh readings took, after the ``all:`` line; nothing when none was timed."""
    timed = [scored for scored in scored_pieces if scored.seconds is not None]
    if not timed:
        return
    slowest = max(timed, key=lambda scored: scored.seconds)
    total = sum(scored.seconds for scored in timed)
    print(f"seconds: {total:.0f} in all, {slowest.seconds:.0f} for the slowest ({slowest.name})")


def _print_marks(found_marks: list[tuple[str, dict[str, tuple[int, int, int]]]]) -> None:
    """The marks found against those written, by piece and by kind, with the extra ones read.

    An extra mark matches nothing written: a fingering invented on a note is one. With the
    many kinds, the table is printed in blocks of eight: each begins again with its title.
    """
    for start in range(0, len(MARK_KINDS), 8):
        print()
        _print_marks_block(found_marks, MARK_KINDS[start : start + 8])


def _print_marks_block(
    found_marks: list[tuple[str, dict[str, tuple[int, int, int]]]], kinds: Sequence[str]
) -> None:
    """One block of the marks table: title, a row a piece, then the all row and precision."""
    print(f"marks found / written (+extra)\n{'piece':32}" + "".join(f"{k:>16}" for k in kinds))
    for name, by_kind in found_marks:
        cells = []
        for kind in kinds:
            found, written, extra = by_kind[kind]
            cells.append(f"{f'{found}/{written}+{extra}':>16}")
        print(f"{name:32}{''.join(cells)}")
    sums = {
        kind: (
            sum(row[kind][0] for _, row in found_marks),
            sum(row[kind][1] for _, row in found_marks),
            sum(row[kind][2] for _, row in found_marks),
        )
        for kind in kinds
    }
    print(
        f"{'all':32}"
        + "".join(
            f"{f'{f / n:.0%} of {n}+{e}' if n else f'-+{e}':>16}" for f, n, e in sums.values()
        )
    )
    print(
        f"{'precision':32}"
        + "".join(f"{f'{f / (f + e):.0%}' if f + e else '-':>16}" for f, _n, e in sums.values())
    )


def _print_routes(scored_pieces: list[_Scored]) -> None:
    """The pieces read as pictures, with why; nothing when every read was of the signs."""
    pictures = [scored for scored in scored_pieces if scored.route == "picture"]
    if not pictures:
        return
    print(f"\nread as pictures: {len(pictures)} of {len(scored_pieces)}")
    for scored in pictures:
        print(f"  {scored.name}: {scored.reason}")


def _print_left_out(scored_pieces: list[_Scored]) -> None:
    """The pieces a reader broke down on, with the page and what it was read without."""
    partly = [scored for scored in scored_pieces if scored.left_out]
    if not partly:
        return
    print(f"\nread without a part: {len(partly)} of {len(scored_pieces)}")
    for scored in partly:
        for page, what in scored.left_out or ():
            print(f"  {scored.name}, page {page}: {what}")


def _print_bars(scored_pieces: list[_Scored]) -> None:
    """The bars table: how many bars are wholly right, and the edits every hundred bars need."""
    print(
        f"\nbars\n{'piece':32} {'bars':>7} {'notes right':>12} {'all right':>11} {'edits/100':>10}"
    )
    bars = right_notes = right = edits = 0
    for scored in scored_pieces:
        print(_bars_line(scored.name, scored.bars))
        bars += scored.bars.bars
        right_notes += scored.bars.right_notes
        right += scored.bars.right
        edits += scored.bars.edits
    print(_bars_line("all", BarScore(bars, right_notes, right, edits)))


def _bars_line(name: str, counted: BarScore) -> str:
    """One row of the bars table: the shares of right bars and the edits per hundred."""
    return (
        f"{name:32} {counted.bars:>7} {counted.right_notes / counted.bars:>12.1%} "
        f"{counted.right / counted.bars:>11.1%} {100 * counted.edits / counted.bars:>10.1f}"
    )


def _print_misses(found: list[Miss], bar_by_bar: bool) -> None:
    """The misses: one line each when ``bar_by_bar``, else tables of the commonest."""
    if bar_by_bar:
        for miss in found:
            print(f"bar {miss.bar} {miss.kind} {miss.what} {miss.mark} x{miss.count}")
        return
    order = {kind: index for index, kind in enumerate(MISS_KINDS)}
    missed: Counter = Counter()
    invented: Counter = Counter()
    by_piece: Counter = Counter()
    for miss in found:
        table = missed if miss.what == "missed" else invented
        table[miss.kind, miss.mark] += miss.count
        by_piece[miss.kind, miss.piece, miss.what] += miss.count
    for title, table in (("MISSED", missed), ("INVENTED", invented), ("BY PIECE", by_piece)):
        print(title)
        for key, total in sorted(table.items(), key=lambda item: (order[item[0][0]], -item[1])):
            if total >= 3:
                print("  " + " ".join(key), total)


def _write_json(
    as_json: Path,
    source: str,
    where: tuple[str | None, str | None, str | None],
    scored_pieces: list[_Scored],
    totals: list[int],
) -> None:
    """Every number of the run, as JSON: the pieces in order, then the totals.

    ``where`` is the corpus folder, or else the set and the kind that were read.
    """
    document = {
        "source": source,
        "corpus": where[0],
        "set": where[1],
        "kind": where[2],
        "pieces": [_as_json(scored) for scored in scored_pieces],
        "all": {
            "notes": totals[2],
            "pitch": totals[0],
            "length": totals[1],
            "placed": totals[4],
            "extra": totals[3],
            "bars": _bars_sums(scored_pieces),
        },
    }
    as_json.parent.mkdir(parents=True, exist_ok=True)
    as_json.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _bars_sums(scored_pieces: list[_Scored]) -> dict[str, int]:
    """The bars measures summed over the pieces, for the JSON file's ``all``."""
    return {
        "bars": sum(scored.bars.bars for scored in scored_pieces),
        "right_notes": sum(scored.bars.right_notes for scored in scored_pieces),
        "right": sum(scored.bars.right for scored in scored_pieces),
        "edits": sum(scored.bars.edits for scored in scored_pieces),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "folder",
        type=Path,
        nargs="?",
        default=BENCHMARK,
        help="the folder of the benchmark, SET/KIND/NAME (default: scratch/benchmark)",
    )
    parser.add_argument("--set", choices=SETS, default="train", dest="set_name")
    parser.add_argument("--kind", choices=KINDS, default="pdf")
    parser.add_argument("--cached", action="store_true", help="score saved .read.ly files instead")
    parser.add_argument("--piece", action="append", help="limit to a piece of the set and kind")
    parser.add_argument("--save", action="store_true", help="keep each read as NAME.read.ly")
    parser.add_argument(
        "--corpus",
        action="store_true",
        help="the folder holds any pieces, each NAME/NAME.ly with NAME.pdf, not the benchmark",
    )
    parser.add_argument(
        "--misses",
        nargs="?",
        const="all",
        metavar="KIND",
        help="also list what was missed or invented: every kind, or one (note, articulation, ...)",
    )
    parser.add_argument(
        "--reads",
        type=Path,
        metavar="FOLDER",
        help="keep each read in this folder (and with --cached, score the reads kept there)",
    )
    parser.add_argument(
        "--json", type=Path, metavar="FILE", help="also write the results to this file"
    )
    parser.add_argument(
        "--pictures",
        action="store_true",
        help="read every PDF as a picture, as a scan must be read",
    )
    args = parser.parse_args()
    sys.exit(
        main(
            args.folder,
            args.set_name,
            args.cached,
            args.piece,
            args.save,
            args.corpus,
            args.misses,
            args.reads,
            args.json,
            args.pictures,
            args.kind,
        )
    )

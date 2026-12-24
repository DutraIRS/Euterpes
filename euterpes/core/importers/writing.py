r"""Writing a score model as LilyPond text.

Importers build a score model; this writes it out, so an imported piece becomes plain LilyPond
that the user can read and edit like anything typed by hand. Pitches are written in Dutch note
names inside ``\fixed c'`` (a name without marks is in the octave of middle C), one bar per
line with a bar check at its end. Slurs, hairpins, the sustain pedal, words at notes and lyrics
are written too, so what an importer reads is all kept.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import groupby, pairwise

from euterpes.core.bars import folded, is_continuation
from euterpes.core.duration import Duration
from euterpes.core.engraving.dynamic_lines import DYNAMIC_LINE
from euterpes.core.general_midi import NAMES
from euterpes.core.importers.crossing import gathered
from euterpes.core.importers.margins import paper_settings
from euterpes.core.importers.notate import silences
from euterpes.core.importers.sides import AsPrinted, as_printed, numbers_of, side_commands
from euterpes.core.importers.slurs import with_ended_slurs, with_sung_slurs, with_told_graces
from euterpes.core.lilypond import bar_number_look, key_room, lyric_look
from euterpes.core.lilypond.arpeggios import settings as arpeggio_settings
from euterpes.core.lilypond.document import SCORE_TITLES
from euterpes.core.lilypond.extensions import BARS, PLACES, block_text
from euterpes.core.lilypond.header_fields import field_words
from euterpes.core.lilypond.mark_reader import DYNAMICS, OPEN_TIES
from euterpes.core.lilypond.words import (
    CLEF_WORDS,
    PEDAL_FORMS_OF,
    as_duration,
    duration_text,
    key_text,
    pitch_text,
)
from euterpes.core.lyrics import line_text, singable
from euterpes.core.model import (
    Barline,
    BeamMark,
    Event,
    EventKind,
    GroupKind,
    OverBar,
    Paragraph,
    Score,
    Staff,
    StaffGroup,
    Syllable,
    SystemPlace,
    TempoMark,
    TextMark,
    Tuplet,
    Voice,
)
from euterpes.core.pitch import Pitch, instrument_pitch
from euterpes.core.repeats import Repeat, from_signs, repeat_signs

FIXED_OCTAVE = 4
"""The octave of a note name without marks inside ``\\fixed c'``."""

CLEF_NAMES = CLEF_WORDS
_BARS = {
    Barline.DOUBLE: "||",
    Barline.FINAL: "|.",
    Barline.REPEAT_START: ".|:",
    Barline.REPEAT_END: ":|.",
    Barline.REPEAT_END_START: ":|.|:",
    Barline.REPEAT_END_START_THICK: ":..:",
    Barline.INVISIBLE: "",
}
_ARTICULATIONS = {
    "staccato": "-.",
    "accent": "->",
    "tenuto": "--",
    "marcato": "-^",
    "staccatissimo": "-!",
    "portato": "-_",
    **{name: f"\\{command}" for command, name in OPEN_TIES.items()},
}


def write_pitch(pitch: Pitch) -> str:
    r"""A pitch with its octave marks inside ``\fixed c'``: ``c'`` is C5, ``c,`` C3."""
    return pitch_text(pitch, pitch.octave - FIXED_OCTAVE)


write_duration = duration_text
write_key = key_text


def write_score(score: Score) -> str:
    """The whole score as a LilyPond file."""
    return write_book((score,))


def write_book(scores: Sequence[Score]) -> str:
    r"""Several scores as one LilyPond file, printed one after another as a book is.

    The file's settings, the staff size, the sheet and the header, are the first score's;
    each score's paragraphs stand before and after its ``\score``. LilyPond prints the piece and
    the catalogue number of the file's header over every score of it, so each has its own.
    """
    first = scores[0]
    lines = ['\\version "2.26.0"', ""]
    places = [place for score in scores for place in score.system_places]
    commands = [BARS] * any(place.bar_edges for place in places)
    commands += [PLACES] * any(place.columns for place in places)
    if commands:
        lines += [block_text(commands).rstrip("\n"), ""]
    if first.staff_size is not None:
        lines += [f"#(set-global-staff-size {first.staff_size:g})", ""]
    paper = _paper_lines(first)
    if paper:
        lines += ["\\paper {", *paper, "}", ""]
    own = SCORE_TITLES if len(scores) > 1 else ()
    fields = [(name, value) for name, value in first.header if value and ":" not in name]
    lines += _header(first, [field for field in fields if field[0] not in own])
    for score in scores:
        if score.opens_page and score is not first:
            lines += ["\\pageBreak", ""]
        lines += _score_lines(score, first, own)
    return "\n".join(lines)


def _header(score: Score, fields: Sequence[tuple[str, str]]) -> list[str]:
    if not fields:
        return []
    looks = {name: score.header_look(name) for name, _ in fields}
    lines = [f"  {name} = {field_words(name, value, looks[name])}" for name, value in fields]
    return ["\\header {", *lines, "}", ""]


def _score_lines(score: Score, first: Score, own: Collection[str] = ()) -> list[str]:
    r"""A score's ``\score`` block, with its paragraphs before and after it.

    ``own`` are the fields of its header that stand in the block.
    A score indented other than the file's first is given its indents in its ``\layout``,
    where LilyPond takes a score's own.
    """
    lines: list[str] = []
    for paragraph in score.paragraphs:
        if paragraph.before:
            lines += [_paragraph_text(paragraph), ""]
    score = folded(score)[0]
    whole, guests = gathered(score)
    begun = _line_marks(whole)
    moves = _Moves(guests, as_printed(score, whole), begun, arpeggio_settings(whole))
    score = whole
    lines.append("\\score {")
    lines.append("  <<")
    for block in _staff_blocks(score, moves):
        lines.extend("    " + line for line in block)
    lines.append("  >>")
    fields = [(name, value) for name, value in score.header if name in own and value]
    lines += [f"  {line}" for line in _header(score, fields) if line]
    hidden = [
        setting
        for shown, setting in (
            (score.bar_numbers, "\\omit BarNumber"),
            (score.bar_lines, "\\hide BarLine"),
            (score.time_signatures, "\\omit TimeSignature"),
        )
        if not shown
    ]
    if score.bar_numbers:
        hidden += bar_number_look.settings(score.bar_number_look)
    hidden += key_room.settings(score.key_room)
    settings = _own_indents(score, first)
    if hidden:
        settings.append(f"\\context {{ \\Score {' '.join(hidden)} }}")
    sung = lyric_look.settings(score.lyric_look)
    if sung:
        settings.append(f"\\context {{ \\Lyrics {' '.join(sung)} }}")
    layout = f"\\layout {{ {' '.join(settings)} }}" if settings else "\\layout { }"
    lines += [f"  {layout}", "  \\midi { }", "}", ""]
    for paragraph in score.paragraphs:
        if not paragraph.before:
            lines += [_paragraph_text(paragraph), ""]
    return lines


def _own_indents(score: Score, first: Score) -> list[str]:
    r"""The indents of a score that differ from the file's, which are the first score's."""
    if score is first or score.indents_mm == first.indents_mm:
        return []
    return [
        f"{name} = {mm:g}\\mm"
        for name, mm in zip(("indent", "short-indent"), score.indents_mm, strict=True)
        if mm is not None
    ]


def _paper_lines(score: Score) -> list[str]:
    r"""The settings of the ``\paper`` block: the sheet, its margins, the indents it sets."""
    settings = []
    if score.paper_mm:
        width, height = score.paper_mm
        settings += [f"paper-width = {width:g}\\mm", f"paper-height = {height:g}\\mm"]
    settings += paper_settings(score)
    if score.margins_mm:
        top, bottom, left, right, two_sided = score.margins_mm
        settings += [f"top-margin = {top:g}\\mm", f"bottom-margin = {bottom:g}\\mm"]
        if two_sided:
            settings += ["two-sided = ##t", f"inner-margin = {left:g}\\mm"]
            settings.append(f"outer-margin = {right:g}\\mm")
        else:
            settings += [f"left-margin = {left:g}\\mm", f"right-margin = {right:g}\\mm"]
    first, later = score.indents_mm
    if first is not None:
        settings.append(f"indent = {first:g}\\mm")
    if later is not None:
        settings.append(f"short-indent = {later:g}\\mm")
    settings += [
        f"{name} = #{spaces:g}"
        for name, spaces in (
            ("top-markup-spacing.basic-distance", score.title_top),
            ("top-markup-spacing.padding", score.title_padding),
            ("markup-markup-spacing.padding", score.paragraph_padding),
        )
        if spaces is not None
    ]
    return [f"  {setting}" for setting in settings]


def _line_marks(score: Score) -> dict[tuple[int, int], list[tuple[Fraction, int, str]]]:
    r"""The breaks, and where each line stands, by the voice that says them.

    That is the first voice with nothing sounding over the place, as nothing is written inside a
    note. In music without ties, notes may ring on over the bar line that ends a line.
    """
    pages = set(score.page_breaks)
    marks = [(at, 5, "\\pageBreak" if at in pages else "\\break") for at in score.breaks]
    marks += [mark for place in score.system_places for mark in _system_place(place)]
    voices = [
        ((staff.number, index), voice)
        for staff in score.staves
        for index, voice in enumerate(voice for voice in staff.voices if voice.events)
    ]
    found: dict[tuple[int, int], list[tuple[Fraction, int, str]]] = {}
    for mark in marks:
        free = (key for key, voice in voices if not _sounds_over(voice, mark[0]))
        found.setdefault(next(free, (0, 0)), []).append(mark)
    return found


def _sounds_over(voice: Voice, at: Fraction) -> bool:
    """Whether a note or a rest of a voice begins before a place and ends after it."""
    return any(event.onset < at < event.end for event in voice.events)


def _fixed_breaks(score: Score) -> list[tuple[Fraction, int, str]]:
    r"""``\autoBreaksOff`` where lines and pages break only by hand, and where it ends."""
    end = score.bars[-1].end if score.bars else Fraction(0)
    lines, pages = set(score.fixed_lines), set(score.fixed_pages)
    found = []
    for what, stretches in (("", lines & pages), ("Line", lines - pages), ("Page", pages - lines)):
        for start, until in stretches:
            found.append((start, 5, f"\\auto{what}BreaksOff"))
            if until < end:
                found.append((until, 5, f"\\auto{what}BreaksOn"))
    return found


def _system_place(place: SystemPlace) -> list[tuple[Fraction, int, str]]:
    r"""Where a line stands, as ``line-break-system-details`` and ``\euterpes-bars`` say it."""
    details = []
    if place.y_offset is not None:
        details.append(f"(Y-offset . {place.y_offset:g})")
    if place.distances:
        details.append(
            "(alignment-distances . (" + " ".join(f"{d:g}" for d in place.distances) + "))"
        )
    marks = []
    if details:
        setting = "\\once \\override Score.NonMusicalPaperColumn.line-break-system-details = #'("
        marks.append((place.position, 6, setting + " ".join(details) + ")"))
    if place.bar_edges:
        edges = " ".join(f"{edge:g}" for edge in place.bar_edges)
        marks.append((place.position, 7, f'\\{BARS} "{edges}"'))
    if place.columns:
        bars = " | ".join(" ".join(f"{x:g}" for x in bar) for bar in place.columns)
        marks.append((place.position, 8, f'\\{PLACES} "{bars}"'))
    return marks


def _paragraph_text(paragraph: Paragraph) -> str:
    r"""A paragraph as a ``\markup`` outside the music: a column of its lines, or one text.

    A justified one is written word by word, as ``\justify`` fills its lines from words.
    """
    rows = [row.strip() for row in paragraph.text.split("\n") if row.strip()]
    if len(rows) > 1:
        style = "".join(
            f"{command} "
            for command, on in (("\\bold", paragraph.bold), ("\\italic", paragraph.italic))
            if on
        )
        column = f"{style}\\column {{ {' '.join(f'"{_escape(row)}"' for row in rows)} }}"
        if paragraph.indent:
            return f"\\markup \\line {{ \\hspace #{paragraph.indent:g} {column} }}"
        return f"\\markup {column}"
    text = rows[0] if rows else ""
    if paragraph.justified:
        return "\\markup \\justify { " + " ".join(f'"{_escape(w)}"' for w in text.split()) + " }"
    styled = f'"{_escape(text)}"'
    if paragraph.bold:
        styled = f"\\bold {styled}"
    if paragraph.italic:
        styled = f"\\italic {styled}"
    if paragraph.size:
        styled = f"\\fontsize #{paragraph.size:g} {styled}"
    if paragraph.centred:
        return f"\\markup \\fill-line {{ {styled} }}"
    if paragraph.side == "right":
        return f"\\markup \\fill-line {{ \\null {styled} }}"
    if paragraph.indent:
        return f"\\markup \\line {{ \\hspace #{paragraph.indent:g} {styled} }}"
    return f"\\markup {{ {styled} }}"


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


@dataclass(frozen=True, slots=True)
class _Moves:
    """What the voices of a score do besides their notes.

    Attributes:
        guests: The staff each note is set on that is not its voice's own, by the note's id.
        turned: Which way the page turns the stems and the rests, where that has to be said.
        lines: What begins the lines, by the voice that says it: its staff and its place there.
        arpeggios: What is said of the arpeggios before one unlike those before it, by the
            note's id.
    """

    guests: Mapping[int, int]
    turned: AsPrinted
    lines: Mapping[tuple[int, int], Sequence[tuple[Fraction, int, str]]]
    arpeggios: Mapping[int, str]


def _staff_blocks(score: Score, moves: _Moves) -> Iterator[list[str]]:
    """The text of every staff, groups wrapped in a piano staff or a staff group."""
    groups = sorted(score.groups, key=lambda group: -len(group.staves))
    yield from _blocks_of(score, [staff.number for staff in score.staves], groups, moves)


def _blocks_of(
    score: Score, staves: Sequence[int], groups: Sequence[StaffGroup], moves: _Moves
) -> Iterator[list[str]]:
    """The text of some staves, with the groups among them, the wider ones first."""
    done: set[int] = set()
    for number in staves:
        if number in done:
            continue
        group = next((each for each in groups if number in each.staves), None)
        if group is None:
            yield _staff_text(score, score.staves[number], moves)
            continue
        done.update(group.staves)
        inner = [each for each in groups if each is not group and {*each.staves} < {*group.staves}]
        named = score.staves[group.staves[0]]
        braced = group.kind is GroupKind.BRACE
        two = any(score.staves[n].instrument for n in group.staves if n != named.number)
        settings = _names_of(named) if braced and not two else []
        if settings:
            unnamed = replace(named, instrument="", short_instrument="")
            rest = score.staves[named.number + 1 :]
            score = replace(score, staves=(*score.staves[: named.number], unnamed, *rest))
        sung = any(event.lyrics for n in group.staves for event in _events_of(score.staves[n]))
        kind = "PianoStaff" if braced else "ChoirStaff" if sung else "StaffGroup"
        block = [f"\\new {kind}{_with(settings)} <<"]
        for lines in _blocks_of(score, group.staves, inner, moves):
            block.extend("  " + line for line in lines)
        block.append(">>")
        yield block


def _events_of(staff: Staff) -> Iterator[Event]:
    return (event for voice in staff.voices for event in voice.events)


def _names_of(staff: Staff) -> list[str]:
    """What a staff is called before its first line and before the others, as settings."""
    names = ("instrumentName", staff.instrument), ("shortInstrumentName", staff.short_instrument)
    return [f'{name} = "{_escape(said)}"' for name, said in names if said]


def _with(settings: Sequence[str]) -> str:
    return f" \\with {{ {' '.join(settings)} }}" if settings else ""


def _staff_name(score: Score, staff: int, guests: Mapping[int, int]) -> str:
    r"""A staff's name; one that ``\change Staff`` has to call is given one."""
    return score.staves[staff].name or (f"staff{staff + 1}" if guests else "")


def _staff_text(score: Score, staff: Staff, moves: _Moves) -> list[str]:
    sung = [replace(voice, events=tuple(with_sung_slurs(voice.events))) for voice in staff.voices]
    staff = replace(staff, voices=tuple(sung))
    voices = [voice for voice in staff.voices if voice.events] or [Voice(0, ())]
    name = _staff_name(score, staff.number, moves.guests)
    name = f' = "{_escape(name)}"' if name else ""
    settings = _names_of(staff)
    if staff.program is not None:
        settings.append(f'midiInstrument = "{NAMES[staff.program]}"')
    name += _with(settings)
    first = staff.number == 0
    kind = "RhythmicStaff" if staff.rhythm else "Staff"
    if len(voices) == 1:
        writer = _VoiceWriter(score, staff, voices[0], True, first, moves)
        writer.add_marks(moves.lines.get((staff.number, 0), ()))
        body = writer.lines()
        added = [f"\\addlyrics {{ {line} }}" for line in _lyric_lines(voices[0])]
        return [f"\\new {kind}{name} \\fixed c' {{", *("  " + line for line in body), "}", *added]
    lines = [f"\\new {kind}{name} \\fixed c' <<"]
    lyrics = _lyrics_of_voices(staff.number + 1, voices)
    sides = [side_commands(score, numbers) for numbers in numbers_of(score, voices)]
    for index, voice in enumerate(voices):
        writer = _VoiceWriter(score, staff, voice, index == 0, first and index == 0, moves)
        command = "".join(f" {name}" for at, name in sides[index] if at == 0)
        writer.add_marks((at, 5, name) for at, name in sides[index] if at > 0)
        writer.add_marks(moves.lines.get((staff.number, index), ()))
        voice_name = f"staff{staff.number + 1}voice{index + 1}"
        named = f' = "{voice_name}"' if any(f'"{voice_name}"' in line for line in lyrics) else ""
        lines.append(f"  \\new Voice{named} {{{command}")
        lines.extend("    " + line for line in writer.lines())
        lines.append("  }")
    lines.append(">>")
    return lines + lyrics


def _spacers_only(voice: Voice) -> bool:
    """Whether a voice holds only spacer rests: marks for the staff, as pianists' dynamics."""
    return all(event.kind is EventKind.SKIP for event in voice.events)


def _beams_held(events: Sequence[Event]) -> tuple[list[Event], frozenset[int]]:
    r"""The beams by hand under ``\autoBeamOff``, each of which LilyPond holds one syllable over.

    The events, those beams marked as :attr:`Event.melisma` has them, and the ids of the first
    notes of the others: a beam that has a syllable under a later note is written with
    ``\autoBeamOn`` before it, which lets every note sing.
    """
    off = any(event.beam is BeamMark.OFF for event in events)
    marked = list(events)
    singing: set[int] = set()
    start = 0
    for number, event in enumerate(events):
        if event.grace:
            continue
        if event.beam in (BeamMark.OFF, BeamMark.AUTO):
            off = event.beam is BeamMark.OFF
        elif event.beam is BeamMark.START:
            start = number
        elif event.beam is BeamMark.END and off:
            if any(each.lyrics for each in events[start + 1 : number + 1]):
                singing.add(events[start].id)
                off = False
            else:
                marked[start] = replace(events[start], melisma=1)
                marked[number] = replace(event, melisma=-1)
    return marked, frozenset(singing)


def _lyric_lines(voice: Voice) -> list[str]:
    """Each verse sung on a voice, written out on the notes that take a syllable."""
    notes = singable(_beams_held(voice.events)[0])
    return [_verse_line(notes, verse) for _number, verse in sorted(_verses(voice).items())]


def _verses(voice: Voice) -> dict[int, dict[Fraction, Syllable]]:
    """The syllables sung on a voice: verse by verse, each at its time."""
    verses: dict[int, dict[Fraction, Syllable]] = {}
    for event in voice.events:
        for syllable in event.lyrics:
            verses.setdefault(syllable.verse, {})[event.onset] = syllable
    return verses


def _verse_line(notes: Sequence[Event], verse: Mapping[Fraction, Syllable]) -> str:
    return line_text([verse.get(note.onset) for note in notes])


def _lyrics_of_voices(staff: int, voices: Sequence[Voice]) -> list[str]:
    r"""The lines of lyrics under a staff of several voices, each following the voice that sings it.

    A verse that passes from one voice to another is one line on the page. It is written for the
    voice that has a note at every syllable; when none has, its parts share a ``Lyrics`` context,
    where a note without a syllable is a ``\skip`` (a ``_`` there leaves LilyPond no room for the
    syllable of the other voice). Voices that sing their own words at one time have a line each.
    """
    notes = [singable(_beams_held(voice.events)[0]) for voice in voices]
    sung = [_verses(voice) for voice in voices]
    lines: list[str] = []
    for verse in sorted({verse for each in sung for verse in each}):
        parts = {index: each[verse] for index, each in enumerate(sung) if verse in each}
        whole = {time: syllable for part in parts.values() for time, syllable in part.items()}
        shared = len(parts) > 1 and len(whole) == sum(map(len, parts.values()))
        if shared:
            for index in parts:
                if whole.keys() <= {note.onset for note in notes[index]}:
                    parts, shared = {index: whole}, False
                    break
        made = "\\new Lyrics"
        for index, part in parts.items():
            text = _verse_line(notes[index], part)
            named = ""
            if shared:
                text = re.sub(r"(?<!\S)_(?!\S)", r"\\skip 1", text)
                named = f' = "staff{staff}verse{verse + 1}"'
            lines.append(f'{made}{named} \\lyricsto "staff{staff}voice{index + 1}" {{ {text} }}')
            made = "\\context Lyrics" if shared else made
    return lines


class _VoiceWriter:
    """Writes one voice, bar by bar, with the staff's changes and the score's marks in place."""

    def __init__(
        self,
        score: Score,
        staff: Staff,
        voice: Voice,
        directives: bool,
        global_marks: bool,
        moves: _Moves,
    ) -> None:
        self.score = score
        self.staff = staff
        self.voice = voice
        self.directives = directives
        self.global_marks = global_marks
        self.moves = moves
        self._stands = staff.number
        self._long = frozenset(e.onset for e in self.score.events() if e.bars > 1)
        self._bar_lines = [bar.end for bar in self.score.bars]
        self._bar_ends = frozenset(self._bar_lines)  # asked after every word of a long piece
        self._previous: Duration | None = None
        self._line: list[str] = []
        self._lines: list[str] = []
        self._cursor = Fraction(0)
        self._slurs: list[bool] = []
        """The slurs open here, innermost last: True for a phrasing slur."""
        self._pending = self._marks()
        self._tuplet_kind: Tuplet | None = None
        """The tuplet last met or about to be: the bracket an irregular gap is written in."""
        self._ottava: dict[int, int] = {}
        """The octave sign the voice last set on each staff it stood on: the sign is the staff's."""
        self._limit: tuple[float, ...] = ()
        """What says from how many bars on a rest is a thick bar, as last written."""
        self._beam_off = False
        """Whether ``\\autoBeamOff`` has been written and not ``\\autoBeamOn`` after it."""
        self._singing: frozenset[int] = frozenset()
        """The first notes of the beams by hand that have a syllable under each note."""
        self._flagged = _flagged_alone(voice.events)
        self._events = with_told_graces(voice.events, moves.turned.slurs)
        """What the voice writes: its slurs as they have to be written out."""
        self._graces = _slurred_groups(self._events)
        rested = directives and not _spacers_only(voice) and not score.blank_gaps
        self._gap = "r" if rested else "s"
        """What fills a gap: rests in the first voice, skips in the others and among spacers,
        and everywhere in a scan."""
        self._others = [
            (event.onset, event.end)
            for other in staff.voices
            if other is not voice
            for event in other.events
            if event.kind is not EventKind.SKIP
        ]
        """When the staff's other voices have notes or rests."""

    def add_marks(self, marks: Iterable[tuple[Fraction, int, str]]) -> None:
        """More to write: each where it stands, and its order among those of one place."""
        self._pending = sorted([*self._pending, *marks])

    def lines(self) -> list[str]:
        """The text of the voice."""
        self._emit_marks(Fraction(0))
        if self.score.bars and self.score.bars[0].number == 0 and self.global_marks:
            self._line.append(f"\\partial {write_duration(as_duration(self.score.bars[0].length))}")
        events = with_ended_slurs(_with_whole_pairs(self._events, self._bar_ends))
        if any(e.beam is BeamMark.OFF and e.id not in self._flagged for e in events):
            self._line.append("\\autoBeamOff")  # before a beam written by hand opens the voice
            self._beam_off = True
        self._singing = _beams_held(events)[1]
        index = 0
        while index < len(events):
            event = events[index]
            self._emit_marks(event.onset)
            if event.tuplets and not event.grace:
                self._tuplet_kind = event.tuplets[0]
            self._fill(event.onset)
            if event.tuplets and not event.grace:
                index = self._tuplet(events, index, 1)
                continue
            self._write_event(event)
            index += 1
        self._emit_marks(self.score.length)  # those after the last note, each where it stands
        self._fill(self.score.length)
        for staff in [staff for staff, octaves in self._ottava.items() if octaves]:
            self._stand_on(staff)
            self._line.append(r"\ottava #0")
        if self._line:
            self._lines.append(" ".join(self._line))
        return self._lines

    def _writes_at(self, position: Fraction) -> bool:
        """Whether this voice is the one that writes its staff's clef at a position.

        It is the staff's first voice, unless a note of it sounds across the position: a clef
        written there would wait for that note's end. Then it is the first that has no such note.
        """
        voices = [voice for voice in self.staff.voices if voice.events] or [self.voice]
        free = (
            voice
            for voice in voices
            if not any(event.onset < position < event.end for event in voice.events)
        )
        return next(free, voices[0]) is self.voice

    def _marks(self) -> list[tuple[Fraction, int, str]]:
        """Changes to write, by position: repeats, time, key, clef, tempo and bar lines."""
        score = self.score
        repeats = from_signs(score.bars, score.voltas, score.inner_signs, score.repeat_passes)
        found = _repeat_marks(repeats)
        found += [
            (change.position, 1, f"\\clef {CLEF_NAMES[change.clef]}")
            for change in self.staff.clefs
            if self._writes_at(change.position)
        ]
        if self.directives:
            if self.score.numeric_time:  # LilyPond sets it staff by staff
                found.append((Fraction(0), -1, r"\numericTimeSignature"))
            found += _transpositions(self.staff)
            found += [
                (change.position, 2, write_key(change.key))
                for change in self.staff.keys
                if change.position > 0 or change.key.fifths
            ]
        if self.global_marks:
            if any(event.bars > 1 for event in score.events()):
                found.append((Fraction(0), -2, r"\compressEmptyMeasures"))
            found += [
                (change.position, 0, f"\\time {change.time.numerator}/{change.time.denominator}")
                for change in self.score.times
            ]
            found += [(mark.position, 3, _tempo(mark)) for mark in self.score.tempos]
            found += _irregular_bars(self.score) + _numbers_set(self.score)
            found += _bar_signs(self.score, repeat_signs(repeats))
            found += _fixed_breaks(self.score)
        return sorted(found)

    def _emit_marks(self, position: Fraction) -> None:
        while self._pending and self._pending[0][0] <= position:
            at, _order, text = self._pending.pop(0)
            self._fill(at)  # a mark stands after the silence before it
            self._stand_on(self.staff.number)
            self._line.append(text)

    def _flush_marks(self, position: Fraction) -> None:
        r"""Write the changes due by a position where the music stands, inside a bracket.

        A clef or key that changes on a note in the middle of a ``\tuplet`` group is written
        there, before the note, and not after the group; no silence is filled first.
        """
        while self._pending and self._pending[0][0] <= position:
            self._stand_on(self.staff.number)
            self._line.append(self._pending.pop(0)[2])

    def _stand_on(self, staff: int) -> None:
        """Move the voice to a staff, if it stands on another."""
        if staff != self._stands:
            name = _escape(_staff_name(self.score, staff, self.moves.guests))
            self._line.append(f'\\change Staff = "{name}"')
            self._stands = staff

    def _fill(self, position: Fraction) -> None:
        """Rests (in the first voice) or skips (in others) up to a position.

        A gap that starts or ends off the plain note values, beside a tuplet, has its
        irregular ends written inside a bracket like that tuplet's, and plain values between.
        """
        if position <= self._cursor:
            return
        start, end = self._cursor, position
        tuplet = self._tuplet_kind
        if tuplet is not None and not (_plain(start) and _plain(end)):
            start = _plain_after(start, end, tuplet.ratio)
            end = max(_plain_before(end, start, tuplet.ratio), start)
            self._bracketed(start, tuplet)
        for piece in silences(self._cursor, end - self._cursor, self._bar_lines, self._long):
            until = piece.onset + piece.length
            # No rest is printed beside another voice's music: that silence is a skip.
            covered = any(onset < until and piece.onset < stop for onset, stop in self._others)
            self._word("s" if covered else self._gap, piece.duration)
            self._advance(until)
        self._cursor = end
        if tuplet is not None:
            self._bracketed(position, tuplet)
        self._cursor = position

    def _bracketed(self, position: Fraction, tuplet: Tuplet) -> None:
        """Rests or skips up to a position, inside a bracket of the given tuplet.

        Over skips the bracket and its figure would stand alone on the page, so they are hidden.
        """
        gap = position - self._cursor
        if gap <= 0:
            return
        word = self._gap
        if word == "s":
            self._line.extend(_unshown(replace(tuplet, number=False, bracket=False)))
        self._line.append(f"\\tuplet {tuplet.numerator}/{tuplet.denominator} {{")
        for piece in silences(Fraction(0), gap / tuplet.ratio, []):
            self._word(word, piece.duration)
        self._line.append("}")
        self._advance(position)

    def _write_event(self, event: Event, check: bool = True) -> None:
        self._write_before(event)
        if event.kind is EventKind.NOTE:
            text = _chord_text(event, self._tied(event))
        elif event.kind is EventKind.MEASURE_REST:
            text = "R"
            limit = event.place("MultiMeasureRest.expand-limit")
            if event.bars > 1 and limit != self._limit:
                self._limit = limit
                asked = f"= #{limit[0]:g}" if limit else ""
                command = "override" if limit else "revert"
                self._line.append(f"\\{command} MultiMeasureRest.expand-limit {asked}".rstrip())
        else:
            text = "s" if event.kind is EventKind.SKIP else "r"
        if event.grace:
            alone = _GRACE_COMMANDS[event.grace_slash, event.grace_slur] + " ", ""
            before, after = self._graces.get(event.id, alone)
            written = f"{text}{write_duration(event.duration)}{self._tail(event)}"
            self._line.append(before + written + after)
            self._previous = event.duration  # a grace note's duration is inherited too
            return
        marks = [(mark, over) for mark in event.texts if (over := mark.over_bar) is not None]
        self._line.extend(_mark_command(m, over) for m, over in marks if over.moment < event.end)
        self._pair_word(event, text)
        self._line.extend(_mark_command(m, over) for m, over in marks if over.moment >= event.end)
        self._advance(event.end, check)

    def _write_before(self, event: Event) -> None:
        """What is set before a note is written: its staff, its stem, its beam, its octave."""
        self._stand_on(self.moves.guests.get(event.id, self.staff.number))
        if event.id in self.moves.turned.stems:
            self._line.append(self.moves.turned.stems[event.id])
        if event.id in self.moves.arpeggios:
            self._line.append(self.moves.arpeggios[event.id])
        if event.id in self.moves.turned.dynamics:
            height = f"{self.moves.turned.dynamics[event.id]:g}"
            self._line.append(f"\\once \\override {DYNAMIC_LINE} = #{height}")
        off = event.beam is BeamMark.OFF
        stated = event.beam in (BeamMark.OFF, BeamMark.AUTO) and event.id not in self._flagged
        if not event.grace and stated and off != self._beam_off:
            self._line.append("\\autoBeamOff" if off else "\\autoBeamOn")
            self._beam_off = off
        if self._beam_off and event.id in self._singing:
            self._line.append("\\autoBeamOn")
            self._beam_off = False
        if event.ottava != self._ottava.get(self._stands, 0):
            self._line.append(f"\\ottava #{event.ottava}")
            self._ottava[self._stands] = event.ottava
        for words in (span.partition(":")[2] for span in event.text_span if span != "stop"):
            text = f'\\markup \\italic "{_escape(words)} "'
            self._line.append(f"\\override TextSpanner.bound-details.left.text = {text}")

    def _pair_word(self, event: Event, text: str) -> None:
        r"""A note and its tail; one of two notes joined by tremolo beams, inside a repeat.

        ``\repeat tremolo n { a16 b }``: each of the two notes is written as long as the
        strokes say, and the repeat as many times as that goes into the length each lasts.
        """
        if event.tremolo_pair == 1:
            self._line.append(f"\\repeat tremolo {event.length * event.tremolo} {{")
        paired = event.tremolo_pair > 0
        duration = as_duration(Fraction(1, event.tremolo)) if paired else event.duration
        if event.kind is EventKind.MEASURE_REST:
            bar = as_duration(event.length / event.bars)  # a bar of 5/4 rests for R1*5/4
            duration = replace(bar, multiplier=bar.multiplier * event.bars)
        height = event.rest_pitch if event.id in self.moves.turned.rests else None
        if height is None:
            self._word(text, duration, self._tail(event))
        else:
            self._word(write_pitch(height), duration, "\\rest" + self._tail(event))
        if event.tremolo_pair == 2:
            self._line.append("}")

    def _tail(self, event: Event) -> str:
        r"""What follows an event's duration.

        LilyPond allows one slur at a time, so a slur begun inside another is written as a
        phrasing slur, ``\(`` ... ``\)``, as one that was read as such is.
        """
        ends = "".join(
            "\\)" if self._slurs and self._slurs.pop() else ")"
            for _ in range(event.slur_ends + event.phrase_ends)
        )
        starts = ""
        side = self.moves.turned.slurs.get(event.id, "")
        kinds = [False] * event.slur_starts + [True] * event.phrase_starts
        for phrasing in kinds:
            phrase = False in self._slurs or (phrasing and True not in self._slurs)
            self._slurs.append(phrase)
            starts += side + ("\\(" if phrase else "(")
        flag = r"\noBeam" if event.id in self._flagged else ""
        sides = self.moves.turned.marks.get(event.id, {})
        return _after(event, ends + starts, sides, self._tied(event)) + flag

    def _tied(self, event: Event) -> dict[int, str]:
        """The ``^`` or ``_`` of the ties of an event that need one, by the number of the note."""
        told = self.moves.turned.ties
        return {
            index: told[event.id, index]
            for index in range(len(event.notes))
            if (event.id, index) in told
        }

    def _tuplet(self, events: Sequence[Event], start: int, depth: int) -> int:
        r"""Write ``\tuplet n/d { }`` around the events sharing their first ``depth`` tuplets.

        Returns the index of the first event outside the group. Each nesting level opens
        its own brace; events deeper than ``depth`` recurse one level further in.
        """
        tuplet = events[start].tuplets[depth - 1]
        assert tuplet is not None
        if tuplet.id in self.moves.turned.tuplets:
            self._line.append(self.moves.turned.tuplets[tuplet.id])
        self._line.extend(_unshown(tuplet))
        self._line.append(f"\\tuplet {tuplet.numerator}/{tuplet.denominator} {{")
        index = start
        prefix = events[start].tuplets[:depth]
        ratio = events[start].tuplets[depth - 1].ratio
        for outer in prefix[:-1]:
            ratio *= outer.ratio
        while index < len(events) and events[index].tuplets[:depth] == prefix:
            self._tuplet_gap(events[index].onset, ratio)
            self._flush_marks(events[index].onset)
            if len(events[index].tuplets) == depth:
                self._write_event(events[index], check=False)
                index += 1
            else:
                index = self._tuplet(events, index, depth + 1)
        self._line.append("}")
        if depth == 1:
            self._advance(self._cursor)
        return index

    def _tuplet_gap(self, onset: Fraction, ratio: Fraction) -> None:
        """Rests (or skips) inside a tuplet up to a note that starts after the last one ended.

        Written lengths inside the bracket are the sounding ones divided by its ratio.
        """
        gap = onset - self._cursor
        if gap <= 0:
            return
        word = self._gap
        remaining = gap / ratio
        for piece in silences(Fraction(0), remaining, []):
            self._word(word, piece.duration)
        self._cursor = onset

    def _word(self, text: str, duration: Duration, after: str = "") -> None:
        written = "" if duration == self._previous else write_duration(duration)
        self._previous = duration
        self._line.append(text + written + after)

    def _advance(self, position: Fraction, check: bool = True) -> None:
        """Move on to a position; at a bar line, end the line with a bar check."""
        self._cursor = max(self._cursor, position)
        if check and position in self._bar_ends:
            self._line.append("|")
            self._lines.append(" ".join(self._line))
            self._line = []


def _with_whole_pairs(events: Sequence[Event], bar_ends: frozenset[Fraction]) -> list[Event]:
    """A voice's events, where half of a two-note tremolo is a note with a tremolo of its own.

    A file may mark a tremolo's first note and not its second, or have a bar line between them;
    written as a pair, the repeat's brace would not close and the rest of the piece be lost.
    """
    whole = list(events)
    halves = {index for index, event in enumerate(events) if event.tremolo_pair}
    for index, (first, second) in enumerate(pairwise(events)):
        if index in halves and _are_a_pair(first, second) and first.end not in bar_ends:
            halves -= {index, index + 1}
    for index in halves:
        whole[index] = replace(events[index], tremolo_pair=0)
    return whole


def _are_a_pair(first: Event, second: Event) -> bool:
    """Whether two events are the two notes of one tremolo, that can be written as a repeat."""
    return (
        (first.tremolo_pair, second.tremolo_pair) == (1, 2)
        and first.end == second.onset
        and (first.length, first.tremolo, first.tuplets)
        == (second.length, second.tremolo, second.tuplets)
        and first.tremolo > 0
        and (first.length * first.tremolo).denominator == 1
    )


_GRACE_COMMANDS = {
    (False, False): "\\grace",
    (True, False): "\\slashedGrace",
    (False, True): "\\appoggiatura",
    (True, True): "\\acciaccatura",
}
"""The command for a grace note, by whether it is slashed and whether it is slurred."""


def _slurred_groups(events: Sequence[Event]) -> dict[int, tuple[str, str]]:
    r"""What stands before and after each grace note of a group slurred to the note after it.

    LilyPond ends the slur of a command with what the command is given: the whole group is one,
    ``\appoggiatura { d'16 e' } f'2``.
    """
    found: dict[int, tuple[str, str]] = {}
    for grace, run in groupby(events, key=lambda event: event.grace):
        group = list(run)
        if not grace or len(group) < 2 or not group[0].grace_slur:
            continue
        found.update((event.id, ("", "")) for event in group)
        found[group[0].id] = _GRACE_COMMANDS[group[0].grace_slash, True] + " { ", ""
        found[group[-1].id] = "", " }"
    return found


def _bar_signs(score: Score, shown: dict[Fraction, Barline]) -> list[tuple[Fraction, int, str]]:
    r"""``\bar`` wherever the line drawn is not the one LilyPond would print by itself.

    ``shown`` are the signs its ``\repeat volta`` commands print. A repeat may begin where no
    sign says so (at the end of the one before): there the page's own line is asked for.
    """
    drawn = {**dict(score.inner_signs), **{bar.end: bar.barline for bar in score.bars}}
    return [
        (at, 4, f'\\bar "{_BARS.get(sign, "|")}"')
        for at, sign in drawn.items()
        if sign is not shown.get(at, Barline.NORMAL)
    ]


def _transpositions(staff: Staff) -> list[tuple[Fraction, int, str]]:
    r"""``\transposition`` where a staff's instrument begins to sound elsewhere than written."""
    changes = dict(staff.sounding_changes)
    changes.setdefault(Fraction(0), staff.sounding)
    found: list[tuple[Fraction, int, str]] = []
    before = 0
    for position, semitones in sorted(changes.items()):
        if semitones != before:
            heard = instrument_pitch(semitones)
            word = pitch_text(heard, heard.octave - 3)  # c without marks is below middle C
            found.append((position, 1, f"\\transposition {word}"))
        before = semitones
    return found


def _irregular_bars(score: Score) -> list[tuple[Fraction, int, str]]:
    r"""``\partial`` at each bar that is not as long as its time signature says.

    The pickup has its own, and a last bar may stop short as it is. A bar that a line break
    cuts in parts is as long as they are together, and the bars of a long rest are whole.
    """
    rests = {event.onset for event in score.events() if event.bars > 1}
    whole: list[tuple[Fraction, Fraction]] = []  # where each bar begins and ends
    for bar in score.bars:
        start = whole.pop()[0] if is_continuation(score.bars, bar.index) else bar.start
        whole.append((start, bar.end))
    found = []
    for start, end in whole:
        full = score.time_at(start).bar_length
        pickup = start == 0 and score.bars[0].number == 0
        stops_short = end == score.bars[-1].end and end - start < full
        if end - start != full and not pickup and not stops_short and start not in rests:
            found.append((start, 3, f"\\partial {write_duration(as_duration(end - start))}"))
    return found


def _numbers_set(score: Score) -> list[tuple[Fraction, int, str]]:
    r"""``\set Score.currentBarNumber`` at each bar whose number is not the next in the count."""
    held = {event.onset: event.bars for event in score.events() if event.bars > 1}
    found = []
    due = 1
    for bar in score.bars:
        if bar.number and not bar.goes_on:
            if bar.number != due:
                found.append((bar.start, 3, f"\\set Score.currentBarNumber = #{bar.number}"))
            due = bar.number + held.get(bar.start, 1)
    return found


def _repeat_marks(repeats: Sequence[Repeat]) -> list[tuple[Fraction, int, str]]:
    r"""Where each repeat opens and closes: ``\repeat volta n {``, its endings, ``}``.

    Closing comes before any other mark at its place, opening after them all.
    """
    found: list[tuple[Fraction, int, str]] = []
    for repeat in repeats:
        found.append((repeat.start, 5, f"\\repeat volta {repeat.passes} {{"))
        if not repeat.endings:
            found.append((repeat.body_end, -2, "}"))
            continue
        found.append((repeat.body_end, -2, "} \\alternative { {"))
        found += [(end, -2, "} {") for _start, end in repeat.endings[:-1]]
        found.append((repeat.end, -2, "} }"))
    return found


def _unshown(tuplet: Tuplet) -> list[str]:
    r"""What hides the figure and the bracket of the tuplet that follows, when the page has none.

    ``\once \omit TupletNumber`` and ``\once \omit TupletBracket``: the notes keep their
    lengths and the page is reproduced as printed.
    """
    parts = [(tuplet.number, "TupletNumber"), (tuplet.bracket, "TupletBracket")]
    return [f"\\once \\omit {name}" for shown, name in parts if not shown]


def _plain(position: Fraction) -> bool:
    """Whether a position is reached by plain (not tuplet) note values from the start."""
    return not position.denominator & (position.denominator - 1)


def _plain_after(start: Fraction, limit: Fraction, ratio: Fraction) -> Fraction:
    """The first plain position after ``start`` that a bracketed gap reaches exactly.

    It is no later than ``limit``; ``start`` itself when it is plain or none is found.
    """
    if _plain(start):
        return start
    for power in range(8):
        grid = Fraction(1, 2**power)
        found = -(-start // grid) * grid
        if found <= limit and _plain((found - start) / ratio):
            return found
    return start


def _plain_before(end: Fraction, limit: Fraction, ratio: Fraction) -> Fraction:
    """The last plain position before ``end`` from which a bracketed gap reaches it exactly.

    It is no earlier than ``limit``; ``end`` itself when it is plain or none is found.
    """
    if _plain(end):
        return end
    for power in range(8):
        grid = Fraction(1, 2**power)
        found = (end // grid) * grid
        if found >= limit and _plain((end - found) / ratio):
            return found
    return end


def _chord_text(event: Event, ties: Mapping[int, str]) -> str:
    """The pitches of a note or a chord; ``ties`` has the ``^`` or ``_`` of those that need one."""
    notes = event.notes
    heads = [write_pitch(each.pitch) + ("!" if each.forced_accidental else "") for each in notes]
    if len(notes) == 1:
        return heads[0]
    apart = ties or not all(note.tie for note in notes)
    inner = " ".join(
        head
        + _finger(event, note.finger, note.finger_below)
        + (ties.get(index, "") + "~" if note.tie and apart else "")
        for index, (head, note) in enumerate(zip(heads, notes, strict=True))
    )
    return f"<{inner}>"


def _finger(event: Event, finger: int | None, below: bool) -> str:
    r"""A finger, on the side of the notes it is on: ``-3``, or moved from its place there."""
    if finger is None:
        return ""
    moved = _tweak(event.offset(f"Fingering.{finger}"))
    if not moved:
        return f"{'_' if below else '-'}{finger}"
    return f"{'_' if below else '-'}{moved}-{finger}"


def _more_fingers(event: Event) -> str:
    """The fingers beyond one for each note, which stand after the note or the chord."""
    return "".join(_finger(event, *each) for note in event.notes for each in note.extra_fingers)


def _tweak(move: tuple[float, float]) -> str:
    r"""What moves a mark right and down from its place, or nothing where it stands there."""
    right, down = move
    return f"\\tweak extra-offset #'({right:g} . {0.0 - down:g}) " if right or down else ""


_FEW_FLAGS = 8
"""The most notes in a row that are each written with ``\\noBeam``."""


def _flagged_alone(events: Sequence[Event]) -> frozenset[int]:
    r"""The notes to write with ``\noBeam``: a few with flags, among others beamed by the metre.

    A longer stretch of them, or a voice that beams nothing by the metre, is written between
    ``\autoBeamOff`` and ``\autoBeamOn``.
    """
    notes = [event for event in events if not event.grace]
    if all(event.beam is not BeamMark.AUTO for event in notes if event.kind is EventKind.NOTE):
        return frozenset()
    found: set[int] = set()
    for off, run in groupby(notes, key=lambda event: event.beam is BeamMark.OFF):
        stretch = [event.id for event in run]
        if off and len(stretch) <= _FEW_FLAGS:
            found.update(stretch)
    return frozenset(found)


_BEAMS = {BeamMark.START: "[", BeamMark.END: "]"}


def _after(event: Event, slurs: str, sides: Mapping[str, str], ties: Mapping[int, str]) -> str:
    """What follows a note's duration: its tremolo and tie, then its marks and words.

    ``sides`` has the ``^`` or ``_`` of the marks that need one, ``ties`` that of the ties.
    """
    text = f":{event.tremolo}" if event.tremolo and not event.tremolo_pair else ""
    if event.notes and all(note.tie for note in event.notes):  # else each has its own
        text += ties.get(0, "") + "~" if len(event.notes) == 1 else "" if ties else "~"
    if len(event.notes) == 1:  # a chord's fingerings stand by its pitches
        text += _finger(event, event.notes[0].finger, event.notes[0].finger_below)
    text += _more_fingers(event)
    text += slurs + _BEAMS.get(event.beam, "")
    text += "".join(_script(event, name, sides.get(name, "")) for name in event.articulations)
    if event.hairpin_end and not event.hairpin_start and not event.dynamic:
        text += "\\!"
    if event.dynamic:
        text += _dynamic(event)
    if event.hairpin_start:
        sign, words = ("\\<", "\\cresc") if event.hairpin_start == "cresc" else ("\\>", "\\dim")
        text += ("^" if event.hairpin_above else "") + (words if event.hairpin_text else sign)
    for state in event.pedal:
        text += PEDAL_FORMS_OF[state]
    for span in event.trill_span:
        text += r"\startTrillSpan" if span == "start" else r"\stopTrillSpan"
    for span in event.text_span:
        text += r"\stopTextSpan" if span == "stop" else r"\startTextSpan"
    return text + "".join(_text_mark(mark) for mark in event.texts if mark.over_bar is None)


def _script(event: Event, name: str, side: str) -> str:
    r"""An articulation or an ornament: ``->``, ``^>`` or one moved, which is spelt whole."""
    if moved := _tweak(event.offset(f"Script.{name}")):
        return f"{side or '-'}{moved}\\{name}"
    mark = _ARTICULATIONS.get(name, f"\\{name}")
    return side + mark.removeprefix("-") if side else mark


def _dynamic(event: Event) -> str:
    r"""A dynamic: ``\f``, ``^\f``, or ``-\tweak extra-offset #'(-0.6 . 0) \f`` when moved."""
    side, moved = "^" if event.dynamic_above else "", _tweak(event.dynamic_shift)
    return f"{side or '-'}{moved}\\{event.dynamic}" if moved else f"{side}\\{event.dynamic}"


_DYNAMIC_WORD = re.compile(r"[sr]?f+[pz]*|pf")
"""A dynamic by its letters, those LilyPond has no command for among them: ``ffz``."""


def _text_mark(mark: TextMark) -> str:
    """Words at a note: ``^"dolce"``, or a markup when they are styled or in several lines."""
    side = "_" if mark.below else "^"
    if moved := _tweak(mark.shift):
        side = f"-{moved}{side}"
    if mark.fingering:  # a small tie between two digits is a command of its own
        tied = "\\tied-lyric " if "~" in mark.text else ""
        return f'{side}\\markup \\finger {tied}"{mark.text}"'
    if _DYNAMIC_WORD.fullmatch(mark.text) and mark.text not in DYNAMICS:
        return f'{side}\\markup \\dynamic "{mark.text}"'
    return side + _styled(mark)


def _mark_command(mark: TextMark, over: OverBar) -> str:
    r"""Words or a sign over a bar line: ``\mark \markup { \bold \box "A" }``."""
    asked = [
        f"\\once \\override Score.RehearsalMark.{name} = #{value}"
        for name, value, on in (
            ("direction", "DOWN", mark.below),
            ("self-alignment-X", _ALIGNED.get(over.align, ""), bool(over.align)),
            ("break-visibility", "begin-of-line-invisible", over.ends),
        )
        if on
    ]
    what = _styled(mark) if mark.text else f'\\markup \\musicglyph "scripts.{mark.marks[0]}"'
    return " ".join([*asked, "\\mark", what])


_ALIGNED = {"left": "LEFT", "centre": "CENTER", "right": "RIGHT"}


def _styled(mark: TextMark) -> str:
    """The words of a mark: a string, or a markup when they are styled or in several lines."""
    rows = [row.strip() for row in mark.text.split("\n") if row.strip()]
    styles = [
        command
        for command, on in (
            (f"\\fontsize #{mark.size:g}", mark.size),
            ("\\italic", mark.italic),
            ("\\bold", mark.bold),
            ("\\box", mark.boxed),
            ("\\circle", mark.circled),
        )
        if on
    ]
    if len(rows) > 1:  # a column, spelt as the parser reads it back: no braces around it
        column = "\\column { " + " ".join(f'"{_escape(row)}"' for row in rows) + " }"
        return f"\\markup {' '.join([*styles, column])}"
    quoted = f'"{_escape(mark.text)}"'
    return f"\\markup {{ {' '.join(styles)} {quoted} }}" if styles else quoted


def _tempo(mark: TempoMark) -> str:
    """A tempo mark, after how large it is and where it stands when that is told."""
    right, down = mark.shift
    asked = [
        f"\\once \\override Score.MetronomeMark.{name} = {value} "
        for name, value, on in (
            ("font-size", f"#{mark.size:g}", mark.size),
            ("extra-offset", f"#'({right:g} . {0.0 - down:g})", right or down),
        )
        if on
    ]
    words = f'"{_escape(mark.text)}" ' if mark.text else ""
    written = f"{''.join(asked)}\\tempo {words}"
    if mark.per_minute is None:
        return written.rstrip()
    last = "" if mark.up_to is None else f"-{round(mark.up_to)}"
    beat = write_duration(as_duration(mark.beat))
    return f"{written}{beat} = {round(mark.per_minute)}{last}"

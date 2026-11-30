r"""Giving a staff its instrument, or its name, as an edit of the score's text.

Each edit is read back before it is handed over: the staff must say what was asked, and every
note and every other staff must be as before. A text where that cannot be done is left alone.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from fractions import Fraction

from euterpes.core.general_midi import program_of
from euterpes.core.instruments import Instrument
from euterpes.core.lilypond.document import parse
from euterpes.core.lilypond.editing import (
    TextEdit,
    diff,
    note_language,
    staff_nodes,
    transposition_text,
)
from euterpes.core.lilypond.lexer import Token, TokenKind, significant, tokenize
from euterpes.core.lilypond.parser import STAFF_CONTEXTS
from euterpes.core.lilypond.staff_head import Replacement, StaffHead, read_head, settings_in
from euterpes.core.lilypond.syntax import (
    ClefNode,
    ContextNode,
    Node,
    NoteNode,
    RestNode,
    SequentialNode,
    SimultaneousNode,
    TranspositionNode,
)
from euterpes.core.lilypond.words import CLEF_WORDS
from euterpes.core.model import Score, Staff


def assign_instrument(
    text: str, staff_number: int, staff_count: int, instrument: Instrument
) -> TextEdit | None:
    r"""Make a staff played by an instrument: its name, sound, transposition and clef.

    The staff's ``\with`` gets ``instrumentName`` and ``midiInstrument``; whatever else it says
    is kept. The ``\transposition`` and the clef at the start are written or replaced. The
    written notes stay as they are. A piano, whose two staves have a clef each, changes no
    clef. Music written outside every staff gets a ``\new Staff`` of its own first.

    Returns:
        The edit, or None when the staff cannot be found or changed without changing more.
    """
    found = _headed(text, staff_number, staff_count)
    if found is None:
        return None
    headed, nodes = found
    tokens = significant(tokenize(headed))
    head = read_head(tokens, nodes[0].span.start)
    if head is None:
        return None
    settings = {"instrumentName": instrument.name, "midiInstrument": instrument.sound}
    before = parse(headed).score
    changes = settings_in(tokens, head, settings)
    changes += _music_changes(headed, tokens, head, nodes, before.staves[staff_number], instrument)
    changed = _replaced(headed, changes)
    if not _as_asked(parse(text).score, parse(changed).score, staff_number, instrument):
        return None
    return diff(text, changed)


def rename_staff(text: str, staff_number: int, staff_count: int, name: str) -> TextEdit | None:
    r"""Name a staff (its ``instrumentName``), or rename it; None when it cannot be found."""
    found = _headed(text, staff_number, staff_count)
    if found is None:
        return None
    headed, nodes = found
    tokens = significant(tokenize(headed))
    head = read_head(tokens, nodes[0].span.start)
    if head is None:
        return None
    changed = _replaced(headed, settings_in(tokens, head, {"instrumentName": name}))
    after = parse(changed).score
    if _music(after) != _music(parse(text).score):
        return None
    return diff(text, changed)


def _headed(text: str, staff_number: int, staff_count: int) -> tuple[str, list[Node]] | None:
    r"""The text with the staff written as a ``\new Staff``, and that staff's places."""
    staves = staff_nodes(text)
    if len(staves) != staff_count or not 0 <= staff_number < len(staves):
        return None
    places = [_staff_of(node) for node in staves[staff_number]]
    if _is_staff(places[0]):
        return text, places
    if len(places) != 1:
        return None  # loose music in several places: one \new Staff cannot hold it
    at = places[0].span.start
    text = text[:at] + "\\new Staff " + text[at:]
    staves = staff_nodes(text)
    if len(staves) != staff_count:
        return None
    places = [_staff_of(node) for node in staves[staff_number]]
    return (text, places) if _is_staff(places[0]) else None


def _staff_of(node: Node) -> Node:
    r"""The staff itself, for a staff read together with its ``\addlyrics``."""
    if isinstance(node, SequentialNode) and node.items and _is_staff(node.items[0]):
        return node.items[0]
    return node


def _is_staff(node: Node) -> bool:
    return isinstance(node, ContextNode) and node.kind in STAFF_CONTEXTS


def _music_changes(
    text: str,
    tokens: Sequence[Token],
    head: StaffHead,
    places: list[Node],
    staff: Staff,
    instrument: Instrument,
) -> list[Replacement]:
    """The changes inside the staff's music: its opening clef and transposition."""
    opening: list[Node] = []
    for place in places:
        if _openings(place, opening):
            break
    clefs = [node for node in opening if isinstance(node, ClefNode)]
    moved = [node for node in opening if isinstance(node, TranspositionNode)]
    changes: list[Replacement] = []
    added: list[str] = []
    if not instrument.grand and staff.clef_at(Fraction(0)) is not instrument.clef:
        word = f"\\clef {CLEF_WORDS[instrument.clef]}"
        changes += [(node.span.start, node.span.end, word) for node in clefs]
        if not clefs:
            added.append(word)
    wanted = transposition_text(instrument.transposition, note_language(text))
    for count, node in enumerate(moved):
        if count == 0 and wanted:
            changes.append((node.span.start, node.span.end, wanted))
        else:
            changes.append(_removal(text, node))
    if wanted and not moved:
        added.append(wanted)
    if added:
        changes += _opened_with(text, tokens, head, places[0], added)
    return changes


def _openings(node: Node, found: list[Node]) -> bool:
    """Gather the clefs and transpositions written before the first note; True once one sounds."""
    if isinstance(node, (ClefNode, TranspositionNode)):
        found.append(node)
        return False
    if isinstance(node, (NoteNode, RestNode)):
        return True
    sounded = False
    fields = getattr(node, "__dataclass_fields__", {})
    for child in _parts(getattr(node, name) for name in fields):
        sounded = _openings(child, found) or sounded
        if sounded and not isinstance(node, SimultaneousNode):
            return True
    return sounded


def _parts(values: Iterable[object]) -> Iterator[Node]:
    """The nodes held in these values, however deep in tuples, in the order they are held."""
    for value in values:
        if isinstance(value, Node):
            yield value
        elif isinstance(value, (tuple, list)):
            yield from _parts(value)


def _removal(text: str, node: Node) -> Replacement:
    """Take a command out, with its line when it has the line to itself."""
    start, end = node.span.start, node.span.end
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    if line_end >= 0 and not text[line_start:start].strip() and not text[end:line_end].strip():
        return (line_start, line_end + 1, "")
    while end < len(text) and text[end] == " ":
        end += 1
    return (start, end, "")


def _opened_with(
    text: str, tokens: Sequence[Token], head: StaffHead, staff: Node, commands: list[str]
) -> list[Replacement]:
    """Write commands at the start of the staff's music, bracing music that has no brace."""
    first = tokens[head.music]
    if first.kind is not TokenKind.OPEN_BRACE:
        end = staff.span.end
        return [(first.start, first.start, f"{{ {' '.join(commands)} "), (end, end, " }")]
    line_end = text.find("\n", first.end)
    if line_end < 0 or text[first.end : line_end].strip():
        return [(first.end, first.end, " " + " ".join(commands))]
    line_start = text.rfind("\n", 0, first.start) + 1
    line = text[line_start : first.start]
    indent = line[: len(line) - len(line.lstrip())] + "  "
    return [(first.end, first.end, "".join(f"\n{indent}{command}" for command in commands))]


def _replaced(text: str, changes: list[Replacement]) -> str:
    """The text with these changes made, from the end so the offsets stay true."""
    for start, end, new in sorted(changes, reverse=True):
        text = text[:start] + new + text[end:]
    return text


def _music(score: Score) -> list[list[tuple[Fraction, Fraction, tuple[int, ...]]]]:
    """What each staff has written: where each event stands, how long, and its pitches."""
    return [
        [
            (event.onset, event.end, tuple(note.pitch.midi for note in event.notes))
            for voice in staff.voices
            for event in voice.events
        ]
        for staff in score.staves
    ]


def _as_asked(before: Score, after: Score, number: int, instrument: Instrument) -> bool:
    """Whether the new score differs from the old only in what was asked of one staff."""
    if _music(before) != _music(after):
        return False
    for old, new in zip(before.staves, after.staves, strict=True):
        if new.number != number and _character(old) != _character(new):
            return False
    staff = after.staves[number]
    return (
        staff.instrument == instrument.name
        and staff.program == program_of(instrument.sound)
        and staff.sounding == instrument.transposition.semitones
        and (instrument.grand or staff.clef_at(Fraction(0)) is instrument.clef)
    )


def _character(staff: Staff) -> tuple[object, ...]:
    """Everything about a staff, besides its notes, that an instrument decides."""
    return (staff.instrument, staff.program, staff.sounding, staff.clefs)

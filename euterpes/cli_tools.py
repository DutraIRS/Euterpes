r"""The command line's tools for editing scores and keeping the library, besides cli.py's own.

``info`` tells what a score holds; ``transpose`` and ``part`` write a new score made from one,
as the Write and Composition pages do (both are text edits, so the rest of the text is kept as
written); ``library`` lists, adds, moves and renders the audio of pieces in the library, as
the Library page does, on the same folders.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from collections.abc import Callable
from fractions import Fraction
from pathlib import Path
from typing import Any

from euterpes import APP_NAME
from euterpes.core.lilypond import Document, Severity, parse
from euterpes.core.lilypond.document import include_from
from euterpes.core.pitch import Interval, Key, Pitch
from euterpes.services.importing import Importer, ImportFailedError
from euterpes.services.includes import with_includes

QUALITIES = {"P": 0, "M": 0, "m": -1, "A": 1, "d": -1}
"""How a quality shifts an interval from its perfect or major form, in semitones."""
_MAJOR_SEMITONES = (0, 2, 4, 5, 7, 9, 11)
_PERFECT = {0, 3, 4}  # unisons, fourths and fifths: the steps that are perfect, not major
_INTERVAL = re.compile(r"^([+-]?)([PMmAd])(\d{1,2})$")
_KEY = re.compile(r"^([A-Ga-g])(#|b|is|es|s)?(m| minor|min)?$")


def parse_interval(written: str) -> Interval:
    """An interval written as quality and number, up or down: ``+M3``, ``-P5``, ``down m3``.

    Raises:
        ValueError: If it is not written that way, or has no such quality (a major fifth).
    """
    spoken = written.strip()
    for word, sign in (("up ", "+"), ("down ", "-")):
        if spoken.lower().startswith(word):
            spoken = sign + spoken[len(word) :].strip()
    found = _INTERVAL.match(spoken)
    if found is None:
        raise ValueError(f"{written!r} is not an interval such as +M3, -P5 or m2")
    sign, quality, number = found.group(1), found.group(2), int(found.group(3))
    if number < 1:
        raise ValueError(f"{written!r}: an interval counts from 1, the unison")
    steps = number - 1
    perfect = steps % 7 in _PERFECT
    if (quality in "Mm" and perfect) or (quality == "P" and not perfect):
        raise ValueError(f"{written!r}: a {number} is {'perfect' if perfect else 'major or minor'}")
    base = _MAJOR_SEMITONES[steps % 7] + 12 * (steps // 7)
    shift = QUALITIES[quality] + (-1 if quality == "d" and not perfect else 0)
    direction = -1 if sign == "-" else 1
    return Interval(direction * steps, direction * (base + shift))


def parse_key(written: str) -> Key:
    """A key written as its tonic, sharp or flat, and ``m`` for minor: ``D``, ``Bb``, ``F#m``.

    Raises:
        ValueError: If it is not written that way.
    """
    found = _KEY.match(written.strip())
    if found is None:
        raise ValueError(f"{written!r} is not a key such as D, Bb, F#m or c minor")
    step = "CDEFGAB".index(found.group(1).upper())
    alter = {"#": 1, "is": 1, "b": -1, "es": -1, "s": -1}.get(found.group(2) or "", 0)
    minor = bool(found.group(3))
    return Key.from_tonic(Pitch(step, alter, 4), "minor" if minor else "major")


# Commands ------------------------------------------------------------------------------------


def info(source: Path, as_json: bool) -> int:
    """Say what a score holds: titles, staves, bars, metre, keys, tempo and length."""
    from euterpes.core.instruments import INSTRUMENTS, out_of_range_notes
    from euterpes.core.timing import Timeline

    document = read_score(source)
    score = document.score
    staves = []
    for staff in score.staves:
        named = next(
            (
                i
                for i in INSTRUMENTS
                if staff.instrument and i.name.lower() in staff.instrument.lower()
            ),
            None,
        )
        notes = [n.pitch for e in staff_events(staff) for n in e.notes]
        staves.append(
            {
                "number": staff.number + 1,
                "name": staff.instrument or staff.name,
                "lowest": min(notes, key=lambda p: p.midi).name() if notes else "",
                "highest": max(notes, key=lambda p: p.midi).name() if notes else "",
                "out_of_range": len(out_of_range_notes(staff, named)) if named else None,
            }
        )
    first_key = score.staves[0].key_at(Fraction(0)) if score.staves else None
    report = {
        "title": score.title,
        "composer": score.header_field("composer"),
        "bars": len(score.bars),
        "time": [f"{c.time.numerator}/{c.time.denominator}" for c in score.times if c.printed],
        "key": key_label(first_key) if first_key else "",
        "tempo": [tempo_label(mark) for mark in score.tempos],
        "seconds": round(Timeline(score).duration, 2),
        "staves": staves,
        "problems": len(problems(document)),
    }
    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    for name in ("title", "composer", "bars", "time", "key", "tempo", "seconds", "problems"):
        value = report[name]
        print(f"{name}: {', '.join(value) if isinstance(value, list) else value}")
    for staff in staves:
        reach = f"{staff['lowest']} to {staff['highest']}" if staff["lowest"] else "no notes"
        outside = staff["out_of_range"]
        extra = f", {outside} outside its range" if outside else ""
        print(f"staff {staff['number']}: {staff['name'] or 'unnamed'}, {reach}{extra}")
    return 0


def transpose(
    source: Path, output: Path | None, interval: str | None, key: str | None, as_json: bool
) -> int:
    """Write the score transposed by an interval, or to a key, with its key signatures."""
    from euterpes.core.lilypond.note_edits import EditError, key_interval
    from euterpes.core.lilypond.note_edits import transpose as transpose_notes

    document = read_score(source)
    try:
        if key is not None:
            current = (
                document.score.staves[0].key_at(Fraction(0)) if document.score.staves else Key(0)
            )
            target = parse_key(key)
            chosen = key_interval(current, target)
        else:
            chosen = parse_interval(interval or "")
        edit = transpose_notes(document, chosen)
    except (ValueError, EditError) as error:
        return fail(f"could not transpose {source.name}: {error}", as_json)
    return write(edit.apply(document.text), output, as_json)


def part(source: Path, output: Path | None, staff: str | None, as_json: bool) -> int:
    """List the staves, or write one of them as a score of its own, cut from the text."""
    from euterpes.core.importers import write_score
    from euterpes.core.lilypond.editing import part_text
    from euterpes.core.parts import extract_part

    document = read_score(source)
    score = document.score
    names = [s.instrument or s.name or f"staff {s.number + 1}" for s in score.staves]
    if staff is None:
        if as_json:
            print(json.dumps({"staves": names}, ensure_ascii=False))
        else:
            print("\n".join(f"{n}: {name}" for n, name in enumerate(names, 1)))
        return 0
    number = _staff_number(staff, names)
    if number is None:
        return fail(
            f"{source.name} has no staff {staff!r}; its staves: {', '.join(names)}", as_json
        )
    cut = part_text(document.text, number, len(score.staves))
    text = cut if cut is not None else write_score(extract_part(score, number))
    return write(text, output, as_json)


def library(arguments: argparse.Namespace) -> int:
    """The library's commands: list, add, move and render-audio."""
    from euterpes.services.library import Library

    root = arguments.root or _library_setting()
    if not root:
        return fail("no library has been chosen yet: give --root FOLDER", arguments.json)
    found = Library(Path(root))
    actions: dict[str, Callable[[Library, argparse.Namespace], int]] = {
        "list": _library_list,
        "add": _library_add,
        "move": _library_move,
        "render-audio": _library_render,
    }
    try:
        return actions[arguments.action](found, arguments)
    except OSError as error:
        return fail(f"the library could not be changed: {error}", arguments.json)


# Library actions -----------------------------------------------------------------------------


def _library_list(library: Any, arguments: argparse.Namespace) -> int:
    from euterpes.core.library import display_name

    entries = library.entries()
    if arguments.json:
        rows = [
            {"folder": "/".join(parts), "slug": p.slug, "title": p.title, "composer": p.composer}
            for parts, p in entries
        ]
        print(json.dumps({"pieces": rows, "folders": ["/".join(f) for f in library.folders()]}))
        return 0
    for parts, piece in entries:
        place = " / ".join(display_name(part) for part in parts)
        print(f"{place}{' / ' if place else ''}{piece.title}  ({piece.composer})  [{piece.slug}]")
    return 0


def _library_add(library: Any, arguments: argparse.Namespace) -> int:
    from euterpes.core.library import slugify

    source: Path = arguments.file
    if not source.is_file():
        return fail(f"no such file: {source}", arguments.json)
    if source.suffix.lower() == ".ly":
        text = with_includes(read_text(source), source.parent)
    else:
        try:
            text = importer().read(source).texts[0]
        except ImportFailedError as error:
            return fail(f"could not read {source.name}: {error}", arguments.json)
    offscreen()
    from euterpes.ui.library_add import guess_piece, render_piece_files
    from euterpes.ui.score_view import load_music_font

    piece = guess_piece(text, source.stem)
    if arguments.title or arguments.composer:
        from dataclasses import replace

        from euterpes.core.library import slug_for

        title = arguments.title or piece.title
        composer = arguments.composer or piece.composer
        piece = replace(piece, title=title, composer=composer, slug=slug_for(composer, title))
    piece = piece.with_slug(library.unique_slug(piece.slug))
    folder = "/".join(slugify(name) for name in (arguments.folder or "").split("/") if name)
    with tempfile.TemporaryDirectory(prefix="euterpes-cli-") as scratch:
        files = render_piece_files(piece, text, load_music_font(), Path(scratch))
        library.add_piece(piece, files, under=folder)
    where = library.find(piece.slug)
    return done({"written": str(where), "slug": piece.slug}, arguments.json)


def _library_move(library: Any, arguments: argparse.Namespace) -> int:
    parts = tuple(p for p in arguments.what.split("/") if p)
    folder = library.find(parts[-1]) if len(parts) == 1 else None
    if folder is not None:
        parts = folder.relative_to(library.root).parts  # a piece named by its slug alone
    if not library.root.joinpath(*parts).is_dir():
        return fail(f"the library has no folder {arguments.what!r}", arguments.json)
    into = tuple(p for p in arguments.into.split("/") if p)
    moved = library.move(parts, into)
    return done({"written": str(library.root.joinpath(*moved))}, arguments.json)


def _library_render(library: Any, arguments: argparse.Namespace) -> int:
    from euterpes.ui import library_seed

    count = library_seed.render_audio(library)
    if arguments.json:
        print(json.dumps({"ok": True, "rendered": count}))
    else:
        print(f"rendered the audio of {count} pieces")
    return 0


# Helpers ------------------------------------------------------------------------------------


def staff_events(staff: Any) -> list[Any]:
    """Every note event of a staff, in all its voices."""
    return [e for voice in staff.voices for e in voice.events if e.notes and not e.grace]


def tempo_label(mark: Any) -> str:
    """A tempo mark as LilyPond writes it: ``Allegro 4 = 120``, ``4. = 50``."""
    from euterpes.core.lilypond.words import as_duration, duration_text

    number = (
        f"{duration_text(as_duration(mark.beat))} = {mark.per_minute:g}" if mark.per_minute else ""
    )
    return " ".join(part for part in (mark.text, number) if part)


def key_label(key: Key) -> str:
    """A key as people write it: ``D major``, ``F# minor``."""
    from euterpes.core.lilypond.words import tonic_of

    minor = key.mode in ("minor", "aeolian")
    tonic = tonic_of(key)
    accidental = {1: "#", -1: "b", 2: "x", -2: "bb"}.get(tonic.alter, "")
    return f"{'CDEFGAB'[tonic.step]}{accidental} {'minor' if minor else 'major'}"


def _staff_number(chosen: str, names: list[str]) -> int | None:
    """The staff a user named: by its number from 1, or by its name, any case."""
    if chosen.isdigit():
        number = int(chosen) - 1
        return number if 0 <= number < len(names) else None
    lowered = [name.lower() for name in names]
    return lowered.index(chosen.lower()) if chosen.lower() in lowered else None


def _library_setting() -> str:
    """The library the program uses, as its settings say."""
    from euterpes import settings

    return str(settings.get(settings.LIBRARY_PATH) or "")


def importer(signs: bool = True) -> Importer:
    """An importer with every engine of this computer: recognition, PDF copies, recordings.

    With ``signs`` a PDF that holds its music as signs of a font is read from them; without, a
    PDF is always read as a picture, as a scan must be.
    """
    from euterpes.adapters.omr import HomrEngine
    from euterpes.adapters.pdf_glyphs import PdfiumSymbols
    from euterpes.adapters.pdf_pages import PdfiumAttachments
    from euterpes.adapters.sound_files import SoundFiles
    from euterpes.paths import engines_dir

    engine = HomrEngine(shipped=engines_dir())
    symbols = PdfiumSymbols() if signs else None
    return Importer(engine, PdfiumAttachments(), SoundFiles(), symbols)


def offscreen() -> None:
    """Start Qt without a window, able to draw text.

    Offscreen Qt on Windows finds no fonts unless told where the system keeps them.
    """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    if sys.platform == "win32":
        fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        os.environ.setdefault("QT_QPA_FONTDIR", str(fonts))
    from PySide6.QtWidgets import QApplication

    QApplication.instance() or QApplication([APP_NAME])


UNKNOWN_COMMAND = r"Unknown command \{name}, read as taking no arguments"
"""The reader's note about a command it does not know, which may come from an included file."""


KEPT = "Kept as written but not shown: {what}"
"""The reader's note about text it keeps and does not draw or play."""


def problems(document: Document, left_out: bool = False) -> list[dict[str, Any]]:
    """What is wrong with a score: its errors and warnings, not what the reader only notes.

    A command the reader does not know is a warning in a file that includes no other, where it
    cannot be defined elsewhere and is most likely a typing mistake.
    """
    includes = "\\include" in document.text
    found = []
    for diagnostic in document.diagnostics:
        severity = diagnostic.severity
        if severity is Severity.INFO and diagnostic.message == UNKNOWN_COMMAND and not includes:
            severity = Severity.WARNING
        if severity is Severity.INFO and left_out and diagnostic.message == KEPT:
            severity = Severity.INFO  # a note: listed, but not a problem
        elif severity is Severity.INFO:
            continue
        line, column = document.line_column(diagnostic.span.start)
        found.append(
            {
                "severity": severity.value,
                "line": line,
                "column": column + 1,
                "message": diagnostic.text(),
            }
        )
    return found


def read_text(path: Path) -> str:
    """The text of a LilyPond file.

    Raises:
        OSError: If the file cannot be read, or is not in UTF-8.
    """
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise OSError(f"{path} is not text in UTF-8, as LilyPond's files are") from error


def read_score(path: Path) -> Document:
    """The score a file holds, with what it includes.

    Raises:
        OSError: If the file cannot be read, or is not in UTF-8.
    """
    text = read_text(path)
    include_from(path.resolve().parent)  # an \include names a file beside the score
    return parse(text)


def write(text: str, output: Path | None, as_json: bool, **told: Any) -> int:
    """Write a score's text to a file, saying so with what else is ``told``, or to the output."""
    if output is None:
        sys.stdout.write(text)
        return 0
    try:
        output.write_text(text, encoding="utf-8", newline="")
    except OSError as error:
        return fail(f"could not write {output}: {error}", as_json)
    return done({"written": str(output), **told}, as_json)


def done(result: dict[str, Any], as_json: bool) -> int:
    """Say what was written. Returns the exit code of a command that went well."""
    if as_json:
        print(json.dumps({"ok": True, **result}, ensure_ascii=False))
    else:
        print(f"wrote {result['written']}")
    return 0


def fail(message: str, as_json: bool) -> int:
    """Say what went wrong. Returns the exit code of a command that failed."""
    if as_json:
        print(json.dumps({"ok": False, "error": message}, ensure_ascii=False))
    else:
        print(f"{APP_NAME}: {message}", file=sys.stderr)
    return 1


def add_commands(commands: Any) -> None:
    """Add info, transpose, part and library to the command line's subcommands."""
    informing = commands.add_parser("info", help="what a score holds: titles, staves, bars, length")
    informing.add_argument("score", type=Path)
    transposing = commands.add_parser(
        "transpose", help="transpose a score by an interval or to a key"
    )
    transposing.add_argument("score", type=Path)
    how = transposing.add_mutually_exclusive_group(required=True)
    how.add_argument("--interval", help='such as "up M3", "down P5", or +M3 and --interval=-P5')
    how.add_argument("--to", dest="key", help="a key such as D, Bb or F#m")
    transposing.add_argument(
        "-o", "--output", type=Path, help="the .ly to write; standard output if none"
    )
    parting = commands.add_parser("part", help="list the staves, or write one as its own score")
    parting.add_argument("score", type=Path)
    parting.add_argument("--staff", help="its number from 1, or its name; leave out to list them")
    parting.add_argument(
        "-o", "--output", type=Path, help="the .ly to write; standard output if none"
    )
    keeping = commands.add_parser("library", help="list, add, move pieces; render their audio")
    keeping.add_argument("--root", help="the library's folder; the program's library if none")
    actions = keeping.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="every piece, under its folders")
    adding = actions.add_parser(
        "add",
        help="add any file convert reads: .ly, MusicXML, MEI, ABC, MIDI, LaTeX, a scan, "
        "a recording",
    )
    adding.add_argument("file", type=Path)
    adding.add_argument(
        "--folder", default="", help="the folders to keep it in, such as romantic/chopin"
    )
    adding.add_argument("--title", default="")
    adding.add_argument("--composer", default="")
    moving = actions.add_parser("move", help="move a piece (by its slug) or a folder into a folder")
    moving.add_argument("what")
    moving.add_argument("into", help="a folder such as romantic/chopin, or / for the top")
    actions.add_parser("render-audio", help="render every piece's audio again")


def run(arguments: argparse.Namespace) -> int | None:
    """Run one of these commands, or None when the command is cli.py's own."""
    if arguments.command == "info":
        return info(arguments.score, arguments.json)
    if arguments.command == "transpose":
        return transpose(
            arguments.score, arguments.output, arguments.interval, arguments.key, arguments.json
        )
    if arguments.command == "part":
        return part(arguments.score, arguments.output, arguments.staff, arguments.json)
    if arguments.command == "library":
        return library(arguments)
    return None

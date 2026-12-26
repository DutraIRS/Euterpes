"""The command line: check, convert, export and render scores without opening a window.

    euterpes-cli check piece.ly                     # problems, exit code 1 if any
    euterpes-cli convert song.musicxml -o song.ly   # MusicXML, MEI, ABC, MIDI, LaTeX, scans, sound
    euterpes-cli convert take.wav -o take.musicxml  # any format to any other, through LilyPond
    euterpes-cli export piece.ly -o piece.pdf       # pdf png jpg svg mid wav flac mp3 ogg or ly
    euterpes-cli render piece.ly -o piece.wav       # the built-in synthesiser
    euterpes-cli check *.ly --json                  # machine-readable output

Each command is a thin layer over the program's own reading, importing, engraving and
synthesis; nothing here decides anything about music. Pictures (PDF, PNG, JPEG, SVG) are
painted by the engraver offscreen, so Qt is loaded for them alone. Every file exported carries a
copy of the score (``--no-copy`` leaves it out), so converting it back loses nothing; what the
format itself cannot hold is listed on standard error, or under ``loses`` with ``--json``.
Exit codes: 0 when all went well, 1 when a score has problems or a file could not be made, 2
for wrong arguments.
"""

from __future__ import annotations

import argparse
import glob
import io
import json
import sys
import tempfile
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

from euterpes import APP_NAME, __version__, cli_tools
from euterpes.cli_tools import done, fail
from euterpes.core.lilypond import Document, Severity

if TYPE_CHECKING:
    import numpy as np

    from euterpes.services.importing import Imported

SOUNDS = (".wav", ".flac", ".mp3", ".ogg")
"""The suffixes ``render`` can write."""

EXPORTS = (
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".svg",
    ".mid",
    ".midi",
    *SOUNDS,
    ".musicxml",
    ".xml",
    ".ly",
)
"""The suffixes ``export`` can write."""


UNKNOWN_COMMAND = r"Unknown command \{name}, read as taking no arguments"
"""The reader's note about a command it does not know, which may come from an included file."""


KEPT = "Kept as written but not shown: {what}"
"""The reader's note about text it keeps and does not draw or play."""


def _problems(document: Document, left_out: bool = False) -> list[dict[str, Any]]:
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


def _checked(path: Path, left_out: bool) -> list[dict[str, Any]]:
    """What is wrong with the score of a file; one that cannot be read has that for its error."""
    try:
        document = cli_tools.read_score(path)
    except OSError as error:
        return [{"severity": "error", "line": 1, "column": 1, "message": str(error)}]
    return _problems(document, left_out)


def check(paths: Sequence[Path], as_json: bool, left_out: bool = False) -> int:
    """Report the problems of each score. 1 if any score has an error or a warning.

    With ``left_out`` it also lists, as notes that do not fail the check, what is kept in the
    text without being shown or played.
    """
    report = {str(path): _checked(path, left_out) for path in paths}
    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for path, problems in report.items():
            for problem in problems:
                print(
                    f"{path}:{problem['line']}:{problem['column']}: {problem['severity']}: "
                    f"{problem['message']}"
                )
            if not problems:
                print(f"{path}: no problems")
    failed = any(p["severity"] != "info" for problems in report.values() for p in problems)
    return 1 if failed else 0


def convert(source: Path, output: Path | None, piece: int, as_json: bool) -> int:
    """Import a file of another kind as LilyPond text, to a file or to standard output."""
    from euterpes.services.importing import FileKind, ImportFailedError, kind_of

    try:
        if kind_of(source) is FileKind.PICTURE:
            imported = _read_drawing(source)
        else:
            imported = cli_tools.importer().read(source)
    except (ImportFailedError, OSError) as error:
        return fail(f"could not convert {source}: {error}", as_json)
    if not 1 <= piece <= len(imported.texts):
        return fail(
            f"{source} holds {len(imported.texts)} pieces; there is no piece {piece}", as_json
        )
    text = imported.texts[piece - 1]
    for caution in () if as_json else _cautions(imported):
        print(f"{source.name}: {caution}", file=sys.stderr)
    if output is not None and output.suffix.lower() not in (".ly", ""):
        with tempfile.TemporaryDirectory(prefix="euterpes-convert-") as folder:
            score = Path(folder) / (source.stem + ".ly")
            score.write_text(text, encoding="utf-8", newline="")
            return export(score, output, as_json)
    return cli_tools.write(text, output, as_json, **_told_of(imported))


def _cautions(imported: Imported) -> list[str]:
    """What whoever converts a file should hear of it: the bars and the pages to look at."""
    said = []
    if imported.doubtful:
        bars = ", ".join(str(bar) for bar in imported.doubtful)
        said.append(f"compare these bars with the page: {bars}")
    if imported.unread:
        pages = ", ".join(str(page) for page in imported.unread)
        said.append(f"no music was read from these pages: {pages}")
    said += [f"page {page} was read without a part: {what}" for page, what in imported.left_out]
    return said


def _told_of(imported: Imported) -> dict[str, Any]:
    """The same for a program: what the JSON answer says of a conversion beside its text."""
    told: dict[str, Any] = {"pieces": len(imported.texts)}
    if imported.doubtful:
        told["doubtful_bars"] = list(imported.doubtful)
    if imported.unread:
        told["unread_pages"] = list(imported.unread)
    if imported.left_out:
        told["left_out"] = [{"page": page, "what": what} for page, what in imported.left_out]
    return told


def _read_drawing(source: Path) -> Imported:
    """An SVG page: the score it carries, else drawn as a picture, offscreen, and read as a scan.

    Raises:
        ImportFailedError: If it cannot be drawn or read.
        OSError: If it cannot be read.
    """
    from euterpes.services.importing import Imported

    importer = cli_tools.importer()
    copy = importer.copy_in(source)
    if copy is not None:
        return Imported((copy,), source.stem, exact=True)
    cli_tools.offscreen()
    from PySide6.QtGui import QGuiApplication

    from euterpes.ui.imports import draw_svg

    _application = QGuiApplication.instance() or QGuiApplication([APP_NAME])
    with tempfile.TemporaryDirectory(prefix="euterpes-svg-") as folder:
        page = Path(folder) / (source.stem + ".png")
        draw_svg(source, page)
        read = importer.read(page)
    return Imported(read.texts, source.stem, doubtful=read.doubtful)


def _engrave_with_lilypond(
    document: Document, output: Path, program: str, as_json: bool, folders: tuple[Path, ...] = ()
) -> int:
    """Write a PDF, PNG or SVG engraved by LilyPond, which must be installed.

    ``folders`` are where pictures the score names are found: the score's own folder.
    """
    from euterpes.adapters.lilypond import LilyPondAdapter
    from euterpes.core.engraved import EngravingError

    form = output.suffix.lower().lstrip(".")
    if form not in ("pdf", "png", "svg"):
        return fail("--engraver lilypond writes .pdf, .png or .svg files", as_json)
    engraver = LilyPondAdapter(program)
    if not engraver.available():
        return fail("LilyPond was not found: install it or give --lilypond", as_json)
    try:
        pages = engraver.engrave(document.text, form, folders=folders)
        names = [output]
        if len(pages) > 1:
            names = [
                output.with_name(f"{output.stem}-{n}{output.suffix}")
                for n in range(1, len(pages) + 1)
            ]
        for name, page in zip(names, pages, strict=True):
            name.write_bytes(page)
    except EngravingError as error:
        return fail(f"LilyPond could not engrave {output.name}:\n{error.output}", as_json)
    except OSError as error:
        return fail(f"could not write {output}: {error}", as_json)
    return done({"written": str(names[0]), "pages": len(pages)}, as_json)


def export(
    source: Path,
    output: Path,
    as_json: bool,
    engraver: str = "builtin",
    lilypond: str = "",
    copy: bool = True,
) -> int:
    """Write a score as a picture, MIDI, audio or a copy of its text, by the output's suffix.

    ``engraver`` is ``builtin`` or ``lilypond`` and chooses who sets PDF, PNG and SVG files;
    ``copy`` keeps a copy of the score inside the file written.
    """
    suffix = output.suffix.lower()
    if suffix not in EXPORTS:
        return fail(f"cannot export to {suffix or 'a file without a suffix'}", as_json)
    document = cli_tools.read_score(source)
    _tell_losses(document, suffix, as_json)
    if engraver == "lilypond":
        code = _engrave_with_lilypond(document, output, lilypond, as_json, (source.parent,))
    elif suffix in SOUNDS:
        code = render(source, output, as_json)
    else:
        try:
            _write(document, output, suffix, source.parent)
        except OSError as error:
            return fail(f"could not write {output}: {error}", as_json)
        code = done({"written": str(output), "loses": _losses(document, suffix)}, as_json)
    if code == 0 and copy and suffix != ".ly":
        try:
            _carry(output, document.text)
        except OSError as error:  # the file is written; only the copy inside it is missing
            print(f"note: no copy of the score kept in {output.name}: {error}", file=sys.stderr)
    return code


def _write(document: Document, output: Path, suffix: str, folder: Path) -> None:
    """Write a picture, MIDI, MusicXML or the text itself, by the output's suffix."""
    writers: dict[str, Callable[[], None]] = {
        **dict.fromkeys(
            (".pdf", ".png", ".jpg", ".jpeg", ".svg"),
            lambda: _picture(document, output, suffix, folder),
        ),
        **dict.fromkeys((".mid", ".midi"), lambda: _midi(document, output)),
        **dict.fromkeys((".musicxml", ".xml"), lambda: _musicxml(document, output)),
    }
    writers.get(suffix, lambda: _copy_of_text(document, output))()


def _musicxml(document: Document, output: Path) -> None:
    from euterpes.core.exporters import write_musicxml

    output.write_text(write_musicxml(document.score), encoding="utf-8", newline="")


def _copy_of_text(document: Document, output: Path) -> None:
    output.write_text(document.text, encoding="utf-8", newline="")


_FORMS = {".jpeg": "jpg", ".mid": "midi", ".midi": "midi", ".xml": "musicxml"}


def _losses(document: Document, suffix: str) -> list[str]:
    """What the format of ``suffix`` cannot hold of the score, in English."""
    from euterpes.core.conversion import losses

    return losses(document.score, _FORMS.get(suffix, suffix.lstrip(".")))


def _tell_losses(document: Document, suffix: str, as_json: bool) -> None:
    lost = _losses(document, suffix)
    if lost and not as_json:
        print(f"note: {suffix.lstrip('.')} cannot hold " + "; ".join(lost), file=sys.stderr)


def _carry(output: Path, text: str) -> None:
    """Keep a copy of the score inside an exported file, as the window does."""
    from euterpes.core import carrier

    if output.suffix.lower() == ".pdf":
        from euterpes.adapters.pdf_pages import PdfiumAttachments

        PdfiumAttachments().attach(output, text)
    else:
        carrier.embed_file(output, text)


def _soundfont_factory(path: Path, preset: str | None):  # type: ignore[no-untyped-def]
    """A synthesiser factory for a SoundFont 2 file and a ``bank:program`` preset.

    Raises:
        ValueError: If the file cannot be used or has no such preset.
    """
    from euterpes.dsp.sf2 import SoundFont
    from euterpes.dsp.soundfont import SoundfontSynth

    font = SoundFont(path)
    if preset is None:
        chosen = font.presets[0]
    else:
        try:
            bank, program = (int(part) for part in preset.split(":"))
        except ValueError:
            raise ValueError(f"the preset must be bank:program, like 0:0, not {preset!r}") from None
        found = font.find_preset(bank, program)
        if found is None:
            raise ValueError(f"{path.name} has no preset {preset}")
        chosen = found
    return lambda rate: SoundfontSynth(font, chosen, rate)


def _cannot_render(suffix: str) -> str:
    """Why sound cannot be written to a file of this suffix, or nothing when it can."""
    if suffix not in SOUNDS:
        return f"cannot render to {suffix or 'a file without a suffix'}"
    if suffix == ".mp3":
        from euterpes.adapters.mp3 import MISSING, LameEncoder

        return "" if LameEncoder().available() else f"cannot write MP3: {MISSING}"
    if suffix == ".ogg":
        from euterpes.adapters import ogg

        return "" if ogg.available() else f"cannot write Ogg: {ogg.OGG_MISSING}"
    return ""


def _write_sound(samples: np.ndarray, output: Path, suffix: str) -> None:
    """Write samples at 44.1 kHz as the suffix says."""
    if suffix == ".mp3":
        from euterpes.adapters.mp3 import LameEncoder

        output.write_bytes(LameEncoder().encode(samples, 44100))
    elif suffix == ".ogg":
        from euterpes.adapters.ogg import encode_ogg

        output.write_bytes(encode_ogg(samples, 44100))
    elif suffix == ".flac":
        from euterpes.dsp.flac import encode_flac

        output.write_bytes(encode_flac(samples, 44100))
    else:
        from euterpes.dsp.offline import write_wav

        write_wav(output, samples)


def render(
    source: Path,
    output: Path,
    as_json: bool,
    soundfont: Path | None = None,
    preset: str | None = None,
) -> int:
    """Render a score's performance as WAV, FLAC, MP3 or Ogg Vorbis, with a soundfont if given.

    FLAC keeps the WAV's samples exactly, in about half the room.
    """
    from euterpes.dsp.offline import render_score

    suffix = output.suffix.lower()
    reason = _cannot_render(suffix)
    if reason:
        return fail(reason, as_json)
    factory = None
    if soundfont is not None:
        try:
            factory = _soundfont_factory(soundfont, preset)
        except ValueError as error:  # SoundfontError is one
            return fail(str(error), as_json)
    samples = render_score(cli_tools.read_score(source).score, synth_factory=factory)
    try:
        _write_sound(samples, output, suffix)
    except OSError as error:
        return fail(f"could not write {output}: {error}", as_json)
    return done({"written": str(output), "seconds": round(len(samples) / 44100, 2)}, as_json)


def _midi(document: Document, output: Path) -> None:
    from euterpes.core.midifile import write_midi
    from euterpes.core.playback import performance
    from euterpes.core.timing import Timeline

    with output.open("wb") as target:
        write_midi(
            performance(document.score, Timeline(document.score)), target, score=document.score
        )


def _picture(document: Document, output: Path, suffix: str, folder: Path) -> None:
    """Paint the score with the program's engraver, offscreen."""
    cli_tools.offscreen()
    from PySide6.QtWidgets import QApplication

    from euterpes.core.lilypond.document import book
    from euterpes.ui.exporting import (
        export_book_pdf,
        export_jpg,
        export_pdf,
        export_png,
        export_svg,
    )
    from euterpes.ui.score_painter import image_folders
    from euterpes.ui.score_view import load_music_font

    _application = QApplication.instance() or QApplication([APP_NAME])
    image_folders[:] = [folder]  # pictures a score names are beside it, as LilyPond looks
    if suffix == ".pdf":
        scores = book(document.text)
        if len(scores) > 1:  # every score of the file, one after another, as LilyPond prints
            export_book_pdf(output, scores, load_music_font())
            return
    writer = {
        ".pdf": export_pdf,
        ".png": export_png,
        ".jpg": export_jpg,
        ".jpeg": export_jpg,
        ".svg": export_svg,
    }[suffix]
    writer(output, document.score, load_music_font())


def parser() -> argparse.ArgumentParser:
    """The command line's arguments."""
    found = argparse.ArgumentParser(
        prog="euterpes-cli", description=f"{APP_NAME} {__version__}, without a window."
    )
    found.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    found.add_argument("--json", action="store_true", help="answer in JSON")
    commands = found.add_subparsers(dest="command", required=True)
    checking = commands.add_parser("check", help="report the problems of LilyPond scores")
    checking.add_argument("scores", nargs="+", type=Path)
    checking.add_argument(
        "--left-out",
        action="store_true",
        help="also list what the text keeps but the score does not show or play",
    )
    converting = commands.add_parser(
        "convert",
        help="MusicXML, MEI, ABC, MIDI, LaTeX, a scan or a recording to LilyPond or any export",
    )
    converting.add_argument("source", type=Path)
    converting.add_argument(
        "-o",
        "--output",
        type=Path,
        help="the file to write, its kind by its suffix; LilyPond on standard output if none",
    )
    converting.add_argument(
        "--piece", type=int, default=1, help="which piece of a LaTeX, ABC or MEI file"
    )
    exporting = commands.add_parser(
        "export",
        help="a score as PDF, PNG, JPEG, SVG, MIDI, MusicXML, WAV, FLAC, MP3, Ogg or LilyPond",
    )
    exporting.add_argument("score", type=Path)
    exporting.add_argument("-o", "--output", type=Path, required=True)
    exporting.add_argument(
        "--engraver",
        choices=("builtin", "lilypond"),
        default="builtin",
        help="who sets PDF, PNG and SVG files: the built-in engraver (default) or LilyPond",
    )
    exporting.add_argument(
        "--lilypond", default="", help="LilyPond's file or folder, when it is not on the PATH"
    )
    exporting.add_argument(
        "--no-copy",
        action="store_true",
        help="leave out the copy of the score kept inside the file",
    )
    rendering = commands.add_parser("render", help="a score's sound as WAV, FLAC, MP3 or Ogg")
    rendering.add_argument("score", type=Path)
    rendering.add_argument("-o", "--output", type=Path, required=True)
    rendering.add_argument("--soundfont", type=Path, help="play it with this SoundFont 2 file")
    rendering.add_argument("--preset", help="the soundfont's preset as bank:program; default first")
    cli_tools.add_commands(commands)
    return found


def _write_utf_8() -> None:
    """Write UTF-8 wherever the output goes: Windows gives a file or a pipe its own few letters."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def _named(paths: Iterable[Path]) -> list[Path]:
    """The files named, patterns such as ``*.ly`` filled in, as Windows' shells leave them."""
    found: list[Path] = []
    for path in paths:
        matching = [] if path.exists() else sorted(glob.glob(str(path)))
        found += [Path(name) for name in matching] or [path]
    return found


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command. Returns the exit code."""
    _write_utf_8()
    arguments = parser().parse_args(argv)
    if arguments.command == "check":
        arguments.scores = _named(arguments.scores)
    source = getattr(arguments, "score", None) or getattr(arguments, "source", None)
    for path in [*getattr(arguments, "scores", []), *([source] if source else [])]:
        if not path.is_file():
            return fail(f"no such file: {path}", arguments.json)
    try:
        return _run(arguments)
    except OSError as error:  # what is written is told where it is written: this is the source
        return fail(f"could not read {source}: {error}", arguments.json)


def _run(arguments: argparse.Namespace) -> int:
    """Run the command given, its files known to be there."""
    if arguments.command == "check":
        return check(arguments.scores, arguments.json, arguments.left_out)
    handled = cli_tools.run(arguments)
    if handled is not None:
        return handled
    if arguments.command == "convert":
        return convert(arguments.source, arguments.output, arguments.piece, arguments.json)
    if arguments.command == "export":
        return export(
            arguments.score,
            arguments.output,
            arguments.json,
            arguments.engraver,
            arguments.lilypond,
            not arguments.no_copy,
        )
    return render(
        arguments.score, arguments.output, arguments.json, arguments.soundfont, arguments.preset
    )


if __name__ == "__main__":
    sys.exit(main())

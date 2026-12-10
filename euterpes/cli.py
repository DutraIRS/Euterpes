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
import json
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

from euterpes import APP_NAME, __version__, cli_tools
from euterpes.core.lilypond import Document, Severity, parse
from euterpes.core.lilypond.document import include_from

if TYPE_CHECKING:
    from euterpes.services.importing import Imported

EXPORTS = (
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".svg",
    ".mid",
    ".midi",
    ".wav",
    ".flac",
    ".mp3",
    ".ogg",
    ".musicxml",
    ".xml",
    ".ly",
)
"""The suffixes ``export`` can write."""


UNKNOWN_COMMAND = r"Unknown command \{name}, read as taking no arguments"
"""The reader's note about a command it does not know, which may come from an included file."""


def _read(path: Path) -> Document:
    text = path.read_text(encoding="utf-8")
    include_from(path.resolve().parent)  # an \include names a file beside the score
    return parse(text)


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


def check(paths: Sequence[Path], as_json: bool, left_out: bool = False) -> int:
    """Report the problems of each score. 1 if any score has an error or a warning.

    With ``left_out`` it also lists, as notes that do not fail the check, what is kept in the
    text without being shown or played.
    """
    report = {str(path): _problems(_read(path), left_out) for path in paths}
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
        return _fail(f"could not convert {source}: {error}", as_json)
    if not 1 <= piece <= len(imported.texts):
        return _fail(
            f"{source} holds {len(imported.texts)} pieces; there is no piece {piece}", as_json
        )
    text = imported.texts[piece - 1]
    if imported.words and piece == 1:
        text = _with_words(text, imported.words)
    if output is None:
        sys.stdout.write(text)
        return 0
    if output.suffix.lower() not in (".ly", ""):
        with tempfile.TemporaryDirectory(prefix="euterpes-convert-") as folder:
            score = Path(folder) / (source.stem + ".ly")
            score.write_text(text, encoding="utf-8", newline="")
            return export(score, output, as_json)
    output.write_text(text, encoding="utf-8", newline="")
    return _done({"written": str(output), "pieces": len(imported.texts)}, as_json)


def _with_words(text: str, words: tuple[str, ...]) -> str:
    r"""The score with the sentences found on its page set above the music, line by line.

    The window sets them as text over the first line, to move or edit; a file has them as a
    ``\markup`` before the ``\score``, which LilyPond prints there too.
    """
    lines = " ".join('"' + line.replace("\\", "\\\\").replace('"', '\\"') + '"' for line in words)
    block = f"\\markup \\column {{ {lines} }}\n\n"
    at = text.find("\\score")
    return text + "\n" + block if at < 0 else text[:at] + block + text[at:]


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
    return Imported(read.texts, source.stem, words=read.words)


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
        return _fail("--engraver lilypond writes .pdf, .png or .svg files", as_json)
    engraver = LilyPondAdapter(program)
    if not engraver.available():
        return _fail("LilyPond was not found: install it or give --lilypond", as_json)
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
        return _fail(f"LilyPond could not engrave {output.name}:\n{error.output}", as_json)
    except OSError as error:
        return _fail(f"could not write {output}: {error}", as_json)
    return _done({"written": str(names[0]), "pages": len(pages)}, as_json)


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
        return _fail(f"cannot export to {suffix or 'a file without a suffix'}", as_json)
    document = _read(source)
    _tell_losses(document, suffix, as_json)
    if engraver == "lilypond":
        done = _engrave_with_lilypond(document, output, lilypond, as_json, (source.parent,))
    elif suffix in (".wav", ".flac", ".mp3", ".ogg"):
        done = render(source, output, as_json)
    else:
        try:
            _write(document, output, suffix)
        except OSError as error:
            return _fail(f"could not write {output}: {error}", as_json)
        done = _done({"written": str(output), "loses": _losses(document, suffix)}, as_json)
    if done == 0 and copy and suffix != ".ly":
        try:
            _carry(output, document.text)
        except OSError as error:  # the file is written; only the copy inside it is missing
            print(f"note: no copy of the score kept in {output.name}: {error}", file=sys.stderr)
    return done


def _write(document: Document, output: Path, suffix: str) -> None:
    """Write a picture, MIDI, MusicXML or the text itself, by the output's suffix."""
    writers: dict[str, Callable[[], None]] = {
        **dict.fromkeys(
            (".pdf", ".png", ".jpg", ".jpeg", ".svg"),
            lambda: _picture(document, output, suffix),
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
    from euterpes.adapters import ogg
    from euterpes.dsp.flac import encode_flac
    from euterpes.dsp.offline import render_score, write_wav

    factory = None
    if soundfont is not None:
        try:
            factory = _soundfont_factory(soundfont, preset)
        except ValueError as error:  # SoundfontError is one
            return _fail(str(error), as_json)
    mp3 = output.suffix.lower() == ".mp3"
    if mp3:
        from euterpes.adapters.mp3 import MISSING, LameEncoder

        encoder = LameEncoder()
        if not encoder.available():
            return _fail(f"cannot write MP3: {MISSING}", as_json)
    vorbis = output.suffix.lower() == ".ogg"
    if vorbis and not ogg.available():
        return _fail(f"cannot write Ogg: {ogg.OGG_MISSING}", as_json)
    samples = render_score(_read(source).score, synth_factory=factory)
    try:
        if mp3:
            output.write_bytes(encoder.encode(samples, 44100))
        elif output.suffix.lower() == ".flac":
            output.write_bytes(encode_flac(samples, 44100))
        elif vorbis:
            output.write_bytes(ogg.encode_ogg(samples, 44100))
        else:
            write_wav(output, samples)
    except OSError as error:
        return _fail(f"could not write {output}: {error}", as_json)
    return _done({"written": str(output), "seconds": round(len(samples) / 44100, 2)}, as_json)


def _midi(document: Document, output: Path) -> None:
    from euterpes.core.midifile import write_midi
    from euterpes.core.playback import performance
    from euterpes.core.timing import Timeline

    with output.open("wb") as target:
        write_midi(
            performance(document.score, Timeline(document.score)), target, score=document.score
        )


def _picture(document: Document, output: Path, suffix: str) -> None:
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
    from euterpes.ui.score_view import load_music_font

    _application = QApplication.instance() or QApplication([APP_NAME])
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


def _done(result: dict[str, Any], as_json: bool) -> int:
    if as_json:
        print(json.dumps({"ok": True, **result}, ensure_ascii=False))
    else:
        print(f"wrote {result['written']}")
    return 0


def _fail(message: str, as_json: bool) -> int:
    if as_json:
        print(json.dumps({"ok": False, "error": message}, ensure_ascii=False))
    else:
        print(f"{APP_NAME}: {message}", file=sys.stderr)
    return 1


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


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command. Returns the exit code."""
    arguments = parser().parse_args(argv)
    source = getattr(arguments, "score", None) or getattr(arguments, "source", None)
    for path in [*getattr(arguments, "scores", []), *([source] if source else [])]:
        if not path.is_file():
            return _fail(f"no such file: {path}", arguments.json)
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

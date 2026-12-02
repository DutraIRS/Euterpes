"""A Qt-free facade over the core, for the Android app (Chaquopy calls it from Kotlin).

The Android front door is a native Kotlin and Jetpack Compose screen. It drives the same core the
desktop uses — the LilyPond reader, the live engraver, the timeline, the MIDI writer and the
library — through this module, whose functions take and give plain values: strings, numbers and
JSON text, which Chaquopy passes between Python and Kotlin as they are. Nothing here imports Qt
or the interface.

One score is open at a time; its parsed form and its timeline are kept here between calls.
"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
from collections.abc import Callable, Collection, Iterator, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from typing import Any, Protocol

from euterpes import APP_NAME, DOCS_URL, SCORE_SUFFIX, SPONSOR_URL, __version__
from euterpes.core import carrier, naming, note_colours, quest
from euterpes.core.annotations import (
    Annotation,
    anchored,
    extent,
    parse_annotations,
    positioned,
    read_annotations,
    write_annotations,
)
from euterpes.core.conversion import losses
from euterpes.core.editing.armed import BAR_TOOLS, ArmedTools
from euterpes.core.editing.bar_tools import handle_at, handles
from euterpes.core.editing.writing import drag_target, dragged_pitch, goes_sideways, pitch_steps
from euterpes.core.engraving import (
    Anchor,
    Curve,
    Glyph,
    Hit,
    Layout,
    LayoutOptions,
    Line,
    Picture,
    Place,
    Polygon,
    Primitive,
    Spacing,
    System,
    Text,
    TextStyle,
    codepoint,
    layout_score,
)
from euterpes.core.engraving.drawing import LYRIC_TOP
from euterpes.core.engraving.layout import pinned_signs
from euterpes.core.engraving.pages import page_breaks, page_top
from euterpes.core.engraving.played import bar_end, played_place
from euterpes.core.engraving.svg import write_svg
from euterpes.core.exporters import write_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.instruments import INSTRUMENTS, by_name, out_of_range_notes
from euterpes.core.library import (
    LibraryNode,
    LibraryPiece,
    display_name,
    group_tree,
    matches,
    slug_for,
    slugify,
)
from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.blank import BLANK_SCORE
from euterpes.core.lilypond.editing import (
    insert_staff,
    move_staff,
    note_language,
    part_text,
    staff_text,
)
from euterpes.core.lilypond.instrument_edits import assign_instrument, rename_staff
from euterpes.core.lilypond.note_edits import EditError
from euterpes.core.lilypond.note_edits import transpose as transpose_notes
from euterpes.core.metronome import TapTempo, clicks, marking
from euterpes.core.midifile import write_midi
from euterpes.core.model import Score, Section
from euterpes.core.parts import extract_part
from euterpes.core.pitch import Interval
from euterpes.core.playback import PlayedNote, performance
from euterpes.core.practice import Verdict
from euterpes.core.symbols import GROUPS, KEYS
from euterpes.core.take import (
    CLICK,
    Take,
    keys_until,
    marks_between,
    mistakes,
    position_at,
    sounded_notes,
    time_at,
    verdicts_until,
)
from euterpes.core.timing import Timeline
from euterpes.core.tuning import (
    STRINGS,
    SessionSummary,
    TuningLog,
    frequency_of,
    note_name,
    plain_first,
)
from euterpes.paths import (
    default_library_dir,
    default_takes_dir,
    ensure_dir,
    local_data_dir,
    resource_path,
    set_android_home,
)
from euterpes.services.app_practice import Session, calibration
from euterpes.services.importing import FileKind, Importer, ImportFailedError, kind_of
from euterpes.services.library import METADATA_FILE, Library, file_in
from euterpes.services.practice import Played

STAFF_SPACE_MM = 1.75
"""A staff space on paper, as the desktop's page view and printed pages have it."""

PAGES, SCROLL, FOLLOW = "pages", "scroll", "follow"
VIEWS = (PAGES, SCROLL, FOLLOW)
"""The three ways to show a score, as the desktop's."""
MP3_KBPS = 192
"""Constant bitrate, as the desktop's: plenty for a synthesised piano."""
STRIP_RIM = 2.0
"""The room around the music in scroll and follow, in staff spaces."""

SEED_DIR = "library_seed"
OFFERED_FILE = "offered-pieces.json"
"""Beside the library: the bundled pieces already offered to it."""
SEED_FORMATS = ("ly", "mid", "pdf")
"""What of each bundled piece goes into a new library. Audio is left out: the phone plays the
MIDI with the system's own synthesiser instead of rendering a recording."""

SOON = ("scribble",)
"""Palette commands that do nothing yet; the desktop shows them greyed, the app leaves them out."""

_DIGITS = 3


class Measurer(Protocol):
    """Measures words in the font the app draws the score's text with (a Kotlin object)."""

    def width(self, text: str, size: float) -> float:
        """How wide ``text`` of a size is, both in staff spaces."""
        ...


@dataclass(frozen=True, slots=True)
class _Open:
    """The score shown: its text, what was read from it, and where its pictures are."""

    text: str
    score: Score
    timeline: Timeline
    folder: Path | None


_open: _Open | None = None
_own: str | None = None
"""The folder, from the library's root, of the library piece that is open, which Save writes back
to; None for a new score, which is saved as a new piece under a title."""
_laid: tuple[Layout, Sheets] | None = None
"""The score shown as it was last engraved, to draw practice on."""
_taps = TapTempo()
_tuning = TuningLog()
_practice: Session | None = None
"""The practice session, made when first asked for: it reads the history from the app's folder."""
_tools = ArmedTools()
"""The tool in the hand and the notes selected on the staff."""
_journey = quest.Journey()
"""The adventure: its progress, which the app keeps, and the card it shows."""

FINGER_REACH = 1.8
"""How far from a note a tap still means it, in staff spaces: a finger is no mouse pointer."""
LEDGER_REACH = 14
"""How far from a staff's middle line a tap writes a note, in half spaces: five ledger lines."""


def bootstrap(files_dir: str) -> str:
    """Start the facade with the app's private files folder. Returns names and addresses."""
    set_android_home(files_dir)
    return json.dumps(
        {"name": APP_NAME, "version": __version__, "sponsor": SPONSOR_URL, "docs": DOCS_URL}
    )


# The library --------------------------------------------------------------------------------


def library() -> Library:
    """The library in the app's storage, with each bundled piece it was never offered added."""
    shelf = Library(default_library_dir())
    seed_library(shelf)
    return shelf


def seed_library(shelf: Library) -> int:
    """Copy each bundled piece the library lacks under its era and author. Returns how many.

    A piece offered before is not added again, so one the user deleted stays deleted; a newer
    version's new pieces are added the first time it runs.
    """
    manifest = resource_path(SEED_DIR, "manifest.json")
    entries: list[dict[str, Any]] = json.loads(manifest.read_text(encoding="utf-8"))
    record = shelf.root.parent / OFFERED_FILE
    try:
        offered = set(json.loads(record.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        offered = set()
    if all(entry["slug"] in offered for entry in entries):
        return 0
    added = 0
    for entry in entries:
        piece = LibraryPiece.from_mapping(entry)
        if piece.slug in offered or shelf.has_piece(piece.slug):
            continue
        folder = resource_path(SEED_DIR, piece.slug)
        files = {
            suffix: folder / f"{piece.slug}.{suffix}"
            for suffix in SEED_FORMATS
            if (folder / f"{piece.slug}.{suffix}").is_file()
        }
        under = "/".join(slugify(str(entry[key])) for key in ("era", "author") if entry.get(key))
        shelf.add_piece(piece, files, under=under, extras=sorted(folder.glob("*.png")))
        added += 1
    ensure_dir(record.parent)
    record.write_text(json.dumps([entry["slug"] for entry in entries]), encoding="utf-8")
    return added


def library_tree(query: str = "") -> str:
    """The library's folders and pieces as one JSON tree, folders in Title Case as on desktop.

    With a ``query``, only the pieces the desktop's search would find, in their folders.
    """
    shelf = library()
    entries = shelf.entries()
    folders = shelf.folders()
    if query.strip():
        entries = [(parts, piece) for parts, piece in entries if matches(piece, parts, query)]
        folders = []
    return json.dumps(_node(shelf, group_tree(entries, folders=folders), ()))


def _node(shelf: Library, node: LibraryNode, parts: tuple[str, ...]) -> dict[str, Any]:
    return {
        "name": display_name(node.name),
        "path": list(parts),
        "folders": [_node(shelf, folder, (*parts, folder.name)) for folder in node.folders],
        "pieces": [_piece(shelf, piece, parts) for piece in node.pieces],
    }


def _piece(shelf: Library, piece: LibraryPiece, parts: tuple[str, ...]) -> dict[str, Any]:
    details = [piece.composer, piece.catalogue, piece.year, ", ".join(piece.character)]
    details += [piece.source, piece.licence]
    pdf = file_in(shelf.root.joinpath(*parts, piece.slug), "pdf")
    return {
        "slug": piece.slug,
        "path": "/".join((*parts, piece.slug)),
        "title": piece.title or display_name(piece.slug),
        "composer": piece.composer,
        "details": [line for line in details if line],
        "pdf": "" if pdf is None else str(pdf),
    }


def _folder_of(shelf: Library, key: str) -> Path | None:
    """The folder of a piece, by its path from the library's root or by its slug alone."""
    named = shelf.root / key
    return named if (named / METADATA_FILE).is_file() else shelf.find(key)


def _score_of(shelf: Library, key: str) -> Path:
    folder = _folder_of(shelf, key)
    path = None if folder is None else file_in(folder, "ly")
    if path is None:
        raise FileNotFoundError(f"the library has no score for {key}")
    return path


def open_piece(key: str) -> str:
    """Open a library piece's LilyPond text, as :func:`open_text` does.

    ``key`` is the piece's path from the library's root, or its slug alone. The library is the
    player's own, the pieces it began with included: a piece opened from it is saved back where
    it is. (The desktop opens a copy instead, since its Save can write anywhere on the computer;
    a phone keeps its scores in the library.) The JSON says so, as ``own``.

    Raises:
        FileNotFoundError: If the library has no LilyPond text for the piece.
    """
    global _own
    shelf = library()
    path = _score_of(shelf, key)
    annotations = read_annotations(path)
    shown = json.loads(open_text(path.read_text(encoding="utf-8"), str(path.parent)))
    _own = path.parent.relative_to(shelf.root).as_posix()
    return json.dumps({**shown, "own": True, "annotations": [item.json() for item in annotations]})


def preview_piece(key: str, measurer: Measurer | None = None) -> str:
    """A library piece engraved on A4 sheets, as :func:`engrave` does, for the page's preview.

    For a piece without a PDF; the score shown on the Write page is left alone.
    """
    path = _score_of(library(), key)
    text = path.read_text(encoding="utf-8")
    score = parse(text).score
    return _engraved(_Open(text, score, Timeline(score), path.parent), Paper(), measurer)[0]


def library_change(action: str, path: str, argument: str = "") -> str:
    """Change the library's folders, as the desktop's page does.

    ``action`` is ``new category`` (inside ``path``, named ``argument``), ``rename category``,
    ``remove category`` (an empty one), ``rename piece`` (``argument`` its new title),
    ``remove piece`` (deleted with every file in it) or ``move`` (into the category
    ``argument``). Paths are from the library's root. Returns JSON with an ``error``, empty when
    it was done.
    """
    shelf = library()
    parts = tuple(part for part in path.split("/") if part)
    folder = shelf.root.joinpath(*parts)
    try:
        if action == "new category":
            shelf.make_folder(parts, argument)
        elif action == "rename category":
            _followed(parts, shelf.rename_folder(parts, argument))
        elif action == "remove category":
            shelf.remove_folder(parts)
        elif action == "rename piece":
            new = shelf.rename_piece(parts[-1], argument, folder)
            _followed(parts, (*parts[:-1], new))
        elif action == "remove piece":
            if not (folder / METADATA_FILE).is_file():
                raise FileNotFoundError(path)
            shutil.rmtree(folder)
            _followed(parts, None)
        elif action == "move":
            into = tuple(part for part in argument.split("/") if part)
            _followed(parts, shelf.move(parts, into))
        else:
            raise ValueError(f"unknown change: {action}")
    except FileExistsError:
        return json.dumps({"error": "A folder of that name is already there."})
    except (OSError, ValueError) as error:
        return json.dumps({"error": f"The library could not be changed: {error}"})
    return json.dumps({"error": ""})


def _followed(old: tuple[str, ...], new: tuple[str, ...] | None) -> None:
    """Keep Save pointing at the open piece when it, or a folder holding it, moves or goes."""
    global _own, _open
    if _own is None:
        return
    own = tuple(_own.split("/"))
    if own[: len(old)] != old:
        return
    if new is None:
        _own = None
        return
    shelf = library()
    if len(own) == len(old) and old[-1] != new[-1]:  # a renamed piece
        _own = "/".join(new)
    else:
        _own = "/".join((*new, *own[len(old) :]))
    if _open is not None:
        _open = replace(_open, folder=shelf.root / _own)


def read_import(path: str) -> str:
    """Read a file of music to add to the library: LilyPond, MusicXML, MIDI or LaTeX.

    Returns JSON with its ``text`` and a first guess at its ``title`` and ``composer`` for the
    player to put right, or an ``error``.
    """
    file = Path(path)
    if kind_of(file) not in (FileKind.LILYPOND, FileKind.MUSICXML, FileKind.MIDI, FileKind.TEX):
        return json.dumps(
            {"error": "Android reads LilyPond, MusicXML, MIDI and LaTeX files for now."}
        )
    try:
        text = Importer().read(file).texts[0]
    except (ImportFailedError, OSError) as error:
        return json.dumps({"error": str(error)})
    score = parse(text).score
    return json.dumps(
        {
            "error": "",
            "text": text,
            "title": score.title or file.stem,
            "composer": score.header_field("composer"),
        }
    )


def add_piece(text: str, details: str, folder: str = "") -> str:
    """Add a piece to the library, with the details the player gave (JSON), under ``folder``.

    ``details`` holds ``title``, ``composer``, ``catalogue``, ``year``, ``character`` (words
    separated by commas), ``source`` and ``licence``. The piece keeps its LilyPond text and its
    MIDI. Returns JSON with its ``path`` and ``title``.
    """
    given = {key: str(value).strip() for key, value in json.loads(details).items()}
    shelf = library()
    title = given.get("title") or "Score"
    composer = given.get("composer", "")
    piece = LibraryPiece(
        slug=shelf.unique_slug(slug_for(composer, title)),
        title=title,
        composer=composer,
        catalogue=given.get("catalogue", ""),
        year=given.get("year", ""),
        character=tuple(
            word.strip() for word in given.get("character", "").split(",") if word.strip()
        ),
        source=given.get("source", ""),
        licence=given.get("licence", ""),
    )
    under = "/".join(slugify(part) for part in folder.split("/") if part.strip())
    score = parse(text).score
    with tempfile.TemporaryDirectory(prefix="euterpes-add-") as scratch:
        written = Path(scratch) / f"{piece.slug}{SCORE_SUFFIX}"
        written.write_text(text, encoding="utf-8")
        sound = Path(scratch) / f"{piece.slug}.mid"
        with sound.open("wb") as target:
            write_midi(performance(score, Timeline(score)), target, score=score)
        shelf.add_piece(piece, {SCORE_SUFFIX.lstrip("."): written, "mid": sound}, under)
    kept = f"{under}/{piece.slug}" if under else piece.slug
    return json.dumps({"path": kept, "title": title})


def new_score() -> str:
    """Start a new score from the desktop's own, as :func:`open_text` does."""
    global _own
    _own = None
    return open_text(BLANK_SCORE)


def save_score(text: str, annotations_json: str | None = None) -> str:
    """Save the text over the library piece that is open. Returns JSON with its slug.

    A PDF of the piece shows it as it was, so it goes; the preview engraves the score instead.

    Raises:
        RuntimeError: If the score is new: it needs :func:`save_new` first.
    """
    shelf = library()
    folder = shelf.root / _own if _own else None
    path = file_in(folder, SCORE_SUFFIX.lstrip(".")) if folder and folder.is_dir() else None
    if folder is None or path is None:
        raise RuntimeError("the score is not in the library yet")
    annotations = parse_annotations(annotations_json) if annotations_json is not None else None
    annotations_changed = annotations is not None and annotations != read_annotations(path)
    if path.read_text(encoding="utf-8") != text or annotations_changed:
        (folder / f"{folder.name}.pdf").unlink(missing_ok=True)
    path.write_text(text, encoding="utf-8")
    if annotations is not None:
        write_annotations(path, annotations)
    return json.dumps({"slug": folder.name})


def save_new(text: str, title: str, folder: str = "", annotations_json: str | None = None) -> str:
    """Save the text as a new piece of the library, in ``folder`` or at its top.

    ``folder`` is a path of the library's folders, as the desktop's "add to library" asks for it
    (``romantic/chopin``); each part is made kebab-case. Pictures beside the score come too.
    Later saves go to the new piece. Returns JSON with its slug and title.
    """
    global _own, _open
    shelf = library()
    annotations = parse_annotations(annotations_json) if annotations_json is not None else None
    name = title.strip() or "Score"
    piece = LibraryPiece(
        slug=shelf.unique_slug(slugify(name) or "score"),
        title=name,
        composer=parse(text).score.header_field("composer"),
    )
    beside = _open.folder if _open is not None else None
    pictures = sorted(beside.glob("*.png")) if beside is not None else []
    under = "/".join(slugify(part) for part in folder.split("/") if part.strip())
    with tempfile.TemporaryDirectory(prefix="euterpes-save-") as scratch:
        written = Path(scratch) / f"{piece.slug}{SCORE_SUFFIX}"
        written.write_text(text, encoding="utf-8")
        shelf.add_piece(piece, {SCORE_SUFFIX.lstrip("."): written}, under, pictures)
    if annotations is not None:
        write_annotations(shelf.root / under / piece.slug / written.name, annotations)
    _own = f"{under}/{piece.slug}" if under else piece.slug
    if _open is not None:  # its pictures are now looked for in the new piece's folder
        _open = replace(_open, folder=shelf.root / _own)
    return json.dumps({"slug": piece.slug, "title": name})


# The score ----------------------------------------------------------------------------------


def open_text(text: str, folder: str = "") -> str:
    """Read LilyPond text and make it the score shown. Returns what the screen shows of it.

    ``folder`` is where pictures the score names are looked for.
    """
    global _open
    document = parse(text)
    score = document.score
    _open = _Open(text, score, Timeline(score), Path(folder) if folder else None)
    problems = sum(1 for item in document.diagnostics if item.severity is Severity.ERROR)
    return json.dumps(
        {
            "title": score.title,
            "composer": score.header_field("composer"),
            "seconds": round(_open.timeline.duration, _DIGITS),
            "problems": problems,
            "text": text,
        }
    )


def _current() -> _Open:
    if _open is None:
        raise RuntimeError("no score is open")
    return _open


@dataclass(frozen=True, slots=True)
class Paper:
    """A sheet of paper and its blank rim, in millimetres."""

    width: float = 210.0
    height: float = 297.0
    margin: float = 20.0

    def spaces(self) -> tuple[float, float, float]:
        """Its width, height and margin in staff spaces."""
        return (
            self.width / STAFF_SPACE_MM,
            self.height / STAFF_SPACE_MM,
            self.margin / STAFF_SPACE_MM,
        )


@dataclass(frozen=True, slots=True)
class ScoreLook:
    """The choices of Options that change how the score is engraved and its notes named.

    Spaces are free room in staff spaces, with the desktop's usual values; ``accidentals`` and
    ``names`` are the reading aids that colour notes; ``spelling`` is how notes are named
    (``letters`` or ``solfege``).
    """

    line_space: float = 8.0
    staff_space: float = 7.0
    title_gap: float = 1.2
    subtitle_gap: float = 0.6
    accidentals: bool = False
    names: bool = False
    spelling: str = naming.LETTERS


_look = ScoreLook()


def score_look(options: str = "{}") -> str:
    """Take the choices of Options from the next engraving on.

    ``options`` is :class:`ScoreLook`'s fields as JSON; a field left out has its usual value.
    """
    global _look
    _look = ScoreLook(**json.loads(options))
    return ""


def _named(name: str) -> str:
    return naming.named(name, _look.spelling)


def _tints(score: Score) -> list[list[Any]]:
    """The notes the reading aids colour, as ``[event, note, key]``.

    Note -1 is the event's own parts (its stem and flag), coloured when all its notes take one
    colour.
    """
    notes = note_colours.note_keys(score, _look.accidentals, _look.names)
    events = note_colours.event_keys(score, _look.accidentals, _look.names)
    return [
        *([event, note, key] for (event, note), key in notes.items()),
        *([event, -1, key] for event, key in events.items()),
    ]


def engrave(
    width_mm: float = 210.0,
    height_mm: float = 297.0,
    margin_mm: float = 20.0,
    measurer: Measurer | None = None,
    view: str = PAGES,
    line: float = 0.0,
    constant: bool = False,
    keep: bool = True,
    annotations_json: str = "[]",
) -> str:
    """Engrave the score shown in one of the desktop's three views.

    ``view`` is "pages" (sheets of the paper given), "scroll" (one long strip of lines, each
    ``line`` staff spaces wide) or "follow" (one endless line, without the titles, to slide past
    a cursor that stays put). ``constant`` spaces the notes by time, so the cursor moves at one
    speed. With ``keep`` false (a file being written) the sheets shown, which taps are read
    against, stay as they were.

    Returns JSON with the ``view``; the sheet's size in staff spaces (in scroll and follow the
    one sheet holds all the music); ``paper``, the width of the paper given, which a view fits
    its zoom to; each page's primitives in staff spaces from the sheet's top left corner (see
    :func:`primitive_json`); the cursor's table (see :func:`cursor_table`); the notes' ``tints``;
    and in follow the ``signs`` held at the left (see :func:`held_signs`). ``measurer``
    measures the score's words in the app's font.
    """
    global _laid
    paper = Paper(width_mm, height_mm, margin_mm)
    shown, laid = _engraved(
        _current(), paper, measurer, view, line, constant, parse_annotations(annotations_json)
    )
    if keep:
        _laid = laid
    return shown


def _engraved(
    opened: _Open,
    paper: Paper,
    measurer: Measurer | None,
    view: str = PAGES,
    line: float = 0.0,
    constant: bool = False,
    annotations: Sequence[Annotation] = (),
) -> tuple[str, tuple[Layout, Sheets]]:
    """A score engraved for a view, as JSON, with the layout and sheets it was made of."""
    if view not in VIEWS:
        raise ValueError(f"no such view: {view}")
    width, height, margin = paper.spaces()
    if view != SCROLL or line <= 0:
        line = width - 2 * margin
    text_width = None if measurer is None else _measure_with(measurer)
    options = LayoutOptions(
        width=max(line, 20.0),
        spacing=Spacing.CONSTANT_SPEED if constant else Spacing.ENGRAVED,
        system_distance=_look.line_space,
        staff_distance=_look.staff_space,
        title=view != FOLLOW,
        single_line=view == FOLLOW,
        title_gap=_look.title_gap,
        subtitle_gap=_look.subtitle_gap,
        text_width=text_width,
        picture_ratio=lambda written: _picture_ratio(opened, written),
    )
    layout = layout_score(opened.score, options, opened.timeline.written_seconds)
    left = min((system.left for system in layout.systems), default=0.0)
    if view == PAGES:
        # Instrument names hang into the margin; a phone's narrow one cannot hold them, and
        # they keep to the sheet.
        sheets = Sheets(page_breaks(layout, height - 2 * margin), max(margin - left, 0.5), margin)
        sheet = (width, height)
    else:
        sheets = Sheets([list(layout.systems)], max(STRIP_RIM - left, 0.5), STRIP_RIM)
        right = max([layout.width, *(system.right for system in layout.systems)])  # titles too
        sheet = (right + sheets.dx + STRIP_RIM, layout.height + 2 * STRIP_RIM)
    placed = [
        _page(layout, systems, number, sheets, opened.folder)
        for number, systems in enumerate(sheets.pages)
    ]
    shown = json.dumps(
        {
            "view": view,
            "width": _r(sheet[0]),
            "height": _r(sheet[1]),
            "paper": _r(width),
            "line": _r(line),
            "space_mm": STAFF_SPACE_MM,
            "pages": placed,
            "annotations": _annotation_sheets(annotations, layout, sheets),
            "signs": held_signs(opened.score, layout, sheets) if view == FOLLOW else [],
            "cursor": cursor_table(opened.score, opened.timeline, layout, sheets),
            "tints": _tints(opened.score),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return shown, (layout, sheets)


def _annotation_sheets(
    annotations: Sequence[Annotation], layout: Layout, sheets: Sheets
) -> list[dict[str, Any]]:
    """Place each annotation on the page holding its current position."""
    starts = [page_top(list(systems), page) for page, systems in enumerate(sheets.pages)]
    placed = []
    for original in annotations:
        item = positioned(original, layout)
        box = layout.boxes.get(item.anchor) if item.anchor is not None else None
        if box is None and 0 <= item.pane < len(sheets.pages):
            page = item.pane
        else:
            y = (box.top + box.bottom) / 2 if box else item.points[0][1]
            page = max((index for index, top in enumerate(starts) if top <= y), default=0)
        dy = sheets.dy(page)
        shown = item.json()
        shown["pane"] = page
        shown["points"] = [[_r(x + sheets.dx), _r(y + dy)] for x, y in item.points]
        placed.append(shown)
    return placed


def _anchor_on_page(item: Annotation, layout: Layout, sheets: Sheets, page: int) -> Annotation:
    starts = [page_top(list(systems), number) for number, systems in enumerate(sheets.pages)]
    top = starts[page]
    bottom = starts[page + 1] if page + 1 < len(starts) else float("inf")
    boxes = {
        number: box
        for number, box in layout.boxes.items()
        if top <= (box.top + box.bottom) / 2 < bottom
    }
    item = replace(item, pane=page, anchor=None, origin=(0.0, 0.0))
    return anchored(item, replace(layout, boxes=boxes))


def annotation_create(
    number: int,
    kind: str,
    page: int,
    points_json: str,
    text: str = "",
    colour: str = "",
    width: float = 0.2,
    opacity: float = 1.0,
) -> str:
    """Create an annotation from points on a currently displayed sheet."""
    if _laid is None:
        raise RuntimeError("the score has not been engraved")
    layout, sheets = _laid
    if page < 0 or page >= len(sheets.pages):
        raise ValueError("the annotation's page is not displayed")
    points = json.loads(points_json)
    item = Annotation.from_json(
        {
            "number": number,
            "kind": kind,
            "points": [[float(x) - sheets.dx, float(y) - sheets.dy(page)] for x, y in points],
            "text": text,
            "pane": page,
            "colour": colour,
            "width": width,
            "opacity": opacity,
        }
    )
    return json.dumps(_anchor_on_page(item, layout, sheets, page).json())


def annotation_move(
    item_json: str, dx: float, dy: float, from_page: int = -1, to_page: int = -1
) -> str:
    """Move an annotation in the currently displayed layout and re-anchor it."""
    if _laid is None:
        raise RuntimeError("the score has not been engraved")
    layout, sheets = _laid
    if from_page != -1 or to_page != -1:
        if not (0 <= from_page < len(sheets.pages) and 0 <= to_page < len(sheets.pages)):
            raise ValueError("the annotation's page is not displayed")
        dy += sheets.dy(from_page) - sheets.dy(to_page)
    item = positioned(Annotation.from_json(json.loads(item_json)), layout)
    moved = replace(item, points=tuple((x + dx, y + dy) for x, y in item.points))
    result = (
        _anchor_on_page(moved, layout, sheets, to_page) if to_page >= 0 else anchored(moved, layout)
    )
    return json.dumps(result.json())


def held_signs(score: Score, layout: Layout, sheets: Sheets) -> list[dict[str, Any]]:
    """What follow holds still at the left while the line slides under it.

    The clefs, keys, time and staff lines, as ``{"from": x, "right": x, "items": [...]}``: from
    where on the sheet they are in force, where they end, and their primitives. One entry for
    each place they change, in order, the first from 0.
    """
    if not layout.systems:
        return []
    system = layout.systems[0]
    dy = sheets.dy(0)
    found: list[dict[str, Any]] = []
    held: tuple[Primitive, ...] | None = None
    for bar in score.bars:
        items, right = pinned_signs(score, system, bar.start)
        if items == held:
            continue
        held = items
        place = layout.cursor(bar.start)
        shown = (primitive_json(item.moved(sheets.dx, dy)) for item in items)
        found.append(
            {
                "from": 0.0 if not found or place is None else _r(place.x + sheets.dx),
                "right": _r(right + sheets.dx),
                "items": [item for item in shown if item is not None],
            }
        )
    return found


def _measure_with(measurer: Measurer) -> Callable[[str, float], float]:
    return lambda text, size: float(measurer.width(text, size))


def _page(
    layout: Layout, systems: Sequence[System], number: int, sheets: Sheets, folder: Path | None
) -> dict[str, Any]:
    """One sheet's primitives, moved onto it: the header on the first, then its lines."""
    items: list[Primitive] = list(layout.header) if number == 0 else []
    for system in systems:
        items.extend(system.items)
    dy = sheets.dy(number)
    found = (primitive_json(item.moved(sheets.dx, dy), folder) for item in items)
    return {"items": [item for item in found if item is not None]}


def _r(value: float) -> float:
    return round(value, _DIGITS)


def primitive_json(item: Primitive, folder: Path | None = None) -> list[Any] | None:
    """One primitive as a short JSON list, its kind first; None for a picture not found.

    - ``["g", x, y, codepoint, scale, event, note]``: a glyph of the music font, origin on the
      baseline; the event and note it draws (-1 for none), for taps and the selection.
    - ``["l", x1, y1, x2, y2, width, event]``: a line with flat ends: a stem has its event.
    - ``["p", x1, y1, x2, y2, ...]``: a filled polygon.
    - ``["c", x0, y0, x1, y1, x2, y2, x3, y3, thickness]``: a tie or slur.
    - ``["t", x, y, text, size, anchor, style, justify, url]``: words on a baseline; anchor is
      ``l``, ``c`` or ``r``, style ``r``, ``b`` or ``i``; the address it links to, or empty.
    - ``["i", x, y, height, path, anchor]``: a picture's file, top at y.
    """
    match item:
        case Glyph():
            event = -1 if item.event_id is None else item.event_id
            note = -1 if item.note is None else item.note
            return ["g", _r(item.x), _r(item.y), codepoint(item.name), _r(item.scale), event, note]
        case Line():
            event = -1 if item.event_id is None else item.event_id
            return ["l", _r(item.x1), _r(item.y1), _r(item.x2), _r(item.y2), _r(item.width), event]
        case Polygon():
            return ["p", *(_r(value) for point in item.points for value in point)]
        case Curve():
            points = (item.start, item.control1, item.control2, item.end)
            return ["c", *(_r(value) for point in points for value in point), _r(item.thickness)]
        case Text():
            return _text_json(item)
        case Picture():
            path = find_picture(item.path, folder)
            if path is None:
                return None
            return ["i", _r(item.x), _r(item.y), _r(item.height), str(path), _ANCHORS[item.anchor]]
    return None


_ANCHORS = {Anchor.LEFT: "l", Anchor.CENTRE: "c", Anchor.RIGHT: "r"}
_STYLES = {TextStyle.REGULAR: "r", TextStyle.BOLD: "b", TextStyle.ITALIC: "i"}


def _text_json(item: Text) -> list[Any]:
    return [
        "t",
        _r(item.x),
        _r(item.y),
        item.text,
        _r(item.size),
        _ANCHORS[item.anchor],
        _STYLES[item.style],
        _r(item.justify),
        item.url,
    ]


def find_picture(written: str, folder: Path | None) -> Path | None:
    """The file a score's picture names: as written, beside the score, or with the seed scores."""
    candidates = [Path(written)] if Path(written).is_absolute() else []
    folders = [folder] if folder is not None else []
    folders.append(resource_path(SEED_DIR, "seikilos-epitaph"))  # the opening score's picture
    candidates += [place / written for place in folders]
    return next((path for path in candidates if path.is_file()), None)


def _picture_ratio(opened: _Open, written: str) -> float:
    """How wide a picture is per unit of height, from its PNG header; 0.75 if unknown."""
    path = find_picture(written, opened.folder)
    if path is None:
        return 0.75
    with path.open("rb") as file:
        head = file.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return 0.75
    width, height = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    return width / height if height else 0.75


# Editing ------------------------------------------------------------------------------------


def palette() -> str:
    """The desktop's palette: each ribbon tab's captioned groups of symbols, and every key.

    Android keeps note groups on Write. Symbols that do nothing yet are left out.
    """
    groups = [
        {
            "caption": group.caption,
            "tab": "write" if group.tab == "notes" else group.tab,
            "symbols": [[s.command, s.glyph, s.tip] for s in group if s.command not in SOON],
        }
        for group in GROUPS
    ]
    return json.dumps({"groups": groups, "keys": [list(key) for key in KEYS]}, ensure_ascii=False)


def set_text(text: str) -> str:
    """The score's text as typed in the text panel: read it again, as :func:`open_text` does."""
    folder = _open.folder if _open is not None else None
    return open_text(text, str(folder) if folder is not None else "")


def staff_tool(command: str) -> str:
    """A palette symbol or a button of the ribbon: arm it, stop it, or do it to the selection.

    Returns JSON with whether the text ``changed``, the ``chosen`` events, the ``armed`` tool's
    command (or null), whether a span tool is ``waiting`` for its last note, a ``message`` to
    show, a ``sound`` (a MIDI pitch, or null) and, when the text changed, the new ``text`` and
    what :func:`open_text` tells of the score.
    """
    return _staff(lambda held: held.tool(command))


def staff_word(text: str, hyphen: bool = False, step: int = 0) -> str:
    """Write what the box open on a note holds, then go on ``step`` notes (0: close it).

    Answers as :func:`staff_tool` does.
    """
    return _staff(lambda held: held.type_word(text, hyphen, step))


def staff_entry_place() -> str:
    """Where the box for words stands on the sheets last engraved, as JSON.

    ``[page, x, y]`` is the middle of its top, in staff spaces, under the note's staff as the
    desktop opens it; ``[]`` with no box open.
    """
    _tools.open(_current().text)
    entry = _tools.entry
    if entry is None or _laid is None:
        return "[]"
    layout, sheets = _laid
    box = layout.box_of(entry.event)
    event = next((e for e in _tools.score.events() if e.id == entry.event), None)
    if box is None or event is None:
        return "[]"
    middle = (box.top + box.bottom) / 2
    for number, systems in enumerate(sheets.pages):
        for system in systems:
            if system.start <= event.onset <= system.end and system.staff_tops:
                # The note's staff: the lowest top line not far below the note itself.
                above = [top for top in system.staff_tops if top <= middle + 3]
                if middle > system.staff_tops[-1] + 12:
                    continue
                staff = max(above) if above else system.staff_tops[0]
                x = (box.left + box.right) / 2 + sheets.dx
                return json.dumps([number, _r(x), _r(staff + LYRIC_TOP - 1.6 + sheets.dy(number))])
    return "[]"


def staff_stop() -> str:
    """Put the armed tool down and forget the selection, as :func:`staff_tool` tells it."""

    def stop(held: ArmedTools) -> None:
        held.stop()
        held.sweep(())

    return _staff(stop)


def staff_tap(page: int, x: float, y: float, hold: bool = False) -> str:
    """A tap on a sheet, in its staff spaces; with ``hold`` it adds a note to the selection.

    Answers as :func:`staff_tool` does. A tap is read against the sheets last engraved.
    """

    def tap(held: ArmedTools) -> None:
        found = _on_layout(page, x, y)
        if found is None:
            return
        layout, shown, at_x, at_y = found
        if held.armed in BAR_TOOLS and not hold and _tap_sign(held, layout, at_x, at_y):
            return
        hit = layout.event_at(at_x, at_y)
        if hit is not None and hit.note is None and held.writes():
            hit = None  # writing: a tap on a rest puts the note into it, at the tap's pitch
        if hit is None and not held.writes():
            hit = _near(layout, at_x, at_y)
        if hit is not None:
            held.press(hit.event_id, -1 if hit.note is None else hit.note, extend=hold)
        elif not hold or held.armed in BAR_TOOLS:
            held.place(_place(held, layout, shown, at_x, at_y), extend=hold)

    return _staff(tap)


def _tap_sign(held: ArmedTools, layout: Layout, x: float, y: float) -> bool:
    """Whether a tap fell on a ⊕ of the Bar tool armed, which then adds its bar."""
    signs = handles(layout, held.score.bars, held.armed == "bar one")
    sign = handle_at(signs, x, y, FINGER_REACH)
    if sign is not None:
        held.insert_bar(sign.index, sign.staff)
    return sign is not None


def _place(held: ArmedTools, layout: Layout, shown: set[int], x: float, y: float) -> Place | None:
    """The place on the staff under a tap on a sheet showing those lines, or None off the music.

    With a Bar tool it is in the bar under the finger: near a bar's end the nearest moment is
    the next bar's.
    """
    place = layout.place_at(x, y)
    if place is None or place.system not in shown or abs(place.step) > LEDGER_REACH:
        return None
    position = layout.position_at(x, y) if held.armed in BAR_TOOLS else None
    return place if position is None else replace(place, position=position)


def staff_box(page: int, x1: float, y1: float, x2: float, y2: float) -> str:
    """A box drawn on a sheet from one corner to the other, as :func:`staff_tool` tells it.

    An armed tool works on every note it touches; at rest they are added to the selection.
    """

    def box(held: ArmedTools) -> None:
        first, second = _on_layout(page, x1, y1), _on_layout(page, x2, y2)
        if first is None or second is None:
            return
        layout = first[0]
        left, right = sorted((first[2], second[2]))
        top, bottom = sorted((first[3], second[3]))
        mine = {
            event_id
            for box, event_id, _note in layout.targets
            if box.right >= left and box.left <= right and box.bottom >= top and box.top <= bottom
        }
        held.sweep(sorted(mine), extend=True)

    return _staff(box)


def staff_drag(page: int, x1: float, y1: float, x2: float, y2: float, drop: bool = False) -> str:
    """A note dragged on a sheet from one point to another with the Move tool.

    While it is held, returns JSON with the ``ghost`` where the note would land, ``[page, x, y]``,
    and its ``name`` and ``sound``, or an empty object. With ``drop``, the note moves, and the
    answer is :func:`staff_tool`'s.
    """
    found, end = _on_layout(page, x1, y1), _on_layout(page, x2, y2)
    opened = _current()
    hit = (
        None
        if found is None
        else found[0].event_at(found[2], found[3]) or _near(found[0], found[2], found[3])
    )
    if found is None or end is None or hit is None or hit.note is None:
        return _staff(lambda held: None) if drop else "{}"
    layout = found[0]
    note = hit.note
    start = layout.place_at(found[2], found[3])
    across, down = x2 - x1, y2 - y1
    steps = round(-down * 2)
    cross, landing = None, 0
    if start is not None:
        _tools.open(opened.text)
        cross, steps, landing = drag_target(
            _tools.score,
            layout,
            (hit.event_id, hit.note),
            (start.staff, start.system),
            steps,
            frozenset(_tools.chosen),
        )
    if cross is None and goes_sideways(across, down):
        place = layout.place_at(end[2], end[3])
        if drop:
            if place is None:
                return _staff(lambda held: None)
            kept = pitch_steps(True, down, steps)
            return _staff(lambda held: held.shift(hit.event_id, place.position, note, kept))
        if place is None or start is None:
            return "{}"
        at = layout.cursor(place.position)
        if at is None:
            return "{}"
        system = layout.systems[at.system]
        y = found[3] + system.staff_tops[0] - layout.systems[start.system].staff_tops[0]
        return _ghost(at.system, at.x, y, "", None)
    if drop:
        return _staff(lambda held: held.drag(hit.event_id, note, steps, cross))
    if start is None:
        return "{}"
    system = layout.systems[start.system]
    numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
    top = system.staff_tops[numbers.index(start.staff if cross is None else cross)]
    event = next(e for e in opened.score.events() if e.id == hit.event_id)
    staff = next(s for s in opened.score.staves if any(event in v.events for v in s.voices))
    pitch = dragged_pitch(staff, event, event.notes[hit.note].pitch, steps)
    box = layout.box_of(hit.event_id)
    x = found[2] if box is None else (box.left + box.right) / 2
    name, octave = note_name(pitch.midi)
    return _ghost(start.system, x, top + 2 - landing / 2, f"{_named(name)}{octave}", pitch.midi)


def _ghost(system: int, x: float, y: float, name: str, sound: int | None) -> str:
    """Where a dragged note shows, on its sheet."""
    assert _laid is not None
    _layout, sheets = _laid
    page = next(
        number
        for number, systems in enumerate(sheets.pages)
        if any(item.index == system for item in systems)
    )
    shown = [page, _r(x + sheets.dx), _r(y + sheets.dy(page))]
    return json.dumps({"ghost": shown, "name": name, "sound": sound}, ensure_ascii=False)


def staff_bar_drag(page: int, x1: float, y1: float, x2: float, y2: float) -> str:
    """A bar dragged onto another with a Bar tool, as :func:`staff_tool` tells it."""

    def drop(held: ArmedTools) -> None:
        start, end = _on_layout(page, x1, y1), _on_layout(page, x2, y2)
        if start is None or end is None:
            return
        layout = start[0]
        place = layout.place_at(start[2], start[3])
        source = _bar_under(held.score, layout, start[2], start[3])
        target = _bar_under(held.score, layout, end[2], end[3])
        if place is not None and source is not None and target is not None and source != target:
            held.drop_bar(source, target, place.staff)

    return _staff(drop)


def _bar_under(score: Score, layout: Layout, x: float, y: float) -> int | None:
    """The index of the bar under a point of the layout, or None off the music."""
    position = layout.position_at(x, y)
    if position is None:
        place = layout.place_at(x, y)
        if place is None:
            return None
        position = place.position
    return next((i for i, bar in enumerate(score.bars) if bar.start <= position < bar.end), None)


def staff_marks() -> str:
    """What a Bar tool shows on the sheets last engraved, as JSON.

    ``handles`` are the ⊕ signs ``[page, x, y]``, and ``tint`` the bars chosen as rectangles
    ``[page, left, top, right, bottom]``, in staff spaces. Both are empty without a Bar tool.
    """
    _tools.open(_current().text)
    signs: list[list[float]] = []
    tint: list[list[float]] = []
    if _laid is not None and _tools.armed in BAR_TOOLS:
        layout, sheets = _laid
        pages = {s.index: number for number, systems in enumerate(sheets.pages) for s in systems}
        for sign in handles(layout, _tools.score.bars, _tools.armed == "bar one"):
            page = pages[sign.system]
            signs.append([page, _r(sign.x + sheets.dx), _r(sign.y + sheets.dy(page))])
        for system, left, top, right, bottom in _chosen_bands(layout, _tools):
            page = pages[system]
            dy = sheets.dy(page)
            tint.append(
                [page, _r(left + sheets.dx), _r(top + dy), _r(right + sheets.dx), _r(bottom + dy)]
            )
    return json.dumps({"handles": signs, "tint": tint})


def _chosen_bands(
    layout: Layout, held: ArmedTools
) -> Iterator[tuple[int, float, float, float, float]]:
    """The chosen bars as (line, left, top, right, bottom), on their one staff if they have one."""
    scope = held.bars.scope
    chosen = None if scope is None else held.bars.chosen()
    if scope is None or chosen is None:
        return
    start, end = held.score.bars[chosen[0]].start, held.score.bars[chosen[1]].end
    lines = [s for s in layout.systems if s.end > start and s.start < end and s.staff_tops]
    for system, band in zip(lines, layout.bands(start, end), strict=True):
        left, top, right, bottom = band
        if scope >= 0:
            numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
            if scope not in numbers:
                continue
            line = system.staff_tops[numbers.index(scope)]
            top, bottom = line - 1.5, line + 5.5
        yield system.index, left, top, right, bottom


def _on_layout(page: int, x: float, y: float) -> tuple[Layout, set[int], float, float] | None:
    """A point of a sheet in the layout: it, the lines on that sheet, and the point's x and y."""
    if _laid is None:
        return None
    layout, sheets = _laid
    if not 0 <= page < len(sheets.pages):
        return None
    shown = {system.index for system in sheets.pages[page]}
    return layout, shown, x - sheets.dx, y - sheets.dy(page)


def _near(layout: Layout, x: float, y: float) -> Hit | None:
    """The note head or rest nearest a point, within a finger's reach."""
    best: tuple[float, Hit] | None = None
    for box, event_id, note in layout.targets:
        distance = (x - (box.left + box.right) / 2) ** 2 + (y - (box.top + box.bottom) / 2) ** 2
        if distance < FINGER_REACH**2 and (best is None or distance < best[0]):
            best = (distance, Hit(event_id, note))
    return None if best is None else best[1]


def _staff(act: Callable[[ArmedTools], None]) -> str:
    """Do something with the tools to the score shown, and tell what came of it."""
    opened = _current()
    _tools.open(opened.text)
    act(_tools)
    done = _tools.done()
    changed = done.text != opened.text
    shown = json.loads(set_text(done.text)) if changed else {}
    shown.update(
        changed=changed,
        chosen=done.chosen,
        armed=done.armed,
        waiting=done.waiting,
        message=done.message,
        sound=done.sound,
        entry=None
        if done.entry is None
        else {"kind": done.entry.kind, "event": done.entry.event, "text": done.entry.text},
    )
    return json.dumps(shown, ensure_ascii=False)


# Instruments --------------------------------------------------------------------------------


def instruments() -> str:
    """The instruments a staff can be given, and the staves of the score shown, as JSON."""
    staves = [
        {
            "number": staff.number,
            "label": staff.instrument or staff.name or f"Staff {staff.number + 1}",
            "instrument": staff.instrument,
            "range": (
                None
                if not (
                    instrument := next(
                        (item for item in INSTRUMENTS if item.name == staff.instrument), None
                    )
                )
                else {
                    "lowest": str(instrument.lowest),
                    "highest": str(instrument.highest),
                    "out": len(out_of_range_notes(staff, instrument)),
                }
            ),
        }
        for staff in _current().score.staves
    ]
    return json.dumps(
        {"instruments": [item.name for item in INSTRUMENTS], "staves": staves}, ensure_ascii=False
    )


def add_instrument(name: str) -> str:
    """Add a staff for an instrument beside the score's staves, as :func:`edit` tells it."""
    opened = _current()
    staff = staff_text(by_name(name), opened.score, note_language(opened.text))
    text = insert_staff(opened.text, staff).apply(opened.text)
    return _edited(opened, text, f"Added a staff for {name}")


def change_instrument(staff: int, name: str) -> str:
    """Make a staff played by an instrument (name, sound, clef, transposition), as :func:`edit`."""
    opened = _current()
    change = assign_instrument(opened.text, staff, len(opened.score.staves), by_name(name))
    if change is None:
        refusal = "That staff's instrument cannot be changed safely in this text."
        return _edited(opened, opened.text, refusal)
    return _edited(opened, change.apply(opened.text), f"The staff now plays the {name}.")


def rename_instrument(staff: int, name: str) -> str:
    """Set the displayed title of a staff without changing its music or instrument."""
    opened = _current()
    change = rename_staff(opened.text, staff, len(opened.score.staves), name.strip())
    if change is None:
        return _edited(opened, opened.text, "That staff could not be renamed safely.")
    return _edited(opened, change.apply(opened.text), f"Named the staff {name.strip()}.")


def move_instrument(staff: int, step: int) -> str:
    """Move one staff up or down in the score."""
    opened = _current()
    change = move_staff(opened.text, staff, step, len(opened.score.staves))
    if change is None:
        return _edited(opened, opened.text, "That staff cannot move.")
    return _edited(opened, change.apply(opened.text), "Moved the staff.")


def extract_instrument_part(staff: int) -> str:
    """Return one staff as standalone LilyPond text."""
    opened = _current()
    cut = part_text(opened.text, staff, len(opened.score.staves))
    if cut is not None:
        return json.dumps({"error": "", "text": cut})
    try:
        return json.dumps({"error": "", "text": write_score(extract_part(opened.score, staff))})
    except ValueError as error:
        return json.dumps({"error": str(error), "text": ""})


def transpose_score(interval: str) -> str:
    """Transpose the open score by a written interval."""
    opened = _current()
    try:
        change = transpose_notes(parse(opened.text), _parse_interval(interval))
    except (ValueError, KeyError, EditError) as error:
        return json.dumps({"error": str(error)})
    return _edited(opened, change.apply(opened.text), "Transposed the score.")


def _parse_interval(written: str) -> Interval:
    """Read the compact interval form used by the desktop transpose dialog."""
    qualities = {"P": 0, "M": 0, "m": -1, "A": 1, "d": -1}
    spoken = written.strip()
    for word, sign in (("up ", "+"), ("down ", "-")):
        if spoken.lower().startswith(word):
            spoken = sign + spoken[len(word) :].strip()
    found = re.fullmatch(r"([+-]?)([PMmAd])(\d{1,2})", spoken)
    if found is None:
        raise ValueError(f"{written!r} is not an interval such as +M3, -P5 or m2")
    sign, quality, number_text = found.groups()
    number = int(number_text)
    steps = number - 1
    perfect = steps % 7 in {0, 3, 4}
    if number < 1 or (quality in "Mm" and perfect) or (quality == "P" and not perfect):
        raise ValueError(f"{written!r} is not a valid interval")
    base = (0, 2, 4, 5, 7, 9, 11)[steps % 7] + 12 * (steps // 7)
    shift = qualities[quality] + (-1 if quality == "d" and not perfect else 0)
    direction = -1 if sign == "-" else 1
    return Interval(direction * steps, direction * (base + shift))


def _edited(opened: _Open, text: str, message: str) -> str:
    """Show a changed text, with nothing chosen, and say what was done."""
    shown = json.loads(set_text(text))
    shown.update(chosen=[], message=message, changed=text != opened.text)
    return json.dumps(shown, ensure_ascii=False)


# Playback -----------------------------------------------------------------------------------


def write_midi_file(
    path: str, percent: int = 100, metronome: bool = False, count_in: int = 0, silent: str = ""
) -> str:
    """Write the score shown as a MIDI file to play, at a tempo in per cent of the written one.

    ``metronome`` writes a click on every beat of the score; ``count_in`` bars of clicks come
    before the music (with or without the metronome, as on the desktop). ``silent`` (a JSON
    list of staff numbers) leaves those staves out: the part the player practices.

    Returns JSON with the length of the performance at that tempo, in seconds; ``lead``, the
    seconds of count-in at the start of the file; and the ``clicks`` heard, each as
    ``[seconds of the file, accented, beat of its bar]``.
    """
    opened = _current()
    stretch = 100.0 / percent
    left_out = set(json.loads(silent)) if silent else set()
    notes = [
        note for note in performance(opened.score, opened.timeline) if note.staff not in left_out
    ]
    heard = [
        click
        for click in clicks(opened.score, opened.timeline, count_in)
        if metronome or click.time < 0
    ]
    lead = max([0.0, *(-click.time for click in heard)])
    knocks = [((click.time + lead) * stretch, click.accent, click.beat) for click in heard]
    with Path(path).open("wb") as target:
        if percent == 100 and not heard:
            write_midi(notes, target, score=opened.score)
        else:  # moved in time, with no tempo marks of its own to contradict it
            write_midi(
                [_moved(item, lead, stretch) for item in notes],
                target,
                clicks=[(at, accent) for at, accent, _beat in knocks],
            )
    return json.dumps(
        {
            "seconds": round(opened.timeline.duration * stretch, _DIGITS),
            "lead": round(lead * stretch, _DIGITS),
            "clicks": [[_r(at), accent, beat] for at, accent, beat in knocks],
        }
    )


def _moved(played: PlayedNote, lead: float, factor: float) -> PlayedNote:
    start, end = (played.start + lead) * factor, (played.end + lead) * factor
    return replace(played, start=start, end=end)


# Practice -----------------------------------------------------------------------------------


def _session() -> Session:
    global _practice
    if _practice is None:
        _practice = Session(local_data_dir(), default_takes_dir())
    return _practice


def practice_about() -> str:
    """The parts and bars of the score shown, and what to practice next, as JSON."""
    return json.dumps(_session().about(_current().score), ensure_ascii=False)


def practice_bars(replay: bool = False) -> str:
    """A bar after every note head, as long as its note lasts.

    On the sheets last engraved, or with ``replay`` on those of the recording shown.

    Returns JSON rows ``[event, page, x, end, y]`` in staff spaces of the sheet.
    """
    if replay:
        if _replay is None:
            return "[]"
        score, laid = _replay[1], _replay[2]
    elif _laid is None:
        return "[]"
    else:
        score, laid = _current().score, _laid
    layout, sheets = laid
    events = {event.id: event for event in score.events() if not event.grace}
    rows = []
    for box, event_id, note in layout.targets:
        event = events.get(event_id)
        end = None if note is None or event is None else bar_end(layout, event)
        if event is None or end is None or end - box.right < 0.4:
            continue
        index = layout.system_of(event.onset)
        if index is None:
            continue
        page, dy = _on_sheet(sheets, index)
        x, y = box.right + sheets.dx, (box.top + box.bottom) / 2 + dy
        rows.append([event_id, page, _r(x), _r(end + sheets.dx), _r(y)])
    return json.dumps(rows)


def _on_sheet(sheets: Sheets, system: int) -> tuple[int, float]:
    """The sheet a line of music is on, and what is added to its heights there."""
    page = next(
        number
        for number, systems in enumerate(sheets.pages)
        if any(line.index == system for line in systems)
    )
    return page, sheets.dy(page)


def _shadow(
    laid: tuple[Layout, Sheets] | None,
    score: Score,
    practiced: Collection[int],
    played: Sequence[Played],
    cursor: Fraction,
) -> list[list[float | None]]:
    """The notes played, as ``[page, x, y, end or null, ledger]`` on the sheets laid out.

    A key still held reaches where the music is, the ``cursor``.
    """
    if laid is None:
        return []
    layout, sheets = laid
    staves = [staff for staff in score.staves if staff.number in practiced]
    rows: list[list[float | None]] = []
    for note in played:
        end = note.end
        if end is None and cursor > note.start:
            end = cursor
        place = played_place(layout, staves, note.pitch, note.start, end)
        if place is None:
            continue
        page, dy = _on_sheet(sheets, place.system)
        reach = None if place.end is None else _r(place.end + sheets.dx)
        ledger = int(abs(place.steps) > 5)
        rows.append([page, _r(place.x + sheets.dx), _r(place.y + dy), reach, ledger])
    return rows


def practice_start(options: str) -> str:
    """Begin a practice run of the score shown, with the choices given.

    ``options`` is JSON: see
    :meth:`~euterpes.services.app_practice.Session.start`. Returns the run's state as JSON.
    """
    return json.dumps(_session().start(_current().score, json.loads(options)), ensure_ascii=False)


def practice_tick(played: str = "[]", frames: str = "[]") -> str:
    """Judge what was played since the last tick and move the run on.

    ``played`` and ``frames`` are JSON, as :meth:`~euterpes.services.app_practice.Session.tick`
    takes them. Returns the run's state as JSON.
    """
    session = _session()
    state = session.tick(json.loads(played), json.loads(frames))
    state["shadow"] = _shadow(
        _laid, _current().score, session.staves, session.played, session.cursor
    )
    return json.dumps(state, ensure_ascii=False)


def practice_calibration(taps: str) -> str:
    """What taps along with the calibration's clicks (JSON seconds) say of the input delay."""
    return json.dumps(calibration(json.loads(taps)))


def practice_keep(microphone: str = "", age: float = 0.0) -> str:
    """Keep the recording of the run that ended, if one was made.

    ``microphone`` is the app's recording of it, a WAV file begun ``age`` seconds ago, or empty.
    Returns whether a take was kept, as JSON.
    """
    kept = _session().keep(Path(microphone) if microphone else None, age)
    return json.dumps(kept is not None)


# The recordings -----------------------------------------------------------------------------

_replay: tuple[Take, Score, tuple[Layout, Sheets], Timeline] | None = None
"""The recording shown: the take, its score, how that is laid out, and its timeline."""


def _take_folder(name: str) -> Path:
    root = _session().takes.root
    folder = root / name
    if folder.parent.parent != root:
        raise ValueError(f"not a recording: {name}")
    return folder


def recordings() -> str:
    """The recorded runs, the newest first, as JSON."""
    store = _session().takes
    found = [
        {
            "folder": folder.relative_to(store.root).as_posix(),
            "name": take.name or take.title,
            "created": take.created,
            "duration": _r(take.duration),
        }
        for folder, take in store.folders()
    ]
    return json.dumps(found, ensure_ascii=False)


def recording_open(folder: str, width_mm: float, height_mm: float, measurer: Measurer) -> str:
    """Show a recording: its score engraved on sheets, its length and what did not go right.

    Returns JSON with ``sheets`` (as :func:`engrave` gives them), ``duration`` and ``mistakes``,
    each with the ``time`` to go to, the ``note`` name, the ``verdict`` and the ``bar`` or null.
    """
    global _replay
    take = _session().takes.load(_take_folder(folder))
    score = parse(take.score).score
    opened = _Open(take.score, score, Timeline(score), None)
    margin = width_mm * 20.0 / 210.0 if width_mm >= 150 else 6.0
    shown, laid = _engraved(opened, Paper(width_mm, height_mm, margin), measurer)
    _replay = (take, score, laid, opened.timeline)
    wrong = []
    for mark in mistakes(take):
        bar = score.bar_at(opened.timeline.locate(max(mark.position, 0.0)).position)
        name, octave = note_name(mark.pitch)
        when = mark.time
        if mark.verdict is Verdict.MISSED:  # judged late: go to where it was due
            when = time_at(take, mark.position)
        wrong.append(
            {
                "time": _r(when),
                "note": f"{_named(name)}{octave}",
                "verdict": mark.verdict.value,
                "bar": None if bar is None else bar.number,
            }
        )
    return json.dumps(
        {"sheets": json.loads(shown), "duration": _r(take.duration), "mistakes": wrong},
        ensure_ascii=False,
    )


def recording_show(now: float, since: float = -1.0) -> str:
    """The recording as it was at ``now``, in its seconds.

    Returns JSON with ``seconds`` (where the music was), ``marks`` so far, the notes ``judged``
    after ``since`` (for their effects; none when ``since`` is negative) and the ``shadow`` of
    what was played.
    """
    if _replay is None:
        raise RuntimeError("no recording is shown")
    take, score, laid, timeline = _replay

    def written(seconds: float) -> Fraction:
        return timeline.locate(max(seconds, 0.0)).position

    played = []
    for pitch, start, end in keys_until(take, now):
        begin = position_at(take, start)
        if begin < 0:
            continue  # pressed during the count-in: it has no place on the page
        released = None if end is None else written(position_at(take, end))
        played.append(Played(pitch, written(begin), released))
    seconds = position_at(take, now)
    fresh = () if since < 0 else marks_between(take, since, now)
    return json.dumps(
        {
            "seconds": _r(seconds),
            "marks": {str(key): value.value for key, value in verdicts_until(take, now).items()},
            "judged": [[mark.verdict.value, mark.event_id] for mark in fresh],
            "shadow": _shadow(laid, score, take.staves, played, written(seconds)),
        }
    )


def recording_sound(folder: str) -> str:
    """What a recording sounds like, for the app to render.

    Returns JSON with ``notes`` ``[start, end, pitch, velocity]``, ``clicks`` ``[time,
    accented]``, the ``microphone`` recording's path (or empty) and when it begins (``offset``).
    """
    store = _session().takes
    where = _take_folder(folder)
    take = store.load(where)
    microphone = store.microphone(where) if take.microphone is not None else None
    return json.dumps(
        {
            "notes": [
                [_r(start), _r(end), pitch, velocity]
                for start, end, pitch, velocity in sounded_notes(take, microphone is None)
            ],
            "clicks": [[_r(e.time), e.accent] for e in take.sounds if e.kind == CLICK],
            "duration": _r(take.duration),
            "microphone": "" if microphone is None else str(microphone),
            "offset": take.microphone or 0.0,
        }
    )


def recording_rename(folder: str, name: str) -> str:
    """Give a recording a name of the player's own."""
    _session().takes.rename(_take_folder(folder), name)
    return ""


def recording_delete(folder: str) -> str:
    """Delete a recording."""
    _session().takes.delete(_take_folder(folder))
    return ""


def practice_stop() -> str:
    """Stop the run where it is. Returns its state as JSON."""
    return json.dumps(_session().stop(), ensure_ascii=False)


def practice_leave() -> str:
    """Stop any run and drop its marks, as when the Practice page is left."""
    _session().clear()
    return ""


def practice_forget() -> str:
    """Delete the practice history; returns what :func:`practice_about` does."""
    _session().forget()
    return practice_about()


# Export -------------------------------------------------------------------------------------


class Outliner(Protocol):
    """Gives the outlines of the music font's glyphs, from the font the app draws with."""

    def outline(self, point: int) -> str:
        """A glyph's outline as SVG path data, one staff space to the unit (see svg.Outline)."""
        ...


PICTURE_WIDTH = 120.0
"""The width of a line of music in SVG and PNG pictures, in staff spaces, as on the desktop."""


def _picture_layout(opened: _Open, measurer: Measurer | None) -> Layout:
    """The whole score laid out as one tall picture, as the desktop's SVG and PNG exports are."""
    options = LayoutOptions(
        width=PICTURE_WIDTH,
        system_distance=_look.line_space,
        staff_distance=_look.staff_space,
        title_gap=_look.title_gap,
        subtitle_gap=_look.subtitle_gap,
        text_width=None if measurer is None else _measure_with(measurer),
        picture_ratio=lambda written: _picture_ratio(opened, written),
    )
    return layout_score(opened.score, options)


def engrave_picture(measurer: Measurer | None = None, annotations_json: str = "[]") -> str:
    """The whole score as one tall picture, for a PNG: :func:`engrave`'s JSON with one sheet."""
    opened = _current()
    layout = _picture_layout(opened, measurer)
    annotations = parse_annotations(annotations_json)
    left, top, right, bottom = extent(
        annotations, layout, None if measurer is None else _measure_with(measurer)
    )
    items = [*layout.header, *(item for system in layout.systems for item in system.items)]
    found = (primitive_json(item.moved(-left, -top), opened.folder) for item in items)
    return json.dumps(
        {
            "width": _r(right - left),
            "height": _r(bottom - top),
            "space_mm": STAFF_SPACE_MM,
            "pages": [{"items": [item for item in found if item is not None]}],
            "annotations": _annotation_sheets(
                annotations, layout, Sheets([layout.systems], -left, -top)
            ),
            "cursor": [],
            "tints": _tints(opened.score),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def export_svg(
    outliner: Outliner, measurer: Measurer | None = None, annotations_json: str = "[]"
) -> str:
    """The whole score as the text of one SVG picture, with the glyphs as outlines."""
    opened = _current()

    def picture(written: str) -> tuple[bytes, float] | None:
        path = find_picture(written, opened.folder)
        return None if path is None else (path.read_bytes(), _picture_ratio(opened, written))

    return write_svg(
        _picture_layout(opened, measurer),
        lambda point: str(outliner.outline(point)),
        picture,
        title=opened.score.title,
        annotations=parse_annotations(annotations_json),
        text_width=None if measurer is None else _measure_with(measurer),
    )


def export_musicxml() -> str:
    """The score shown as MusicXML text, as the desktop exports it."""
    return write_musicxml(_current().score)


def export_losses(kind: str) -> str:
    """What exporting the score to a format (``midi``, ``png``…) would lose, as JSON words."""
    return json.dumps(losses(_current().score, kind))


def export_carry(path: str) -> bool:
    """Keep a copy of the score's text inside a file just exported, as the desktop does.

    Opening it again then loses nothing. False for a format that cannot carry a copy.
    """
    return carrier.embed_file(Path(path), _current().text)


def encode_mp3(source: str, target: str, rate: int) -> str:
    """Encode raw 16-bit mono samples (the file ``source``) as an MP3 file, with LAME.

    The sound is rendered in Kotlin and passed through files, so no array crosses the bridge.
    Returns "" when it is written, else why it could not be.
    """
    try:
        import lameenc  # LAME's own Android build, from Chaquopy's index (android/app)
    except ImportError:
        return "the MP3 encoder is not in this build"
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(MP3_KBPS)
    encoder.set_in_sample_rate(rate)
    encoder.set_channels(1)
    encoder.set_quality(2)
    sound = Path(source).read_bytes()
    Path(target).write_bytes(bytes(encoder.encode(sound) + encoder.flush()))
    return ""


def performance_notes() -> str:
    """Every note the score plays, as JSON rows ``[start, end, pitch, velocity, staff]``.

    Times are seconds at the written tempo. The app renders them as audio with the desktop's
    additive synthesiser, which it carries in Kotlin (numpy has no place on the phone yet).
    """
    opened = _current()
    return json.dumps(
        [
            [_r(item.start), _r(item.end), item.pitch, item.velocity, item.staff]
            for item in performance(opened.score, opened.timeline)
        ]
    )


@dataclass(frozen=True, slots=True)
class Sheets:
    """Lines of music placed on sheets: which lines each sheet holds and how they are moved.

    Attributes:
        pages: The lines of each sheet.
        dx: What is added to a layout x to place it on its sheet, in staff spaces.
        margin: The sheet's blank rim, in staff spaces.
    """

    pages: Sequence[Sequence[System]]
    dx: float
    margin: float

    def dy(self, number: int) -> float:
        """What is added to a layout y to place it on sheet ``number``."""
        return self.margin - page_top(list(self.pages[number]), number)


def cursor_table(
    score: Score, timeline: Timeline, layout: Layout, sheets: Sheets
) -> list[list[float]]:
    """Where the playback cursor is through the performance.

    One row ``[seconds, page, line, x, top, bottom, bar]`` for every moment of every line each
    time it is played, in time order, in staff spaces on its sheet, with the number of the bar
    it is in. Between two rows of the same line the cursor moves evenly; from one line to the
    next it jumps.
    """
    page_of = {
        system.index: number for number, systems in enumerate(sheets.pages) for system in systems
    }
    last_bar = score.bars[-1].number if score.bars else 0
    rows = []
    for index, section in enumerate(_sections(score)):
        for system, position, x in _stops(layout, section):
            place = layout.cursor(system.start)
            if place is None:
                continue
            number = page_of[system.index]
            dy = sheets.dy(number)
            bar = score.bar_at(position)
            rows.append(
                [
                    _r(timeline.seconds_in(index, position)),
                    float(number),
                    float(system.index),
                    _r(x + sheets.dx),
                    _r(place.top + dy),
                    _r(place.bottom + dy),
                    float(bar.number if bar is not None else last_bar),
                ]
            )
    return rows


def _sections(score: Score) -> tuple[Section, ...]:
    """The sections in play order; a piece without any is one section from start to end."""
    if score.play_order:
        return score.play_order
    return (Section(Fraction(0), score.length),) if score.length else ()


def _stops(layout: Layout, section: Section) -> Iterator[tuple[System, Fraction, float]]:
    """Each moment of the lines that a section plays, with its line and its x, in order."""
    for system in layout.systems:
        if system.end < section.start or system.start > section.end:
            continue
        for stop in system.stops:
            if section.start <= stop.position <= section.end:
                yield system, stop.position, stop.x


# The metronome and the tuner ----------------------------------------------------------------


def tap(seconds: float) -> float:
    """Record a tap on the Tap button at a time in seconds; the tempo found, or 0 after one."""
    return _taps.tap(seconds) or 0.0


def tempo_word(per_minute: float) -> str:
    """The Italian word for a tempo, such as ``Andante``."""
    return marking(per_minute)


def tuner_strings(reference: float = 440.0) -> str:
    """Each instrument's open strings, with their names and frequencies at a tuning of A4."""
    return json.dumps(
        {key: [_note(midi, reference) for midi in strings] for key, strings in STRINGS.items()},
        ensure_ascii=False,
    )


def note(midi: int, reference: float = 440.0) -> str:
    """A note's name, octave and frequency at a tuning of A4, as JSON."""
    return json.dumps(_note(midi, reference), ensure_ascii=False)


def note_names() -> str:
    """Every MIDI note's names with their octaves, the one without an accidental first."""
    return json.dumps(
        [[f"{_named(name)}{octave}" for name, octave in plain_first(m)] for m in range(128)],
        ensure_ascii=False,
    )


def tuning_add(readings: str, unfolded: bool = False) -> str:
    """Add readings (JSON rows ``[seconds, cents]``) to the tuning session.

    ``unfolded`` says the cents are the distance to a goal note. Returns the session's chart as
    JSON: ``slice`` (seconds a point stands for), ``readings`` and the ``summary`` or null.
    """
    for seconds, cents in json.loads(readings):
        _tuning.add(float(seconds), float(cents), unfolded=unfolded)
    return json.dumps(
        {
            "slice": _tuning.slice_seconds,
            "readings": [[_r(at), _r(cents)] for at, cents in _tuning.readings],
            "summary": _summary(_tuning.summary()),
        }
    )


def tuning_end() -> str:
    """End the tuning session: its summary as JSON (or null), and start afresh."""
    summary = _tuning.summary()
    _tuning.clear()
    return json.dumps(_summary(summary))


def _summary(summary: SessionSummary | None) -> dict[str, Any] | None:
    if summary is None:
        return None
    return {
        "minutes": _r(summary.minutes),
        "share": _r(summary.in_tune_share),
        "drift": _r(summary.drift_per_minute),
        "trend": summary.trend,
    }


def _note(midi: int, reference: float) -> dict[str, Any]:
    name, octave = note_name(midi)
    hertz = _r(frequency_of(midi, reference))
    return {"midi": midi, "name": _named(name), "octave": octave, "hz": hertz}


# The adventure ------------------------------------------------------------------------------

QUEST_WORDS: dict[str, tuple[str, str, str]] = {
    # chapter: the task, the hint on a phone, the hint on a tablet
    "silence": (
        "Tap Play and let the old song sound, just to hear the strings again.",
        "Play is at the left of the bar under the page.",
        "Play is at the left of the bar along the bottom.",
    ),
    "feather": (
        "Edit the music: change any note in the text, like d4 to e4.",
        "On Write, the Text button at the top shows the text. Pause a moment after typing; "
        "the score follows.",
        "The music is the text on the left; Text, on the View tab, shows and hides it. Pause "
        "a moment after typing; the score follows.",
    ),
    "eye": (
        "Turn on Edit, then tap a note in the score to choose it.",
        "Edit is the pencil at the top of Write. The Text button there brings the score back.",
        "Edit is the pencil at the top right of Write. Then tap any notehead.",
    ),
    "stones": (
        "With the Move hand, drag a note up or down on the staff to change it.",
        "Move is chosen for you. Put a finger on a notehead, slide it up or down and let go. "
        "Undo puts it back.",
        "Move, the hand on the Write tab, is chosen for you. Put a finger on a notehead, slide "
        "it up or down and let go. Undo puts it back.",
    ),
    "crack": (
        "Break a note (type zz4 in the text), then mend the text again.",
        "The Text button at the top of Write shows the text. Delete zz4, or press Undo, to "
        "mend it.",
        "Type in the text on the left. Delete zz4, or press Undo, to mend it.",
    ),
    "pulse": (
        "Turn on the metronome.",
        "Tap the tempo in the bar under the page, then tick Metronome.",
        "Metronome is beside the tempo, in the bar along the bottom.",
    ),
    "tempo": (
        "Change the tempo to anything other than 100 per cent.",
        "Tap the tempo in the bar under the page for − and +. It changes the speed without "
        "changing the score.",
        "The − and + beside Tempo, in the bar along the bottom, change the speed without "
        "changing the score.",
    ),
    "chorus": (
        "Open Practice, choose your part and tap Start practicing.",
        "Practice is in the bar along the bottom. Play on the keys on screen, a MIDI keyboard "
        "or into the microphone.",
        "Practice is in the rail on the left. Play on the keys on screen, a MIDI keyboard or "
        "into the microphone.",
    ),
    "fork": (
        "Open the Tuner and play its long tone, or let it listen to you.",
        "The fork in the bar under the page opens the Tuner. Long tone sounds the note shown.",
        "The Tuner is on the Tools page, in the rail on the left. Long tone sounds the note shown.",
    ),
    "glass": (
        "Zoom the score in or out.",
        "Spread or pinch two fingers on the score, or double-tap it while Edit is off.",
        "Pinch the score with two fingers, or use Smaller and Larger on the View tab.",
    ),
    "keep": (
        "Save the score so nothing is lost on the way down.",
        "Open ⋮ at the top of Write and tap Save. A new score asks for its title.",
        "Save is the disk at the top right of Write. A new score asks for its title.",
    ),
}
_QUEST_AWAY = {
    quest.DECLINE: "You can start the adventure any time from Options.",
    quest.PAUSE: "The adventure is paused. Resume it any time from Options.",
}


def quest_do(action: str, argument: str = "", wide: bool = False) -> str:
    """Do something with the adventure, and tell what to keep and what card to show.

    ``action`` is "load" (``argument`` is the progress kept last time, or nothing at the first
    start), "open" or "restart" (from Options), "check" (``argument`` is the open chapter's
    value as JSON), "show" (nothing happens: the card again, as for a screen of another width),
    or a button of the card. ``wide`` words the hints for a tablet.

    Returns JSON with the progress to keep (``saved``), whether one is ``under_way``, the
    ``card`` (or null) and a ``message`` to show.
    """
    global _journey
    message = ""
    if action == "load":
        saved = json.loads(argument) if argument else {}
        _journey = quest.Journey(
            saved.get("state", ""), saved.get("chapter", ""), list(saved.get("clues", []))
        )
        _journey.start_up()
    elif action == "open":
        _journey.open()
    elif action == "restart":
        _journey.restart()
    elif action == "check":
        _journey.check(json.loads(argument))
    elif action != "show":
        _journey.act(action)
        message = _QUEST_AWAY.get(action, "")
    return json.dumps(
        {
            "saved": {
                "state": _journey.state,
                "chapter": _journey.chapter,
                "clues": _journey.clues,
            },
            "under_way": _journey.under_way,
            "card": _quest_card(wide),
            "message": message,
        },
        ensure_ascii=False,
    )


def _quest_card(wide: bool) -> dict[str, Any] | None:
    """The card the adventure shows now: its words, picture, dots and buttons."""
    journey = _journey
    if not journey.card:
        return None
    total = len(quest.STAGES)
    card: dict[str, Any] = {"kind": journey.card, "task": "", "hint": "", "chapter": ""}
    if journey.card == quest.OFFER:
        card.update(
            _quest_face("prologue", "♪", quest.PROLOGUE),
            kicker="An optional adventure · about 10 minutes",
            title=quest.QUEST_TITLE,
            dots=[],
            primary=["Begin the adventure", quest.BEGIN],
            secondary=["Not now", quest.DECLINE],
            close=quest.DECLINE,
        )
    elif journey.card == quest.END:
        found = len(journey.clues)
        card.update(
            _quest_face("finale", "✦", quest.FINALE),
            kicker=f"You learned {found} {'skill' if found == 1 else 'skills'} of {total}",
            title="Orpheus is ready!",
            dots=quest.dots(journey.clues, total),
            primary=["The end", quest.FINISH],
            secondary=None,
            close=quest.FINISH,
        )
    else:
        stage = journey.stage
        number = quest.KEYS.index(stage.key) + 1
        card.update(kicker=f"Chapter {number} of {total}", close=quest.PAUSE)
        if journey.card == quest.CHAPTER:
            task, narrow_hint, wide_hint = QUEST_WORDS[stage.key]
            card.update(
                _quest_face(stage.key, stage.glyph, stage.story),
                title=stage.title,
                task=task,
                hint=wide_hint if wide else narrow_hint,
                chapter=stage.key,
                dots=quest.dots(journey.clues, journey.index),
                primary=None,
                secondary=["Skip this step", quest.SKIP],
            )
        else:
            card.update(
                _quest_face(stage.key, stage.glyph, stage.clue),
                title="Skill learned!",
                dots=quest.dots(journey.clues, journey.index),
                primary=["Follow the clue", quest.PROCEED],
                secondary=None,
            )
    return card


def _quest_face(name: str, glyph: str, story: Sequence[str]) -> dict[str, Any]:
    picture = resource_path("quest", f"{name}.png")
    return {
        "image": str(picture) if picture.is_file() else "",
        "glyph": glyph,
        "story": list(story),
    }

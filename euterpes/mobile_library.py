"""Android score library, imports, and saving."""

from __future__ import annotations

import json
import shutil
import tempfile
from bisect import bisect_left
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from euterpes import (
    APP_NAME,
    BUG_REPORT_URL,
    DOCS_URL,
    SCORE_SUFFIX,
    SPONSOR_URL,
    __version__,
    i18n,
)
from euterpes.core.anchors import renumbered
from euterpes.core.annotations import (
    Annotation,
    parse_annotations,
    read_annotations,
    write_annotations,
)
from euterpes.core.files import write_safely
from euterpes.core.library import (
    LibraryNode,
    LibraryPiece,
    display_name,
    group_tree,
    matches,
    slug_for,
    slugify,
)
from euterpes.core.lilypond import Diagnostic, Severity, parse
from euterpes.core.lilypond.blank import BLANK_SCORE
from euterpes.core.lilypond.document import include_from
from euterpes.core.midifile import write_midi
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline
from euterpes.i18n import N_, _, explained, n_
from euterpes.mobile_runtime import state
from euterpes.mobile_score import Measurer, Paper, _engraved, _Open
from euterpes.paths import (
    default_library_dir,
    ensure_dir,
    resource_path,
    set_android_home,
)
from euterpes.services.importing import (
    LOOK_AT,
    PARTLY,
    UNREAD,
    FileKind,
    Importer,
    ImportFailedError,
    bar_list,
    kind_of,
)
from euterpes.services.includes import included_files, with_includes
from euterpes.services.library import METADATA_FILE, Library, file_in

if TYPE_CHECKING:
    from euterpes.mobile_scan import Follower

READ_HERE = frozenset(
    {
        FileKind.LILYPOND,
        FileKind.MUSICXML,
        FileKind.MEI,
        FileKind.ABC,
        FileKind.MIDI,
        FileKind.TEX,
        FileKind.AUDIO,
    }
)
"""The files ``read_import`` reads on the phone; pictures and PDFs go to :func:`scan_picture`."""

SEED_DIR = "library_seed"
OFFERED_FILE = "offered-pieces.json"
SEED_FORMATS = ("ly", "mid", "pdf")
_DIGITS = 3
_LINE_SHOWN = 200
"""The most of its line a problem shows, in characters."""


def bootstrap(files_dir: str, language: str = "en") -> str:
    """Start the facade with the app's private files folder. Returns names and addresses.

    ``language`` is the locale the app's own words are shown in, such as ``it_IT`` or
    ``pt_BR``: the core's words (the adventure, messages) are given back in it.
    """
    set_android_home(files_dir)
    i18n.load(i18n.resolve(None, language))
    return json.dumps(
        {
            "name": APP_NAME,
            "version": __version__,
            "sponsor": SPONSOR_URL,
            "docs": DOCS_URL,
            "report": BUG_REPORT_URL,
        }
    )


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
    a phone keeps its scores in the library.) The JSON says so, as ``own``, and where Save
    writes, as ``owner``: the piece's path from the library's root.

    Raises:
        FileNotFoundError: If the library has no LilyPond text for the piece.
    """
    shelf = library()
    path = _score_of(shelf, key)
    annotations = read_annotations(path)
    shown = json.loads(open_text(path.read_text(encoding="utf-8"), str(path.parent)))
    owner = path.parent.relative_to(shelf.root).as_posix()
    state().owner = owner
    marks = [item.json() for item in annotations]
    return json.dumps({**shown, "own": True, "owner": owner, "annotations": marks})


def open_file(path: str, folder: str = "") -> str:
    r"""Open a LilyPond file's own text, as the desktop does, from the app's copy of the file.

    A file that is not UTF-8 text is refused, never read with its letters replaced: Save writes
    the text back over the file. The open score is then left as it was. ``folder`` is where the
    app has put copies of the files the score ``\include``\ s, once the player let it read them.

    Returns JSON as :func:`open_text` does, with an ``error``, empty when it was opened.

    Raises:
        OSError: If the file cannot be read.
    """
    file = Path(path)
    try:
        text = file.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        refused = ImportFailedError(N_("{name} is not UTF-8 text"), name=file.name)
        return json.dumps({"error": explained(refused)})
    return json.dumps({"error": "", **json.loads(open_text(text, folder))})


def open_draft(text: str, owner: str = "", folder: str = "") -> str:
    """Show again a score the app was left with unsaved, from the draft it kept.

    ``owner`` is the library piece Save wrote to, by its path from the library's root, or ""
    for none; ``folder``, for none, is where the app keeps the files the score includes.
    Returns JSON as :func:`open_text` does, with ``owner``: that path while the piece is still
    there, so that Save writes to it again, and "" otherwise, so that Save asks for a title.
    """
    piece = library().root / owner
    there = bool(owner) and piece.is_dir() and file_in(piece, "ly") is not None
    shown = json.loads(open_text(text, str(piece) if there else folder))
    state().owner = owner if there else None
    return json.dumps({**shown, "owner": owner if there else ""})


def preview_piece(key: str, measurer: Measurer | None = None) -> str:
    """A library piece engraved on A4 sheets, as :func:`engrave` does, for the page's preview.

    For a piece without a PDF; the score shown on the Write page is left alone. The app calls
    this on a thread of its own, beside the other calls, so that they need not wait for it:
    nothing they change may be changed here.
    """
    path = _score_of(Library(default_library_dir()), key)  # listed, so the library is seeded
    # The reader looks for included files beside the open score, which this is not.
    text = with_includes(path.read_text(encoding="utf-8"), path.parent)
    score = parse(text).score
    opened = _Open(text, score, Timeline(score), path.parent)
    return _engraved(opened, Paper(), measurer, cached_views=False)[0]


def library_change(action: str, path: str, argument: str = "") -> str:
    """Change the library's folders, as the desktop's page does.

    ``action`` is ``new category`` (inside ``path``, named ``argument``), ``rename category``,
    ``remove category`` (an empty one), ``rename piece`` (``argument`` its new title),
    ``remove piece`` (deleted with every file in it) or ``move`` (into the category
    ``argument``). Paths are from the library's root. Returns JSON with an ``error``, empty when
    it was done, and the ``owner``: where Save now writes the open score, "" when it is in no
    piece (it never was, or its piece was just removed), so that Save asks for a title.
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
        return _answered(_("A folder of that name is already there."))
    except (OSError, ValueError) as error:
        words = _("The library could not be changed: {error}").format(error=explained(error))
        return _answered(words)
    return _answered("")


def _answered(error: str) -> str:
    """What :func:`library_change` returns."""
    return json.dumps({"error": error, "owner": state().owner or ""})


def _followed(old: tuple[str, ...], new: tuple[str, ...] | None) -> None:
    """Keep Save pointing at the open piece when it, or a folder holding it, moves or goes."""
    mobile = state()
    if mobile.owner is None:
        return
    own = tuple(mobile.owner.split("/"))
    if own[: len(old)] != old:
        return
    if new is None:
        mobile.owner = None
        return
    mobile.owner = "/".join((*new, *own[len(old) :]))
    if mobile.opened is not None:
        mobile.opened = replace(mobile.opened, folder=library().root / mobile.owner)


def read_import(path: str) -> str:
    """Read a file of music to add to the library, or a recording.

    LilyPond, MusicXML, MEI, ABC, MIDI and LaTeX are read as on the desktop; a recording comes
    as a WAV file (the app decodes the others to WAV first, with Android's decoders).

    Returns JSON with its ``text`` and a first guess at its ``title`` and ``composer`` for the
    player to put right, or an ``error``. A file that holds several pieces, as a LaTeX document
    may, gives each in ``pieces`` (its ``text``, ``title`` and ``composer``), for the player to
    choose one as the desktop asks; the first is also given on its own. A recording takes a
    while (it is listened to as the desktop listens): call this away from the screen's thread.
    """
    from euterpes.adapters.sound_files import SoundFiles

    file = Path(path)
    if kind_of(file) not in READ_HERE or (
        kind_of(file) is FileKind.AUDIO and file.suffix.lower() != ".wav"
    ):
        return json.dumps({"error": _("Android cannot read this kind of file.")})
    try:
        texts = Importer(listener=SoundFiles()).read(file).texts
    except (ImportFailedError, OSError) as error:
        return json.dumps({"error": explained(error)})
    pieces = [_piece_read(text, file.stem) for text in texts]
    return json.dumps({"error": "", **pieces[0], "pieces": pieces})


def scan_picture(path: str, models: str, drawn: str = "", follower: Follower | None = None) -> str:
    """Read the music of a photographed or scanned page, or of a PDF's pages.

    Returns the same JSON as :func:`read_import`: the ``text`` read and a first guess at its
    ``title`` and ``composer``, or an ``error``; and a ``note`` for the player that names the
    pages nothing was read from and the bars to compare with the page, empty when there are
    none. It takes a while (about a minute a page on a phone): call it away from the screen's
    thread.

    Args:
        path: The picture, or the PDF.
        models: The folder of homr's models.
        drawn: For a PDF, the folder of its pages' pictures (:class:`~euterpes.mobile_scan
            .PhoneHomr`).
        follower: Told how far the reading is, and asked whether to go on.
    """
    from euterpes.mobile_scan import PICTURES, PhoneHomr, followed_by

    file = Path(path)
    if file.suffix.lower() not in PICTURES | {".pdf"}:
        return json.dumps({"error": _("Android reads the music of PNG and JPEG pictures.")})
    engine = PhoneHomr(Path(models), Path(drawn) if drawn else None)
    if not engine.available():
        return json.dumps({"error": _("The models that read music are missing.")})
    _scratch_room()
    watch = followed_by(follower) if follower is not None else None
    try:
        read = Importer(engine=engine).read(file, watch)
    except (ImportFailedError, OSError) as error:
        return json.dumps({"error": explained(error)})
    pieces = [_piece_read(text, file.stem) for text in read.texts]
    name, notes = pieces[0]["title"], []
    if pages := read.unread:
        notes.append(n_(*UNREAD, len(pages)).format(name=name, pages=bar_list(pages)))
    if pages := read.partly:
        notes.append(n_(*PARTLY, len(pages)).format(name=name, pages=bar_list(pages)))
    if bars := read.doubtful:
        notes.append(n_(*LOOK_AT, len(bars)).format(name=name, bars=bar_list(bars)))
    return json.dumps({"error": "", "note": " ".join(notes), **pieces[0], "pieces": pieces})


def _scratch_room() -> None:
    """Make the folder for temporary files again if it is gone.

    Chaquopy keeps it in the app's cache, which Android may empty whenever it likes.
    """
    Path(tempfile.gettempdir()).mkdir(parents=True, exist_ok=True)


def _piece_read(text: str, name: str) -> dict[str, str]:
    """A piece read from a file: its text, and a first guess at its title and composer."""
    score = parse(text).score
    return {
        "text": text,
        "title": score.title or name,
        "composer": score.header_field("composer"),
    }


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
    _scratch_room()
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
    state().owner = None
    return open_text(BLANK_SCORE)


def save_score(
    text: str, annotations_json: str | None = None, counted_in: str | None = None
) -> str:
    """Save the text over the library piece that is open. Returns JSON with its slug.

    ``counted_in`` is the text the annotations count their notes in, where that is an older one
    (see :func:`_marks_to_keep`).

    The file is written whole or not at all, as the desktop writes it. A PDF of the piece shows
    it as it was, so it goes; the preview engraves the score instead.

    Raises:
        RuntimeError: If the score is new: it needs :func:`save_new` first.
        OSError: If the file cannot be written; the old one is then untouched.
    """
    shelf = library()
    owner = state().owner
    folder = shelf.root / owner if owner else None
    path = file_in(folder, SCORE_SUFFIX.lstrip(".")) if folder and folder.is_dir() else None
    if folder is None or path is None:
        raise RuntimeError("the score is not in the library yet")
    annotations = _marks_to_keep(annotations_json, counted_in, text)
    annotations_changed = annotations is not None and annotations != read_annotations(path)
    changed = path.read_text(encoding="utf-8") != text or annotations_changed
    write_safely(path, text)
    if changed:
        (folder / f"{folder.name}.pdf").unlink(missing_ok=True)
    if annotations is not None:
        write_annotations(path, annotations)
    return json.dumps({"slug": folder.name})


def _marks_to_keep(
    annotations_json: str | None, counted_in: str | None, text: str
) -> list[Annotation] | None:
    """The annotations to keep beside ``text``, each on the note it was put on.

    They may still count the notes of an older text, ``counted_in``: what was typed since is not
    read yet, or has errors that the app waits to see mended before the marks follow.
    """
    if annotations_json is None:
        return None
    annotations = parse_annotations(annotations_json)
    if counted_in is None or counted_in == text or not annotations:
        return annotations
    numbers = renumbered(
        [item.anchor for item in annotations],
        counted_in,
        parse(counted_in).score,
        text,
        parse(text).score,
    )
    return [replace(item, anchor=n) for item, n in zip(annotations, numbers, strict=True)]


def save_new(
    text: str,
    title: str,
    folder: str = "",
    annotations_json: str | None = None,
    counted_in: str | None = None,
) -> str:
    """Save the text as a new piece of the library, in ``folder`` or at its top.

    ``folder`` is a path of the library's folders, as the desktop's "add to library" asks for it
    (``romantic/chopin``); each part is made kebab-case. Pictures beside the score come too, and
    the files it includes. Later saves go to the new piece. ``counted_in`` is as in
    :func:`save_score`. Returns JSON with its slug and title, and its ``owner``: its path from
    the library's root.
    """
    shelf = library()
    annotations = _marks_to_keep(annotations_json, counted_in, text)
    name = title.strip() or "Score"
    piece = LibraryPiece(
        slug=shelf.unique_slug(slugify(name) or "score"),
        title=name,
        composer=parse(text).score.header_field("composer"),
    )
    opened = state().opened
    beside = opened.folder if opened is not None else None
    pictures = sorted(beside.glob("*.png")) if beside is not None else []
    under = "/".join(slugify(part) for part in folder.split("/") if part.strip())
    _scratch_room()
    with tempfile.TemporaryDirectory(prefix="euterpes-save-") as scratch:
        written = Path(scratch) / f"{piece.slug}{SCORE_SUFFIX}"
        written.write_text(text, encoding="utf-8")
        shelf.add_piece(piece, {SCORE_SUFFIX.lstrip("."): written}, under, pictures)
    if beside is not None:
        _bring_includes(text, beside, shelf.root / under / piece.slug)
    if annotations is not None:
        write_annotations(shelf.root / under / piece.slug / written.name, annotations)
    owner = f"{under}/{piece.slug}" if under else piece.slug
    state().owner = owner
    if opened is not None:  # its pictures are now looked for in the new piece's folder
        state().opened = replace(opened, folder=shelf.root / owner)
    return json.dumps({"slug": piece.slug, "title": name, "owner": owner})


def _bring_includes(text: str, source: Path, target: Path) -> None:
    """Copy the files a score includes from its folder to the one it is now kept in."""
    for file in included_files(text, source):
        place = target / file.relative_to(source.resolve())
        if not place.exists():  # the score's own file, above all
            place.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, place)


def open_text(text: str, folder: str = "") -> str:
    r"""Read LilyPond text and make it the score shown. Returns what the screen shows of it.

    ``folder`` is the score's own, where the pictures and the files it names are looked for.
    The JSON's ``missing`` holds, for each file an ``\include`` names that was not there, the
    places looked for it from that folder.
    """
    include_from(Path(folder) if folder else None)
    document = parse(text)
    score = document.score
    opened = _Open(text, score, Timeline(score), Path(folder) if folder else None)
    state().opened = opened
    state().owner = None
    state().laid = None
    problems = sum(1 for item in document.diagnostics if item.severity is Severity.ERROR)
    return json.dumps(
        {
            "title": score.title,
            "composer": score.header_field("composer"),
            "seconds": round(opened.timeline.duration, _DIGITS),
            "problems": problems,
            "marks": _marks(text, document.diagnostics),
            "text": text,
            "missing": [list(places) for places in document.missing_includes],
        }
    )


def _marks(text: str, diagnostics: Iterable[Diagnostic]) -> list[dict[str, Any]]:
    """The errors and warnings the desktop marks in the text and lists, in the text's order.

    Each tells where it is (``start`` and ``end`` in UTF-16 code units, as Kotlin counts, the
    end at least one past the start inside the text), its ``line`` from 1 and what is
    ``written`` there (see :func:`_excerpt`), what it says in the app's language, and whether
    it is an ``error`` rather than a warning.
    """
    found = sorted(
        (item for item in diagnostics if item.severity is not Severity.INFO),
        key=lambda item: (item.span.start, item.span.end),
    )
    if not found:
        return []
    astral = [at for at, char in enumerate(text) if ord(char) > 0xFFFF]
    lines = text.split("\n")

    def unit(offset: int) -> int:
        return offset + bisect_left(astral, offset)

    marks = []
    for item in found:
        start = min(item.span.start, len(text))
        end = min(max(item.span.end, start + 1), len(text))
        line = text.count("\n", 0, start) + 1
        marks.append(
            {
                "start": unit(start),
                "end": unit(end),
                "line": line,
                "written": _excerpt(lines[line - 1], start - text.rfind("\n", 0, start) - 1),
                "message": _(item.message).format(**dict(item.arguments)),
                "error": item.severity is Severity.ERROR,
            }
        )
    return marks


def _excerpt(line: str, column: int) -> str:
    """``line`` without its indentation, a long one cut to what is around ``column``.

    Every problem carries its own: a score written on one line would otherwise be sent to the
    screen again for each of them.
    """
    bare = line.strip()
    if len(bare) <= _LINE_SHOWN:
        return bare
    at = column - (len(line) - len(line.lstrip()))
    first = max(0, min(at - _LINE_SHOWN // 3, len(bare) - _LINE_SHOWN))
    last = first + _LINE_SHOWN
    return ("…" if first else "") + bare[first:last] + ("…" if last < len(bare) else "")


def _current() -> _Open:
    opened = state().opened
    if opened is None:
        raise RuntimeError("no score is open")
    return opened

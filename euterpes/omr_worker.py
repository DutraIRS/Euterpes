"""Reading printed music with homr, in a process of its own.

:mod:`euterpes.adapters.omr` runs this module beside the program, so the memory the models take
is given back when it ends and a reading can be stopped by ending the process:

    python -m euterpes.omr_worker MODELS PROGRESS OUTPUT PICTURE...

``MODELS`` is the folder of homr's six models and the three that read words
(``tools/fetch_engines.py``); ``PROGRESS`` a file
it appends what share of the work is done to, a line at a time, and why a page could not be read;
``OUTPUT`` the MusicXML file it writes, the pages that could be read joined one after the other.
The exit code is 0 when it was written, :data:`NOTHING_READ` when no page could be read, 2 when
misused; 1 is Python's own, for a worker that broke, its traceback on the standard error.

homr reads the notes and marks. The words are read by RapidOCR, from the models beside homr's,
which is kept from downloading others on first use: the first page's header (title, composer,
instruction) and, on every page, the words between the staves (``dolce``, ``cresc.``,
``poco rit.``), each written at the note nearest its start. Where those models are missing the
words are left unread. The hairpins, which homr does not read either, are found on each page
by :mod:`euterpes.omr_wedges` and written from the note each begins at to the note it ends at.
The sustain pedal is picked out of the same reading of words by :mod:`euterpes.omr_pedal`.
Nothing leaves the computer.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time
import types
import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator, Sequence
from concurrent.futures import Future
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
from fractions import Fraction
from functools import cache, partial
from itertools import accumulate, chain, zip_longest
from pathlib import Path
from statistics import median
from threading import Lock
from typing import Any, TextIO

from euterpes.core.importers.key_rooms import say_key_left
from euterpes.core.importers.musicxml import PIECE
from euterpes.core.importers.partwise import write_bar_numbers
from euterpes.core.ports import RecognitionError
from euterpes.core.text import N_
from euterpes.omr_accidentals import (
    Accidental,
    find_accidentals,
    is_a_sign,
    rubbed_out,
    signs_at,
    signs_over,
    without_lines,
)
from euterpes.omr_articulations import (
    find_articulations,
    on_their_notes,
    take_unprinted,
    write_articulations,
)
from euterpes.omr_bar_numbers import read_bar_numbers
from euterpes.omr_bars import (
    BarLine,
    find_bar_lines,
    place_bar_lines,
    write_bar_lines,
)
from euterpes.omr_beams import Head as NoteHead
from euterpes.omr_beams import beamed_together, heads_told_apart, write_beams
from euterpes.omr_beside import in_reading_order, regions_of
from euterpes.omr_breaths import find_breaths, write_breaths
from euterpes.omr_clef_shapes import clef_on, clefs_by_shape, with_clefs_as_printed
from euterpes.omr_clefs import clefs_printed, eights_below, lower_an_octave
from euterpes.omr_dynamics import (
    dynamics_among,
    place_dynamics,
    with_dynamics_apart,
    without_dynamics_read,
    write_dynamics,
)
from euterpes.omr_early import find_between, from_the_clef, with_bars_between, without_preface
from euterpes.omr_elisions import without_small_ties
from euterpes.omr_endings import (
    Ending,
    find_endings,
    without_endings_read,
    without_numbers,
    write_endings,
)
from euterpes.omr_extenders import find_extenders, write_extenders
from euterpes.omr_fermatas import find_fermatas, write_fermatas, write_over_bar_lines
from euterpes.omr_fingers import (
    MIN_SCORE,
    Box,
    Polyline,
    apart,
    digit_boxes,
    digit_of,
    digits,
    leans,
    off_graces,
    off_heads,
    off_rests,
    place_fingers,
    set_as_usual,
    without_look_alikes,
    without_staff_lines,
    without_the_pages_number,
    write_fingerings,
    write_triplets,
)
from euterpes.omr_geometry import (
    PageLayout,
    after_clefs,
    as_sheet,
    believed,
    picture_dpi,
    settled,
    staff_space,
    write_layout,
)
from euterpes.omr_graces import with_graces_passed_over
from euterpes.omr_guard import put_back, staying
from euterpes.omr_guard_signs import at_heads
from euterpes.omr_headers import header_by_place
from euterpes.omr_heads import at_their_heads, centre, columns_of, line_of
from euterpes.omr_held import with_voices_held
from euterpes.omr_joining import is_even, joined_pages
from euterpes.omr_key_shapes import keys_by_shape, with_keys_as_printed
from euterpes.omr_left_over import REACH, is_music, is_past_the_clef, with_heads_left_over
from euterpes.omr_letter_places import figure_beside, read_along
from euterpes.omr_letters import letters_clear, number_boxes
from euterpes.omr_line_picture import about_its_ink, alone, of_whole_letters
from euterpes.omr_lines import Lines, lines_of, with_thin_lines
from euterpes.omr_lyric_looks import write_lyric_looks
from euterpes.omr_lyrics import Note as SungNote
from euterpes.omr_lyrics import (
    Verse,
    beside_syllables,
    in_a_verse,
    is_a_syllable,
    sung_on,
    verses,
    with_short_syllables,
    write_lyrics,
)
from euterpes.omr_made_up import (
    bars_of,
    with_bars_ended_once,
    with_chords_of_one_length,
    without_made_up_triplets,
)
from euterpes.omr_margins import are_alike, say_lines, write_margins
from euterpes.omr_mark_heights import dynamic_place
from euterpes.omr_metre import (
    lengths_as_drawn,
    metre_left,
    metres_at,
    metres_at_the_end,
    metres_seen,
    say_signs,
    with_metres_passed_over,
    with_units_as_printed,
    without_lone_metres,
    without_made_up_metres,
    without_unprinted_metres,
)
from euterpes.omr_moments import with_moments_as_printed
from euterpes.omr_ornaments import Ornament, find_ornaments, has_ornaments, write_ornaments
from euterpes.omr_ottava import Shift, find_shifts, without_shifts_read, write_shifts
from euterpes.omr_page import PrintedPage, printed_page, without_signs
from euterpes.omr_parts import Look, slots_of_lines, with_the_same_parts
from euterpes.omr_passed_over import with_notes_passed_over
from euterpes.omr_pedal import (
    find_stars,
    in_a_pedal_row,
    is_pedal,
    large_as_ped,
    pedal_signs,
    place_pedal,
    with_a_pedal_down,
    write_pedal,
)
from euterpes.omr_picture import by_columns, grey_picture, ink_of, picture_of
from euterpes.omr_put_in import Music, without_stems
from euterpes.omr_repeats import (
    Repeat,
    as_long_as_they_repeat,
    as_rests,
    find_repeats,
    is_at_one_of,
    without_what_was_made_of_them,
    write_repeats,
)
from euterpes.omr_rests import (
    Rest,
    as_long_as_their_bars,
    as_whole_rests,
    find_rests,
    heights_of,
    is_of_a_beam,
    with_rests_as_printed,
    write_heights,
)
from euterpes.omr_ringing import open_stretches, say_open, write_ringing
from euterpes.omr_seams import parted_again, parted_systems
from euterpes.omr_sides import say_sides, say_where
from euterpes.omr_slurs import (
    find_curves,
    is_of_words,
    join_curves,
    posts_of,
    slurs_for_ties,
    slurs_of,
    slurs_read_as_ties,
    ties_among,
    without_ties,
    write_slurs,
)
from euterpes.omr_small import with_small_staves
from euterpes.omr_staccato import staccato_chords, without_slur_ends_as_dots
from euterpes.omr_staff_names import write_names
from euterpes.omr_staves import (
    SideBySide,
    share_processors,
    shared,
    side_by_side,
    triangles_of,
)
from euterpes.omr_steps import (
    as_high_as_written,
    with_steps_as_printed,
    with_the_clef_in_force,
)
from euterpes.omr_sung_lines import with_lines_between
from euterpes.omr_systems import whole_systems
from euterpes.omr_tempo import drawn_in, outside_marks, spelled_marks, without_notes_of
from euterpes.omr_threes import Beams, with_triplets_beamed
from euterpes.omr_ties import pairs_among, tie_together, tied, untie, write_ties
from euterpes.omr_timing import TimedBar, write_timed
from euterpes.omr_titles import titles_printed, write_titles
from euterpes.omr_tremolo import (
    Slashed,
    Trembled,
    beamed_halves,
    find_slashed,
    half_as_long,
    without_half_tremolos,
    without_slashes_as_beams,
    write_trembled,
    write_tremolos,
)
from euterpes.omr_trills import is_trill, trills_read, without_digits_as_trills
from euterpes.omr_tuplet_figures import (
    without_tuplet_figures,
    write_tuplets,
    write_tuplets_read,
)
from euterpes.omr_tuplets import (
    Figured,
    drawn_on,
    is_on,
    tuplet_figures,
    with_tuplets_as_printed,
)
from euterpes.omr_twins import set_at_their_twins, tell_apart
from euterpes.omr_values import with_heads_as_printed, with_lengths_as_beamed
from euterpes.omr_wedges import (
    Wedge,
    accents_among,
    find_wedges,
    join_hairpins,
    place_wedges,
    staff_beside,
    write_accents,
    write_wedges,
)
from euterpes.omr_whole_staves import follow_staves
from euterpes.omr_whose import on_its_own_line
from euterpes.omr_word_looks import word_look
from euterpes.omr_words import (
    Head,
    Header,
    Line,
    Staff,
    Whose,
    after_the_head,
    expression_words,
    first_page_head,
    footnotes,
    header_of,
    in_words,
    numbered,
    parted,
    piece_heads,
    place,
    without_poet,
    without_tempo_words,
    write_articulation,
    write_footnotes,
    write_header,
    write_unnumbered,
    write_words,
)

PIECES_AT_ONCE = 2
"""How many pieces of a page homr tells note heads, stems and staves apart in at once: 8 of its own
accord, which takes twice the memory and no less time."""

SEGMENTATION_SHARE = 0.4
"""The share of a page's time spent finding its staves, before they are read one by one."""

WORD_MODELS = (
    "PP-OCRv6_det_small.onnx",
    "PP-OCRv6_rec_small.onnx",
    "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
)
"""The three models that read words: where they are on a page, what they say, which way up."""

WIDE = 1.3
"""How many times wider than tall a box found on a page must be to be read: a fingering digit
or a lone dynamic, which homr reads, is not; *Ped.* (1.4 to 1.6) is."""

WORDS_MARGIN = 0.3
"""The paper a line of words is given over and under its letters, in staff spaces, before the
blank on both sides tells its line of music: about what the finder of words leaves."""

DIGIT_MARGIN = 0.3
"""The white read around a fingering digit, as a share of its height. Cut to its ink, a lone
digit is read as a letter or not at all; with room about it, the recogniser reads one in
twenty-five more of them, and none of the rest differently."""

DIGIT_SCALE = 2
"""A fingering digit is read a second time at this many times its size, and the surer reading
is kept: the recogniser reads words larger than a fingering, and a 1 or a 5 it could not
read at a staff space's size it reads doubled, never differently."""

DIGIT_AGAIN = 0.6
"""The wider white, as a share of its height, read around a box that gave no sure digit: a 1
read as a Chinese character with less room is read as the 1 it is with more."""

DIGIT_WIDE = 0.45
"""How wide a box is at least, in its height, to be looked at again: a digit is over half."""

_SEEN = re.compile(r"\s*imgpos:\s*(-?[\d.]+),\s*(-?[\d.]+)\s*$")
"""The comment homr leaves in each note: where on the picture it saw it."""

PageWords = tuple[list[Line], list[Staff]]
"""The words between the staves of a page and its staves, in the input picture's pixels."""

PageWedges = tuple[list[Wedge], list[list[Staff]]]
"""The hairpins of a page and its staves, line by line, in the input picture's pixels."""

BY_AN_ORNAMENT = 2.0
"""How far from the middle of an ornament an accidental that is the ornament's stands at most, in
staff spaces."""

NOTHING_READ = 3
"""The exit code when no page could be read: not 1, which Python gives a worker that broke."""

LEFT_OUT = "left out "
"""How a line of progress begins that says a page was read without one of its parts: then the
picture's name, a colon, what was left out and why (:func:`_left_out`)."""

SMALL_MODEL_PATTERNS = ("staff_relations_*.onnx", "staff_pieces_*.onnx", "numbers_*.onnx")
"""homr's small models: which staves are one system, which pieces one staff, a metre's figures."""

MODEL_PATTERNS = ("segnet_*.onnx", "encoder_*.onnx", "decoder_*.onnx", *SMALL_MODEL_PATTERNS)
"""The models homr reads with: one finds the staves and symbols, two read each staff, and three
small ones (:data:`SMALL_MODEL_PATTERNS`)."""

SCRATCH_PATTERNS = ("euterpes-scan-*", "euterpes-self-test-*")
"""The temporary folders readings work in (``services/importing.py``, ``app.py``)."""

STALE_SECONDS = 24 * 60 * 60
"""How long untouched a reading's folder must be to be taken for one a killed program left."""

ToInput = Callable[[tuple[float, float]], tuple[float, float]]
"""What turns a point of the page homr reads into one of the input picture, where homr says it
saw each note."""

_words: Callable[..., Any] | None = None
"""The reader of words, once :func:`point_homr_at` has found it a home; ``None`` without one."""

_reading = [""]
"""The name of the picture being read: a process reads one page at a time."""


@contextmanager
def _no_page_afterwards() -> Iterator[None]:
    """Forget the picture being read once the reading of the pages ends, however it ends."""
    try:
        yield
    finally:
        _reading[0] = ""


def _left_out(progress: TextIO, what: str, error: object) -> None:
    """Say that the page being read goes on without one of its parts, and why.

    A reader of words, hairpins or fingerings that breaks down must not take the notes with it,
    but neither may it look as if the page had none: whoever follows the progress tells the
    user which pages were read only in part.
    """
    progress.write(f"{LEFT_OUT}{_reading[0]}: {what}: {error}\n")


def left_out_of(said: Iterable[str], names: Sequence[str]) -> list[tuple[int, str]]:
    """What lines of progress say was left out of each page: its number, from 1, and what.

    ``names`` are the names of the pictures, in the order of their pages. What a reader broke
    down on twice in a page is told once.
    """
    numbers = {name: number for number, name in enumerate(names, 1)}
    told = []
    for line in said:
        name, _colon, what = line.removeprefix(LEFT_OUT).partition(": ")
        if line.startswith(LEFT_OUT) and name in numbers:
            told.append((numbers[name], what.strip()))
    return sorted(dict.fromkeys(told), key=lambda one: one[0])


def has_models(folder: Path) -> bool:
    """Whether homr's six models are in ``folder``."""
    return all(any(folder.glob(pattern)) for pattern in MODEL_PATTERNS)


def found_no_music(said: Iterable[str], otherwise: str) -> RecognitionError:
    """Why no page was read, from what the worker said: its last failure, else ``otherwise``.

    The desktop reads it from the worker's progress file, the phone from the reading in its
    own process.
    """
    failures = [line for line in said if line.startswith("failed ")]
    detail = failures[-1] if failures else otherwise
    return RecognitionError(N_("homr found no music ({detail})"), detail=detail)


def _one(models: Path, pattern: str) -> str:
    found = sorted(models.glob(pattern))
    if not found:
        raise FileNotFoundError(f"no {pattern} in {models}")
    return str(found[0])


class DownloadRefusedError(OSError):
    """What RapidOCR's downloader raises here: nothing it reads with is fetched."""


def _refuse_download(*_args: object, **_kwargs: object) -> None:
    raise DownloadRefusedError("RapidOCR may not download anything")


def _words_reader(models: Path) -> Callable[..., Any] | None:
    """The word reader, built from the models in ``models``; ``None`` where it cannot be.

    RapidOCR's downloader is made to refuse first: it fetches a recogniser's dictionary of
    characters when the model holds none, and nothing may leave the computer. The models that
    come with Euterpes hold theirs (``tests/test_omr_worker.py`` checks), so a model that does
    not leaves the words unread rather than fetching it.
    """
    found = [models / name for name in WORD_MODELS]
    if not all(path.is_file() for path in found):
        return None
    try:
        from rapidocr import RapidOCR
        from rapidocr.utils.download_file import DownloadFile
    except ImportError:
        return None
    DownloadFile.run = _refuse_download  # type: ignore[method-assign,assignment]
    detector, recogniser, direction = (str(path) for path in found)
    try:
        return RapidOCR(  # type: ignore[no-any-return]
            params={
                "Global.log_level": "error",
                "Det.model_path": detector,
                "Rec.model_path": recogniser,
                "Cls.model_path": direction,
            }
        )
    except DownloadRefusedError:
        return None


def can_read_words(models: Path) -> bool:
    """Whether the word models are in ``models`` and the reader that runs them is here."""
    return _words_reader(models) is not None


class _NoWordReader:
    """homr's word reader where there is none: a class, as homr's annotations need, never built."""

    def __init__(self, *_args: object, **_kwargs: object) -> None:
        raise RuntimeError("no word reader here")


def point_homr_at(models: Path) -> None:
    """Make homr use the models in ``models`` and never download any.

    homr keeps its models' paths in module globals read when its modules are imported, so this
    must run before ``homr.main`` is imported. Where the word models are missing, homr's own
    title reader, which would fetch its models on first use, is replaced by one that is never
    run.
    """
    global _words
    _words = _words_reader(models)
    if _words is None:
        reader = types.ModuleType("rapidocr")
        reader.RapidOCR = _NoWordReader  # type: ignore[attr-defined]
        sys.modules["rapidocr"] = reader
    segnet, encoder, decoder = (
        _one(models, pattern) for pattern in ("segnet_*.onnx", "encoder_*.onnx", "decoder_*.onnx")
    )
    import homr.segmentation.config as segmentation
    from homr.transformer import configs

    segmentation.segnet_path_onnx = segnet
    original = configs.FilePaths.__init__

    def paths(self: Any) -> None:
        original(self)
        self.encoder_path, self.decoder_path = encoder, decoder

    configs.FilePaths.__init__ = paths  # type: ignore[method-assign]
    configs.default_config = configs.Config()
    _point_small_models_at(models)


def _point_small_models_at(models: Path) -> None:
    """Make homr take its three small models from ``models`` too.

    One tells which staves of a page are one system, one which pieces are one staff, one reads the
    figures of a time signature. homr keeps the path of each as the default of the function that
    loads it, set when the module is read: both are put right here.
    """
    from homr import number_recognition, staff_relations

    relations, pieces, numbers = (_one(models, pattern) for pattern in SMALL_MODEL_PATTERNS)
    staff_relations.model_path = relations
    staff_relations.horizontal_model_path = pieces
    staff_relations.get_model.__defaults__ = (relations,)
    staff_relations.StaffRelationModel.__init__.__defaults__ = (relations,)
    number_recognition.model_path = numbers
    number_recognition.NumberReader.__init__.__defaults__ = (numbers,)


def _over_the_first_staff(reader: Callable[..., Any], image: Any, staff_top: int) -> list[Line]:
    """The lines of words above the first staff of the first page, read by themselves."""
    # Said each time: the reader keeps the last call's choices, and a box read alone turns off
    # finding, which a second reading in the same process (the phone's) would inherit.
    found = reader(
        image[:staff_top], use_det=True, use_cls=True, use_rec=True, return_word_box=False
    )
    if not found or found.txts is None:
        return []
    return [
        Line(text, *map(float, (*box[0], *box[2])), float(score))
        for box, text, score in zip(found.boxes, found.txts, found.scores, strict=True)
    ]


def _read_lines(reader: Callable[..., Any], image: Any) -> list[Line]:
    """The lines of words on a page: found first, then read only where words fit.

    Most of what is found on a page is fingering, dynamics and signs, no wider than tall; to
    read only the rest takes a page a third of the time. The fingerings are looked for apart,
    as ink: the finder of words passes most of them by.
    """
    lines, narrow = _read_wide(reader, image)
    pedals = [line for line in lines if is_pedal(line)]
    for left, top, right, bottom in narrow:  # a star lets the pedal up, level with Ped.
        if in_a_pedal_row(top, bottom, pedals):
            lines += _read_box(reader, image, left, top, right, bottom)
    level = [box for box in narrow if beside_syllables(box[1], box[3], lines)]
    return lines + [
        word
        for box in level
        for word in _read_box(reader, image, *box, of_words=True)
        if is_a_syllable(word)
    ]


def _read_wide(reader: Callable[..., Any], image: Any) -> tuple[list[Line], list[Box]]:
    """What is read in the boxes found on a page that words fit, and the other boxes, unread."""
    found = reader(image, use_det=True, use_cls=False, use_rec=False)
    wide: list[tuple[Box, tuple[tuple[float, float], ...]]] = []
    narrow: list[Box] = []
    for box in found.boxes if found is not None and found.boxes is not None else ():
        xs, ys = [float(point[0]) for point in box], [float(point[1]) for point in box]
        left, top, right, bottom = min(xs), min(ys), max(xs), max(ys)
        if right - left <= WIDE * (bottom - top):
            narrow.append((left, top, right, bottom))
        else:
            wide.append(((left, top, right, bottom), tuple(zip(xs, ys, strict=True))))
    read = side_by_side(
        lambda each: _read_box(reader, image, *each[0], each[1], of_words=True), wide
    )
    return [line for lines in read for line in lines], narrow


def _read_box(
    reader: Callable[..., Any],
    image: Any,
    left: float,
    top: float,
    right: float,
    bottom: float,
    corners: tuple[tuple[float, float], ...] | None = None,
    margin: int = 2,
    scale: int = 1,
    of_words: bool = False,
) -> list[Line]:
    """What one box found on a page says, as a line; none where it cannot be read.

    The box is read with a margin of white around it, within the page: a lone digit is read
    more surely with room about it than cut to its ink. With ``scale``, the box is read that
    many times its size. The small ties under its words, which the reader takes for letters or
    for nothing, are looked for by themselves. Of a line ``of_words``, what the music draws into
    its box is taken out before; where that leaves less of a letter that a bar line runs through,
    the box is read more surely as it is.
    """
    x, y = max(int(left) - margin, 0), max(int(top) - margin, 0)
    edges = x, y, max(int(right) + margin, x), max(int(bottom) + margin, y)
    if min(image[edges[1] : edges[3], edges[0] : edges[2]].shape[:2]) < 4:
        return []  # the reader fails on a sliver
    if of_words:
        moved = of_whole_letters(image, edges)
        left, right = left + moved[0] - edges[0], right + moved[2] - edges[2]
        x, edges = moved[0], moved
    crop = image[edges[1] : edges[3], edges[0] : edges[2]]
    clean, held = alone(image, edges) if of_words else (crop, ())
    views = [clean] if held or (clean == crop).all() else [clean, crop]
    readings = [reading for view in views for reading in _read_view(reader, view, scale)]
    if not readings:
        return []
    said, figure = max(readings, key=lambda reading: reading[0].score)
    line = replace(
        said,
        left=left,
        top=top,
        right=right,
        bottom=bottom,
        corners=corners,
        places=tuple((x + begun / scale, x + ended / scale) for begun, ended in said.places),
        ties=tuple(x + at for at in said.ties),
        held=tuple(x + at for at in held),
    )
    return [line] if figure is None or not of_words else list(parted(line, figure))


def _read_view(reader: Callable[..., Any], crop: Any, scale: int) -> list[tuple[Line, int | None]]:
    """What a line's picture says, in its own pixels, and which letter is a figure beside it."""
    crop, ties = without_small_ties(crop)
    if scale > 1:
        import cv2

        crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    read = reader(crop, use_det=False, use_cls=False, use_rec=True, return_word_box=True)
    if read is None or not read.txts:
        return []
    text, places, figure = _along(read, crop)
    score = float(read.scores[0])
    return [(Line(text, 0.0, 0.0, 0.0, 0.0, score, places=places, ties=ties), figure)]


def _along(read: Any, crop: Any) -> tuple[str, tuple[tuple[float, float], ...], int | None]:
    """What a line just read says, where its letters stand and which is a figure beside them.

    The reader goes along a line in even steps, and says at which it saw each letter.
    """
    letters = (getattr(read, "word_results", None) or (None,))[0]
    if letters is None or not letters.line_txt_len:
        return read.txts[0], (), None
    step = crop.shape[1] / letters.line_txt_len
    seen = [(column + 0.5) * step for word in letters.word_cols for column in word]
    grey = crop.min(axis=2) if crop.ndim == 3 else crop
    ink = grey < (int(grey.min()) + int(grey.max())) / 2
    text, places = read_along(read.txts[0], seen, ink)
    return text, places, figure_beside(text, places, ink)


def _mapped(
    to_input: ToInput, left: float, top: float, right: float, bottom: float
) -> tuple[float, float, float, float]:
    """A box of the page homr reads, in the input picture's pixels."""
    (x0, y0), (x1, y1) = to_input((left, top)), to_input((right, bottom))
    return float(x0), float(y0), float(x1), float(y1)


def _staves_of(system: Any) -> list[tuple[Staff, float]]:
    """The staves of five lines on one of homr's systems, each with the distance between its lines.

    homr reads a piano's two staves as one of ten lines. They are taken apart here: what stands
    between them is no part of a staff, and a word or a hairpin there belongs to one of the two.
    """
    out = []
    for staff in system.staffs:
        lines = [point.y for point in staff.grid]  # each line's height, along the staff
        for first in range(0, len(lines[0]) - 4, 5):
            own = [heights[first : first + 5] for heights in lines]
            top, bottom = min(float(each[0]) for each in own), max(float(each[4]) for each in own)
            space = median((float(each[4]) - float(each[0])) / 4 for each in own)
            out.append((Staff(float(staff.min_x), top, float(staff.max_x), bottom), space))
    return out


def _staff_lines(systems: Iterable[Any]) -> list[list[tuple[float, float]]]:
    """Every staff line on a page as homr traced it: the points along it, left to right."""
    return [line for system in systems for staff in _lines_of(system) for line in staff]


def _lines_of(system: Any) -> list[list[list[tuple[float, float]]]]:
    """The lines of each staff of five on one of homr's systems, as homr traced them."""
    out = []
    for staff in system.staffs:
        count = len(staff.grid[0].y) if staff.grid else 0
        lines = [[(float(p.x), float(p.y[index])) for p in staff.grid] for index in range(count)]
        out += [lines[first : first + 5] for first in range(0, count, 5)]
    return out


def _dump_lines(lines: list[Line], staves: list[Staff]) -> None:
    """Keep what the reader of words found on a page, to look at while developing a reader.

    Written where the ``EUTERPES_OMR_DUMP`` environment variable points, one JSON file a page,
    in the input picture's pixels. Nothing is kept without it.
    """
    data = {"lines": [asdict(line) for line in lines], "staves": [asdict(s) for s in staves]}
    _dump("lines", data)


def _dump(kind: str, data: Any) -> None:
    """Keep a page's ``kind`` of findings as JSON where ``EUTERPES_OMR_DUMP`` points, if set."""
    folder = _dump_folder(kind, ".json")
    if folder is not None:
        folder.write_text(json.dumps(data, ensure_ascii=False), "utf-8")


def _dump_copy(kind: str, file: Path) -> None:
    """Keep a copy of a page's ``kind`` of file, homr's MusicXML as it wrote it, the same way."""
    target = _dump_folder(kind, file.suffix)
    if target is not None:
        shutil.copyfile(file, target)


def _dump_picture(
    image: Any, staves: list[Staff], staff_lines: list[list[tuple[float, float]]]
) -> None:
    """Keep the page as homr sees it, the picture the readers are given, the same way.

    Its staves and the staff lines homr traced go with it, in the picture's own pixels.
    """
    target = _dump_folder("page", ".png")
    if target is not None:
        import cv2

        cv2.imwrite(str(target), image)
        _dump("page-staves", {"staves": [asdict(s) for s in staves], "lines": staff_lines})


def _dump_folder(kind: str, suffix: str) -> Path | None:
    """Where the next ``kind`` of dump goes, numbered from 0, or None when nothing is kept."""
    folder = os.environ.get("EUTERPES_OMR_DUMP")
    if not folder:
        return None
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    return path / f"{kind}-{len(list(path.glob(f'{kind}-*{suffix}')))}{suffix}"


def _page_words(
    reader: Callable[..., Any],
    image: Any,
    systems: list[Any],
    to_input: ToInput,
    first_page: bool,
    picture: str,
) -> tuple[
    PageWords, PageWords, PageWords, list[str], list[Head], list[Line], PageWords, list[Line]
]:
    """The words of a page: those between the staves, its pedal signs, fingerings, footnotes.

    After them come the heads of the pieces that begin on the page, every line and digit read,
    the metronome marks, and the digits that may be a tuplet's. Each but the footnotes, the
    heads, the lines and those digits comes with its staves, all in the input picture's pixels.
    The fingerings are
    the digits read where ink the size of a digit stands near a staff: the finder of words
    misses them. The footnotes are the sentences printed under the music, each one text. A
    head is the title and instruction between two lines of music, where a piece ends and the
    next begins. Among every line and digit read are the octave signs: a bare 8 is no wider
    than a digit, and is read only as one.

    Args:
        reader: The reader of words.
        image: The page as homr sees it, cropped and scaled.
        systems: homr's systems of staves on the page.
        to_input: What turns a point of the page into one of the input picture.
        first_page: Whether it is the first page, whose header is read apart.
        picture: The input picture. The pedal's stars are looked for there: on the page made
            smaller their petals run together.
    """
    by_line = [_staves_of(system) for system in systems]
    measured = [(staff, space) for line in by_line for staff, space in line]
    read = with_dynamics_apart(_read_lines(reader, image))
    marks = spelled_marks(image, read)
    read = outside_marks(read, marks)  # a mark is no words, and its digits no fingerings
    fingers: list[Line] = []  # what the digit finder found is read as digits and nothing else
    figures: list[Line] = []
    stars: list[Line] = []
    if measured:
        space = median(space for _staff, space in measured)
        read += _pedals(reader, image, read, space)
        stars = _stars(picture, _mapped(to_input, 0.0, 0.0, 0.0, space))
        staves_seen = [staff for staff, _space in measured]
        staff_lines = _staff_lines(systems)
        boxes = digit_boxes(image, staves_seen, space, read, staff_lines)
        _dump("digit-boxes", {"space": space, "boxes": boxes})
        clean = without_staff_lines(image, staff_lines, space)  # a digit on a line, whole
        found = side_by_side(partial(_read_digit, reader, image, clean), boxes)
        fingers = apart(chain.from_iterable(found), clean, staves_seen)
        figures = outside_marks(tuplet_figures(fingers, leans(fingers, clean), staves_seen), marks)
        fingers = outside_marks(without_look_alikes(fingers, clean, staves_seen), marks)
    staves = [
        Staff(*_mapped(to_input, staff.left, staff.top, staff.right, staff.bottom))
        for staff, _space in measured
    ]
    lines, fingers = _to_input(to_input, read), _to_input(to_input, fingers)
    _dump_lines(lines + fingers, staves)
    _dump_picture(image, [staff for staff, _space in measured], _staff_lines(systems))
    systems = [
        [Staff(*_mapped(to_input, s.left, s.top, s.right, s.bottom)) for s, _space in line]
        for line in by_line
    ]
    heads = piece_heads(lines, systems)
    worded = [line for line in lines if not is_trill(line)]
    return (
        (expression_words(worded, staves, first_page, heads), staves),
        (pedal_signs(lines, stars, staves), staves),
        (digits(lines + fingers), staves),
        footnotes(lines, staves),
        heads,
        lines + fingers,
        (_to_input(to_input, marks), staves),
        _to_input(to_input, figures),
    )


def _pedals(reader: Callable[..., Any], image: Any, read: list[Line], space: float) -> list[Line]:
    """The *Ped.* signs of a page that are not among the lines read on it."""
    clear = without_lines(ink_of(grey_picture(image)), space)
    known = [line for line in read if is_pedal(line)]
    boxes = [
        box
        for box in large_as_ped(clear, space)
        if not in_words(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), known)
    ]
    found = side_by_side(lambda box: _read_box(reader, image, *box), boxes)
    return [line for lines in found for line in lines if is_pedal(line)]


def _stars(picture: str, a_space: tuple[float, float, float, float]) -> list[Line]:
    """The stars of a page's own picture, where ``a_space`` is a staff space from top to bottom."""
    space = a_space[3] - a_space[1]
    return find_stars(without_lines(ink_of(grey_picture(picture)), space), space)


def _read_digit(reader: Callable[..., Any], page: Any, clean: Any, box: Box) -> list[Line]:
    """The surest reading of a box of ink as a digit.

    The box is read on the page with its staff lines rubbed out, at two sizes. Where neither
    gives a sure digit, it is read once more with more white around it, and once on the page
    as it is: a 5 whose middle stroke lies along a staff line loses it with the line. A 0 read
    only on this second look is not taken: it is what any oval piece of ink is read as. Nor is
    a box much taller than wide looked at again, which holds a natural or a flag.
    """
    height = box[3] - box[1]
    margin = round(DIGIT_MARGIN * height)
    readings = [
        _read_box(reader, clean, *box, margin=margin, scale=scale) for scale in (1, DIGIT_SCALE)
    ]
    wide_enough = box[2] - box[0] >= DIGIT_WIDE * height
    if wide_enough and max(map(_surety, readings)) < MIN_SCORE:
        again = [
            _read_box(reader, clean, *box, margin=round(DIGIT_AGAIN * height)),
            _read_box(reader, page, *box, margin=margin // 2),
        ]
        readings += [[line for line in r if digit_of(line.text) != "0"] for r in again]
    return max(readings, key=_surety)


def _surety(reading: list[Line]) -> float:
    """How surely a box was read as a digit: its score, or nothing where no digit was read."""
    return max((line.score for line in reading if digit_of(line.text) is not None), default=0.0)


def _to_input(to_input: ToInput, lines: list[Line]) -> list[Line]:
    """Lines read on the page homr reads, in the input picture's pixels."""
    return [
        Line(
            line.text,
            *_mapped(to_input, line.left, line.top, line.right, line.bottom),
            line.score,
            leaning=line.leaning,
            places=tuple(
                (float(to_input((a, line.top))[0]), float(to_input((b, line.top))[0]))
                for a, b in line.places
            ),
            ties=tuple(float(to_input((at, line.top))[0]) for at in line.ties),
            held=tuple(float(to_input((at, line.top))[0]) for at in line.held),
        )
        for line in lines
    ]


def _page_wedges(image: Any, systems: list[Any], to_input: ToInput) -> list[Wedge]:
    """The hairpins of a page, in the input picture's pixels.

    Args:
        image: The page as homr sees it, cropped and scaled.
        systems: homr's systems of staves on the page.
        to_input: What turns a point of the page into one of the input picture.
    """
    measured = [each for system in systems for each in _staves_of(system)]
    if not measured:
        return []
    space = median(space for _staff, space in measured)
    found = find_wedges(image, [staff for staff, _space in measured], space)
    return [
        Wedge(*_mapped(to_input, wedge.left, wedge.top, wedge.right, wedge.bottom), wedge.crescendo)
        for wedge in found
    ]


def _page_lines(systems: list[Any], to_input: ToInput) -> list[list[Staff]]:
    """The staves of a page, line by line, in the input picture's pixels; none where it has none."""
    lines = [[staff for staff, _space in _staves_of(system)] for system in systems]
    if not any(lines):
        return []
    return [
        [
            Staff(*_mapped(to_input, staff.left, staff.top, staff.right, staff.bottom))
            for staff in line
        ]
        for line in lines
    ]


def _page_space(image: Any, systems: list[Any], to_input: ToInput) -> float | None:
    """The distance between two lines of a staff on the page, in the input picture's pixels.

    Measured on the page's own staff lines: homr's staves overstate their height by the
    wander of their lines, and the staff size would come out too large by it. Where a slanted
    page has no row dark across a staff, homr's traced lines give it, point by point.
    """
    measured = [each for system in systems for each in _staves_of(system)]
    if not measured:
        return None
    space = staff_space(image, [staff for staff, _space in measured])
    if space is None:
        space = median(space for _staff, space in measured)
    _left, top, _right, bottom = _mapped(to_input, 0.0, 0.0, 0.0, space)
    return bottom - top


@dataclass
class PageFound:
    """What was found on a page beside homr's notes, to be written into what homr wrote.

    A new reading pass adds a field here, not a parameter to every function on the way.

    Attributes:
        header: The first page's title, composer and instruction.
        above: The lines read by themselves above its first staff, on the page homr reads.
        between: The words between the staves.
        hairpins: The hairpins.
        pedals: The pedal's signs, found by the same reading as the words.
        fingerings: The digits over and under the notes, found by the same reading.
        tempos: The metronome marks, each spelled with the note drawn in it.
        footnotes: The sentences printed under the music, each one text.
        heads: The heads of the pieces that begin between two of the page's lines of music.
        page: The page's number from 0, for the credits its footnotes are written as.
        lines: The page's lines of music, top first, each its staves, in the input picture's
            pixels: where the score's lines break.
        traced: The staves' lines as homr traced them, in the same pixels.
        barlines: The bar lines of each of those lines, with their kinds.
        size: The input picture's width and height, in pixels.
        dpi: The input picture's resolution, when its file says it.
        space: The distance between two lines of a staff, measured on the page's staff lines,
            in the input picture's pixels; None when it could not be.
        eights: For each staff of each line, whether an 8 stands under its clef.
        signs: The words read that may be octave signs, in the input picture's pixels.
        figures: The digits that may be a tuplet's, in the same; None when no words were read.
        figured: The notes found under each of those; None where they were not looked for.
        timed: The bars that come out full as their columns time them.
        metre: How long the bars at its end are, by the metre printed last; None where not plain.
        times: The two figures each part ends in as homr wrote it, for the next page to go on in.
        began_in: Those the page before ended in, which this one goes on in.
        as_read: homr's own symbols with what the page says of octave signs and time signatures
            alone, then the page written from them (:mod:`euterpes.omr_guard`); None once used.
        shifts: The reach of each octave sign.
        slashed: The staff space and the stems slashed for a note repeated.
        trembled: The tremolos between two notes.
        repeats: The signs that say the beat or the bar before once more.
        rests: How many steps over the middle of its staff each rest is, by where it is seen.
        altering: The sharps and flats, by the left of each and how far down it stands.
        ornaments: The staff space and the turns, mordents and pralls.
        open: Where bar lines stand between the staves only, as in editions of old music, on each
            line of music that has a staff; empty where they go through the staves.
        breaths: The breath marks, with the page's staves.
        endings: The brackets of a repeat's endings.
        extenders: Each ``cresc.`` or ``dim.`` with a dashed line, with the page's staves.
        beams: The staff space and the page's picture, where its beams are followed.
        dynamics: The dynamics read by themselves; None before they were looked for.
        sung: The staves that are sung, here or on the page before
            (:func:`~euterpes.omr_lyrics.sung_on`).
        verses: The verses written of it.
        numbers: The figures alone in its margins, where a page's number stands.
    """

    header: Header | None = None
    above: list[Line] = field(default_factory=list)
    between: PageWords | None = None
    hairpins: PageWedges | None = None
    pedals: PageWords | None = None
    fingerings: PageWords | None = None
    tempos: PageWords | None = None
    footnotes: list[str] | None = None
    heads: list[Head] | None = None
    page: int = 0
    lines: list[list[Staff]] | None = None
    traced: list[Polyline] | None = None
    barlines: list[list[BarLine]] | None = None
    size: tuple[int, int] | None = None
    dpi: float | None = None
    space: float | None = None
    eights: list[list[bool]] | None = None
    signs: list[Line] | None = None
    figures: list[Line] | None = None
    figured: list[Figured] | None = None
    timed: list[TimedBar] | None = None
    metre: Fraction | None = None
    times: list[tuple[str, str] | None] | None = None
    began_in: list[tuple[str, str] | None] | None = None
    as_read: Any = None
    shifts: list[Shift] | None = None
    slashed: tuple[float, list[Slashed]] | None = None
    ornaments: tuple[float, list[Ornament]] | None = None
    open: list[list[float]] = field(default_factory=list)
    trembled: list[Trembled] | None = None
    repeats: list[Repeat] | None = None
    rests: dict[tuple[float, float], int] = field(default_factory=dict)
    altering: list[tuple[float, float]] = field(default_factory=list)
    breaths: tuple[list[tuple[float, float, int]], list[Staff]] | None = None
    endings: list[Ending] | None = None
    extenders: tuple[list[tuple[Line, float]], list[Staff]] | None = None
    beams: tuple[float, str] | None = None
    dynamics: list[Line] | None = None
    sung: dict[tuple[int, int], tuple[float, int]] = field(default_factory=dict)
    verses: list[Verse] = field(default_factory=list)
    numbers: list[Line] = field(default_factory=list)


Found = dict[int, PageFound]
"""What was found on each page, by its number from 0."""


def _word_reader(
    state: dict[str, int], found: Found, progress: TextIO
) -> Callable[[Any, Any], Future[str]]:
    """A stand-in for homr's title reader that keeps the first page's header in ``found``.

    It reads at once, not in a thread as homr's does: homr gives up the whole page when its
    title takes over a minute, and a page's words are not worth its notes.
    """

    def read_words(debug: Any, top_staff: Any) -> Future[str]:
        page, staff_top = state["page"], int(top_staff.min_y)
        if _words is not None and page == 0 and staff_top >= 30:  # later pages have no header
            try:
                image = debug.original_image
                found[page].above = _over_the_first_staff(_words, image, staff_top)
                found[page].header = header_of(found[page].above, image.shape[1], staff_top)
            except Exception as error:  # whatever the reader raises, the notes go on
                _left_out(progress, "words not read", error)
        header = found[page].header
        title: Future[str] = Future()
        title.set_result(header.title if header is not None else "")
        return title

    return read_words


def _read_the_head(found: PageFound, above: list[Line], width: float) -> None:
    """Tell the first page's header from the words at its first notes, by all that was read.

    ``above`` are the lines read by themselves above its first staff, and ``width`` is the
    page's, all in the input picture's pixels.
    """
    if not found.between or not found.between[1]:
        return
    words, staves = found.between
    marks = found.tempos[0] if found.tempos else []
    lines, apart = (
        [line for line in outside_marks(read, marks) if not is_trill(line)]
        for read in (found.signs or [], above)
    )
    found.header, noted = first_page_head(lines, apart, marks, staves, width)
    found.between = [*words, *noted], staves


def _between_staves(
    state: dict[str, int], found: Found, pictures: list[str], progress: TextIO
) -> Callable[[Any, list[Any], dict[str, Any]], None]:
    """What reads a page's words between its staves, and its pedal signs, into ``found``."""

    def read_words(debug: Any, systems: list[Any], homr_options: dict[str, Any]) -> None:
        if _words is None:
            return
        page = state["page"]
        to_input = homr_options.get("page_to_input_image", lambda point: point)
        try:
            words, signs, fingers, under, heads, lines, tempos, figures = _page_words(
                _words, debug.original_image, systems, to_input, page == 0, pictures[page]
            )
            before = found[page - 1].pedals if page - 1 in found else None
            pedals = with_a_pedal_down(signs[0], before[0] if before else [])
            found[page].between, found[page].pedals = words, (pedals, signs[1])
            found[page].tempos = tempos
            found[page].fingerings = fingers
            found[page].footnotes = under
            found[page].heads = heads
            found[page].signs = lines
            found[page].figures = figures
            found[page].page = page
            if page == 0:
                wide = float(to_input((debug.original_image.shape[1], 0.0))[0])
                above = _to_input(to_input, found[page].above)
                _read_the_head(found[page], above, wide)
        except Exception as error:  # whatever the reader raises, the notes go on
            _left_out(progress, "words not read", error)

    return read_words


def _hairpins(
    state: dict[str, int], found: Found, progress: TextIO
) -> Callable[[Any, list[Any], dict[str, Any]], None]:
    """What measures a page's staves and finds its hairpins into ``found``, once homr has them.

    The staves come first and by themselves: every later reader of the page goes by them, and
    a finder of hairpins that breaks down must cost the page its hairpins and nothing else.
    """

    def find(debug: Any, systems: list[Any], homr_options: dict[str, Any]) -> None:
        to_input = homr_options.get("page_to_input_image", lambda point: point)
        page = found[state["page"]]
        page.page = state["page"]
        try:
            page.lines = _page_lines(systems, to_input)
            page.traced = [[to_input(point) for point in line] for line in _staff_lines(systems)]
            page.space = _page_space(debug.original_image, systems, to_input)
        except Exception as error:  # whatever goes wrong, the notes go on
            _left_out(progress, "staves not measured", error)
        try:
            wedges = _page_wedges(debug.original_image, systems, to_input)
            page.hairpins = wedges, page.lines or []
        except Exception as error:  # whatever goes wrong, the notes go on
            _left_out(progress, "hairpins not read", error)

    return find


def _bar_lines(
    state: dict[str, int], found: Found, progress: TextIO
) -> Callable[[Any, list[Any], dict[str, Any]], None]:
    """What finds a page's bar lines and their kinds into ``found``, once homr has its staves."""

    def find(debug: Any, systems: list[Any], homr_options: dict[str, Any]) -> None:
        to_input = homr_options.get("page_to_input_image", lambda point: point)
        try:
            found[state["page"]].barlines = _page_bars(debug.original_image, systems, to_input)
        except Exception as error:  # whatever goes wrong, the notes go on
            _left_out(progress, "bar lines not read", error)

    return find


def _page_bars(image: Any, systems: list[Any], to_input: ToInput) -> list[list[BarLine]]:
    """The bar lines of a page, line by line, in the input picture's pixels."""
    measured = [_staves_of(system) for system in systems]
    lines = [[staff for staff, _space in line] for line in measured]
    if not any(lines):
        return []
    space = median(space for line in measured for _staff, space in line)
    return [
        [
            BarLine(*_mapped(to_input, sign.left, sign.top, sign.right, sign.bottom), sign.kind)
            for sign in line
        ]
        for line in find_bar_lines(image, lines, space)
    ]


def _go_on_from(found: Found, page: int) -> None:
    """Let a page know which staves the page before it was sung on."""
    if page - 1 in found:
        found[page].sung |= found[page - 1].sung


def _read_the_picture(picture: str, found: PageFound, progress: TextIO) -> None:
    """Find what is looked for on a page's own picture, at its full size.

    The 8 under a clef is often too faint in homr's smaller one, as an octave line's dashes are.
    """
    lines = [line for line in found.lines or [] if line]
    if not lines or not Path(picture).is_file():
        return
    space = found.space or median(staff.height for line in lines for staff in line) / 4
    staves = [staff for line in lines for staff in line]
    words = found.signs or []
    readers: tuple[tuple[str, str, Callable[[], Any]], ...] = (
        ("clefs", "eights", lambda: eights_below(picture, lines, space)),
        ("octave signs", "shifts", lambda: find_shifts(picture, words, lines, space)),
        ("tremolos", "slashed", lambda: (space, find_slashed(picture, space))),
        ("ornaments", "ornaments", lambda: (space, find_ornaments(picture, space))),
        ("open staves", "open", lambda: _bars_between(picture, lines, space)),
        ("breath marks", "breaths", lambda: (_breaths(picture, staves, words, space), staves)),
        (
            "dashed lines",
            "extenders",
            lambda: (find_extenders(grey_picture(picture), words, space), staves),
        ),
        (
            "endings",
            "endings",
            lambda: find_endings(grey_picture(picture), lines, _bars_of_lines(found), words, space),
        ),
        ("beams", "beams", lambda: (space, picture)),
    )
    for what, field_name, reader in readers:
        try:
            setattr(found, field_name, reader())
        except Exception as error:  # whatever goes wrong, the notes go on
            _left_out(progress, f"{what} not read", error)


def _bars_between(picture: str, lines: list[list[Staff]], space: float) -> list[list[float]]:
    """Where bar lines stand between the staves only, by line of music; empty where none does."""
    places = find_between(grey_picture(picture), lines, space)
    return places if any(places) else []


def _bar_places(found: PageFound) -> list[list[float]]:
    """Where each of a page's lines of music has its bar lines, those between its staves too."""
    between = iter(found.open)
    return [
        sorted([*(sign.x for sign in signs), *(next(between, []) if line else [])])
        for line, signs in zip_longest(found.lines or [], found.barlines or [], fillvalue=[])
    ]


def _bars_of_lines(found: PageFound) -> list[list[BarLine]]:
    """The bar lines of each of a page's lines of music that has a staff."""
    lines, bars = found.lines or [], found.barlines or []
    return [own for line, own in zip(lines, bars, strict=False) if line]


def _breaths(
    picture: str, staves: list[Staff], words: list[Line], space: float
) -> list[tuple[float, float, int]]:
    """The breath marks of a page's own picture."""
    ink = ink_of(grey_picture(picture))
    worded = [word for word in _of_letters(words) if len(word.text.strip()) > 2]  # not "9 3"
    return find_breaths(without_lines(ink, space) > 0, staves, worded)


def _write_ties(
    score: ElementTree.Element, picture: str, traced: list[Polyline], space: float
) -> list[tuple[int, int]]:
    """Write the ties of a page's own picture into a score.

    Returns those homr has of which none was found, each as its two notes' numbers in the score.
    """
    pairs = pairs_among(_notes_seen(score), score, space)
    places = [pair for *_notes, pair in pairs]
    unseen = write_ties(score, pairs, tied(grey_picture(picture), places, traced, space))
    number = {note: at for at, note in enumerate(score.iter("note"))}
    return [(number[first], number[second]) for first, second in unseen]


def _write_slurs(
    score: ElementTree.Element,
    picture: str,
    staves: Sequence[Staff],
    words: Sequence[Line],
    figures: Sequence[Line],
    space: float,
    unseen: Sequence[tuple[int, int]] = (),
) -> None:
    """Write the slurs of a page's own picture into a score, and the ties among its curves.

    ``unseen`` are the ties homr has there of which none was found, as :func:`_write_ties` has them.
    """
    grey = grey_picture(picture)
    curves = [
        curve
        for curve in find_curves(grey, staves, space, figures)
        if not is_of_words(curve, words)
    ]
    posts = posts_of(score, _notes_seen(score), ink_of(grey) > 0, space)
    slurs = slurs_of(curves, posts, space, staves)
    for first, second in slurs_for_ties(slurs, posts, space):
        untie(first, second)
    for (first, second), below in ties_among(slurs, posts, space):
        tie_together(first, second, below)
    slurs = without_ties(slurs, posts, space)
    notes = list(score.iter("note"))
    ties = [(notes[a], notes[b]) for a, b in unseen]
    for first, second in slurs_read_as_ties(slurs, ties, posts):
        untie(first, second)
    write_slurs(score, slurs)


def _write_beams(score: ElementTree.Element, picture: str, space: float) -> None:
    """Write the beams of a page's own picture into a score."""
    ink = by_columns(ink_of(grey_picture(picture)) > 0)
    write_beams(score, ink, _notes_seen(score), space)


def _notes_seen(
    musicxml: ElementTree.Element,
) -> list[tuple[ElementTree.Element, tuple[float, float]]]:
    """The notes and rests of a score homr wrote, each with where on the picture it saw it."""
    seen = []
    for note in musicxml.iter("note"):
        for child in note:
            where = _SEEN.match(child.text or "") if child.tag is ElementTree.Comment else None
            if where:
                seen.append((note, (float(where[1]), float(where[2]))))
                break
    return seen


def _whose(found: PageFound, margin: float | None = None, close: bool = False) -> Whose | None:
    """What tells whose line of music a mark of the page is, by its picture; None without one.

    ``margin`` is how much paper, in staff spaces, a mark's box is given about its ink; ``close``
    says that the marks' boxes are close around them.
    """
    if not found.beams:
        return None
    space, picture = found.beams
    ink = ink_of(grey_picture(picture)) > 0

    def lines(box: Box) -> Sequence[list[Staff]]:
        own = box if margin is None else about_its_ink(box, ink, margin * space)
        return on_its_own_line(own, found.lines or [], ink, space, close)

    return lines


def _write_between(
    score: ElementTree.Element,
    between: PageWords,
    found: PageFound,
    from_the_top: bool = False,
) -> None:
    """Write the words between the staves into a score, each at the note nearest its start.

    How high they stand is told from the staff of that note, or ``from_the_top`` one of its line.
    """
    words, staves = between
    notes = _notes_seen(score)
    bars = [(bar.x, bar.top, bar.bottom) for line in found.barlines or [] for bar in line]
    where = [where for _note, where in notes]
    placed = place(words, staves, where, found.lines or [], _whose(found, WORDS_MARGIN), bars)
    looks: list[dict[str, str]] = []
    if placed and found.beams and found.size and any(found.lines or []):
        layout = _layout_of(found)
        page, lines = grey_picture(found.beams[1]), [line for line in layout.lines if line]
        for word, at, _above in placed:
            note, (x, y) = notes[at]
            row, staff = staff_beside(x, x, y, lines, below=1.0)
            left = _left_of(note, x, layout.space)
            its = lines[row][0 if from_the_top else staff]
            looks.append(word_look(page, word, left, its, layout))
    write_words([(notes[i][0], word.text, above) for word, i, above in placed], score, looks)


_HEAD, _WHOLE = 0.6, 1.0
"""How far the left of a note's head is from its middle, in staff spaces, and of a whole note's."""


def _left_of(note: ElementTree.Element, x: float, space: float) -> float:
    """Where the left of a note's head is whose middle is at ``x``."""
    return x - space * (_WHOLE if note.findtext("type") == "whole" else _HEAD)


def _write_header(score: ElementTree.Element, header: Header, found: PageFound) -> None:
    """Write the header into a score, what it says over the first note as it is printed there."""
    notes = _notes_seen(score)
    if not (notes and found.signs and found.beams and found.size and any(found.lines or [])):
        write_header(header, score)
        return
    (note, (x, _y)), lines = notes[0], found.signs
    layout, page = _layout_of(found), grey_picture(found.beams[1])
    staff = next(line for line in layout.lines if line)[0]

    def look(text: str) -> dict[str, str]:
        line = next((line for line in lines if are_alike(line.text.strip(), text)), None)
        if line is None:
            return {}
        return word_look(page, line, _left_of(note, x, layout.space), staff, layout)

    write_header(header, score, look)


def _write_words(score: ElementTree.Element, between: PageWords, found: PageFound) -> None:
    """Write the words for the player into a score, but for those that are sung."""
    words, staves = between
    if found.signs and found.space:
        sung, _notes = _verses(score, found)
        words = [word for word in words if not in_a_verse(word, sung)]
    _write_between(score, (words, staves), found)


def _verses(
    score: ElementTree.Element, found: PageFound
) -> tuple[list[Verse], list[ElementTree.Element]]:
    """The verses sung on a page, and the notes that they count, each chord's first."""
    seen = _notes_sung(score)
    held = _held_over(score)
    places = [SungNote(x, y, note in held) for note, (x, y) in seen]
    space, words, lines = found.space or 0.0, found.signs or [], found.lines or []
    if found.beams:
        _space, picture = found.beams
        words = with_lines_between(words, lines, ink_of(grey_picture(picture)) > 0, space)
    found_verses = verses(words, lines, places, space, found.sung)
    return found_verses, [note for note, _where in seen]


def _notes_sung(
    score: ElementTree.Element,
) -> list[tuple[ElementTree.Element, tuple[float, float]]]:
    """The notes a syllable may stand under, each chord's first, with where each was seen."""
    return [
        (note, where)
        for note, where in _notes_seen(score)
        if all(note.find(other) is None for other in ("rest", "chord", "grace"))
    ]


def _write_verses(score: ElementTree.Element, found: PageFound) -> None:
    """Write the verses of a page into a score, and keep which of its staves are sung."""
    sung, notes = _verses(score, found)
    write_lyrics(sung, notes)
    found.verses = sung
    found.sung |= sung_on(sung, found.space or 0.0)


def _held_over(score: ElementTree.Element) -> set[ElementTree.Element]:
    """The notes that go on with what is sung before them: tied to it, or under its slur."""
    held = {note for note in score.iter("note") if note.find("tie[@type='stop']") is not None}
    for part in score.iter("part"):
        under: dict[str, set[str]] = defaultdict(set)
        for note in part.iterfind("measure/note"):
            voice = note.findtext("voice") or "1"
            if under[voice]:
                held.add(note)
            for slur in note.iterfind("notations/slur"):
                change = under[voice].add if slur.get("type") == "start" else under[voice].discard
                change(slur.get("number", "1"))
    return held


def _write_dynamics(score: ElementTree.Element, found: PageFound) -> None:
    """Write the dynamics read by themselves into a score, each at the note it is printed at."""
    notes = _notes_seen(score)
    places = [where for _note, where in notes]
    placed = place_dynamics(
        found.dynamics or [], found.lines or [], places, found.space or 0.0, _whose(found)
    )
    lines = [line for line in found.lines or [] if line]
    stand: list[dict[str, str] | None] = []
    if found.beams and lines:
        space, picture = found.beams
        page = grey_picture(picture)
        for line, at, _above in placed:
            x, y = places[at]
            row, staff = staff_beside(x, x, y, lines, below=1.0)
            stand.append(dynamic_place(page, line, x, lines[row][staff], space))
    write_dynamics([(notes[at][0], line.text, above) for line, at, above in placed], score, stand)


def _write_hairpins(
    score: ElementTree.Element, hairpins: PageWedges, whose: Whose | None = None
) -> None:
    """Write the hairpins into a score, each from the note it begins at to the one it ends at.

    Those that are accents, too long for homr to know, are written as accents.
    """
    wedges, systems = hairpins
    notes = _notes_seen(score)
    heads = [(note, where) for note, where in notes if note.find("rest") is None]
    space = median(staff.height for system in systems for staff in system) / 4
    accents = accents_among(wedges, [where for _note, where in heads], space)
    write_accents([heads[index][0] for index in accents.values()], score)
    wedges = [wedge for number, wedge in enumerate(wedges) if number not in accents]
    placed = place_wedges(wedges, systems, [where for _note, where in notes], whose)
    write_wedges(placed, [note for note, _where in notes], score)


def _write_articulations(
    score: ElementTree.Element,
    picture: str,
    staves: list[Staff],
    words: Sequence[Line],
    space: float,
) -> None:
    """Write the accents, tenutos, wedges and fermatas of a page's own picture into a score."""
    chords: list[list[tuple[ElementTree.Element, tuple[float, float]]]] = []
    for note, where in _notes_seen(score):
        if note.find("chord") is not None and chords:
            chords[-1].append((note, where))
        else:
            chords.append([(note, where)])
    ink = ink_of(grey_picture(picture)) > 0
    clear = without_lines(ink.astype("uint8") * 255, space)
    texts = _of_letters(words)
    signs = [
        sign
        for sign in find_articulations(ink, clear, space)
        if not in_words(centre(sign.box), texts)
    ]
    lines = lines_of(ink, staves, space)
    alone = write_fermatas(chords, find_fermatas(clear, space), staves, space, lines)
    write_over_bar_lines(score, chords, alone, staves)
    chords = [chord for chord in chords if chord[0][0].find("rest") is None]
    places = [[where for _note, where in chord] for chord in chords]
    placed = on_their_notes(signs, places, lines, ink, space)
    write_articulations([[note for note, _where in chord] for chord in chords], placed)
    say_sides(chords, ((index, sign.kind, centre(sign.box)) for index, sign in placed), lines)


def _lines_seen(picture: str, staves: Sequence[Staff], space: float) -> list[Lines]:
    """The lines of a page's staves, as its own picture shows them; none without a picture."""
    return lines_of(ink_of(grey_picture(picture)) > 0, staves, space) if picture else []


def _write_staccatos(
    score: ElementTree.Element,
    picture: str,
    digits: list[Line],
    space: float,
    words: Sequence[Line] = (),
    staves: Sequence[Staff] = (),
) -> None:
    """Write the staccato dots of a page's own picture into a score, where homr has none.

    Without a picture only what homr made of the ends of slurs is taken out.
    """
    chords: list[list[tuple[ElementTree.Element, tuple[float, float]]]] = []
    for note, where in _notes_seen(score):
        if note.find("chord") is not None and chords:
            chords[-1].append((note, where))
        elif note.find("rest") is None and note.find("grace") is None:
            chords.append([(note, where)])
        else:
            chords.append([])
    dotted: dict[int, tuple[float, float]] = {}
    if picture:
        places = [[where for _note, where in chord] for chord in chords]
        dotted = staccato_chords(grey_picture(picture), places, digits, space, words)
        unless = ("staccato", "staccatissimo", "detached-legato")
        write_articulation("staccato", [chords[index][0][0] for index in dotted], score, unless)
    own = [[note for note, _where in chord] for chord in chords]
    take_unprinted(own, "staccato", dotted)
    without_slur_ends_as_dots(own, dotted)
    lines = _lines_seen(picture, staves, space)
    say_sides(chords, ((index, "staccato", dot) for index, dot in dotted.items()), lines)


def _write_ornaments(
    score: ElementTree.Element, signs: Sequence[Ornament], space: float, found: PageFound
) -> None:
    """Write the turns, the mordents and the trills of a page into a score, where they stand."""
    lines: list[Lines] = []
    if found.beams:
        staves = [staff for line in found.lines or [] for staff in line]
        lines = _lines_seen(found.beams[1], staves, found.beams[0])
    write_ornaments(score, signs, space, _notes_seen, lines)


def _write_pedals(score: ElementTree.Element, pedals: PageWords) -> None:
    """Write the pedal's steps into a score, each at the note it takes effect at."""
    signs, staves = pedals
    notes = _notes_seen(score)
    placed = place_pedal(signs, staves, [where for _note, where in notes])
    write_pedal([(notes[i][0], kind) for i, kind in placed], score)


def _write_fingerings(score: ElementTree.Element, fingerings: PageWords, page: PageFound) -> None:
    """Write the fingerings into a score, each as the fingering of the note it stands at."""
    found, staves = fingerings
    figured, lines = page.figured or [], [line for line in page.lines or [] if line]
    found = without_tuplet_figures(found, score, figured, _notes_seen)
    found = without_numbers(found, page.signs or [], page.endings or [], lines)
    if page.signs and page.space:  # the syllable *o* is read as a 0
        sung, _notes = _verses(score, page)
        found = [digit for digit in found if not in_a_verse(digit, sung)]
    seen = _notes_seen(score)
    notes = [(note, where) for note, where in seen if note.find("rest") is None]
    found = off_rests(found, [where for note, where in seen if note.find("rest") is not None])
    found = off_graces(found, [where for note, where in notes if note.find("grace") is not None])
    found = without_the_pages_number(found, page.page + 1, staves)
    chords = list(accumulate(int(note.find("chord") is None) for note, _where in notes))
    placed = place_fingers(found, staves, [where for _note, where in notes], chords)
    _dump(
        "fingers",
        {
            "found": [asdict(line) for line in found],
            "notes": [where for _note, where in notes],
            "placed": [(asdict(line), index, above) for line, index, above in placed],
        },
    )
    write_triplets([notes[i][0] for line, i, _above in placed if line.leaning], score)
    said = {line.text.strip() for line, _i, _above in placed}
    if len(said) == 1 and any(figure.text.strip() in said for figure in page.figures or []):
        placed = []  # beside a page's triplets, 3s and no other finger are triplets' too
    placed.sort(key=lambda entry: entry[0].top)  # as the digits stand, the highest first
    column = median(staff.height for staff in staves) / 4 if staves else 0.0  # a staff space
    written = write_fingerings(
        [(notes[i][0], line.text.strip(), above) for line, i, above in placed],
        score,
        {note: x for note, (x, _y) in notes},
        column,
        {str(group.number) for group in figured},
    )
    if page.beams:
        space, picture = page.beams
        ruled = _lines_seen(picture, [staff for line in lines for staff in line], space)
        for number, fingering in written.items():
            digit, at, _above = placed[number]
            chord = [each for each, own in zip(notes, chords, strict=True) if own == chords[at]]
            say_where(fingering, (digit.centre, (digit.top + digit.bottom) / 2), chord, ruled)


def _changes(found: PageFound) -> list[tuple[str, Callable[[ElementTree.Element], None]]]:
    """What to write into a score of what was found, each named for what it adds."""
    header, between, hairpins, pedals = found.header, found.between, found.hairpins, found.pedals
    fingerings = found.fingerings
    changes: list[tuple[str, Callable[[ElementTree.Element], None]]] = []
    if between and between[0]:
        changes.append(("words", lambda score: _write_words(score, between, found)))
    if found.tempos and found.tempos[0]:
        tempos = found.tempos  # a mark's words are written with its tempo, not in the header
        changes.append(("tempo", lambda score: _write_between(score, tempos, found, True)))
        header = header and without_tempo_words(header, tempos[0])
    if found.dynamics:
        changes.append(("dynamics", lambda score: _write_dynamics(score, found)))
    if hairpins and hairpins[0]:
        changes.append(
            ("hairpins", lambda score: _write_hairpins(score, hairpins, _whose(found, close=True)))
        )
    if pedals and pedals[0]:
        changes.append(("pedal", lambda score: _write_pedals(score, pedals)))
    if fingerings and fingerings[0]:
        changes.append(("fingerings", lambda score: _write_fingerings(score, fingerings, found)))
    if found.slashed and found.slashed[1]:
        space, slashed = found.slashed
        changes.append(
            ("tremolos", lambda score: write_tremolos(score, slashed, space, _notes_seen))
        )
    changes += _picture_changes(found)
    if header:
        changes.append(  # after the syllables, which say whether somebody sings
            (
                "words",
                lambda score: _write_header(
                    score, header if found.sung else without_poet(header), found
                ),
            )
        )
    if found.footnotes:
        under, page = found.footnotes, found.page + 1
        changes.append(("footnotes", lambda score: write_footnotes(under, score, page)))
    return changes + _page_changes(found)


def _picture_changes(
    found: PageFound,
) -> list[tuple[str, Callable[[ElementTree.Element], None]]]:
    """What to write into a score of the marks read off the page's own picture."""
    changes: list[tuple[str, Callable[[ElementTree.Element], None]]] = []
    if found.breaths and found.breaths[0]:
        marks, staves = found.breaths
        changes.append(
            ("breath marks", lambda score: write_breaths(score, marks, staves, _notes_seen(score)))
        )
    if found.extenders and found.extenders[0]:
        extenders, under = found.extenders
        changes.append(
            (
                "dashed lines",
                lambda score: write_extenders(score, extenders, under, _notes_seen(score)),
            )
        )
    if found.beams:
        space, picture = found.beams
        traced = found.traced or []
        changes.append(("beams", lambda score: _write_beams(score, picture, space)))
        read = found.fingerings[0] if found.fingerings else []
        words = found.signs or []
        staves = [staff for line in found.lines or [] for staff in line]
        changes.append(
            (
                "articulations",
                lambda score: _write_articulations(score, picture, staves, words, space),
            )
        )
        changes.append(
            (
                "staccato",
                lambda score: _write_staccatos(score, picture, read, space, words, staves),
            )
        )
        # After the dots: a note under one is struck, not tied to.
        unseen: list[tuple[int, int]] = []
        changes.append(
            ("ties", lambda score: unseen.extend(_write_ties(score, picture, traced, space)))
        )
        figures = found.figures or []
        changes.append(
            (
                "slurs",
                lambda score: _write_slurs(score, picture, staves, words, figures, space, unseen),
            )
        )
    if found.signs and found.space:  # after the ties: no syllable is sung on a note tied to
        changes.append(("lyrics", lambda score: _write_verses(score, found)))
    if found.page == 0 and found.signs and found.size and not numbered(found.signs, found.size[1]):
        changes.append(("page number", write_unnumbered))
    return changes


def _staff_changes(found: PageFound) -> list[tuple[str, Callable[[ElementTree.Element], None]]]:
    """What to write into a score of how its staves are read: the 8 of a clef, the rests' height."""
    eights, rests = found.eights, found.rests
    changes: list[tuple[str, Callable[[ElementTree.Element], None]]] = []
    if eights and any(map(any, eights)):
        changes.append(("clefs", lambda score: lower_an_octave(score, eights)))
    if rests:  # after the clefs: a height is told as the note that stands there
        changes.append(("rests", lambda score: write_heights(score, rests, _notes_seen(score))))
    return changes


def _page_changes(found: PageFound) -> list[tuple[str, Callable[[ElementTree.Element], None]]]:
    """What to write into a score of the page's lines: breaks, pieces, bar lines, layout."""
    lines, number = found.lines, found.page
    if not lines:
        return []
    changes = _staff_changes(found)
    if found.shifts:
        shifts = found.shifts
        changes.append(("octave signs", lambda score: _write_shifts(score, shifts, lines)))
    if len(lines) > 1 or number > 0:
        changes.append(("breaks", lambda score: _write_breaks(score, lines, number)))
    if found.signs and found.space:
        words, space = found.signs, found.space
        changes.append(("names", lambda score: _write_names(score, words, lines, space, number)))
    if found.heads:
        heads = found.heads
        changes.append(("pieces", lambda score: _write_heads(score, heads, lines)))
    if found.barlines and any(found.barlines):
        signs = found.barlines
        changes.append(("bar lines", lambda score: _write_bar_lines(score, signs, lines)))
    if found.endings is not None:
        endings = found.endings
        changes.append(("endings", lambda score: _write_endings(score, endings, lines)))
    if any(lines) and found.size:
        changes.append(("layout", lambda score: _write_layout(score, found)))
    return changes


def _picture_size(picture: str) -> tuple[int, int] | None:
    """A picture's width and height in pixels, as it is read; None when it cannot be opened."""
    try:
        height, width = grey_picture(picture).shape
    except Exception:  # the notes are still read: only the layout wants the size
        return None
    return width, height


def _line_of(lines: list[list[Staff]], y: float) -> int:
    """Which of a page's lines of music a height falls in: the nearest, by the gaps between."""
    tops = [min(staff.top for staff in line) for line in lines]
    bottoms = [max(staff.bottom for staff in line) for line in lines]
    edges = [(bottom + top) / 2 for bottom, top in zip(bottoms[:-1], tops[1:], strict=True)]
    return sum(1 for edge in edges if y >= edge)


def _layout_of(found: PageFound) -> PageLayout:
    """The page's layout: its sheet, and its staves as they lie on it."""
    assert found.lines and found.size
    lines = [line for line in found.lines if line]
    space = found.space or median(staff.height for line in lines for staff in line) / 4
    width, height = map(float, found.size)
    dpi = believed(found.dpi, space)
    if dpi is None:
        dpi, height = as_sheet(width, height, space)
    staves = found.lines
    if found.beams:
        _space, picture = found.beams
        staves, space = settled(picture, staves, space)
    return PageLayout(width, height, dpi, space, staves)


def _header_by_place(found: PageFound) -> Header | None:
    """The first page's header, by where its lines stand once they are measured on the page."""
    if found.page or found.header is None or not (found.signs and found.beams and found.size):
        return found.header
    if not any(found.lines or []):
        return found.header
    marks = found.tempos[0] if found.tempos else []
    lines = [line for line in outside_marks(found.signs, marks) if not is_trill(line)]
    return header_by_place(found.header, lines, found.beams[1], _layout_of(found))


def _write_layout(score: ElementTree.Element, found: PageFound) -> None:
    """Write the page's layout into a score homr wrote.

    Its sheet, staff size and margins, and the place of each line and bar line.
    """
    assert found.lines
    layout = replace(_layout_of(found), bar_lines=_bar_places(found))
    titles = {}
    if found.page == 0 and found.header and found.signs and found.beams:
        titles = titles_printed(found.header, found.signs, found.beams[1], layout)
        layout = replace(layout, head=min((each.top for each in titles.values()), default=None))
    measures = []
    for part in score.findall("part"):
        own: list[tuple[int | None, tuple[float, float]]] = []
        for measure in part.findall("measure"):
            seen = [where for _note, where in _notes_seen(measure)]
            if seen:
                line = _line_of(found.lines, seen[0][1])
                own.append((line, (min(x for x, _y in seen), max(x for x, _y in seen))))
            else:
                own.append((None, (0.0, 0.0)))
        measures.append(own)
    write_layout(score, layout, measures, found.page == 0, _notes_seen)
    say_key_left(score, after_clefs(found.altering, layout))
    write_titles(score, titles, layout)
    if found.beams and found.signs:
        words = found.signs + found.numbers
        say_lines(score, words, found.header, found.beams[1], layout)
    if found.beams and found.verses:
        sung = [note for note, _where in _notes_sung(score)]
        write_lyric_looks(score, found.verses, sung, found.beams[1], layout)
    if found.beams and layout.dpi:
        _write_bar_numbers(score, found, layout)


def _write_bar_numbers(score: ElementTree.Element, found: PageFound, layout: PageLayout) -> None:
    """Say at the first measure of a page how its lines are numbered, where it tells."""
    assert found.beams and layout.dpi
    _space, picture = found.beams
    first = score.find("part/measure")
    numbers = read_bar_numbers(picture, layout.lines, layout.space, layout.dpi, found.page == 0)
    if numbers is not None and first is not None:
        write_bar_numbers(first, numbers)


def _write_shifts(
    score: ElementTree.Element, shifts: list[Shift], lines: list[list[Staff]]
) -> None:
    """Move the notes under each octave sign of a page, in the score homr wrote."""
    lines = [line for line in lines if line]
    write_shifts(score, shifts, lines, _notes_seen, lambda y: _line_of(lines, y))


def _write_bar_lines(
    score: ElementTree.Element, signs: list[list[BarLine]], lines: list[list[Staff]]
) -> None:
    """Write the kind of bar line each measure ends at, as found on the page, into homr's score.

    A double bar, a final bar, a repeat homr did not read; what it read, it keeps.
    """
    for part in score.findall("part"):
        measures = part.findall("measure")
        notes = [[where for _note, where in _notes_seen(measure)] for measure in measures]
        placed = place_bar_lines(signs, lines, notes)
        write_bar_lines(
            [
                (
                    measures[index] if index >= 0 else None,
                    kind,
                    measures[index + 1] if index + 1 < len(measures) else None,
                )
                for index, kind in placed
            ]
        )


def _write_endings(
    score: ElementTree.Element, endings: list[Ending], lines: list[list[Staff]]
) -> None:
    """Write the endings found on a page into homr's score, and none but those."""
    lines = [line for line in lines if line]
    write_endings(
        score, endings, lines, lambda measure: [where for _note, where in _notes_seen(measure)]
    )


def _write_breaks(score: ElementTree.Element, lines: list[list[Staff]], page: int) -> None:
    """Mark where the page's lines of music begin, and the page itself, in a score homr wrote.

    A measure whose first note homr saw on a lower line than the measure before begins a new
    system (``<print new-system="yes"/>``); the first measure of every page but the first
    begins a new page. ``lines`` are the page's, top first, each its staves.
    """
    tops = [min(staff.top for staff in line) for line in lines]
    bottoms = [max(staff.bottom for staff in line) for line in lines]
    edges = [(bottom + top) / 2 for bottom, top in zip(bottoms[:-1], tops[1:], strict=True)]
    for part in score.findall("part"):
        last = 0
        for number, measure in enumerate(part.findall("measure")):
            seen = _notes_seen(measure)
            at = sum(1 for edge in edges if seen[0][1][1] >= edge) if seen else last
            new_page = number == 0 and page > 0
            if new_page or at > last:
                mark = ElementTree.Element("print")
                mark.set("new-page" if new_page else "new-system", "yes")
                measure.insert(0, mark)
            last = max(last, at)


def _write_names(
    score: ElementTree.Element,
    words: list[Line],
    lines: list[list[Staff]],
    space: float,
    page: int,
) -> None:
    """Write what the staves of a page are called into a score homr wrote."""

    def line_of(measure: ElementTree.Element) -> int | None:
        seen = _notes_seen(measure)
        return _line_of(lines, seen[0][1][1]) if seen else None

    write_names(score, words, lines, line_of, space, first_page=page == 0)


def _write_heads(score: ElementTree.Element, heads: list[Head], lines: list[list[Staff]]) -> None:
    """Mark where each piece that begins on the page begins, with its head, in homr's score.

    The first measure of the first part whose first note homr saw on the piece's first line
    opens with a direction the importer knows (:data:`PIECE`): the title in bold, then each
    paragraph of the instruction. Any other program shows them as words over the music.
    """
    part = score.find("part")
    if part is None:
        return
    measures = part.findall("measure")
    firsts: dict[int, ElementTree.Element] = {}
    for measure in measures:
        seen = _notes_seen(measure)
        if seen:
            firsts.setdefault(_line_of(lines, seen[0][1][1]), measure)
    for head in heads:
        measure = firsts.get(head.line)
        if measure is None:
            continue
        direction = ElementTree.Element("direction", placement="above")
        kind = ElementTree.SubElement(direction, "direction-type")
        ElementTree.SubElement(kind, "other-direction").text = PIECE
        if head.title:
            kind = ElementTree.SubElement(direction, "direction-type")
            words = ElementTree.SubElement(kind, "words")
            words.set("font-weight", "bold")
            words.set("justify", "center")
            words.text = head.title
        for paragraph in head.paragraphs:
            kind = ElementTree.SubElement(direction, "direction-type")
            ElementTree.SubElement(kind, "words").text = paragraph
        at = next(
            (i for i, child in enumerate(measure) if child.tag not in ("print", "attributes")),
            len(measure),
        )
        measure.insert(at, direction)


def _changes_in(
    score: ElementTree.Element, found: PageFound
) -> list[tuple[str, Callable[[ElementTree.Element], None]]]:
    """What to write into a score homr wrote: what was found, and what its own marks ask for."""
    changes = _changes(found)
    if any(mark.get("type") in ("start", "stop") for mark in score.iter("tremolo")):
        changes.append(("tremolo pairs", without_half_tremolos))
    if found.trembled:
        pairs = found.trembled
        changes.append(("tremolos", lambda score: write_trembled(score, pairs, _notes_seen)))
    if found.figured is not None and score.find(".//time-modification") is not None:
        figured = found.figured  # before the fingerings, whose digits make tuplets as well
        changes.insert(0, ("tuplets", lambda score: write_tuplets(score, figured, _notes_seen)))
    if found.timed and not found.open:  # where notes ring over the bar lines no bar is by itself
        bars = found.timed
        changes.insert(0, ("bars as timed", lambda score: write_timed(score, bars, _notes_seen)))
    between, signs = found.ornaments or (found.space or 0.0, [])
    signs = signs + trills_read(found.signs or [])
    if signs or has_ornaments(score):  # what homr named itself is put right as well
        changes.append(("ornaments", lambda score: _write_ornaments(score, signs, between, found)))
    if not found.beams and score.find(".//staccato") is not None:  # no picture to look at
        changes.append(("ends of slurs", lambda score: _write_staccatos(score, "", [], 0.0)))
    if found.open:
        changes.append(("open staves", say_open))
    if found.repeats:  # last of all, for the notes are copied with all that is written at them
        again = found.repeats
        changes.append(("repeats", lambda score: write_repeats(score, again, _notes_seen)))
    return changes


def _write_found(found: PageFound, musicxml: Path, progress: TextIO) -> None:
    """Add what was found beside homr to the MusicXML file it wrote.

    That is the header, the words between the staves, the hairpins, the pedal and the
    fingerings. What does not fit is left out, and the file as homr wrote it where nothing does:
    its notes are worth more.
    """
    _dump_copy("musicxml", musicxml)
    try:
        comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
        score = ElementTree.parse(musicxml, comments).getroot()
    except Exception as error:  # a file homr wrote that cannot be read is left as it is
        _left_out(progress, "words not written", error)
        return
    try:
        header = _header_by_place(found)
        title = score.find("work/work-title")  # homr wrote it as the words tell it
        if title is not None and header and found.header and header.title != found.header.title:
            title.text = header.title
        found.header = header
    except Exception as error:  # it stays as its words tell it
        _left_out(progress, "titles not placed", error)
    score, changed = _with_found(score, found, progress)
    try:
        stay = _staying_as_read(score, found)
    except Exception as error:  # whatever went wrong, the bars are as they were mended
        _left_out(progress, "bars not kept as read", error)
        stay = 0
    if changed or stay:
        ElementTree.ElementTree(score).write(musicxml, encoding="UTF-8", xml_declaration=True)
        _dump_copy("written", musicxml)


MENDING = frozenset(
    {
        "tremolos",
        "tremolo pairs",
        "beams",
        "articulations",
        "staccato",
        "ends of slurs",
        "ties",
        "slurs",
        "clefs",
        "tuplets",
        "bars as timed",
        "open staves",
        "repeats",
    }
)
"""The changes that mend what homr read. The others add what it does not read at all."""


def _with_found(
    score: ElementTree.Element, found: PageFound, progress: TextIO, mending: bool = True
) -> tuple[ElementTree.Element, bool]:
    """A score with what was found beside homr written into it, and whether anything was.

    Without ``mending``, only what homr does not read is: its own notes are not touched.
    """
    changed = False
    for what, change in _changes_in(score, found):
        if what in MENDING and not mending:
            continue
        trial = copy.deepcopy(score)
        try:
            change(trial)
        except Exception as error:  # whatever went wrong, the notes are kept
            _left_out(progress, f"{what} not written", error)
        else:
            score, changed = trial, True
    return score, changed


def _staying_as_read(score: ElementTree.Element, found: PageFound) -> int:
    """Put homr's own reading back in the bars of a mended page that hold as it read them.

    How many stay (:mod:`euterpes.omr_guard`). What homr does not read is written onto its own
    reading as it was onto the mended one, so a bar that stays keeps its words, marks and
    fingerings. A page whose notes ring over its bar lines is left as mended: there no bar holds
    by itself.
    """
    as_read, found.as_read = found.as_read, None  # a page is asked once, and the copy let go
    if not isinstance(as_read, ElementTree.Element) or found.open:
        return 0
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    as_read = ElementTree.fromstring(ElementTree.tostring(as_read), comments)  # as from its file
    digits, space = found.figures, found.space or 0.0
    at_heads(as_read, score, space)  # what is added is placed by the heads, as on the mended page
    as_read, _changed = _with_found(as_read, replace(found), io.StringIO(), mending=False)
    if digits is not None:
        marked = copy.deepcopy(as_read)
        with contextlib.suppress(Exception):  # its tuplets stay marked as homr marked them
            write_tuplets_read(marked, found.figured or [], digits, space, _notes_seen)
            as_read = marked
    _dump("as-read", ElementTree.tostring(as_read, encoding="unicode"))
    which = staying(score, as_read, found.began_in)
    put_back(score, as_read, which)
    _dump("kept", which)
    return len(which)


class StoppedError(Exception):
    """Raised out of :func:`read` when it was asked to stop."""


def _stop_if(stopped: Callable[[], bool] | None) -> None:
    """Give up the reading where ``stopped`` says so."""
    if stopped is not None and stopped():
        raise StoppedError("the reading was stopped")


def read(
    pictures: list[str],
    output: Path,
    progress: TextIO,
    stopped: Callable[[], bool] | None = None,
) -> bool:
    """Read each picture as a page and write what was read to ``output``.

    Returns whether any page was read.

    Args:
        pictures: The pages, one picture each.
        output: The MusicXML file to write.
        progress: Where the share done and why a page could not be read are written.
        stopped: Asked before each page, once its staves are found and after each staff;
            where it says so the reading gives up. The phone, which cannot end a process, stops
            a reading with it.

    Raises:
        StoppedError: If ``stopped`` said so.
    """
    written = read_pages(pictures, range(len(pictures)), progress, stopped)
    if written:
        _join(written, output)
    return bool(written)


class _AllSeenError(Exception):
    """Raised to leave homr once a page's words and staves are known, before its notes."""


def printed_on(picture: Path, number: int = 0) -> PrintedPage:
    """The words and the staff lines printed on a page, without its notes being read.

    Args:
        picture: The page's picture.
        number: Which page of its file, from 0.

    Raises:
        Exception: What homr raises where it finds no staff on the page.
    """
    from homr import main as homr
    from homr import staff_detection
    from homr.music_xml_generator import XmlGeneratorArguments

    seen: list[tuple[list[Line], list[Any]]] = []

    def look(debug: Any, systems: list[Any], *_args: Any, **options: Any) -> None:
        to_input = options.get("page_to_input_image", lambda point: point)
        lines = _all_words(_words, debug.original_image, systems) if _words is not None else []
        staves = [
            [[[to_input(point) for point in line] for line in staff] for staff in _lines_of(system)]
            for system in in_reading_order(systems)
        ]
        seen.append((_to_input(to_input, lines), staves))
        raise _AllSeenError

    untitled: Future[str] = Future()
    untitled.set_result("")
    with (
        tempfile.TemporaryDirectory() as folder,  # homr writes, and deletes, beside the picture
        _patched(
            (homr, "parse_staffs", look),
            (homr, "detect_title", lambda *_args: untitled),
            *_opening_patches(),
            *_segmenting_patches(homr),
            *_grouping_patches(homr),
            *_detecting_patches(staff_detection),
        ),
        contextlib.suppress(_AllSeenError),
    ):
        own = Path(folder) / f"page{picture.suffix}"
        shutil.copyfile(picture, own)
        homr.process_image(str(own), _homr_config(homr), XmlGeneratorArguments())
    ((lines, staves),) = seen
    return printed_page(number, grey_picture(picture), picture_dpi(picture), lines, staves)


def _all_words(reader: Callable[..., Any], image: Any, systems: list[Any]) -> list[Line]:
    """Every word on a page, and every letter or number that stands alone, but its music's signs."""
    lines, narrow = _read_wide(reader, image)
    measured = [each for system in systems for each in _staves_of(system)]
    space = median(space for _staff, space in measured)
    grey = grey_picture(image)
    ink = grey < (int(grey.min()) + int(grey.max())) // 2
    filled, white = heads_told_apart(ink, space)
    lone = [line for box in narrow for line in _read_box(reader, image, *box)]
    staves = [staff for staff, _space in measured]
    return lines + without_signs(lone, staves, [*filled, *white])


def _homr_config(homr: Any) -> Any:
    """How homr is asked to read."""
    return homr.ProcessingConfig(
        enable_debug=False,
        enable_cache=False,
        write_staff_positions=False,
        read_staff_positions=False,
        selected_staff=-1,
        transformer_use_gpu=False,
        segnet_use_gpu=False,
        coreml_encoder=False,
        title_detection=_words is not None,
    )


def read_pages(
    pictures: list[str],
    which: Iterable[int],
    progress: TextIO,
    stopped: Callable[[], bool] | None = None,
    by_page: bool = False,
) -> list[str]:
    """Read the pictures numbered in ``which``, one after the other, each as the page it is.

    A page is its picture's place in ``pictures``, whichever of them this reads: the first
    carries the header, and later ones begin a new page. Returns the MusicXML files homr wrote,
    in the order read. Several readers can share a score's pages: each takes the numbers it is
    handed (:func:`take_pages`) and :func:`join_pages` joins what they wrote.

    Args:
        pictures: Every page of the score, one picture each.
        which: The numbers of the pages to read, from 0.
        progress: Where the share done and why a page could not be read are written.
        stopped: As in :func:`read`.
        by_page: Whether the share is written as ``page NUMBER SHARE``, for the program that
            joins the lines of several readers, rather than as the share of all the pages.

    Raises:
        StoppedError: If ``stopped`` said so.
    """
    import onnxruntime
    from homr import main as homr
    from homr import staff_detection, staff_dewarping, staff_parsing, staff_parsing_tromr
    from homr.music_xml_generator import XmlGeneratorArguments

    onnxruntime.set_default_logger_severity(3)
    config = _homr_config(homr)
    pages = len(pictures)
    state = {"page": 0, "staff": 0, "staves": 1, "done": 0}
    found: Found = defaultdict(PageFound)
    read_words = _word_reader(state, found, progress)
    read_between = _between_staves(state, found, pictures, progress)
    find_hairpins = _hairpins(state, found, progress)
    find_bar_lines_on = _bar_lines(state, found, progress)

    def tell(share_of_page: float) -> None:
        if by_page:
            progress.write(f"page {state['page']} {share_of_page:.3f}\n")
        else:
            progress.write(f"{(state['done'] + share_of_page) / pages:.3f}\n")
        progress.flush()
        _stop_if(stopped)

    def a_staff_done() -> None:
        state["staff"] += 1
        tell(SEGMENTATION_SHARE + (1 - SEGMENTATION_SHARE) * state["staff"] / state["staves"])

    parse_staffs = homr.parse_staffs
    read_staff = SideBySide(staff_parsing.parse_staff_image, a_staff_done)

    def counted_staves(debug: Any, staffs: list, *args: Any, **kwargs: Any) -> Any:
        state["staff"], state["staves"] = 0, max(sum(len(row.staffs) for row in staffs), 1)
        tell(SEGMENTATION_SHARE)
        staffs = whole_systems(staffs)
        _follow_staves(debug, staffs, progress)
        staffs = in_reading_order(staffs)
        _without_preface(debug, staffs[:1] if state["page"] == 0 else [], progress)
        read_between(debug, staffs, kwargs)
        find_hairpins(debug, staffs, kwargs)
        find_bar_lines_on(debug, staffs, kwargs)
        hiding = _hiding_patches(staff_parsing, debug, progress)
        with _patched(*_cropping_patches(staff_parsing, staffs), *hiding):
            return read_staff.all_of(parse_staffs, debug, staffs, *args, **kwargs)

    written: list[str] = []
    with (
        _no_page_afterwards(),
        _patched(
            (homr, "parse_staffs", counted_staves),
            (homr, "detect_title", read_words),
            (staff_parsing, "parse_staff_image", read_staff),
            (staff_parsing_tromr, "Staff2Score", shared(staff_parsing_tromr.Staff2Score)),
            (staff_dewarping.DelaunayTriangulation, "find_simplex", triangles_of),
            *_segmenting_patches(homr),
            *_grouping_patches(homr, progress),
            *_opening_patches(),
            *_detecting_patches(staff_detection),
            *_writing_patches(
                homr, _mending(state, found, pictures, progress), state, found, progress
            ),
        ),
    ):
        for page in which:
            picture = pictures[page]
            state["page"], _reading[0] = page, Path(picture).name
            _stop_if(stopped)
            found[page].size, found[page].dpi = _picture_size(picture), picture_dpi(picture)
            try:
                result = homr.process_image(picture, config, XmlGeneratorArguments())
            except StoppedError:
                raise
            except Exception as error:  # homr raises plain Exception; one page leaves the others
                progress.write(f"failed {Path(picture).name}: {error}\n")
            else:
                try:
                    _read_the_picture(picture, found[page], progress)
                    _go_on_from(found, page)
                    _write_found(found[page], Path(result), progress)
                except BaseException:
                    Path(result).unlink(missing_ok=True)  # homr's bare page is not this page
                    raise
                written.append(result)
            tell(1.0)
            state["done"] += 1
    return written


def _follow_staves(debug: Any, systems: list[Any], progress: TextIO) -> None:
    """Have the staves that homr saw a part of go to the ends of their lines."""
    try:
        follow_staves(grey_picture(debug.original_image), systems)
    except Exception as error:  # whatever goes wrong, the staves are read as homr saw them
        _left_out(progress, "staves not followed", error)


def _without_preface(debug: Any, first: list[Any], progress: TextIO) -> None:
    """Take the short staff of the old source off the first line of music of a piece."""
    try:
        for system in first:
            without_preface(grey_picture(debug.original_image), system)
    except Exception as error:  # whatever goes wrong, the staves are read whole
        _left_out(progress, "preface not looked for", error)


def _segmenting_patches(homr: Any) -> list[tuple[Any, str, Any]]:
    """Have homr look at fewer pieces of a page at once: as fast on a processor, in less memory."""
    extract = getattr(homr, "extract", None)
    return [(homr, "extract", partial(extract, batch_size=PIECES_AT_ONCE))] if extract else []


def _detecting_patches(detection: Any) -> list[tuple[Any, str, Any]]:
    """Have homr keep a staff printed smaller than the others of its page."""
    usual = getattr(detection, "filter_unusual_anchors", None)
    return [(detection, "filter_unusual_anchors", with_small_staves(usual))] if usual else []


def _grouping_patches(homr: Any, progress: TextIO | None = None) -> list[tuple[Any, str, Any]]:
    """Have homr mend the systems of a page once those that no line holds together are parted.

    And not put together again those that stand on a page whose lines are drawn.
    """
    usual = getattr(homr, "repair_systems", None)
    if usual is None:
        return []

    def repair_systems(debug: Any, systems: list[Any]) -> Any:
        try:
            ink = ink_of(grey_picture(debug.original_image)) > 0
            systems = parted_systems(systems, ink)
        except Exception as error:  # whatever goes wrong, they are as homr has them
            if progress is not None:
                _left_out(progress, "lines of music not parted", error)
            return usual(debug, systems)
        return parted_again(usual(debug, systems), ink)

    return [(homr, "repair_systems", repair_systems)]


def _cropping_patches(parsing: Any, staffs: list[Any]) -> list[tuple[Any, str, Any]]:
    """Have homr read each staff from the whole of its picture, whatever stands beside it."""
    region = getattr(parsing, "_calculate_region", None)
    if region is None:
        return []
    return [(parsing, "_calculate_region", regions_of(staffs, region, parsing.StaffRegions))]


def _hiding_patches(parsing: Any, debug: Any, progress: TextIO) -> list[tuple[Any, str, Any]]:
    """Have homr told whose the staves of each line are, where not every line has all of them."""
    usual = getattr(parsing, "_assign_parts", None)
    if usual is None:
        return []

    def assigned(systems: list[Any]) -> Any:
        try:
            return slots_of_lines(_looks_of(debug, systems)) or usual(systems)
        except Exception as error:  # whatever goes wrong, they are whose homr takes them for
            _left_out(progress, "parts not told", error)
            return usual(systems)

    return [(parsing, "_assign_parts", assigned)]


def _looks_of(debug: Any, systems: list[Any]) -> list[list[Look]]:
    """What is seen of each part on each line of a page: a pair of staves or one, and its clef."""
    grey = grey_picture(debug.original_image)
    ink = ink_of(grey) > 0
    looks = []

    def clef_of(staff: Staff, space: float) -> str | None:
        clef = clef_on(ink, lines_of(ink, [staff], space)[0])
        is_low = eights_below(grey, [[staff]], space)[0][0]
        return clef and clef[0] + ("_8" if is_low else "")

    for system in systems:
        clefs = [clef_of(staff, space) for staff, space in _staves_of(system)]
        own, line = iter(clefs), []
        for staff in system.staffs:
            first, *_others = [next(own, None) for _ in range(len(staff.grid[0].y) // 5)]
            line.append(Look(bool(staff.is_grandstaff), first))
        looks.append(line)
    return looks


def _mending(
    state: dict[str, int], found: Found, pictures: list[str], progress: TextIO
) -> Callable[[Any], Any]:
    """What mends homr's symbols of the page being read before it writes them.

    The lengths have to be right by then: homr works the metre out from the bars, and times one
    hand by the other.
    """

    def mended(staffs: Any) -> Any:
        page, before = found[state["page"]], found.get(state["page"] - 1)
        goes_on = before.metre if before is not None else None
        try:
            if not page.space or not page.lines:
                return [without_made_up_triplets(voice, _chords(voice)) for voice in staffs]
            picture = pictures[state["page"]]
            if page.dynamics is None:
                _take_letters(page, _letters_read(picture, page, progress))
            page.numbers = _numbers_read(picture, page, progress)
            if page.dynamics:
                staffs = [without_dynamics_read(each, page.dynamics, page.space) for each in staffs]
            if page.fingerings:
                fingers, staves = _seen_whole(page.fingerings, picture, page.space)
                page.fingerings = outside_marks(fingers, page.dynamics), staves
            digits = page.fingerings[0] if page.fingerings else []
            page.trembled, page.timed, figured = [], [], list[Figured]()
            figures = page.figures and outside_marks(page.figures, page.dynamics)
            tell_apart(staffs)
            mended = _as_printed(
                staffs,
                picture,
                page.lines,
                page.space,
                digits,
                page.trembled,
                figures,
                figured,
                page.timed,
                goes_on,
                page.signs or [],
                [[bar.x for bar in line] for line in _bars_of_lines(page)],
                page,
            )
            set_at_their_twins(page.as_read or [], mended)
            page.metre = metre_left(mended[0], goes_on) if mended else goes_on
            page.figured = None if figures is None else figured
            return mended
        except Exception as error:  # whatever goes wrong, the notes go on
            _left_out(progress, "lengths not mended", error)
            return staffs

    return mended


def _take_letters(found: PageFound, letters: list[Line]) -> None:
    """Take what a page's letters say for its dynamics, and for what its verses lack."""
    words = found.signs or []
    found.dynamics = dynamics_among([*words, *letters], found.space or 0.0)
    if letters:
        found.signs = with_short_syllables(words, letters)


def _letters_read(picture: str, found: PageFound, progress: TextIO) -> list[Line]:
    """What the letters say that stand alone on a page's own picture, passed by as no words."""
    space, words = found.space or 0.0, found.signs or []
    reader = _words
    if reader is None or not space:
        return []
    try:
        image = picture_of(picture)
        staves = [staff for line in found.lines or [] for staff in line]
        ink = ink_of(grey_picture(picture)) > 0
        boxes = letters_clear(ink, staves, _of_letters(words) + _sure_digits(words), space)
        read = side_by_side(lambda box: _read_box(reader, image, *box), boxes)
        return [line for lines in read for line in lines]
    except Exception as error:  # whatever the reader raises, the notes go on
        _left_out(progress, "letters not read", error)
        return []


def _numbers_read(picture: str, found: PageFound, progress: TextIO) -> list[Line]:
    """The figures that stand alone in a page's margins, where its number does."""
    lines = [line for line in found.lines or [] if line]
    reader, space = _words, found.space
    if reader is None or not space or not lines:
        return []
    try:
        image = picture_of(picture)
        ink = ink_of(grey_picture(picture)) > 0
        boxes = number_boxes(ink, lines, found.signs or [], space)
        margin = round(space / 2)
        read = side_by_side(lambda box: _read_box(reader, image, *box, margin=margin), boxes)
        return [
            line
            for each in read
            for line in each
            if line.score >= MIN_SCORE and line.text.strip().isdecimal()
        ]
    except Exception as error:  # whatever the reader raises, the notes go on
        _left_out(progress, "page number not read", error)
        return []


def _of_letters(lines: Sequence[Line]) -> list[Line]:
    """The lines read that are words: a letter or a number alone may be a sign taken for one."""
    return [line for line in lines if sum(map(str.isalpha, line.text)) > 1]


def _sure_digits(lines: Sequence[Line]) -> list[Line]:
    """The digits the reader is sure of. A 0 is none of them: it may be the syllable *o*."""
    return [
        line
        for line in lines
        if line.score >= MIN_SCORE and line.text.strip().isdigit() and line.text.strip() != "0"
    ]


def _seen_whole(digits: PageWords, picture: str, space: float) -> PageWords:
    """The digits of a page, less what the picture shows to be none, or no fingerings.

    homr sees the page made smaller, where a staccatissimo's wedge is a handful of pixels and
    hardly tapers. And what the reader of words takes for a digit, a turn for a 2, was not
    looked at yet.
    """
    lines, staves = digits
    clear = 255 * (1 - (without_lines(ink_of(grey_picture(picture)), space) > 0).astype("uint8"))
    return set_as_usual(without_look_alikes(lines, clear, staves), clear, staves), staves


def _as_printed(
    staffs: Any,
    picture: str,
    lines: list[list[Staff]],
    space: float,
    digits: list[Line],
    trembled: list[Trembled],
    figures: list[Line] | None = None,
    figured: list[Figured] | None = None,
    timed: list[TimedBar] | None = None,
    goes_on: Fraction | None = None,
    words: Sequence[Line] = (),
    bars: Sequence[Sequence[float]] = (),
    page: PageFound | None = None,
) -> Any:
    """The symbols, each note seen at its own head and as long as its beams on the page say.

    What was made of a digit over a note, one of ``digits``, is taken off it, and what is a piece
    of a note's head is taken out of them. The tremolos
    between two notes are added to ``trembled``. The tuplets are those that ``figures`` show, and
    the notes under each are added to ``figured``, and the bars that come out full with them to
    ``timed``; where None are given, no digit was looked for, and they stay as they were read.
    ``goes_on`` is how long a bar is by the metre at the end of the page before. An accidental in
    one of the ``words`` is a letter. The ``bars`` are where the bar lines of each line of music
    are printed. The note drawn in one of the metronome marks of the ``page`` is none of the
    music's. It is told its signs that say a beat or a bar once more, how high each rest stands
    and where its sharps and flats are.
    """
    grey = grey_picture(picture)
    # Column by column, for the stems: a search down the page is many times faster so.
    ink = by_columns(ink_of(grey) > 0)
    texts = _of_letters(words)
    lines = [line for line in lines if line]
    reach = [
        (min(staff.top for staff in line), max(staff.bottom for staff in line)) for line in lines
    ]
    heads: list[NoteHead] = []
    white: list[NoteHead] = []
    slashed: list[Slashed] = []
    signs: dict[tuple[float, float], str | None] = {}
    over: dict[tuple[float, float], str] = {}
    altering: list[Accidental] = []
    rests: list[Rest] = []
    staves = lines_of(ink, [staff for line in lines for staff in line], space)
    ink = with_thin_lines(ink, staves)
    again = find_repeats(ink, staves)
    page = page or PageFound()
    page.repeats, page.altering = again, []
    rests += as_rests(again)
    for size, own in _by_size(lines, space).items():  # a small staff's signs are small too
        near = [
            (top - REACH * size, bottom + REACH * size) for top, bottom in (reach[at] for at in own)
        ]
        clear = without_lines(ink.astype("uint8") * 255, size)
        of_music = partial(_is_of_music, near, texts)
        found = find_accidentals(clear, size, of_music)
        rests += [
            rest
            for rest in find_rests(clear, size, found, staves)
            if of_music(rest.box)
            and is_past_the_clef(rest.box, staves, ink)
            and not is_of_a_beam(rest, ink, size)
            and not any(sign.has(centre(rest.box)) for sign in again)
        ]
        altering += [sign for sign in found if sign.kind in ("#", "b")]
        bare = rubbed_out(ink, found)
        own_heads, own_white = (
            [head for head in each if any(a < head[1] < b for a, b in near)]
            for each in heads_told_apart(bare, size)
        )
        of_line: dict[int, list[NoteHead]] = defaultdict(list)
        for head in (*own_heads, *own_white):
            of_line[line_of(centre(head)[1], reach)].append(head)
        for at, those in of_line.items():
            of_notes = [head for head in those if is_music(head, staves, ink)]
            columns, letters = columns_of(of_notes, size), [*{*those} - {*of_notes}]
            before = signs_at(columns, found, clear, size, letters, of_music)
            signs.update((centre(head), sign) for head, sign in before.items())
            rests = [rest for rest in rests if not is_a_sign(rest.box, before, found, size)]
            tops = [(staff.top, staff.bottom) for staff in lines[at]]
            above = signs_over(columns, found, tops, size)
            over |= _of_the_notes(above, texts, picture, size)
        heads += own_heads
        white += own_white
        slashed += [
            stem for stem in find_slashed(picture, size) if any(a < stem.top < b for a, b in near)
        ]
    page.rests = heights_of(rests, staves)
    between, is_printed = find_between(grey, lines, space), clefs_printed(ink, staves, space)
    of_marks = drawn_in(grey, page.tempos[0] if page.tempos else [])
    black, hollow = ({centre(head): head for head in each} for each in (heads, white))
    all_heads = black | hollow
    mended, printed = [], (heads, white)
    page.altering = [(sign.box[0], sign.y) for sign in altering]
    sizes = [len(line) for line in lines]
    clefs = clefs_by_shape(ink, staves, sizes)
    middles = [centre(head) for head in (*heads, *white)]
    staffs = [with_clefs_as_printed(voice, clefs(voice), middles) for voice in staffs]
    keys = keys_by_shape(ink, staves, sizes, altering, [*heads, *white])
    staffs = [with_keys_as_printed(voice, keys(voice)) for voice in staffs]
    page.as_read = _as_read(staffs, [*heads, *white], of_marks, grey, lines, space)
    for voice in staffs:
        voice = from_the_clef(without_shifts_read(voice))  # the page says how far a sign reaches
        voice = without_what_was_made_of_them(voice, again)
        voice = with_bars_ended_once(without_endings_read(voice))
        voice = with_the_clef_in_force(voice, is_printed, partial(is_at_one_of, again))
        voice = as_high_as_written(voice, staves, space)
        voice = at_their_heads(voice, _chords(voice), reach, heads, space, white)
        voice = without_notes_of(voice, [*heads, *white], of_marks)
        voice = with_heads_left_over(voice, _chords(voice), staves, printed, ink, space)
        voice = without_made_up_metres(voice, space, by_rests=False)
        mended.append(with_metres_passed_over(voice, grey, lines, space))
    signed = partial(_is_in_one, metres_at(mended, grey, lines, space))
    rests = [rest for rest in rests if not signed(centre(rest.box))]
    seen = {each.image_coordinates for voice in mended for each in voice} & all_heads.keys()
    read = [all_heads[place] for place in seen]
    digits[:], bars = off_heads(digits, read, space), without_stems(bars, read, reach, space)
    mended = with_notes_passed_over(mended, staves, printed, bars, ink, space)
    mended = with_graces_passed_over(mended, staves, printed, bars, ink, space)
    staffs, mended = with_rests_as_printed(mended, rests, staves, all_heads, bars, space), []
    of_page = Music(staffs, staves, all_heads, bars, space)
    in_time = {centre(rest.box): rest.value > 0 for rest in rests}
    staffs = with_moments_as_printed(of_page, in_time, ink)
    for voice in staffs:
        voice = with_steps_as_printed(voice, staves, signs, over)
        voice = with_heads_as_printed(voice, black, hollow, ink, space)
        voice = with_lengths_as_beamed(voice, _chords(voice), black, ink, space)
        pairs = beamed_halves(_chords(voice), hollow, ink, space)
        voice = with_bars_between(half_as_long(voice, pairs), reach, between, space)
        trembled += pairs
        voice = without_digits_as_trills(voice, digits, reach, ink, space)
        voice = without_slashes_as_beams(voice, slashed, space)
        voice = without_made_up_metres(voice, space)
        chords, metres = _chords(voice), metres_seen(voice, grey, lines, space)
        beams, drawn = _beams_over(chords, heads, ink, space), lengths_as_drawn(chords, metres)
        voice = without_made_up_triplets(voice, chords, beams, drawn)
        voice = with_chords_of_one_length(voice, _chords(voice))
        beams = _beams_over(_chords(voice), heads, ink, space)
        voice = with_triplets_beamed(voice, _chords(voice), beams)
        voice = with_units_as_printed(voice, _chords(voice), metres)
        mended.append(as_long_as_they_repeat(voice, again, goes_on))
    if figures is None:
        return [as_long_as_their_bars(voice, goes_on) for voice in mended]
    known = [
        each for each in digits if not any(is_on(each, staff) for own in lines for staff in own)
    ]
    drawn = drawn_on(ink, [*heads, *white], space, _text_in(picture, known))
    staves = [[(staff.top, staff.bottom) for staff in line] for line in lines]
    mended = [as_whole_rests(voice) for voice in mended]
    chords = [_chords(voice) for voice in mended]
    mended = with_tuplets_as_printed(
        mended, chords, figures, drawn, staves, figured, timed, goes_on
    )
    return [as_long_as_their_bars(voice, goes_on) for voice in mended]


def _as_read(
    staffs: Any,
    heads: list[NoteHead],
    of_marks: Any,
    grey: Any,
    lines: list[list[Staff]],
    space: float,
) -> Any:
    """The symbols as homr read them, but for what the page says of octave signs and metres.

    A copy: the bars that hold so stay so (:mod:`euterpes.omr_guard`), whatever is mended after.
    Long notes may fill a bar over which plain ones were read as triplets, so that it holds;
    those are plain here too.
    """
    read = []
    for voice in copy.deepcopy(staffs):
        voice = without_notes_of(without_shifts_read(voice), heads, of_marks)
        voice = without_made_up_metres(without_endings_read(voice), space, by_rests=False)
        voice = without_made_up_metres(with_metres_passed_over(voice, grey, lines, space), space)
        chords, metres = _chords(voice), metres_seen(voice, grey, lines, space)
        drawn = lengths_as_drawn(chords, metres)
        voice = without_made_up_triplets(voice, chords, printed=drawn)
        read.append(with_units_as_printed(voice, _chords(voice), metres))
    return read


def _is_in_one(boxes: Sequence[Box], place: tuple[float, float]) -> bool:
    """Whether a place on the page is in one of some boxes."""
    x, y = place
    return any(left <= x <= right and top <= y <= bottom for left, top, right, bottom in boxes)


def _is_of_music(near: Sequence[tuple[float, float]], words: Sequence[Line], box: NoteHead) -> bool:
    """Whether something on the page is ``near`` the staves, and is no letter of its words."""
    return any(top < box[1] < bottom for top, bottom in near) and not in_words(centre(box), words)


def _text_in(picture: str, digits: list[Line]) -> Callable[[Box], str]:
    """What the word reader makes of a box of a page where none of its ``digits`` stands.

    What it is not sure of is no text, nor is there any where a digit was read: it is known. How
    a digit on a staff's lines leans is not, so one of those may be the figure of a tuplet.
    """
    page = cache(lambda: picture_of(picture))  # most pages have nothing to look for
    opening = Lock()  # boxes are read several at a time: the first opens it, the others wait

    def read(box: Box) -> str:
        middles = (each.middle for each in digits)
        if _words is None or any(box[0] < x < box[2] and box[1] < y < box[3] for x, y in middles):
            return ""
        with opening:
            image = page()
        lines = _read_box(_words, image, *box, margin=0)
        return "".join(line.text for line in lines if line.score >= MIN_SCORE)

    return read


def _of_the_notes(
    above: dict[NoteHead, Accidental], texts: Sequence[Line], picture: str, space: float
) -> dict[tuple[float, float], str]:
    """The accidentals over notes, by the notes' middles, but for those of a word or an ornament."""
    if not above:
        return {}
    ornaments = find_ornaments(picture, space)
    return {
        centre(head): sign.kind
        for head, sign in above.items()
        if sign.kind
        and not in_words(centre(sign.box), texts)
        and not any(
            math.dist(centre(sign.box), (each.x, each.y)) <= BY_AN_ORNAMENT * space
            for each in ornaments
        )
    }


def _by_size(lines: list[list[Staff]], space: float) -> dict[float, list[int]]:
    """The lines of a page by their staff space: the page's own, and that of smaller staves."""
    sizes: dict[float, list[int]] = defaultdict(list)
    for index, line in enumerate(lines):
        own = median(staff.height for staff in line) / 4
        sizes[space if own > 0.88 * space else round(own, 1)].append(index)
    return sizes


def _beams_over(chords: Any, heads: list[NoteHead], ink: Any, space: float) -> Beams:
    """The place in its beam of each note of a part, by the note's ``id``."""
    at = {centre(head): head for head in heads}
    places: dict[int, tuple[int, int]] = {}
    for bar in bars_of(chords):
        voices: dict[str, list[list[Any]]] = defaultdict(list)
        for chord in bar:
            own: dict[str, list[Any]] = defaultdict(list)
            for note in chord:
                if note.image_coordinates in at:
                    own[note.position].append(note)
            for position, notes in own.items():
                voices[position].append(notes)
        for chorded in voices.values():
            of = [[at[each.image_coordinates] for each in notes] for notes in chorded]
            for number, where in beamed_together(list(enumerate(of)), ink, space).items():
                places.update({id(note): where for note in chorded[number]})
    return places


def _chords(voice: Any) -> Any:
    """A part's symbols, those that begin together in one list."""
    from homr.transformer.vocabulary import sort_token_chords

    return sort_token_chords(voice)


def _opening_patches() -> list[tuple[Any, str, Any]]:
    """Have homr open a page's picture as the readers here do (:mod:`euterpes.omr_picture`)."""
    import cv2

    return [(cv2, "imread", picture_of)]


def _writing_patches(
    homr: Any,
    mend: Callable[[Any], Any],
    state: dict[str, int],
    found: Found,
    progress: TextIO | None = None,
) -> list[tuple[Any, str, Any]]:
    """Have homr write its bars from mended symbols, in the metre the page before ended in.

    ``mend`` gives the symbols to write from those homr read. homr goes on in the metre of the
    page before only when it reads the pages of a file itself; here it is given one page at a
    time, so each page is told what the one before it (``found[state["page"] - 1]``) ended in.
    """
    write = getattr(homr, "generate_xml", None)
    if write is None:
        return []

    def mended(args: Any, staffs: Any, title: str, *more: Any) -> Any:
        staffs = mend(staffs)
        page, before = found[state["page"]], found.get(state["page"] - 1)
        if not more and before is not None and before.times:
            more = (before.times,)
        score = write(args, staffs, title, *more)
        page.began_in = before.times if before else None
        goes_on = any(page.began_in or [])
        _finish(score, staffs, goes_on)
        page.times = metres_at_the_end(score, page.began_in)
        read, page.as_read = page.as_read, None
        try:
            if read is not None:
                page.as_read = _finish(write(args, read, title, *more), read, goes_on)
        except Exception as error:  # whatever goes wrong, the page is as it was mended
            page.as_read = None
            if progress is not None:
                _left_out(progress, "bars not written as read", error)
        return score

    def _finish(score: Any, staffs: Any, goes_on: bool) -> Any:
        without_unprinted_metres(score, staffs)
        say_signs(score, [_chords(voice) for voice in staffs])
        without_lone_metres(score, goes_on)
        return score

    return [(homr, "generate_xml", mended)]


_MISSING = object()


@contextmanager
def _patched(*patches: tuple[Any, str, Any]) -> Iterator[None]:
    """Put each ``(owner, name, value)`` in place for a reading, and what was there back after.

    The one place homr's functions are wrapped and unwrapped: the phone reads page after page
    in one process, and must not wrap a wrapper.
    """
    kept = [(owner, name, getattr(owner, name, _MISSING)) for owner, name, _value in patches]
    for owner, name, value in patches:
        setattr(owner, name, value)
    try:
        yield
    finally:
        for owner, name, value in kept:
            if value is _MISSING:
                delattr(owner, name)
            else:
                setattr(owner, name, value)


def _join(written: list[str], output: Path) -> None:
    """Write the pages homr wrote to ``output``, one after the other.

    The first page's head is the score's. The others' credits, the footnotes read under their
    music, are carried over here.
    """
    pages = [ElementTree.parse(page).getroot() for page in written]
    changed = with_the_same_parts(pages)
    stretches = open_stretches(pages)
    changed |= write_margins(pages)
    join_curves(pages)
    if len(written) == 1:
        changed |= with_voices_held(pages[0]) or not is_even(pages[0])
    if not join_hairpins(pages) and len(written) == 1 and not (stretches or changed):
        Path(written[0]).replace(output)
    else:
        joined = joined_pages(pages)
        _carry_credits(joined, written[1:])
        with_voices_held(joined)
        write_ringing(joined, stretches)
        ElementTree.ElementTree(joined).write(output, encoding="UTF-8", xml_declaration=True)


def _carry_credits(joined: ElementTree.Element, pages: list[str]) -> None:
    """Add the credits of the later pages to a joined score, after its own, in page order."""
    credits = [
        credit for page in pages for credit in ElementTree.parse(page).getroot().findall("credit")
    ]
    at = after_the_head(joined)
    for credit in credits:
        joined.insert(at, credit)
        at += 1


def sweep_stale(keep: Path | None = None, now: float | None = None) -> None:
    """Delete the folders of readings that a program ended in the middle of one left behind.

    A reading's folder, page pictures and all, is deleted when it ends, but not when the program
    is killed first. A folder nothing in has changed for :data:`STALE_SECONDS` is taken for one
    of those; ``keep`` is the reading's own, and what cannot be deleted is left.
    """
    now = time.time() if now is None else now
    scratch = Path(tempfile.gettempdir())
    for pattern in SCRATCH_PATTERNS:
        for folder in scratch.glob(pattern):
            if keep is not None and folder.resolve() == keep.resolve():
                continue
            try:
                if not folder.is_dir():
                    continue
                touched = max(path.stat().st_mtime for path in (folder, *folder.rglob("*")))
            except OSError:
                continue
            if now - touched > STALE_SECONDS:
                shutil.rmtree(folder, ignore_errors=True)


INK_SWITCH = "--ink"
"""As the first argument, what has the worker read handwriting instead of music."""


def read_handwriting(models: Path, output: Path, pictures: Sequence[str]) -> int:
    """Write to ``output`` the words of each picture, one line of writing each."""
    reader = _words_reader(models)
    if reader is None:
        return NOTHING_READ
    lines = []
    for picture in pictures:  # as bytes: its path may hold letters the reader cannot open
        found = reader(Path(picture).read_bytes(), use_det=False, use_cls=False, use_rec=True)
        if found and found.txts:
            lines.append(found.txts[0])
    output.write_text("\n".join(lines), encoding="utf-8")
    return 0


PART_SWITCH = "--part"
"""As the first argument, what has the worker read the pages it takes of a score's, only."""

JOIN_SWITCH = "--join"
"""As the first argument, what has the worker join the pages the others read."""

PAGES_SWITCH = "--pages"
"""As the first argument, what has the worker take a file of several pages apart, and no more."""


def take_pages(count: int, claims: Path) -> Iterator[int]:
    """The numbers of the pages this reader takes, each one that no other reader has taken.

    A page is taken by making a file of its number in ``claims``, which only one reader can do:
    readers that finish early take more, and none waits for another's slow page.
    """
    for page in range(count):
        try:
            os.close(os.open(claims / str(page), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError:
            continue
        yield page


def picture_result(picture: str) -> Path:
    """Where homr writes what it read of a picture."""
    return Path(picture).with_suffix(".musicxml")


def join_pages(pictures: Sequence[str], output: Path) -> bool:
    """Join what was read of the pictures, those of them that were, in the pictures' order."""
    results = [picture_result(picture) for picture in pictures]
    written = [str(result) for result in results if result.is_file()]
    if written:
        _join(written, output)
    return bool(written)


def read_part(models: Path, progress: TextIO, claims: Path, pictures: list[str]) -> int:
    """Read the pages of a score that no other reader has taken; each is left beside its picture."""
    share_processors()
    point_homr_at(models)
    read_pages(pictures, take_pages(len(pictures), claims), progress, by_page=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Read the pictures named on the command line. Returns the exit code."""
    arguments = sys.argv[1:] if argv is None else argv
    if arguments[:1] == [INK_SWITCH] and len(arguments) >= 4:
        _switch, models, output, *pictures = arguments
        return read_handwriting(Path(models), Path(output), pictures)
    if arguments[:1] == [PART_SWITCH] and len(arguments) >= 5:
        _switch, models, progress, claims, *pictures = arguments
        with open(progress, "a", encoding="utf-8") as told:
            return read_part(Path(models), told, Path(claims), pictures)
    if arguments[:1] == [PAGES_SWITCH] and len(arguments) == 3:
        from euterpes.picture_pages import part  # the desktop's worker only: see there

        return 0 if part(Path(arguments[1]), Path(arguments[2])) else NOTHING_READ
    if arguments[:1] == [JOIN_SWITCH] and len(arguments) >= 4:
        _switch, _models, output, *pictures = arguments
        return 0 if join_pages(pictures, Path(output)) else NOTHING_READ
    if len(arguments) < 4:
        print(__doc__, file=sys.stderr)
        return 2
    models, progress, output, *pictures = arguments
    share_processors()
    point_homr_at(Path(models))
    with open(progress, "a", encoding="utf-8") as told:
        return 0 if read(pictures, Path(output), told) else NOTHING_READ


if __name__ == "__main__":
    sys.exit(main())

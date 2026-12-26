"""The library's "clean note" measure: the share of true notes read with nothing wrong.

A true note is clean when it was read and its pitch, rhythm, slurs, ties, articulations,
fingering and dynamic all agree. The music library that uses Euterpes quotes this number; the
tool brings it in so both projects quote one. It scores saved readings only, never a PDF.

Usage::

    python tools/accuracy/clean_notes.py [FOLDER] [--set train|test] [--kind scans|synthetic|pdf]
        [--piece NAME]... [--corpus] [--reads FOLDER]

The pieces are those of the benchmark (``omr_accuracy.py``), or with ``--corpus`` any folder of
pieces. A piece of the test set is shown by its number, never by its name.
"""

from __future__ import annotations

import argparse
import difflib
import sys
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from euterpes.core.exporters import write_musicxml
from euterpes.core.model import Score
from tools.accuracy import omr_accuracy

KINDS = ("pitch", "rhythm", "slur", "tie", "articulation", "fingering", "dynamic")
"""What must agree for a note to be clean."""

_STEPS = "C D EF G A B"
_ALTER_NAMES = {1: "#", -1: "b", 2: "##", -2: "bb"}


def _note_record(
    item: ElementTree.Element, number: int, started: float
) -> tuple[float, int, dict[str, Any]] | None:
    """One ``note`` element as (where it starts, its height, its record); None for a hidden rest."""
    pitch = item.find("pitch")
    if pitch is None and item.get("print-object") == "no":
        return None
    name, height = "r", -1
    if pitch is not None:
        step = pitch.findtext("step", "")
        alter = int(pitch.findtext("alter") or 0)
        octave = int(pitch.findtext("octave", "0"))
        name = step + _ALTER_NAMES.get(alter, "") + str(octave)
        height = 12 * octave + _STEPS.index(step) + alter
    marks = item.find("notations")

    def found(path: str) -> list[ElementTree.Element]:
        return [] if marks is None else marks.findall(path)

    record = {
        "bar": number,
        "pitch": name,
        "rhythm": (
            item.findtext("type", ""),
            len(item.findall("dot")),
            item.find("grace") is not None,
            item.find("time-modification") is not None,
        ),
        "slur": sorted(s.get("type", "") for s in found("slur")),
        "tie": sorted(t.get("type", "") for t in item.findall("tie")),
        "articulation": sorted(a.tag for a in found("articulations/*") + found("ornaments/*")),
        "fingering": sorted(f.text or "" for f in found("technical/fingering")),
        "dynamic": [],
    }
    return round(started, 4), height, record


def _measure(measure: ElementTree.Element, number: int, divisions: int) -> list[dict[str, Any]]:
    """The records of one measure, sorted by start and height, its dynamics on the first note."""
    dynamic: list[str] = []
    found: list[tuple[float, int, dict[str, Any]]] = []
    now = started = 0.0
    for item in measure:
        length = float(item.findtext("duration") or 0) / divisions
        if item.tag == "backup":
            now -= length
        elif item.tag == "forward":
            now += length
        if item.tag == "direction":
            dynamic += [d.tag for each in item.iter("dynamics") for d in each]
        if item.tag != "note":
            continue
        if item.find("chord") is None:
            started, now = now, now + length
        record = _note_record(item, number, started)
        if record is not None:
            found.append(record)
    found.sort(key=lambda n: n[:2])
    sounding = [n[2] for n in found if n[2]["pitch"] != "r"] or [n[2] for n in found]
    if dynamic and sounding:
        sounding[0]["dynamic"] = sorted(dynamic)
    return [n[2] for n in found]


def notes_of(musicxml: str) -> list[dict[str, Any]]:
    """Every note and printed rest of a MusicXML score, bar by bar, in a fixed order.

    Within a bar the order is by where the note starts and then from the lowest pitch up, so
    the voice or staff a note is written in does not matter.
    """
    found: list[dict[str, Any]] = []
    for part in ElementTree.fromstring(musicxml).iter("part"):
        divisions = 1
        for number, measure in enumerate(part.findall("measure"), 1):
            divisions = int(measure.findtext("attributes/divisions") or divisions)
            found += _measure(measure, number, divisions)
    return found


def score_notes(score: Score) -> list[dict[str, Any]]:
    """The notes of a score, through the MusicXML Euterpes writes for it."""
    return notes_of(write_musicxml(score))


def compare(
    truth: list[dict[str, Any]], read: list[dict[str, Any]]
) -> tuple[Counter[str], set[int]]:
    """What disagrees, counted by kind, and which true notes (from 0) are not clean."""
    wrong: Counter[str] = Counter()
    bad: set[int] = set()
    opcodes = difflib.SequenceMatcher(
        a=[n["pitch"] for n in truth], b=[n["pitch"] for n in read], autojunk=False
    ).get_opcodes()
    for at, (_op, i1, i2, j1, j2) in enumerate(opcodes):
        both = min(i2 - i1, j2 - j1)
        for k in range(both):
            for kind in KINDS:
                if truth[i1 + k][kind] != read[j1 + k][kind]:
                    wrong[kind] += 1
                    bad.add(i1 + k)
        if i2 - i1 > both:
            wrong["missing note"] += i2 - i1 - both
            bad.update(range(i1 + both, i2))
        if j2 - j1 > both and 0 < at < len(opcodes) - 1:
            wrong["extra note"] += j2 - j1 - both
    return wrong, bad


def _renumbered(parts: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Each score's bars follow the previous score's."""
    found: list[dict[str, Any]] = []
    bars = 0
    for part in parts:
        found += [{**note, "bar": note["bar"] + bars} for note in part]
        bars = found[-1]["bar"] if found else 0
    return found


def _shown(score: Score, bars: slice) -> list[dict[str, Any]]:
    kept = score_notes(score)
    if bars == slice(None):
        return kept
    first = (bars.start or 0) + 1
    return [n for n in kept if first <= n["bar"] and (bars.stop is None or n["bar"] <= bars.stop)]


def clean(truth: omr_accuracy.Truth, read: omr_accuracy.Read) -> tuple[int, int, Counter[str]]:
    """How many true notes are clean, how many there are, and the disagreements by kind."""
    truth_notes = _renumbered([_shown(score, bars) for score, bars in truth.parts])
    read_notes = _renumbered([score_notes(score) for score in read.scores])
    wrong, bad = compare(truth_notes, read_notes)
    return len(truth_notes) - len(bad), len(truth_notes), wrong


def _line(name: str, count: int, good: int, wrong: Counter[str]) -> str:
    text = ", ".join(f"{kind} {number}" for kind, number in wrong.most_common())
    return f"{name:32} {count:>6} {good:>7} {good / count if count else 0:>7.1%}  {text}".rstrip()


def main(
    folder: Path,
    set_name: str,
    selected: list[str] | None,
    corpus: bool,
    reads: Path | None,
    kind: str = "pdf",
) -> int:
    """Score the saved readings of the chosen pieces. Returns the exit code."""
    try:
        chosen, shown = omr_accuracy._chosen(folder, set_name, kind, selected, corpus)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"clean_notes: {error}", file=sys.stderr)
        return 1
    print(f"{'piece':32} {'notes':>6} {'clean':>7} {'share':>7}  disagreements")
    total, good_total = 0, 0
    scored = 0
    for piece in chosen:
        name = shown.get(piece.name, piece.name)
        path = omr_accuracy.read_path(piece, reads)
        if not path.is_file():
            print(f"{name}: no saved read")
            continue
        try:
            read = omr_accuracy.parse_read(path.read_text(encoding="utf-8"))
            good, count, wrong = clean(omr_accuracy.truth_of(piece), read)
        except (OSError, ValueError) as error:
            print(f"{name}: {error}")
            continue
        print(_line(name, count, good, wrong))
        total += count
        good_total += good
        scored += 1
    if scored:
        print(_line("all", total, good_total, Counter()))
    return 0 if scored else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=omr_accuracy.BENCHMARK)
    parser.add_argument("--set", choices=omr_accuracy.SETS, default="train", dest="set_name")
    parser.add_argument("--kind", choices=omr_accuracy.KINDS, default="pdf")
    parser.add_argument("--piece", action="append")
    parser.add_argument("--corpus", action="store_true")
    parser.add_argument("--reads", type=Path)
    args = parser.parse_args()
    sys.exit(main(args.folder, args.set_name, args.piece, args.corpus, args.reads, args.kind))

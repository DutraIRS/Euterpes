r"""How many notes PDF import reads correctly, against scores whose LilyPond source is known.

Give a folder with one sub-folder per piece, holding ``NAME.ly`` (the truth) and
``NAME-a4.pdf``. By default the current importer reads each PDF again without overwriting
the corpus. ``--cached`` instead scores the existing ``NAME.read.ly`` files.

The fixed Mutopia split is in ``tools/accuracy/omr_mutopia_split.json``. Development uses the
training set by default; run ``--split test`` only for held-out evaluation. ``--corpus`` scores
any other folder of pieces the same way, each ``NAME/NAME.ly`` with ``NAME.pdf``: a library's
reviewed pages against the scan they were read from. A page that shows the end of one piece and
the start of the next has, instead of ``NAME.ly``, a ``NAME.truth.json`` listing the scores on
it in order, each ``{"ly": "../01.ly", "bars": [24, 30]}``: the file, relative to the page's
folder, and the first and last of its bars shown, all of them when left out.

A note is correct when its bar, as read, holds a note of the same pitch and exact duration
(including dots and tuplets), whatever the staff, voice or place in the bar. The bars of the
two are first lined up so that a bar missed or read twice costs only itself. The percentages
are recall, not precision: unmatched read notes, including wrong durations, are counted
separately. Grace notes are counted apart, by pitch and bar only: how long a grace note is
written is cosmetic. A piece whose source prints no bar lines (``\hide BarLine``) shows no
bars on its page to read, so its notes are counted over the whole piece instead.

Marks are counted the same way, by bar and by kind: articulations, dynamics, hairpins (a
crescendo or diminuendo begun, as a wedge or as words), the words written at the notes (each
word by its first three letters, so ``rit.`` and ``ritard.`` agree), pedal changes and
fingerings (each by its digit). Marks read that match nothing written are counted as extra.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.document import book
from euterpes.core.model import Barline, Event, Score

SPLIT_FILE = Path(__file__).with_name("omr_mutopia_split.json")


def parse_score(text: str, source: str) -> Score:
    """Reject incomplete scores rather than silently scoring a parser recovery."""
    document = parse(text)
    for diagnostic in document.diagnostics:
        if diagnostic.severity is Severity.ERROR:
            raise ValueError(f"{source}: {diagnostic.text()}")
    return document.score


@dataclass(frozen=True)
class Read:
    """What was read: the scores of the file, one after another, as a book holds them.

    A page that shows the end of one piece and the start of the next is read as two scores;
    their bars are counted in turn, as the truth's are.
    """

    scores: tuple[Score, ...]

    def bars(self, of: Callable[[Score], list[Counter]]) -> list[Counter]:
        """The bars read, each score's in turn, as ``of`` counts them."""
        return [bar for score in self.scores for bar in of(score)]

    @property
    def staves(self) -> int:
        """How many staves were read: the most of any score."""
        return max(len(score.staves) for score in self.scores)


def parse_read(text: str) -> Read:
    """Every score of a recognised file, rejecting an incomplete one as :func:`parse_score`."""
    parse_score(text, "recognised score")
    return Read(book(text))


def _struck(event: Event) -> tuple[int, Fraction]:
    """How often a note is struck and how long each time: a slashed stem repeats it."""
    if not event.tremolo or event.tremolo_pair:
        return 1, event.length
    times = max(1, round(event.length * event.tremolo))
    return times, event.length / times


def notes(score: Score, with_length: bool, grace: bool = False) -> list[Counter]:
    """What each bar holds, all staves together: how often each pitch (and length) stands."""
    bars: list[Counter] = [Counter() for _bar in score.bars]
    for event in score.events():
        bar = score.bar_at(event.onset)
        if bar is None or event.grace is not grace:
            continue
        times, length = _struck(event)
        for note in event.notes:
            bars[bar.index][note.pitch.midi, length if with_length else 0] += times
    return bars


def _words(text: str) -> list[str]:
    """The words of a text, each by its first three letters, lower case: no number or sign."""
    return [word[:3] for word in re.findall(r"[^\W\d_]{2,}", text.lower())]


def _written_words(event: Event) -> list[str]:
    spans = [span.removeprefix("start:") for span in event.text_span if span.startswith("start:")]
    return [
        word for text in [*(mark.text for mark in event.texts), *spans] for word in _words(text)
    ]


_MARKS: dict[str, Callable[[Event], Iterable[str]]] = {
    "articulation": lambda event: event.articulations,
    "dynamic": lambda event: [event.dynamic] if event.dynamic else [],
    "hairpin": lambda event: [event.hairpin_start] if event.hairpin_start else [],
    "words": _written_words,
    "pedal": lambda event: event.pedal,
    "fingering": lambda event: [
        str(note.finger) for note in event.notes if note.finger is not None
    ],
    "line": lambda event: [],  # where a line of the page begins: counted by the bar
    "barline": lambda event: [],  # a bar line other than a plain one: counted by the bar
}
MARK_KINDS = tuple(_MARKS)
"""The kinds of marks counted, in the order they are reported."""


def marks(score: Score, kind: str) -> list[Counter]:
    """The marks of one kind in each bar, all staves together: how often each stands."""
    bars: list[Counter] = [Counter() for _bar in score.bars]
    for event in score.events():
        bar = score.bar_at(event.onset)
        if bar is not None:
            bars[bar.index].update(_MARKS[kind](event))
    for at, mark in _by_the_bar(score, kind):
        bar = score.bar_at(at)
        if bar is not None:
            bars[bar.index][mark] += 1
    return bars


def _by_the_bar(score: Score, kind: str) -> list[tuple[Fraction, str]]:
    """The marks of a kind that stand at a position of the score rather than on a note."""
    if kind == "words":  # a tempo's words, written as \tempo or as words over the note alike
        return [(mark.position, word) for mark in score.tempos for word in _words(mark.text)]
    if kind == "line":  # a bar that begins a line of the page: a score's first, or a \break
        return [(Fraction(0), "break"), *((at, "break") for at in score.breaks if at)]
    if kind == "barline":  # a repeat, double or final bar line at a bar's end
        return [
            (bar.start, bar.barline.value or "none")
            for bar in score.bars
            if bar.barline is not Barline.NORMAL
        ]
    return []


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

    def bars(self, of: Callable[[Score], list[Counter]]) -> list[Counter]:
        """The bars of the truth, each score's shown bars in turn, as ``of`` counts them."""
        return [bar for score, bars in self.parts for bar in of(score)[bars]]

    @property
    def staves(self) -> int:
        """How many staves the pages show: the most of any score on them."""
        return max(len(score.staves) for score, _bars in self.parts)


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
        printed = tuple((score, slice(None)) for score in book(text))  # as the pages show them
        return Truth(printed, hides_bar_lines(text))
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


def pieces(folder: Path, split: str, selected: list[str] | None = None) -> list[Path]:
    """Return the requested pieces from the fixed, disjoint Mutopia split."""
    data = json.loads(SPLIT_FILE.read_text(encoding="utf-8"))
    train, test = data["train"], data["test"]
    if (
        not isinstance(train, list)
        or not isinstance(test, list)
        or not all(isinstance(name, str) and name for name in [*train, *test])
        or len(set(train + test)) != len(train) + len(test)
    ):
        raise ValueError("the split must contain distinct nonempty piece names")
    expected = set(train + test)
    actual = {path.name for path in folder.iterdir() if path.is_dir()}
    if expected != actual:
        raise ValueError(
            f"corpus does not match the split: missing {sorted(expected - actual)}, "
            f"unlisted {sorted(actual - expected)}"
        )
    names = train + test if split == "all" else data[split]
    if selected:
        unknown = set(selected) - set(names)
        if unknown:
            raise ValueError(f"pieces not in the {split} split: {sorted(unknown)}")
        names = [name for name in names if name in selected]
    return [folder / name for name in sorted(names)]


def corpus_pieces(folder: Path, selected: list[str] | None = None) -> list[Path]:
    """Every piece of a corpus folder, outside the Mutopia split: a library's reviewed pages.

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


def _read_afresh(importer: Any, piece: Path) -> str:
    """The LilyPond text the importer makes of a piece's PDF, read by recognition."""
    print(f"reading {piece.name}...", file=sys.stderr, flush=True)
    pdf = piece / f"{piece.name}-a4.pdf"
    if not pdf.exists():
        pdf = piece / f"{piece.name}.pdf"
    imported = importer.read(pdf)
    if imported.exact:
        raise ValueError("PDF contains an embedded score; recognition was bypassed")
    if len(imported.texts) != 1:
        raise ValueError(f"import returned {len(imported.texts)} scores, expected one")
    return str(imported.texts[0])


def main(
    folder: Path,
    split: str = "train",
    cached: bool = False,
    selected: list[str] | None = None,
    save: bool = False,
    corpus: bool = False,
) -> int:
    """Measure recognition on a split, returning nonzero if any input cannot be scored.

    With ``corpus``, the folder is not the Mutopia split but any folder of pieces, each a
    sub-folder holding ``NAME.ly`` and ``NAME.pdf`` (or ``NAME-a4.pdf``): a library's reviewed
    pages against their scans.
    """
    from euterpes import cli_tools
    from euterpes.services.importing import ImportFailedError

    try:
        chosen = _chosen(folder, split, selected, corpus)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"accuracy: {error}", file=sys.stderr)
        return 1
    importer = None if cached else cli_tools.importer()
    totals = [0, 0, 0, 0]
    found_marks: list[tuple[str, dict[str, tuple[int, int, int]]]] = []
    source = "saved reads" if cached else "current PDF importer"
    print(f"{f'corpus: {folder}' if corpus else f'split: {split}'}; source: {source}", flush=True)
    print(
        f"{'piece':32} {'staves':>7} {'notes':>6} {'pitch':>7} "
        f"{'+length':>8} {'extra':>6} {'grace':>7}"
    )
    for piece in chosen:
        read_file = piece / f"{piece.name}.read.ly"
        try:
            truth = truth_of(piece)
            if cached:
                text = read_file.read_text(encoding="utf-8")
            else:
                assert importer is not None
                text = _read_afresh(importer, piece)
                if save:  # for --cached, to score again without reading again
                    read_file.write_text(text, encoding="utf-8")
            read = parse_read(text)
            if not read.staves:
                raise ValueError("the recognised score contains no staves")
        except (OSError, ValueError, ImportFailedError) as error:
            print(f"accuracy: {piece.name}: {error}", file=sys.stderr)
            return 1

        pitched, full, count, graced, graces, extra = _notes_scored(truth, read)
        if not count:
            print(f"accuracy: {piece.name}: reference contains no measured notes", file=sys.stderr)
            return 1
        found_marks.append((piece.name, _marks_scored(truth, read)))
        totals = [totals[0] + pitched, totals[1] + full, totals[2] + count, totals[3] + extra]
        staves = f"{truth.staves}/{read.staves}"
        shares = f"{pitched / count:>7.1%} {full / count:>8.1%}"
        print(
            f"{piece.name:32} {staves:>7} {count:>6} {shares} {extra:>6} {graced:>3}/{graces:<3}",
            flush=True,
        )
    if totals[2]:
        print(
            f"all: pitch recall {totals[0] / totals[2]:.1%}, "
            f"pitch and length recall {totals[1] / totals[2]:.1%}, "
            f"unmatched read notes {totals[3]}"
        )
        _print_marks(found_marks)
    return 0 if totals[2] else 1


def _scored(truth: Truth, read: Read, of: Callable[[Score], list[Counter]]) -> tuple[int, int]:
    return matched(as_whole(truth.bars(of), truth.whole), as_whole(read.bars(of), truth.whole))


def _notes_scored(truth: Truth, read: Read) -> tuple[int, int, int, int, int, int]:
    """The notes found by pitch, by pitch and length, and written; the graces; the extra read.

    The graces are those found and those written; the extra notes read match none written.
    """
    pitched, count = _scored(truth, read, lambda score: notes(score, False))
    full, _count = _scored(truth, read, lambda score: notes(score, True))
    graced, graces = _scored(truth, read, lambda score: notes(score, False, True))
    found = sum(sum(bar.values()) for bar in read.bars(lambda score: notes(score, True)))
    return pitched, full, count, graced, graces, found - full


def _marks_scored(truth: Truth, read: Read) -> dict[str, tuple[int, int, int]]:
    """By kind, the marks found, written, and read but matching none (invented)."""
    out = {}
    for kind in MARK_KINDS:
        got, written = _scored(truth, read, lambda score, kind=kind: marks(score, kind))
        read_count = sum(sum(bar.values()) for bar in read.bars(lambda s, k=kind: marks(s, k)))
        out[kind] = (got, written, read_count - got)
    return out


def _chosen(folder: Path, split: str, selected: list[str] | None, corpus: bool) -> list[Path]:
    """The pieces to score: a corpus folder's, or the split's."""
    if corpus:
        return corpus_pieces(folder, selected)
    return pieces(folder, split, selected)


def _print_marks(found_marks: list[tuple[str, dict[str, tuple[int, int, int]]]]) -> None:
    """The marks found against those written, by piece and by kind, with the extra ones read.

    An extra mark matches nothing written: a fingering invented on a note is one.
    """
    print(
        f"\nmarks found / written (+extra)\n{'piece':32}" + "".join(f"{k:>16}" for k in MARK_KINDS)
    )
    for name, by_kind in found_marks:
        print(f"{name:32}" + "".join(f"{f'{f}/{n}+{e}':>16}" for f, n, e in by_kind.values()))
    sums = {
        kind: (
            sum(row[kind][0] for _, row in found_marks),
            sum(row[kind][1] for _, row in found_marks),
            sum(row[kind][2] for _, row in found_marks),
        )
        for kind in MARK_KINDS
    }
    print(
        f"{'all':32}"
        + "".join(
            f"{f'{f / n:.0%} of {n}+{e}' if n else f'-+{e}':>16}" for f, n, e in sums.values()
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "folder",
        type=Path,
        nargs="?",
        default=Path(__file__).resolve().parents[2] / "scratch" / "mutopia" / "p",
        help="folder containing the Mutopia pieces (default: scratch/mutopia/p)",
    )
    parser.add_argument("--split", choices=("train", "test", "all"), default="train")
    parser.add_argument("--cached", action="store_true", help="score saved .read.ly files instead")
    parser.add_argument("--piece", action="append", help="limit to a piece in the selected split")
    parser.add_argument("--save", action="store_true", help="keep each read as NAME.read.ly")
    parser.add_argument(
        "--corpus",
        action="store_true",
        help="the folder holds any pieces, each NAME/NAME.ly with NAME.pdf, not the Mutopia split",
    )
    args = parser.parse_args()
    sys.exit(main(args.folder, args.split, args.cached, args.piece, args.save, args.corpus))

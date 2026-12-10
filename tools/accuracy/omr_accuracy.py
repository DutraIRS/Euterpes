r"""How many notes PDF import reads correctly, against scores whose LilyPond source is known.

Give a folder with one sub-folder per piece, holding ``NAME.ly`` (the truth) and
``NAME-a4.pdf``. By default the current importer reads each PDF again without overwriting
the corpus. ``--cached`` instead scores the existing ``NAME.read.ly`` files.

The fixed Mutopia split is in ``tools/accuracy/omr_mutopia_split.json``. Development uses the
training set by default; run ``--split test`` only for held-out evaluation.

A note is correct when its bar, as read, holds a note of the same pitch and exact duration
(including dots and tuplets), whatever the staff, voice or place in the bar. The bars of the
two are first lined up so that a bar missed or read twice costs only itself. The percentages
are recall, not precision: unmatched read notes, including wrong durations, are counted
separately. Grace notes are counted apart, by pitch and bar only: how long a grace note is
written is cosmetic. A piece whose source prints no bar lines (``\hide BarLine``) shows no
bars on its page to read, so its notes are counted over the whole piece instead.

Marks are counted the same way, by bar and by kind: articulations, dynamics, hairpins (a
crescendo or diminuendo begun, as a wedge or as words), the words written at the notes (each
word by its first three letters, so ``rit.`` and ``ritard.`` agree), and pedal changes.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from euterpes.core.lilypond import Severity, parse
from euterpes.core.model import Event, Score

SPLIT_FILE = Path(__file__).with_name("omr_mutopia_split.json")


def parse_score(text: str, source: str) -> Score:
    """Reject incomplete scores rather than silently scoring a parser recovery."""
    document = parse(text)
    for diagnostic in document.diagnostics:
        if diagnostic.severity is Severity.ERROR:
            raise ValueError(f"{source}: {diagnostic.text()}")
    return document.score


def notes(score: Score, with_length: bool, grace: bool = False) -> list[Counter]:
    """What each bar holds, all staves together: how often each pitch (and length) stands."""
    bars: list[Counter] = [Counter() for _bar in score.bars]
    for event in score.events():
        bar = score.bar_at(event.onset)
        if bar is None or event.grace is not grace:
            continue
        for note in event.notes:
            bars[bar.index][note.pitch.midi, event.length if with_length else 0] += 1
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
    if kind == "words":  # a tempo's words, written as \tempo or as words over the note alike
        for mark in score.tempos:
            bar = score.bar_at(mark.position)
            if bar is not None:
                bars[bar.index].update(_words(mark.text))
    return bars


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


def _read_afresh(importer: Any, piece: Path) -> str:
    """The LilyPond text the importer makes of a piece's PDF, read by recognition."""
    print(f"reading {piece.name}...", file=sys.stderr, flush=True)
    imported = importer.read(piece / f"{piece.name}-a4.pdf")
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
) -> int:
    """Measure recognition on a split, returning nonzero if any input cannot be scored."""
    from euterpes import cli_tools
    from euterpes.services.importing import ImportFailedError

    try:
        chosen = pieces(folder, split, selected)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"accuracy: {error}", file=sys.stderr)
        return 1
    importer = None if cached else cli_tools.importer()
    totals = [0, 0, 0, 0]
    found_marks: list[tuple[str, dict[str, tuple[int, int]]]] = []
    source = "saved reads" if cached else "current PDF importer"
    print(f"split: {split}; source: {source}", flush=True)
    print(
        f"{'piece':32} {'staves':>7} {'notes':>6} {'pitch':>7} "
        f"{'+length':>8} {'extra':>6} {'grace':>7}"
    )
    for piece in chosen:
        truth_file, read_file = piece / f"{piece.name}.ly", piece / f"{piece.name}.read.ly"
        try:
            truth_text = truth_file.read_text(encoding="utf-8")
            truth = parse_score(truth_text, "reference")
            whole = hides_bar_lines(truth_text)
            if cached:
                text = read_file.read_text(encoding="utf-8")
            else:
                assert importer is not None
                text = _read_afresh(importer, piece)
                if save:  # for --cached, to score again without reading again
                    read_file.write_text(text, encoding="utf-8")
            read = parse_score(text, "recognised score")
            if not read.staves:
                raise ValueError("the recognised score contains no staves")
        except (OSError, ValueError, ImportFailedError) as error:
            print(f"accuracy: {piece.name}: {error}", file=sys.stderr)
            return 1

        def scored(of: Callable[[Score], list[Counter]]) -> tuple[int, int]:
            return matched(as_whole(of(truth), whole), as_whole(of(read), whole))  # noqa: B023

        pitched, count = scored(lambda score: notes(score, False))
        full, _count = scored(lambda score: notes(score, True))
        graced, graces = scored(lambda score: notes(score, False, True))
        if not count:
            print(f"accuracy: {piece.name}: reference contains no measured notes", file=sys.stderr)
            return 1
        found = sum(sum(bar.values()) for bar in notes(read, True))
        extra = found - full
        found_marks.append(
            (
                piece.name,
                {
                    kind: scored(lambda score, kind=kind: marks(score, kind))  # type: ignore[misc]
                    for kind in MARK_KINDS
                },
            )
        )
        totals = [totals[0] + pitched, totals[1] + full, totals[2] + count, totals[3] + extra]
        staves = f"{len(truth.staves)}/{len(read.staves)}"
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


def _print_marks(found_marks: list[tuple[str, dict[str, tuple[int, int]]]]) -> None:
    """The marks found against those written, piece by piece and kind by kind."""
    print(f"\nmarks found / written\n{'piece':32}" + "".join(f"{k:>14}" for k in MARK_KINDS))
    for name, by_kind in found_marks:
        print(f"{name:32}" + "".join(f"{f'{f}/{n}':>14}" for f, n in by_kind.values()))
    sums = {
        kind: (
            sum(row[kind][0] for _, row in found_marks),
            sum(row[kind][1] for _, row in found_marks),
        )
        for kind in MARK_KINDS
    }
    print(
        f"{'all':32}"
        + "".join(f"{f'{f / n:.0%} of {n}' if n else '-':>14}" for f, n in sums.values())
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
    args = parser.parse_args()
    sys.exit(main(args.folder, args.split, args.cached, args.piece, args.save))

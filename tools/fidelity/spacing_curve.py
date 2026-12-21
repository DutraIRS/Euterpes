r"""Measure how far apart LilyPond 2.26 sets the notes of one line, for the engraver to match.

Each probe is a short score of one staff in one line (``ragged-right`` so the line is not
stretched, ``indent`` 0). LilyPond compiles it to a PDF and the x of each note head is read from
the PDF; the distances between successive heads, in staff spaces, are what the engraver's
spacing must reproduce. The result is written to ``tests/fixtures/spacing/lilypond.json``.

    python tools/fidelity/spacing_curve.py [--lilypond PATH] [--out FILE.json]

Needs LilyPond 2.26 and, to read the PDFs, pypdfium2 and fontTools (both used by the reader).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

LILYPOND = Path("C:/Users/quiia/AppData/Local/Programs/LilyPond/2.26.0/bin/lilypond.exe")
FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "spacing" / "lilypond.json"

HEADER = r"""\version "2.26.0"
\paper { indent = 0 paper-width = 1500\mm paper-height = 120\mm }
\layout { ragged-right = ##t }
"""


def _bars(time: str, bars: list[str]) -> str:
    return HEADER + "\\new Staff { \\time " + time + " " + " | ".join(bars) + " | }\n"


def _repeat(count: int, text: str) -> list[str]:
    return [text] * count


_Q = "c''4 c'' c'' c''"
_E = "c''8 " * 8
_S = "c''16 " * 16
_H = "c''2 c''"

PROBES: dict[str, str] = {
    "whole": _bars("2/1", _repeat(4, "c''1 c''1")),
    "halves": _bars("4/4", _repeat(4, _H)),
    "quarters": _bars("4/4", _repeat(4, _Q)),
    "eighths": _bars("4/4", _repeat(4, _E)),
    "sixteenths": _bars("4/4", _repeat(3, _S)),
    "thirty-seconds": _bars("2/4", _repeat(3, "c''32 " * 16)),
    "dotted-quarters": _bars("6/4", _repeat(4, "c''4. c'' c'' c''")),
    "dotted-halves": _bars("3/2", _repeat(4, "c''2. c''2.")),
    "triplet-eighths": _bars("4/4", _repeat(4, "\\tuplet 3/2 { c''8 c'' c'' } " * 4)),
    "half-and-eighths": _bars("4/4", _repeat(4, "c''2 c''8 c'' c'' c''")),
    "quarter-and-sixteenths": _bars("2/4", _repeat(4, "c''4 c''16 c'' c'' c''")),
    "long-note-and-sixteenths": _bars("4/4", _repeat(4, "c''2. c''16 c'' c'' c''")),
    "dotted-eighth-and-sixteenth": _bars("4/4", _repeat(4, "c''8. c''16 " * 4)),
    "quarters-then-eighths": _bars("4/4", [_Q, _Q, _Q, _E]),
    "quarters-then-sixteenths": _bars("4/4", [_Q, _Q, _Q, _S]),
    "halves-then-sixteenths": _bars("4/4", [_H, _H, _H, _S]),
    "halves-then-thirty-seconds": _bars("2/4", ["c''2", "c''2", "c''2", "c''32 " * 16]),
    "halves-then-dotted-eighths": _bars("4/4", [_H, _H, _H, "c''8. c''16 " * 4]),
    "halves-then-triplet-quarters": _bars(
        "4/4", [_H, _H, _H, "\\tuplet 3/2 { c''4 c'' c'' } " * 2]
    ),
    "eighths-then-quarters": _bars("4/4", [_E, _E, _E, _Q]),
    "sixteenths-then-quarters-and-halves": _bars("4/4", [_S, _S, _S, _Q, _H]),
    "quarters-then-triplets": _bars("4/4", [_Q, _Q, _Q, "\\tuplet 3/2 { c''8 c'' c'' } " * 4]),
    "two-quarter-bars-two-eighth-bars": _bars("4/4", [_Q, _Q, _E, _E]),
}


def _compile(lilypond: Path, name: str, text: str, folder: Path) -> Path:
    source = folder / f"{name}.ly"
    source.write_text(text, encoding="utf-8")
    subprocess.run(
        [str(lilypond), "-o", str(folder / name), str(source)],
        check=True,
        capture_output=True,
        timeout=120,
    )
    return folder / f"{name}.pdf"


def measure(pdf: Path) -> dict[str, object]:
    """The distances, in staff spaces, between the heads of a one-line PDF, bar by bar.

    Returns:
        ``bars``: for each bar, the distances between its successive heads; ``across``: for each
        pair of neighbouring bars, the distance from the last head of one to the first of the
        next; ``start``: the first head's distance from the left end of the staff lines.
    """
    from euterpes.adapters.pdf_glyphs import read_pages

    page = read_pages(pdf)[0]
    levels = sorted(
        {
            round(stroke.points[0][1], 3)
            for stroke in page.strokes
            if stroke.shape == "line"
            and stroke.points[0][1] == stroke.points[1][1]
            and abs(stroke.points[0][0] - stroke.points[1][0]) > 50
        }
    )
    space = (levels[-1] - levels[0]) / 4
    left = min(
        min(point[0] for point in stroke.points)
        for stroke in page.strokes
        if stroke.shape == "line" and round(stroke.points[0][1], 3) == levels[0]
    )
    heads = sorted(
        glyph.x for glyph in page.glyphs if glyph.name.startswith(("noteheads.", "rests."))
    )
    bar_lines = sorted(
        stroke.points[0][0]
        for stroke in page.strokes
        if stroke.shape == "line"
        and stroke.points[0][0] == stroke.points[1][0]
        and abs(stroke.points[0][1] - stroke.points[1][1]) > 3 * space
    )
    owner = [sum(1 for edge in bar_lines if edge < x) for x in heads]
    bars: list[list[float]] = [[] for _ in range(max(owner) + 1)]
    across: list[float] = []
    for index in range(1, len(heads)):
        step = round((heads[index] - heads[index - 1]) / space, 3)
        if owner[index] == owner[index - 1]:
            bars[owner[index]].append(step)
        else:
            across.append(step)
    return {
        "staff_space_mm": round(space, 4),
        "start": round((heads[0] - left) / space, 3),
        "bars": bars,
        "across": across,
    }


def _staves_and_bar_lines(page: Any) -> tuple[list[tuple[float, float, float]], list[Any]]:
    """The staves of a page as (top, bottom, left) and its upright thin strokes."""
    levels: dict[tuple[float, float], list[float]] = {}
    verticals: list[tuple[float, float, float]] = []
    for stroke in page.strokes:
        box = stroke.box
        if box.width > 40 and box.height < 1.0:
            levels.setdefault((round(box.left), round(box.right)), []).append(box.middle_y)
        elif box.height > 3 and 0.25 < box.width < 1.2:
            verticals.append((box.middle_x, box.top, box.bottom))
    staves = []
    for (left, _right), found_ys in levels.items():
        ys = sorted({round(y, 1) for y in found_ys})
        staves.extend((ys[at], ys[at + 4], left) for at in range(0, len(ys) - 4, 5))
    return sorted(staves), verticals


def _bar_line_columns(
    top: float, bottom: float, left: float, verticals: list[Any]
) -> tuple[int, ...]:
    """Where the bar lines of one staff stand, whole millimetres, a double line as one."""
    merged: list[float] = []
    for x in sorted(
        x
        for x, low, high in verticals
        if low <= top + 0.8 and high >= bottom - 0.8 and x > left + 0.5
    ):
        if not merged or x - merged[-1] > 2.0:
            merged.append(x)
    return tuple(round(x) for x in merged)


def bars_per_system(pdf: Path) -> list[int]:
    """How many bars each system of a PDF holds, page after page.

    A staff is five level lines; staves side by side that share their bar lines are one system;
    a system's bars are the bar lines inside it, not counting the one at its left end.
    """
    from euterpes.adapters.pdf_glyphs import read_pages

    found: list[int] = []
    for page in read_pages(pdf):
        staves, verticals = _staves_and_bar_lines(page)
        previous: tuple[float, tuple[int, ...]] | None = None
        for top, bottom, left in staves:
            columns = _bar_line_columns(top, bottom, left, verticals)
            if previous is None or previous[1] != columns or top - previous[0] > 25:
                found.append(len(columns))
            previous = (bottom, columns)
    return found


def main(argv: list[str] | None = None) -> int:
    """Compile every probe and write the measured distances."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lilypond", type=Path, default=LILYPOND)
    parser.add_argument("--out", type=Path, default=FIXTURE)
    arguments = parser.parse_args(argv)
    folder = Path(tempfile.mkdtemp(prefix="spacing-"))
    try:
        found: dict[str, object] = {}
        for name, text in PROBES.items():
            found[name] = {"ly": text, **measure(_compile(arguments.lilypond, name, text, folder))}
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    arguments.out.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {len(found)} probes to {arguments.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

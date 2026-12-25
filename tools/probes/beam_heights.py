r"""Where LilyPond lays beams, asked of the installed program: the answers the tests hold.

    python tools/probes/beam_heights.py FOLDER [--seed N] [--count N] [--out FILE]

Random beams of every sort (one note a stem and chords, like and mixed values, up to four strokes,
of full size and of grace notes, and over notes of two staves) are written as LilyPond input, the
program is run on them, and what it says of each beam is kept: a list of
``[size, span, [[x, lowest, highest, strokes, up, staff offset], ...], left, right]``, in staff
spaces from the middle line of the staff the beam begins on.
"""

import argparse
import json
import random
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from euterpes.adapters.lilypond import find_lilypond
from tools.probes.beam_probe import Case, Stem, ask, pitch

FIXTURE = Path(__file__).parents[2] / "tests" / "fixtures" / "lilypond" / "beam_heights.json"
_PART = 60  # the beams over two staves of one run
_CROSSING = r"""\version "2.26.0"
#(set-global-staff-size 20)
\paper { indent = 0\mm ragged-right = ##t print-page-number = ##f }
\header { tagline = ##f }
#(define (head-of stem)
   (ly:grob-property (car (ly:grob-array->list (ly:grob-object stem 'note-heads))) 'staff-position))
#(define (staff-of grob system)
   (ly:grob-relative-coordinate (ly:grob-object grob 'staff-symbol) system Y))
#(define (report-beam grob)
   (let ((ends (ly:grob-property grob 'positions))
         (across (ly:grob-property grob 'X-positions))
         (system (ly:grob-system grob)))
     (format #t "BEAM ~a ~a ~a ~a ~a ~a" (assoc-ref (ly:grob-property grob 'details) 'case)
             (car ends) (cdr ends) (car across) (cdr across) (staff-of grob system))
     (for-each
      (lambda (stem)
        (format #t " | ~a ~a ~a" (ly:grob-relative-coordinate stem system X) (head-of stem)
                (staff-of stem system)))
      (ly:grob-array->list (ly:grob-object grob 'stems)))
     (newline)
     (ly:beam::print grob)))
\layout {
  \context { \Score \omit BarNumber \override Beam.stencil = #report-beam }
  \context {
    \PianoStaff
    \override StaffGrouper.staff-staff-spacing =
      #'((basic-distance . 11.5) (minimum-distance . 11.5) (padding . -100) (stretchability . 0))
  }
}
"""

_Crossing = tuple[list[tuple[str, int]], int, bool]


def beams(count: int, grace: bool) -> list[Case]:
    """Random beams on one staff."""
    cases = []
    for _ in range(count):
        base, width = random.randint(-9, 9), random.choice((1, 2, 3, 4, 6))
        log, mixed = random.randint(3, 6), random.random() < 0.4
        chords = random.random() < 0.3
        stems = []
        for _ in range(random.randint(2, 7)):
            low = max(-13, min(13, base + random.randint(-width, width)))
            chord = chords and random.random() < 0.6
            heads = (low, low + random.randint(2, 7)) if chord else (low,)
            stems.append(Stem(heads, random.randint(3, 6) if mixed else log))
        cases.append(Case(tuple(stems), up=random.random() < 0.5, grace=grace))
    return cases


def crossings(count: int) -> list[_Crossing]:
    """Random beams that go once from one staff to the other: the notes, their value, the way."""
    cases = []
    for _ in range(count):
        size = random.randint(2, 6)
        cut, lower = random.randint(1, size - 1), random.random() < 0.5
        notes = [
            ("lower", random.randint(-2, 8))
            if (at < cut) == lower
            else ("upper", random.randint(-8, 2))
            for at in range(size)
        ]
        cases.append((notes, random.choice((3, 4)), random.random() < 0.5))
    return cases


def crossing_text(cases: Sequence[_Crossing]) -> str:
    """The LilyPond file that asks about beams over two staves, each on a line of its own."""
    upper, lower = [], []
    for number, (stems, log, up) in enumerate(cases):
        notes, staff = [], "upper"
        for where, position in stems:
            change = "" if where == staff else rf'\change Staff = "{where}" '
            notes.append(f"{change}{pitch(position)}{1 << log}")
            staff = where
        notes[0] += "["
        notes[-1] += "]"
        way = r"\stemUp" if up else r"\stemDown"
        tell = rf"\override Beam.details.case = #{number}"
        back = r'\change Staff = "upper" \bar "|" \break'
        upper.append(rf"  r8 {way} {tell} {' '.join(notes)} {back}")
        lower.append(rf'  s8 s{1 << log}*{len(stems)} \bar "|" \break')
    staves = [
        "\n".join([rf'  \new Staff = "{name}" {{ \cadenzaOn', *lines, "  }"])
        for name, lines in (("upper", upper), ("lower", lower))
    ]
    return "\n".join([_CROSSING, r"\new PianoStaff <<", *staves, ">>", ""])


def ask_crossings(cases: Sequence[_Crossing], folder: Path) -> list[list[Any]]:
    """What LilyPond says of beams over two staves, as the fixture keeps it."""
    program = find_lilypond()
    if program is None:
        raise RuntimeError("LilyPond is not installed")
    kept = []
    for start in range(0, len(cases), _PART):
        part = cases[start : start + _PART]
        source = folder / "crossings.ly"
        source.write_text(crossing_text(part), encoding="utf-8")
        done = subprocess.run(  # the installed LilyPond, on a file written here
            [str(program), "-dno-point-and-click", "-o", str(folder / "crossings"), str(source)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        rows = [line for line in done.stdout.splitlines() if line.startswith("BEAM ")]
        if len(rows) != len(part):
            raise RuntimeError(f"LilyPond answered {len(rows)} of {len(part)}: {done.stderr}")
        for row in rows:
            head, *stems = (field.split() for field in row.split(" | "))
            _notes, log, up = part[int(head[1])]
            left, right, begin, end, staff = map(float, head[2:])
            found = [
                [float(x) - begin, int(note), int(note), log - 2, up, float(own) - staff]
                for x, note, own in stems
            ]
            kept.append(_rounded(1.0, end - begin, found, left, right))
    return kept


def _rounded(
    size: float, span: float, stems: list[list[Any]], left: float, right: float
) -> list[Any]:
    for stem in stems:
        stem[0], stem[5] = round(stem[0], 9), round(stem[5], 9)
    return [size, round(span, 9), stems, round(left, 4), round(right, 4)]


def _kept(answer: dict[str, Any], size: float) -> list[Any]:
    begin = answer["from"]
    stems = [
        [stem["x"] - begin, stem["heads"][0], stem["heads"][-1], stem["log"] - 2, stem["up"], 0.0]
        for stem in answer["stems"]
    ]
    return _rounded(size, answer["to"] - begin, stems, answer["left"], answer["right"])


def main() -> None:
    """Ask LilyPond and write its answers."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path, help="where LilyPond's files go")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--count", type=int, default=300, help="beams of each of the three sorts")
    parser.add_argument("--out", type=Path, default=FIXTURE)
    given = parser.parse_args()
    given.folder.mkdir(parents=True, exist_ok=True)
    random.seed(given.seed)
    rows: list[list[Any]] = []
    for size, grace in ((1.0, False), (0.8, True)):
        rows += [_kept(each, size) for each in ask(beams(given.count, grace), given.folder)]
        print(len(rows), "beams asked", flush=True)
    rows += ask_crossings(crossings(given.count), given.folder)
    given.out.parent.mkdir(parents=True, exist_ok=True)
    lines = ",\n".join(json.dumps(row, separators=(",", ":")) for row in rows)
    given.out.write_text(f"[\n{lines}\n]\n", encoding="utf-8", newline="\n")
    print(len(rows), "beams written to", given.out)


if __name__ == "__main__":
    main()

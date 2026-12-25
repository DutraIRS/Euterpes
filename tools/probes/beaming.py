r"""Which notes LilyPond joins by the metre, asked of the installed program.

    python tools/probes/beaming.py FOLDER                    asks the kept pieces again
    python tools/probes/beaming.py FOLDER --fresh 7 500      500 random pieces, held to Euterpes

A piece is a line of LilyPond input with no beam written in it. The answers kept in
``tests/fixtures/lilypond/beaming.json`` say, for each, the moments of the notes every beam joins.
"""

import argparse
import json
import random
import subprocess
from collections.abc import Sequence
from fractions import Fraction
from pathlib import Path

from euterpes.adapters.lilypond import find_lilypond
from euterpes.core.engraving.notation import score_beams
from euterpes.core.lilypond import parse

FIXTURE = Path(__file__).parents[2] / "tests" / "fixtures" / "lilypond" / "beaming.json"
_PART = 250  # the pieces of one run: a book of thousands takes LilyPond very long to page
_HEAD = r"""\version "2.26.0"
\header { tagline = ##f }
\paper { page-breaking = #ly:minimal-breaking ragged-right = ##t ragged-bottom = ##t }
#(define (report-beam n)
   (lambda (grob)
     (let ((stems (ly:grob-array->list (ly:grob-object grob 'stems))))
       (format #t "BEAM ~a ~a~%" n
               (string-join
                (map (lambda (stem)
                       (let ((when (grob::when stem)))
                         (format #f "~a:~a" (ly:moment-main when) (ly:moment-grace when))))
                     stems)
                " ")))))
"""
_SCORE = r"""\score { %s
  \layout { \context { \Score \override Beam.after-line-breaking = #(report-beam %d) } } }
"""
_METRES = (
    "2/2",
    "2/4",
    "3/4",
    "4/4",
    "5/4",
    "6/4",
    "3/8",
    "4/8",
    "5/8",
    "6/8",
    "7/8",
    "9/8",
    "12/8",
)

Beams = list[list[str]]


def wrapped(piece: str) -> str:
    """A piece as both programs read it."""
    alone = piece.lstrip().startswith(("\\new", "<<"))
    return piece if alone else f"\\new Staff {{ {piece} }}"


def lilypond_beams(pieces: Sequence[str], folder: Path) -> list[Beams]:
    """The beams LilyPond gives each piece: the moments of their notes, in order."""
    program = find_lilypond()
    if program is None:
        raise RuntimeError("LilyPond is not installed")
    found: list[Beams] = [[] for _ in pieces]
    for start in range(0, len(pieces), _PART):
        part = pieces[start : start + _PART]
        source = folder / "beaming.ly"
        scores = (_SCORE % (wrapped(piece), start + at) for at, piece in enumerate(part))
        source.write_text(_HEAD + "".join(scores), encoding="utf-8")
        done = subprocess.run(  # the installed LilyPond, on a file written here
            [str(program), "-dno-print-pages", "-o", str(folder / "beaming"), str(source)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if done.returncode != 0:
            raise RuntimeError(f"LilyPond failed: {done.stderr[-2000:]}")
        for line in done.stdout.splitlines():
            if line.startswith("BEAM "):
                _, index, *stems = line.split()
                if all(stem.endswith(":0") for stem in stems):  # the rest are of grace notes
                    found[int(index)].append([stem.partition(":")[0] for stem in stems])
        print(start + len(part), "of", len(pieces), "asked", flush=True)
    for beams in found:
        beams.sort(key=lambda beam: [Fraction(stem) for stem in beam])
    return found


def euterpes_beams(piece: str) -> Beams:
    """The beams Euterpes gives a piece, told the same way."""
    score = parse(wrapped(piece)).score
    beams = sorted([event.onset for event in beam] for beam in score_beams(score))
    return [[str(onset) for onset in beam] for beam in beams]


def fresh(count: int) -> list[str]:
    """Random pieces of two bars: notes of many lengths, dots, rests and triplets."""
    pieces = []
    for _ in range(count):
        metre = random.choice(_METRES)
        over, under = map(int, metre.split("/"))
        bars = []
        for _ in range(2):
            left, bar = Fraction(over, under), []
            while left:
                value = random.choice((8, 8, 8, 16, 16, 16, 32, 4))
                dots = random.choice((0, 0, 0, 1))
                length = Fraction(1, value) * (Fraction(3, 2) if dots else 1)
                if random.random() < 0.1 and left >= Fraction(2, value):
                    bar.append(rf"\tuplet 3/2 {{ c''{value} c'' c'' }}")
                    left -= Fraction(2, value)
                elif length <= left:
                    bar.append(random.choice(("c''",) * 7 + ("r",)) + f"{value}{'.' * dots}")
                    left -= length
                elif left < Fraction(1, 32):
                    bar.append(f"c''{left.denominator}")
                    left -= Fraction(1, left.denominator)
            bars.append(" ".join(bar))
        pieces.append(rf"\time {metre} {' | '.join(bars)}")
    return pieces


def main() -> None:
    """Ask LilyPond of the kept pieces, or hold Euterpes to it on new ones."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path, help="where LilyPond's files go")
    parser.add_argument("--fresh", type=int, nargs=2, metavar=("SEED", "COUNT"))
    given = parser.parse_args()
    given.folder.mkdir(parents=True, exist_ok=True)
    if given.fresh:
        random.seed(given.fresh[0])
        pieces = fresh(given.fresh[1])
        answers = lilypond_beams(pieces, given.folder)
        wrong = [
            each for each in zip(pieces, answers, strict=True) if euterpes_beams(each[0]) != each[1]
        ]
        for piece, beams in wrong[:10]:
            print(piece, "\n   LilyPond", beams, "\n   Euterpes", euterpes_beams(piece))
        print(len(pieces) - len(wrong), "of", len(pieces), "pieces beamed alike")
        return
    pieces = list(json.loads(FIXTURE.read_text(encoding="utf-8")))
    write(dict(zip(pieces, lilypond_beams(pieces, given.folder), strict=True)))


def write(answers: dict[str, Beams]) -> None:
    """Keep answers, a piece on a line."""
    rows = (f"{json.dumps(piece)}:{json.dumps(beams)}" for piece, beams in answers.items())
    FIXTURE.write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

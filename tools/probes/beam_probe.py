r"""Ask LilyPond where it puts beams and stems.

A probe is a score of notes written for the purpose, each case alone on a line, with callbacks that
print what LilyPond decided: where the two ends of a beam lie and, for each of its stems, where it
stands, which way it points, its notes, and how far the stem would like to reach and must reach at
least; for a note with no beam, where its stem ends. Nothing of LilyPond is used but what it
prints for such scores: it is run as any user runs it.

The numbers are LilyPond's own: heights in staff spaces from the middle line (a stem's end and a
note's place in half spaces, as LilyPond counts staff positions), distances along the line in staff
spaces.
"""

from __future__ import annotations

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from euterpes.adapters.lilypond import find_lilypond

_NAMES = "cdefgab"
_MIDDLE_LINE = 34  # the b' of the treble clef, in steps from the c five octaves below c'''''
_HEAD = r"""\version "2.26.0"
#(set-global-staff-size 20)
\paper {
  indent = 0\mm
  ragged-right = ##t
  ragged-bottom = ##t
  ragged-last-bottom = ##t
  print-page-number = ##f
  page-breaking = #ly:minimal-breaking
}
\header { tagline = ##f }
#(define (heads-of stem)
   (let ((heads (ly:grob-object stem 'note-heads)))
     (if (ly:grob-array? heads)
         (sort (map (lambda (head) (ly:grob-property head 'staff-position))
                    (ly:grob-array->list heads)) <)
         '())))
#(define (case-of grob) (assoc-ref (ly:grob-property grob 'details) 'case))
#(define (report-beam grob)
   (let* ((ends (ly:grob-property grob 'positions))
          (across (ly:grob-property grob 'X-positions))
          (system (ly:grob-system grob)))
     (format #t "BEAM ~a ~a ~a ~a ~a ~a ~a ~a ~a" (case-of grob) (car ends) (cdr ends) (car across)
             (cdr across) (ly:grob-property grob 'knee) (ly:grob-property grob 'shorten)
             (ly:grob-property grob 'concaveness) (ly:grob-property grob 'least-squares-dy))
     (for-each
      (lambda (stem)
        (let ((info (ly:grob-property stem 'stem-info)))
          (format #t " | ~a ~a ~a ~a ~a ~a" (ly:grob-relative-coordinate stem system X)
                  (ly:grob-property stem 'direction) (ly:grob-property stem 'duration-log)
                  (heads-of stem) (if (pair? info) (car info) "-")
                  (if (pair? info) (cadr info) "-"))))
      (ly:grob-array->list (ly:grob-object grob 'stems)))
     (newline)))
#(define (report-stem grob)
   (if (and (not (ly:grob? (ly:grob-object grob 'beam))) (case-of grob))
       (format #t "STEM ~a ~a ~a ~a ~a ~a~%" (case-of grob) (ly:grob-property grob 'direction)
               (ly:grob-property grob 'duration-log) (heads-of grob)
               (ly:grob-property grob 'stem-begin-position) (ly:grob-property grob 'length))))
\layout {
  \context {
    \Score
    \omit BarNumber
    \override Beam.after-line-breaking = #report-beam
    \override Stem.after-line-breaking = #report-stem
  }
}
"""


@dataclass(frozen=True, slots=True)
class Stem:
    """One note or chord of a case.

    Attributes:
        heads: The staff position of each note, 0 the middle line, in half spaces.
        log: The value: 2 a quarter, 3 an eighth, 4 a sixteenth and so on.
        before: LilyPond input set before the note, such as an override for its stem.
    """

    heads: tuple[int, ...]
    log: int = 3
    before: str = ""


@dataclass(frozen=True, slots=True)
class Case:
    """Notes LilyPond is asked about: joined by one beam, or each with a stem of its own.

    Attributes:
        stems: The notes, in order.
        up: Which way the stems are told to point; None leaves it to LilyPond.
        beamed: Whether one beam joins them all.
        before: LilyPond input set before the case, such as an override.
        grace: Whether they are grace notes.
    """

    stems: tuple[Stem, ...]
    up: bool | None = None
    beamed: bool = True
    before: str = ""
    grace: bool = False


def pitch(position: int) -> str:
    """The name LilyPond gives the note at a staff position of the treble clef."""
    octave, step = divmod(position + _MIDDLE_LINE, 7)
    return _NAMES[step] + ("'" * (octave - 3) if octave >= 3 else "," * (3 - octave))


def _note(stem: Stem) -> str:
    names = [pitch(head) for head in stem.heads]
    note = (names[0] if len(names) == 1 else "<" + " ".join(names) + ">") + str(1 << stem.log)
    return note if not stem.before else f"{stem.before} {note}"


def _case_text(number: int, case: Case) -> str:
    way = {None: "", True: r"\stemUp", False: r"\stemDown"}[case.up]
    notes = [_note(stem) for stem in case.stems]
    untold = r"\override Stem.details.case = ##f"
    if case.beamed:
        notes[0] += "["
        notes[-1] += "]"
        tell = rf"{untold} \override Beam.details.case = #{number}"
    else:
        tell = rf"\override Stem.details.case = #{number}"
    music = " ".join(notes)
    if case.grace:  # the way is set within: grace notes begin by pointing their stems up
        music = rf"\grace {{ {way} {tell} {music} {untold} }} \stemNeutral b'4"
        return rf'  {case.before} {music} \bar "|" \break'
    return rf'  {case.before} \stemNeutral {way} {tell} {music} \bar "|" \break'


def probe_text(cases: Sequence[Case]) -> str:
    """The LilyPond file that asks about every case, each alone on a line of its own."""
    lines = [_case_text(number, case) for number, case in enumerate(cases)]
    body = "\n".join(lines)
    return (
        _HEAD
        + "\\score {\n  \\new Staff {\n    \\clef treble \\cadenzaOn \\omit Staff.TimeSignature\n"
        + body
        + "\n  }\n}\n"
    )


def _numbers(text: str) -> tuple[int, ...]:
    return tuple(int(float(part)) for part in text.strip("()").split())


def _number(text: str) -> float | None:
    return None if text == "()" else float(text)


def _beam(fields: list[str]) -> dict[str, Any]:
    first = fields[0].split()
    stems = []
    for field in fields[1:]:
        x, way, log, rest = field.split(maxsplit=3)
        heads, _bracket, numbers = rest.rpartition(")")
        ideal, least = numbers.split()
        stems.append(
            {
                "x": float(x),
                "up": int(way) > 0,
                "log": int(log),
                "heads": _numbers(heads + ")"),
                "ideal": None if ideal == "-" else float(ideal),
                "least": None if least == "-" else float(least),
            }
        )
    return {
        "case": int(first[1]),
        "left": float(first[2]),
        "right": float(first[3]),
        "from": float(first[4]),
        "to": float(first[5]),
        "knee": first[6] == "#t",
        "shorten": _number(first[7]),
        "concaveness": _number(first[8]),
        "rise": _number(first[9]),
        "stems": stems,
    }


def _stem(line: str) -> dict[str, Any]:
    _word, case, way, log, rest = line.split(maxsplit=4)
    heads, _bracket, numbers = rest.rpartition(")")
    begin, length = (float(number) for number in numbers.split())
    return {
        "case": int(case),
        "up": int(way) > 0,
        "log": int(log),
        "heads": _numbers(heads + ")"),
        "end": begin + (length if int(way) > 0 else -length),
    }


_PART = 250  # the cases of one run: LilyPond's memory grows with the lines of a score
_TRIES = 4


def ask(cases: Sequence[Case], folder: Path, name: str = "probe") -> list[dict[str, Any]]:
    """Run LilyPond on probes of the cases and return what it printed, in the cases' order.

    A beamed case gives one answer with its stems; a case without a beam one answer a stem. The
    cases go to LilyPond a few hundred at a time, so that a long list takes no more memory than a
    short one.

    Raises:
        RuntimeError: If LilyPond is not installed, or says nothing of a case.
    """
    program = find_lilypond()
    if program is None:
        raise RuntimeError("LilyPond is not installed")
    folder.mkdir(parents=True, exist_ok=True)
    answers: list[dict[str, Any]] = []
    for start in range(0, len(cases), _PART):
        for answer in _ask_part(program, cases[start : start + _PART], folder, name):
            answer["case"] += start
            answers.append(answer)
    return answers


def _ask_part(
    program: Path, cases: Sequence[Case], folder: Path, name: str
) -> list[dict[str, Any]]:
    source = folder / f"{name}.ly"
    source.write_text(probe_text(cases), encoding="utf-8")
    command = [str(program), "-dno-print-pages", "-dno-point-and-click"]
    said = ""
    for _ in range(_TRIES):  # now and then a run of LilyPond dies for no fault of the file
        done = subprocess.run(  # the installed LilyPond, on a file written here
            [*command, "-o", str(folder / name), str(source)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        answers: list[dict[str, Any]] = []
        for line in done.stdout.splitlines():
            if line.startswith("BEAM "):
                answers.append(_beam(line.split(" | ")))
            elif line.startswith("STEM "):
                answers.append(_stem(line))
        answers.sort(key=lambda answer: answer["case"])
        missing = set(range(len(cases))) - {answer["case"] for answer in answers}
        if not missing:
            return answers
        said = f"LilyPond said nothing of {len(missing)} cases: {done.stderr[-2000:]}"
    raise RuntimeError(said)

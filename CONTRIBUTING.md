# Contributing to Euterpes

Thank you for your interest. Euterpes is public-domain (Unlicense); by contributing you agree
your work is dedicated the same way.

## Setting up

```
git clone https://github.com/DutraIRS/Euterpes
cd Euterpes
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

On Linux and macOS the venv binary path is `.venv/bin/` instead of `.venv\Scripts\`.

## Before you open a pull request

Run the whole check locally; CI runs exactly these:

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

The rules behind them:

- The layering of `core`, `dsp`, `adapters`, `services` and `ui` is enforced by
  `tests/test_architecture.py`. Read `docs/architecture.md` before adding an import.
- `core` uses the standard library only. `services` never touches Qt or numpy.
- A docstring on every public module, class and function (ruff `D`, Google style).
- A complexity cap of 10 per function. If a function needs more, split it.
- `mypy --strict` on `euterpes/core` and `euterpes/services`.
- British spelling in interface text ("colour"), except "practice", spelled so as noun and verb.
- Tests for everything in `core`, `dsp` and `services`; UI flows are tested offscreen.

## Import accuracy

How well Euterpes reads printed music is measured on one benchmark, defined in
`tools/accuracy/benchmark.json`: a `train` set, which the work may look at, and a `test` set,
which is closed. Each set holds three kinds of piece: `scans` (scans of real prints, each with
a checked transcription), `synthetic` (scores composed from a seed by
`tools/accuracy/make_synthetic.py` and engraved by LilyPond) and `pdf` (public-domain pieces of
the Mutopia Project, drawn at random, with LilyPond's own PDF; `sources` in the definition says
where each one comes from, and the originals carry their attribution and licence). A synthetic
piece and a PDF are read two ways, from the PDF's own signs and as a scan of each page, so a
set fills five columns of the table. The pieces are not part of the repository: they are kept
in `scratch/benchmark/SET/KIND/NAME/`.

```
python tools/accuracy/benchmark.py train                           # the train set, whole
python tools/accuracy/benchmark.py train --kind pdf --way scan     # one column of it
python tools/accuracy/benchmark.py train --at COMMIT               # with a commit's program
python tools/accuracy/omr_accuracy.py --set train --kind pdf --piece NAME --misses note
python tools/accuracy/accuracy_table.py                            # the table as it stands
python -m pytest tools/accuracy/check_benchmark.py                 # each tool has its checks
```

Reading a page as a scan needs homr's models (`python tools/fetch_engines.py`). Each piece is
read in a process of its own and its result is kept, so a run that was stopped goes on where it
was. A change is measured after it is committed (`--at`), so that the table says what the
history holds. A note is right when its bar, as read, holds a note of the same pitch and exact
length, dots and tuplets included; a stricter count asks for the same time in the bar too.
Notes that were read and are not written are counted apart, and so is every kind of mark. The
benchmark and the tools' checks are run explicitly, not as part of the default pytest suite.

The test set is never a parameter of the work, on the reader or on the engraver:

- No piece of it is opened, listed, engraved for comparison or scored by itself, and it is
  never read to see what a change does or to choose between two versions. The tools tell only
  its totals, and read it only with the program of a commit, for a release.
- A piece of it that was looked at, for whatever reason, becomes a train piece: move its name
  in `benchmark.json`. A rule is never kept because the test set liked it.
- A loss on the test set is never studied on its pieces: its cause is sought on the train set
  or on freshly drawn pieces.

How a change to the reader is judged:

- On the train set, by the piece as well as over the set: the loss is mostly a few pieces that
  go wrong as a whole. Read both ways, from the PDFs' signs and as scans: what both lose is not
  the scan reader's.
- Only pieces the work never saw say what a new page gets: the first read of freshly drawn
  pieces, which then join the train set, and the test set's totals at a release.
- A rule is a rule of printed music that names no piece, comes from a cause seen in at least
  two unrelated pieces, and has a test that fails without it. A rule that costs is taken out,
  not adjusted.
- An answer file and the way of counting are never changed after a miss was seen.

Every release publishes its numbers. `ACCURACY.md` shows each column of the benchmark by each
kind of mark for the last release, what changed since the one before, and a line for each
release; the records are in `tools/accuracy/releases/`. A release whose numbers fell is not
published as it is: `tools/accuracy/release_record.py` refuses, and only the project's owner
may let it through, with the reason written in the record. The steps are in
`packaging/README.md`.

## What is welcome

- Fixes and tests around the LilyPond subset, the live engraver, timing and practice.
- Corpus pieces for `tests/fixtures/` (public domain only, with source and licence noted).
- Translations of the program (`euterpes/resources/locales/`) and of the documentation
  (`docs/locales/<code>/`; missing pages fall back to English).
- Documentation fixes. Keep claims to what the code and tests show.

Ask before starting large work: open an issue first so efforts do not overlap.

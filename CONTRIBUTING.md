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

## PDF import accuracy

The public-domain Mutopia corpus in `scratch/mutopia/p/` contains the reference LilyPond
sources and PDFs, with attribution and licensing information in the originals. The
five-piece training and three-piece held-out splits are in `tools/accuracy/omr_mutopia_split.json`.
Use the training split for development and reserve the test split for evaluation.

```
python tools/accuracy/omr_accuracy.py
python tools/accuracy/omr_accuracy.py --split test
python tools/accuracy/omr_accuracy.py --cached
python -m pytest tools/accuracy/check_accuracy.py
```

By default the benchmark runs the PDF importer, requiring homr's models (`python tools/fetch_engines.py`). `--cached` scores the
saved `.read.ly` files instead. It reports recall for pitches and for pitches with exact
durations, including dots and tuplets; unmatched recognised notes are reported separately.
Notes are matched by bar rather than staff or position, and grace notes are counted by pitch
only. The benchmark checks are run explicitly, not as part of the default pytest suite.

## What is welcome

- Fixes and tests around the LilyPond subset, the live engraver, timing and practice.
- Corpus pieces for `tests/fixtures/` (public domain only, with source and licence noted).
- Translations of the program (`euterpes/resources/locales/`) and of the documentation
  (`docs/locales/<code>/`; missing pages fall back to English).
- Documentation fixes. Keep claims to what the code and tests show.

Ask before starting large work: open an issue first so efforts do not overlap.

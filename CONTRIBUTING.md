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
- British spelling in interface text ("colour", "practise" the verb).
- Tests for everything in `core`, `dsp` and `services`; UI flows are tested offscreen.

## What is welcome

- Fixes and tests around the LilyPond subset, the live engraver, timing and practice.
- Corpus pieces for `tests/fixtures/` (public domain only, with source and licence noted).
- Translations of the documentation (`docs/locales/<code>/`; missing pages fall back to English) and, as they arrive, of the program's interface.
- Documentation fixes. Keep claims to what the code and tests show.

Ask before starting large work: open an issue first so efforts do not overlap.

## Commit style

Short imperative subject line, body when the reason is not obvious from the diff.

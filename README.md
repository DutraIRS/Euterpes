# Euterpes

Write, hear and practise music. A free, public-domain score editor built on LilyPond text,
with playback, a metronome and practice tools, in the spirit of Metronaut and NoteLite.

The LilyPond text is the single source of truth: the program parses a documented subset of
LilyPond, the editor edits the text precisely, and the two views can never disagree.

- Windows first; Linux, Android and iOS stay possible.
- A built-in live engraver for the interactive score; LilyPond itself for print quality.
- Practice with a MIDI keyboard or a microphone, with or without an accompaniment that waits.

Status: pre-alpha, milestone M1 (score core). Nothing is released yet.

## Running from source

Requires Python 3.12+.

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

## Development

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy
```

See [docs/architecture.md](docs/architecture.md), the [decision records](docs/adr/) and
[docs/development.md](docs/development.md). The full plan is in [PLAN.md](PLAN.md).

## Licence

Released into the public domain through the [Unlicense](LICENSE). Third-party components and
their licences are listed in `THIRD_PARTY_NOTICES.md`.

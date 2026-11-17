# Euterpes

**Write, hear and practise music.** Euterpes is a free LilyPond-text score editor for Windows. It keeps the score text as the source of truth and pairs it with an interactive score view, playback and a metronome.

> Pre-alpha software. The application and its importers are under active development; there is no stable release yet. Planned features such as OCR-assisted score recognition and guided practice are not yet available.

- [Project website](https://dutrairs.github.io/Euterpes/) · [Website source](tools/website.py)
- [User documentation](https://dutrairs.github.io/Euterpes/docs/)
- [Source and issue tracker](https://github.com/DutraIRS/Euterpes)

## What is here now

The current application provides a text editor for LilyPond scores, a live score view, playback controls, a metronome and a LilyPond-based engraved preview when LilyPond is installed. The live view is an interactive preview; use LilyPond for publication-quality engraving. The parser supports a defined subset of LilyPond rather than every command in the language. See [Supported score text](docs/score-text.md).

Euterpes is not yet a general-purpose notation editor, OCR application, or complete practice platform. The [roadmap](ROADMAP.md) describes planned work.

## Try from source

Requires Python 3.12 or later. From the repository root:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

Playback needs a working audio device. LilyPond is optional; without it, the built-in live score view remains available. See [Getting started](docs/getting-started.md) for current limitations and setup details.

## Development

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

Read [architecture](docs/architecture.md), [development setup](docs/development.md), the [decision records](docs/adr/) and [PLAN.md](PLAN.md). The plan is aspirational; the code and tests define what currently works.

## Licence

Euterpes is released into the public domain under the [Unlicense](LICENSE). Third-party components and their licences are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

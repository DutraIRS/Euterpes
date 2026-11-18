# Euterpes

**Write, hear and practise music.** Euterpes is a free score editor for Windows. A score is a plain LilyPond text file: edit the text, or click and drag on the staff, and both change the same text.

> Pre-alpha software. It works, but there is no stable release yet. Keep a copy of scores you care about.

- [Project website](https://dutrairs.github.io/Euterpes/)
- [Documentation](https://dutrairs.github.io/Euterpes/docs/) ([tutorial: your first 30 minutes](docs/tutorial.md))
- [Source and issue tracker](https://github.com/DutraIRS/Euterpes)

![The Write page](website/assets/screenshots/write-light.png)

## What it does

- **Write.** LilyPond text beside the staff, with problems underlined. Drag notes; a palette of values, rests, dots, ties, accidentals, articulations, dynamics, clefs and metres; keys for fast entry; select, copy, paste, duplicate and transpose.
- **Hear.** A built-in synthesiser (or your own SoundFont), a metronome with a swinging pendulum, count-in and tempo from 25 to 200 per cent.
- **Practise.** Play your part on a MIDI keyboard, the on-screen keys or a microphone. *Wait for me* or *Keep tempo*; delay calibration; loop with a tempo ramp; a shadow of what you played; and suggestions for what to practise next. See [Practising](docs/practice.md).
- **Tune.** A tuner with a needle, a reference tone, each string of six instruments and a history.
- **Keep.** A library of pieces, with six to try.
- **Compose.** Add staves for fourteen instruments and check their range.
- **Bring in.** MusicXML, MIDI, the LilyPond in a LaTeX file, and scans through Audiveris. Or play a piece in and get the score.
- **Send out.** PDF, PNG, SVG, MIDI, MusicXML, WAV, MP3 and LilyPond; print-quality PDF through LilyPond when it is installed.
- **Script.** `euterpes-cli` checks, converts, exports and renders without a window.
- Five themes, an adventure that teaches the program (*Orpheus Prepares*), and ten languages of documentation.

Nothing leaves your computer except one optional update check. The microphone is never recorded. See [Privacy](docs/privacy.md).

## Install

Download **Euterpes-Setup.exe** (or the portable zip) from the [latest release](https://github.com/DutraIRS/Euterpes/releases/latest). Windows 10 or later, 64-bit. See [Getting started](docs/getting-started.md).

## Try from source

Requires Python 3.12 or later. From the repository root:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

LilyPond and Audiveris are optional. Playback needs a sound device.

## Development

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

Read [architecture](docs/architecture.md), [development](docs/development.md), the [decision records](docs/adr/), [CONTRIBUTING.md](CONTRIBUTING.md), the [roadmap](ROADMAP.md) and [PLAN.md](PLAN.md). The code and tests define what works.

## Licence

Euterpes is released into the public domain under the [Unlicense](LICENSE). Third-party components and their licences are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

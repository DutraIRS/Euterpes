# Euterpes

**Write, hear and practice music.** Euterpes is a free score editor for Windows, Linux and Android. A score is a plain LilyPond text file: edit the text, or click and drag on the staff, and both change the same text.

> Euterpes 1.0 is the stable release. Keep a copy of scores you care about.

- [Project website](https://dutrairs.github.io/Euterpes/)
- [Documentation](https://dutrairs.github.io/Euterpes/docs/) ([tutorial: your first 30 minutes](docs/tutorial.md))
- [Source and issue tracker](https://github.com/DutraIRS/Euterpes)

![The Write page](website/assets/screenshots/write-light.png)

## What it does

- **Write.** LilyPond text beside the staff, with problems underlined. Drag notes; a palette of values, rests, dots, ties, accidentals, articulations, dynamics, clefs and metres; keys for fast entry; select, copy, paste, duplicate and transpose.
- **Hear.** A built-in synthesiser (or your own SoundFont), a metronome with a swinging pendulum, count-in and tempo from 25 to 400 per cent.
- **Practice.** Play your part on a MIDI keyboard, the on-screen keys or a microphone. *Wait for me* or *Keep tempo*; delay calibration; loop with a tempo ramp; a shadow of what you played; and suggestions for what to practice next. See [Practicing](docs/practice.md).
- **Tune.** A tuner with a needle, a reference tone, each string of six instruments and a history.
- **Keep.** A library of pieces, with ten to start with.
- **Compose.** Add staves for fourteen instruments and check their range.
- **Bring in.** MusicXML, MIDI, the LilyPond in a LaTeX file, and scans, read by the homr that comes with it (experimental). Or play a piece in and get the score.
- **Send out.** PDF, PNG, SVG, MIDI, MusicXML, WAV, MP3 and LilyPond; print-quality PDF through LilyPond when it is installed.
- **Script.** `euterpes-cli` checks, converts, exports and renders without a window.
- Six themes, an adventure that teaches the program (*Orpheus' Journey*), and an interface and documentation in eleven languages. The ten translations were reviewed by hand; a random sample of 734 translated strings and guide paragraphs, across the app, Android, the website and the guides, found 98.8 % of them correct (95 % interval 97.7–99.4 %). Spot a mistake? [Open an issue](https://github.com/DutraIRS/Euterpes/issues).

Your scores stay on your computer. Euterpes uses the network only for an optional update check and for the soundfonts you ask it to download. See [Privacy](PRIVACY.md).

## Install

From the [latest release](https://github.com/DutraIRS/Euterpes/releases/latest):

- **Windows** 10 or later, 64-bit: **Euterpes-Setup.exe**, or the portable zip.
- **Linux**, 64-bit: **Euterpes-Linux-amd64.deb** for Debian, Ubuntu and their relatives
  (`sudo apt install ./Euterpes-Linux-amd64.deb`), or the portable **Euterpes-Linux-x86_64.tar.gz**
  (unpack it and run `Euterpes/Euterpes`), or the Flatpak bundle
  (`flatpak install --user ./Euterpes-Linux-x86_64.flatpak`). Tested on Debian 13; Ubuntu 24.04 or
  newer and other distributions with glibc 2.39 or newer should work. Sound needs PortAudio
  (`libportaudio2`), which the .deb installs.
- **Android** tablets and phones (alpha): the same editor, player, practice, tuner and library on a
  touch screen. See [Euterpes on Android](docs/android.md).

See [Getting started](docs/getting-started.md).

## Try from source

Requires Python 3.12 or later. From the repository root:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

On Linux, the MIDI library is compiled during the install and sound uses the system's PortAudio:

```bash
sudo apt install libasound2-dev libportaudio2   # Debian and Ubuntu
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m euterpes
```

LilyPond is optional. Playback needs a sound device. To read scans from the source code, run `python tools/fetch_engines.py` once (the packages come with it).

## Development

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

Read [architecture](docs/architecture.md), [development](docs/development.md), the [decision records](docs/adr/), [CONTRIBUTING.md](CONTRIBUTING.md) and the [roadmap](ROADMAP.md). The code and tests define what works.

## Licence

Euterpes is released into the public domain under the [Unlicense](LICENSE). Third-party components and their licences are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

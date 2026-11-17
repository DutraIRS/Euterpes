# Getting started

Euterpes is early-stage desktop software. It currently runs from a Python environment; there is no stable public installer. Save work frequently and keep a backup of score files.

## Requirements

- Windows 10 or later, 64-bit.
- Python 3.12 or later.
- An audio output device for playback.
- LilyPond 2.24 or later is optional and required only for LilyPond engraving/preview. Treat score files from untrusted sources cautiously: LilyPond files can contain executable Scheme expressions.

## Run from source

From a checkout of the repository, create an environment and install the declared requirements:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

To run the test suite instead, use `.venv\Scripts\python -m pytest`. Developer lint, formatting and type-check commands are in [development setup](development.md).

## Open and edit a score

Open a `.ly` file with the application's Open command, or begin with the bundled welcome score. The text editor is authoritative: the score view is parsed from that text. Edit the source; unsupported LilyPond constructs may not appear correctly in the live view. See [Score text](score-text.md).

Use the transport bar to play, pause and move through the score. Use the metronome controls to set or tap a tempo. The audio backend depends on the system's available audio device; if playback is silent, check the selected Windows output device and application volume first.

## Update checks

About four seconds after startup, Euterpes makes one HTTPS request to `https://dutrairs.github.io/Euterpes/version.json` to check for a newer release. The request identifies the app version in its user-agent; it does not send score contents, preferences or personal identifiers. Network failures are silent. If a newer version is available, a small notice appears at most once for that version. **Download** opens the releases page; **Close** dismisses the notice. Turn startup checks off or on in **Tools → Check for updates at startup**.

## Current limitations

Euterpes is pre-alpha. Compatibility is limited to the documented parser subset. OCR/OMR conversion, full LilyPond-language editing, microphone pitch recognition and a guided practice mode are roadmap work, not promises of this build. The live score view is not a replacement for LilyPond's publication-quality engraving.

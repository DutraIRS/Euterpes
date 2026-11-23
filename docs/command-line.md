# Command line

`euterpes-cli` does without a window what the program does with one. It is installed next to
`Euterpes.exe` (and as `euterpes-cli` with `pip install`), and is meant for scripts and
batch work: checking a folder of scores, converting a pile of MusicXML files, or rendering
a library's audio.

```
euterpes-cli check piece.ly                      # problems; exit code 1 if there are any
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MIDI, LaTeX or a scan, to LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .svg .mid .wav .mp3 .musicxml or .ly
euterpes-cli render piece.ly -o piece.mp3        # the sound (.wav or .mp3); add --soundfont your.sf2 for your own
euterpes-cli --json check *.ly                   # answers in JSON, for scripts
```

## Commands

- **check** reads each score and lists what it could not understand, with line and column.
  Things the reader keeps but does not draw are not problems. A command it does not know is a
  warning, unless the file `\include`s another that could define it.
- **convert** imports a file of another kind and writes LilyPond text, to `-o` or to standard
  output. `--piece N` chooses one fragment of a LaTeX file that holds several. Scans (PDF,
  PNG, JPG, TIFF) need [Audiveris](https://audiveris.github.io/audiveris/) installed.
- **export** writes a picture, MIDI, audio, MusicXML (`.musicxml` or `.xml`) or a copy of the
  text, by the suffix of `-o`.
  Pictures are painted by the program's own engraver; with `--engraver lilypond` a `.pdf`,
  `.png` or `.svg` is set by [LilyPond](lilypond.md) instead (give `--lilypond PATH` when it
  is not on the PATH). A picture of several pages is written as `name-1`, `name-2`, and so on.
- **render** writes the performance as a 16-bit WAV file, or as a mono 192 kbit/s MP3 at
  44.1 kHz when `-o` ends in `.mp3`. MP3 needs the `lameenc` encoder, which ships with the
  program; if it is missing the command says so and exits with 1. `--soundfont FILE.sf2`
  plays it with your own [soundfont](soundfonts.md) (`--preset BANK:PROGRAM`, default the
  first); an unusable file is reported and exits with 1.

`--version` prints the version and exits. `--json` goes before the command. Every command answers with an object such as
`{"ok": true, "written": "piece.pdf"}`, or `{"ok": false, "error": "..."}`; `check` answers
with the problems of each file.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | All went well. |
| 1 | A score has problems, a file is missing, or a file could not be made. |
| 2 | The arguments were wrong. |

Nothing is sent anywhere: the command line reads and writes only the files you name.

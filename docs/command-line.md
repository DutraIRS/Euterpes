# Command line

`euterpes-cli` does without a window what the program does with one. It is installed next to
`Euterpes.exe` (and as `euterpes-cli` with `pip install`), and is meant for scripts and
batch work: checking a folder of scores, converting a pile of MusicXML files, or rendering
a library's audio.

```
euterpes-cli check piece.ly                      # problems; exit code 1 if there are any
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MIDI, LaTeX or a scan, to LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .svg .mid .wav or .ly
euterpes-cli render piece.ly -o piece.wav        # the sound, from the built-in synthesiser
euterpes-cli --json check *.ly                   # answers in JSON, for scripts
```

## Commands

- **check** reads each score and lists what it could not understand, with line and column.
  Things the reader keeps but does not draw are not problems.
- **convert** imports a file of another kind and writes LilyPond text, to `-o` or to standard
  output. `--piece N` chooses one fragment of a LaTeX file that holds several. Scans (PDF,
  PNG, JPG, TIFF) need [Audiveris](https://audiveris.github.io/audiveris/) installed.
- **export** writes a picture, MIDI, audio or a copy of the text, by the suffix of `-o`.
  Pictures are painted by the program's own engraver.
- **render** writes the performance as a 16-bit WAV file.

`--json` goes before the command. Every command answers with an object such as
`{"ok": true, "written": "piece.pdf"}`, or `{"ok": false, "error": "..."}`; `check` answers
with the problems of each file.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | All went well. |
| 1 | A score has problems, a file is missing, or a file could not be made. |
| 2 | The arguments were wrong. |

Nothing is sent anywhere: the command line reads and writes only the files you name.

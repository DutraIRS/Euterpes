# Frequently asked questions

### Is Euterpes free?

Yes. It is free and open source, released into the public domain under [the Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). You can support it with **Donate** (Ko-fi) in the program or on the [website](https://dutrairs.github.io/Euterpes/).

### Is it ready for everyday use?

It is pre-alpha software. It works, and its tests are thorough, but there is no stable release yet. Keep a copy of scores you care about.

### Does it need the internet?

No. Everything works offline. The only request it makes of its own is a small update check at start-up, which you can turn off. See [Privacy](privacy.md).

### Does it support every LilyPond file?

No. Euterpes reads the common part of LilyPond. Anything else is kept in the text, never deleted, and shown as a problem. See [Score text](score-text.md).

### Do I need LilyPond installed?

No. Euterpes draws, plays, exports and edits scores without it. LilyPond is optional, for print-quality PDF, PNG and SVG and a print preview. See [LilyPond engraving](lilypond.md).

### Why is playback silent?

Check that Windows has an active output device, that Euterpes is not muted in the volume mixer, and that the **speaker** switch in the bottom bar is not on mute (**Ctrl+Shift+K** toggles it).

### The score does not follow my typing

It follows a moment after you stop typing. If a line is underlined, there is a problem in the text; rest the mouse on it.

### Can I import a scan, a MIDI file or MusicXML?

Yes: *File ▸ Import…*. MusicXML, MIDI and LaTeX are read directly. Scans (PDF, PNG, JPG, TIFF) are read by [Audiveris](https://audiveris.github.io/audiveris/), which comes with Euterpes; this is experimental, so check the result against the page. See [Import and export](import-export.md).

### Can I play a piece in and get the score?

Yes, with a MIDI keyboard, the on-screen keys or a microphone: *File ▸ Record from keyboard or microphone…*. See [Recording into notation](recording.md).

### Can I practice with a microphone or a MIDI keyboard?

Yes. On the Practice page choose *You play on* a MIDI keyboard or the microphone (one voice at a time). If notes you play on time count as late, measure the input delay. See [Practicing](practice.md).

### Can I use my own instrument sounds?

Yes: *Options ▸ Sound* adds a SoundFont 2 (`.sf2`) file. See [Playback and metronome](playback.md#your-own-soundfont).

### Is my microphone recorded?

No. The microphone opens only while the tuner, practice or recording listens. The sound is analysed as it arrives and never stored or sent. See [Privacy](privacy.md#the-microphone).

### Does Euterpes check for updates?

Yes, once at start-up: one request for a small file on the project's website, with nothing about you or your scores. A newer version produces a notice, once. Turn the check off with *Help ▸ Check for updates at startup*.

### How do I uninstall it, and what happens to my files?

Use *Settings ▸ Apps*. The uninstaller asks whether to delete your library and all of Euterpes' data; the default is to keep them. Scores you saved elsewhere are always kept. See [Getting started](getting-started.md#uninstalling).

### Which languages does it speak?

The program's interface is in English and Brazilian Portuguese; it follows your system's language, and *Options* chooses another. This documentation is also available in Arabic, German, Spanish, French, Italian, Japanese, Korean, Brazilian Portuguese, Russian and Simplified Chinese (some pages fall back to English).

### Where can I report a defect?

*Help ▸ Report a problem…* opens the form on the [GitHub issue tracker](https://github.com/DutraIRS/Euterpes/issues), and *Help ▸ Open the log folder* shows the program's log, kept on your computer only. If an error window appears, **Report on GitHub…** copies a report to paste into the issue. Include the steps to reproduce and, when you can share it, a small score.

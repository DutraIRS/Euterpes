# Frequently asked questions

### Is Euterpes free?

Yes. It is free and open source, released into the public domain under [the Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). You can support it with **Donate** (Ko-fi) in the program or on the [website](https://dutrairs.github.io/Euterpes/).

### Is it ready for everyday use?

Yes. Euterpes has been stable since 1.0, and its tests are thorough. The Android app is still an alpha. Keep a copy of scores you care about.

### Does it run on Android?

Yes, as an alpha, on tablets and phones: the same editor, playback (in a soundfont too), practice, recording into notation, importing and scanning a page with the camera, tuner, metronome and library, laid out for touch. Scan needs the reading models, which come with the app from Google Play. The rhythm game and sight-reading are in the app too, as tabs of its Practice page; dictation is on the desktop only. See [Euterpes on Android](android.md), which also tells how to build the app.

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

Yes: *File ▸ Import…*, or drop the file on the window. MusicXML, MEI, ABC, MIDI and LaTeX are read directly. Scans and pictures (PDF, PNG, JPG, TIFF, SVG) are read by [homr](https://github.com/liebharc/homr), which comes with Euterpes, and a recording of one voice (WAV, MP3, FLAC, Ogg) is written down by ear. Both are experimental, so check the result. On Android, Import reads the same files, except that a scanned page must be a PNG or JPEG picture, and *Scan* photographs one with the camera. See [Import and export](import-export.md).

### Can I play a piece in and get the score?

Yes, with a MIDI keyboard, the on-screen keys or a microphone: *File ▸ Record from keyboard or microphone…*, or **Record** in the ribbon. On Android, **Record** is on the Write page (in the ⋮ menu on a phone). See [Recording into notation](recording.md).

### Can I practice with a microphone or a MIDI keyboard?

Yes. On the Practice page choose a MIDI keyboard or the microphone under *Input* (one voice at a time). If notes you play on time count as late, measure the input delay. See [Practicing](practice.md).

### Can I use my own instrument sounds?

Yes: *Options ▸ Sound* downloads one of the free soundfonts it lists, or adds any SoundFont 2 (`.sf2`) file you have, on the desktop and on Android. See [Your own soundfonts](soundfonts.md).

### Is my microphone recorded?

Not unless you ask. The microphone opens only while the tuner, practice or recording listens. The sound is analyzed as it arrives and never sent. It is kept in one case only: you tick **Record this run** on the Practice page and play with the microphone; the recording then stays on your computer until you delete it. See [Privacy](privacy.md#the-microphone).

### Does Euterpes check for updates?

Yes, once at start-up: one request for a small file on the project's website, with nothing about you or your scores. A newer version produces a notice, once. Turn the check off with *Help ▸ Check for updates at startup*.

### How do I uninstall it, and what happens to my files?

Use *Settings ▸ Apps*. The uninstaller asks whether to delete your library and all of Euterpes' data; the default is to keep them. Scores you saved elsewhere are always kept. See [Getting started](getting-started.md#uninstalling).

### Which languages does it speak?

The program and its documentation are available in Arabic, German, English, Spanish, French, Italian, Japanese, Korean, Brazilian Portuguese, Russian and Simplified Chinese. The program follows the system language, and *Options* lets you choose another.

### Can I make the program larger, or keep it still?

Yes, on the desktop: *Options ▸ Accessibility* sets the **Size of the program** (100 % to 200 %, from the next start). **Calm motion** stops the throbbing, bursts and other movement, and **Verdict colours** can leave red and green out of practice. See [Options](options.md#accessibility).

### Where can I report a defect?

*Help ▸ Report a problem…* opens the form on the [GitHub issue tracker](https://github.com/DutraIRS/Euterpes/issues), and *Help ▸ Open the log folder* shows the program's log, kept on your computer only. If an error window appears, **Report on GitHub…** copies a report to paste into the issue. Include the steps to reproduce and, when you can share it, a small score.

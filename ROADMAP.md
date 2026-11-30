# Roadmap

> **Build command** (Windows PowerShell, from the repo root; the releases are built with it):
>
> ```powershell
> powershell -ExecutionPolicy Bypass -File packaging\build.ps1
> ```
>
> Runs pytest first, builds the PyInstaller folder and proves it (`--self-test` and a CLI check),
> then makes the portable zip and the Inno Setup installer: `dist\Euterpes-Portable.zip`,
> `dist\Euterpes-<version>-setup.exe`, `dist\SHA256SUMS.txt`. Flags: `-SkipInstaller`, `-SkipZip`.
> The installer's soundfont page is driven by `packaging\test_installer.ps1` (needs Inno Setup 6
> at `%LOCALAPPDATA%\Programs\Inno Setup 6`).

python tools/i18n.py extract # updates messages.json


we have drowned in slop documentation which is very startup ceo-sounding and useless. down to earth now. no more bull
shit, no more slop, no more running after our tails. fix the issues in C:\Users\quiia\Desktop\coordination\reports\eute
rpes-clean-code.md. then lets finish v1.0.0 features

- ~~the tutorial quest of moving a note above or below fails because the user is in view mode and cannot move in this mode.~~
- do we have good heuristics to suggest the user what to practice next in the practice page left panel?
- ~~there's no way to remove rehearsal marks and emojis? re-applying them on the same note should delete, like already is with other marks~~
- ~~"Repeat the selected bars" and "Repeat with two endings" dont seem to work at all~~
- ~~score -> Key seems to be selection first, we need to correct. also drag and drop~~
- ~~"Show next problem in text" should maybe show a dialog explaining what the problem is (or add lilypond comments next to the problem, whatever is easiest)~~
- ~~accidentals treat chords as one note, i should be able to say that only one note in the chord is sharp (apparently it only modifies the lowest note)~~
- ~~![alt text](image.png) chopin's nocturne is full of collisions. why are we incapable of preventing this?~~
- do we have all the cannonical marks, tools, accidents, annotations etc of music notation? do they all work, both writing them and in the playback? i think we dont have and octave (ottava 8va/8vb) tool and bow up/bow down annotations for example. let's not worry about super weird stuff like microtonality signs, but let's have all the common stuff.
  - done: ottava, bow marks, dashed hairpins, arpeggio; playback of hairpins, accents, ornaments. Left: tremolo, glissando, caesura, fingering, hearing fermatas.
- try to import C:/Users/quiia/Downloads/bach-orchestral-suite-no-2-badinerie.pdf. non-existent tenuto marks appear, there's no title, author, corpus number (lets add this option to titles), the fermatas and trilss get lost, we dont have the dashed (de)crescendos (lets make), for some reason we presumed the piece is for voice ("voice", not baritone, not soprano, "voice"). we got wrong some grace notes. check the other library's pdf and what we made of them

## 1. Codebase Remediation & UI Terminology

* **Static Analysis & Clean-Code Audit:** Resolve all defects, code smells, and architectural violations documented in `C:\Users\quiia\Desktop\coordination\reports\euterpes-clean-code.md`.
* ~~**Sound Source Nomenclature ("Built-in sound" vs. "Pure tone"):** Audit the audio synthesis backend for both options. If they share the same synthesis implementation, consolidate them into a single option; if they differ (e.g., sampled/wavetable synthesis versus a raw sine-wave oscillator), rename and document them so the distinction is self-explanatory in the UI.~~

## 2. Feature Implementation & Interaction Refinements

* **Freehand Annotations & Arbitrary Text/LaTeX Blocks:**
* *Phase 1 (Block Reservation):* Implement freehand scribble overlays and reserve fixed layout blocks on the score page for arbitrary plain-text or LaTeX-formatted paragraphs.
* *Phase 2 (Relative Positioning):* Allow text/LaTeX blocks to be anchored and positioned arbitrarily relative to individual staves and systems (above, below, or interleaved between systems).


* ~~**Bar Manipulation Tools (`This staff` / `All staves`):** Complete the implementation of the bar-level editing tools beyond single-measure selection. Provide intuitive, discoverable workflows for inserting, deleting, duplicating, and reordering measures on either an isolated staff or across all staves simultaneously.~~
  - on the library scores 210 of 240 edits work and 30 are refused, none wrong. Refused: Debussy (`\parallelMusic`), one staff of Rachmaninoff, moves into a bar of another length.
* **Lyrics, Chords, and Armed-Tool Cursor Feedback:**
* ~~Shift lyrics and chord symbols from a selection-first workflow to a tool-armed workflow: clicking **Lyrics** or **Chord** arms the tool and changes the score cursor to an I-beam (`IBeamCursor`), after which clicking any note opens the inline entry field at that note.~~
* ~~Support dragging and dropping the **Lyrics** or **Chord** ribbon buttons directly onto a target note.~~
* ~~Fix `Palette.miniature` so that arming the **Emoji** or **Text** mark tools displays the corresponding cursor-follower ghost preview alongside the pointer.~~


* ~~**Instruments Management UX:** Streamline the Instruments dialog and ribbon controls so users can add new staves, bind an unassigned staff to an instrument, and reassign an existing staff's instrument (updating clef, transposition, and playback patch) in minimal steps.~~

## 3. Repertoire & Library Verification

* ~~**Library Management:** Verify all library workflows end-to-end, including custom directory initialization, piece indexing, search/filtering, importing external files into the library, and opening library items as unsaved working copies.~~
* **Existing Library Engraving Audit:** Inspect all seeded and imported library scores against their reference PDFs to identify and fix glyph collisions, layout overlaps, and unparsed musical markings.
* **Multi-Instrument Showcase Repertoire:** Add and verify two multi-staff orchestral/concertante scores to demonstrate multi-instrument layout, transposition, and playback:
* Sergei Rachmaninoff — *Piano Concerto No. 2 in C minor, Op. 18* (at least Movement I).
* Ludwig van Beethoven — *Symphony No. 5 in C minor, Op. 67* (Movement I opening / full multi-staff exposition).



## 4. I/O Round-Trips, Audio Stability & Performance

* **Format Import, Export & Round-Trip Verification:**
* Verify bidirectional import and export across all supported symbolic, graphical, and audio formats: LilyPond (`.ly`/`.ily`), MusicXML, MIDI, PDF, PNG, JPG, WAV, and MP3 (and evaluate whether additional formats such as SVG import, MEI, ABC, or lossless FLAC/OGG should be supported).
* Confirm that exporting to formats incapable of representing specific score features (e.g., MIDI, audio, or raster images) triggers explicit, accurate loss-of-information warnings.
* Validate round-trip fidelity (export followed by re-import) across each supported format category (symbolic notation, OMR image/PDF scanning, and audio-to-score transcription).


* **Microphone Pitch Detection:** Verify real-time pitch tracking accuracy, latency, and mute/device state handling in both the **Tuner** and **Practice** modes.
* **Core Writing, Composition & Real-Time Playback:**
* Verify continuous editing, LilyPond re-parsing, and multi-staff playback stability.
* Eliminate audio dropouts, crackling, or tempo drift under high CPU load—evaluating pre-rendered PCM audio buffering against real-time synthesis during playback.


* **Resource & Performance Profiling:** Profile the application for memory leaks, unclosed file/audio device handles, redundant UI repaints, and unnecessary background CPU/RAM consumption.

## 5. Documentation, Pedagogical Media & Release Specification

* **Localization & Documentation Suite:**
* Complete all `i18n` string extractions and locale translations.
* Finalize the project website, end-user manual, and interactive in-app tutorials.
* Publish contributor and fork guides containing UML diagrams (component, class, and sequence diagrams) and module-level technical reports explaining the architecture (`core`, `adapters`, `services`, `dsp`, `ui`) for third-party developers.


* **Pedagogical Walkthrough Videos:** Produce Manim-animated tutorial videos narrated with an upbeat Hugging Face text-to-speech voice, using UI highlights, callouts, and zoom-ins to demonstrate core features and workflows for non-technical users.
* **Exhaustive Feature Specification (`FEATURE_FREEZE.md`):** Author a comprehensive, strictly factual `FEATURE_FREEZE.md` documenting every feature, UI control, state transition, keyboard shortcut, interaction path, and expected behavior across the entire application.

if we have this and you dont break anything, we have v1.0.0. we'll then port to linux, polish a few more things, make it prettier and have a solid release. next step is android. enough philosophy, enough trash docs, enough pretty talk. JUST FUCKING DO IT.

- ~~bar tools: ⊕ on barlines, drag a bar~~
- move tool: time and pitch in one drag, move a block, shift = one axis
- pedal and trill line as first/last-note tools
- second voice on a staff; solo a part
- ~~a sound for each instrument (midiInstrument)~~
- musicxml: export 8va and trill lines; chopin bar 37 slur
- double-click a chord symbol to edit it
- colour notes an instrument can't play
- check 150 % scaling; retake screenshots

## After v1.0.0: linux
- prove flatpak and snap; check XFCE, GNOME and KDE (PLATFORM_CHECKS.md)

## Then: android
- shared numpy sound engine, soundfonts, practice, file import, touch read/edit

## Later
- metronome mini-game; method-book exercises chosen in the installer
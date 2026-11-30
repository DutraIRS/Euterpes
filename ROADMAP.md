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

we have drowned in slop documentation which is very startup ceo-sounding and useless. down to earth now. no more bullshit, no more slop, no more running after our tails.

- do we have good heuristics to suggest the user what to practice next in the practice page left panel?

- do we have all the cannonical marks, tools, accidents, annotations etc of music notation? do they all work, both writing them and in the playback? i think we dont have and octave (ottava 8va/8vb) tool and bow up/bow down annotations for example. let's not worry about super weird stuff like microtonality signs, but let's have all the common stuff.
  - done: ottava, bow marks, dashed hairpins, arpeggio, tremolo, glissando, caesura, fingering; tools for triplets, grace notes, double and final bar lines, tenor clef; playback of hairpins, accents, ornaments, fermatas, breaths.
  - left: 4/4 and 2/2 can be shown as C and ¢ or as numbers, both offered.
  - left: hearing rit./rall. (slows to about 75%) and accel. (speeds up to about 125%); they are only words now. Proposed, not yet agreed: gradual from the word to "a tempo", a tempo mark or the end (about two bars if none is near), the new speed held until then; practice follows it too.
  - left: a tremolo between two notes (`\repeat tremolo`) drawn as one, with a tool; it plays correctly but is shown written out.
  - not wanted: a tie button (legato replaced it).

- try to import C:/Users/quiia/Downloads/bach-orchestral-suite-no-2-badinerie.pdf. non-existent tenuto marks appear, there's no title, author, corpus number (lets add this option to titles), the fermatas and trilss get lost, we dont have the dashed (de)crescendos (lets make), for some reason we presumed the piece is for voice ("voice", not baritone, not soprano, "voice"). we got wrong some grace notes. check the other library's pdf and what we made of them

* **Freehand Annotations & Arbitrary Text/LaTeX Blocks:**
* *Phase 1 (Block Reservation):* Implement freehand scribble overlays and reserve fixed layout blocks on the score page for arbitrary plain-text or LaTeX-formatted paragraphs.
* *Phase 2 (Relative Positioning):* Allow text/LaTeX blocks to be anchored and positioned arbitrarily relative to individual staves and systems (above, below, or interleaved between systems).

* **Existing Library Engraving Audit:** Inspect all seeded and imported library scores against their reference PDFs to identify and fix glyph collisions, layout overlaps, and unparsed musical markings.

* **Multi-Instrument Showcase Repertoire:** Add and verify two multi-staff orchestral/concertante scores to demonstrate multi-instrument layout, transposition, and playback:
* Sergei Rachmaninoff — *Piano Concerto No. 2 in C minor, Op. 18* (at least Movement I).
* Ludwig van Beethoven — *Symphony No. 5 in C minor, Op. 67* (Movement I opening / full multi-staff exposition).
(i put in \scratch extremely short extracts of the above. the program takes forever and comes out full of errors. maybe lets have the option to move the import to the background, charging bar in the lower bar, to the right. can we multi-thread the ocr? any way of doing it faster and with higher accuracy? work in this until we can import the three pdfs quickly and without any errors)

* **Format Import, Export & Round-Trip Verification:**
* Verify bidirectional import and export across all supported symbolic, graphical, and audio formats: LilyPond (`.ly`/`.ily`), MusicXML, MIDI, PDF, PNG, JPG, WAV, and MP3 (and evaluate whether additional formats such as SVG import, MEI, ABC, or lossless FLAC/OGG should be supported).
* Confirm that exporting to formats incapable of representing specific score features (e.g., MIDI, audio, or raster images) triggers explicit, accurate loss-of-information warnings.
* Validate round-trip fidelity (export followed by re-import) across each supported format category (symbolic notation, OMR image/PDF scanning, and audio-to-score transcription).

* **Microphone Pitch Detection:** Verify real-time pitch tracking accuracy, latency, and mute/device state handling in both the **Tuner** and **Practice** modes.

* **Core Writing, Composition & Real-Time Playback:**
* Verify continuous editing, LilyPond re-parsing, and multi-staff playback stability.
* Eliminate audio dropouts, crackling, or tempo drift under high CPU load—evaluating pre-rendered PCM audio buffering against real-time synthesis during playback.

* **Resource & Performance Profiling:** Profile the application for memory leaks, unclosed file/audio device handles, redundant UI repaints, and unnecessary background CPU/RAM consumption.

* **Localization & Documentation Suite:**
* Complete all `i18n` string extractions and locale translations.
* Finalize the project website, end-user manual, and interactive in-app tutorials.
* Publish contributor and fork guides containing UML diagrams (component, class, and sequence diagrams) and module-level technical reports explaining the architecture (`core`, `adapters`, `services`, `dsp`, `ui`) for third-party developers.

* **Exhaustive Feature Specification (`FEATURE_FREEZE.md`):** Author a comprehensive, strictly factual `FEATURE_FREEZE.md` documenting every feature, UI control, state transition, keyboard shortcut, interaction path, and expected behavior across the entire application.

- move tool: time and pitch in one drag, move a block, shift = one axis
- pedal and trill line as first/last-note tools
- second voice on a staff; solo a part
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

* **Pedagogical Walkthrough Videos:** Produce Manim-animated tutorial videos narrated with an upbeat Hugging Face text-to-speech voice, using UI highlights, callouts, and zoom-ins to demonstrate core features and workflows for non-technical users.
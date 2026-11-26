# Decisions

One entry per question that needs a choice before it can be built. Each has the question, the options, a
recommendation and a status. When one is decided, it becomes a decision record in
[docs/adr/](docs/adr/) or an item in [ROADMAP.md](ROADMAP.md), and its entry is deleted here. The old list
is in [docs/archive/](docs/archive/discussion_topics-2026-11-26.md).

## Decided (2026-11-26)

- **Who it is for:** a music student who imports, annotates and practises. (In ROADMAP and CLAUDE.md.)
- **Android reuses the core; backbone features are platform independent** → [ADR 11](docs/adr/011-one-core-every-platform.md).
- **Parked by the user, not urgent:** what "1.0 for Windows" means and when to freeze features; merging `desktop-feats` into `main` and tagging a first release. Until then nothing is tagged and `PLATFORM_CHECKS.md` should stop naming a `linux-port` branch that does not exist.

## Proposed, waiting for sign-off

| ADR | Question | Recommendation | To accept |
|---|---|---|---|
| [8](docs/adr/008-render-first-playback.md) | Render score playback first, with a content-addressed cache? | Yes, if the spike shows ≥ 2× real time | Run S1 and write the numbers in |
| [9](docs/adr/009-three-modes.md) | Play / Annotate / Edit instead of Select / Write? | Yes | Your yes, then a prototype on a real import |
| [10](docs/adr/010-extending-the-score-text.md) | Native LilyPond first; header fields and a self-contained no-op block for the rest; sidecar for library data? | Yes | Test the two LilyPond claims on real LilyPond |

## Open

1. **Which instruments does the student play?** Decides the Practice listening path. A keyboard with MIDI
   is exact; a piano heard by microphone needs polyphonic listening (B10, hard); a violin or voice needs
   one-voice listening, which exists. *Recommendation:* name the first two; test Practice on those.
2. **How does a student on a phone import a PDF or photo?** Audiveris needs Java, which Android lacks.
   (a) scan on the desktop and open the result on the phone; (b) an on-device engine (homr or oemer through
   ONNX Runtime); (c) MusicXML and MIDI only on the phone. *Recommendation:* **(c) first, (a) as the
   documented path**, (b) only after a spike.
3. **Soundfont downloads on a phone** (Light 6 MB, Standard 32 MB, Best 216 MB), and **how the alpha
   reaches people.** *Recommendation:* offer all three, default Standard, Best with its size and a Wi-Fi
   note; send a sideloaded APK to 3 to 5 students rather than wait for a store.
4. **Is recording→notation (D3, D5, D7, B10, B12) core?** *Recommendation:* label it Experimental; the bar is
   "never crashes, says what it could not do".
5. **Languages.** The docs claim ten and the app is English only (945 strings). *Recommendation:* English
   and Brazilian Portuguese first (PLAN D6); machine translations into eight more, unread by a native
   speaker, will ship wrong strings.
6. **First-run setup.** *Recommendation:* the first step of the existing quest card, three choices (note
   names, theme, language), skippable, never a pop-up.
7. **Engraving fidelity.** "Replicate this two-page score with all features" never ends. *Recommendation:*
   a golden list of 5 to 8 pieces and features (tuplets, cross-staff, dynamics between staves, pedal,
   lyrics); done means those draw with no overlap.
8. **Delight features** (effects, fireworks, bouncing emoji, the mini-game) are about a seventh of the old
   roadmap. *Recommendation:* freeze them until verified.
9. **Release channels.** *Recommendation:* Windows installer, portable zip and the Store; Linux `.deb` and
   AppImage; Flatpak and Snap after the first release.
10. **iOS: a goal or dropped?** No plan exists, and "every platform" in ADR 6 makes each decision heavier.
    *Recommendation:* remove it from the stated requirements until someone owns it.
11. **Composition scope:** A20 chords, K2 to K4, K6, A12. *Recommendation:* K4 is cheap and teaches; A20 only
    if the students are singers or guitarists; the rest later.
12. **Branch hygiene** (parked above, but one fact stays): `desktop-feats` is 73 commits ahead of `main` and
    `android-port` 17; the longer they are apart, the costlier the merge.

# Decisions

One entry per question that needs a choice before it can be built: the question, the options, a recommendation and a
status. When one is decided it becomes a decision record in [docs/adr/](docs/adr/) or a task in
[ROADMAP.md](ROADMAP.md), and its entry is deleted here.

## Decided

- **Who it is for:** a music student who imports, annotates and practises (2026-11-26).
- **Read and Edit, stamping, overwrite and insert, bars** → [ADR 9](docs/adr/009-three-modes.md), accepted 2026-11-26.
  Defaults chosen where you did not say, cheap to change: a note too long for its bar is **refused** in v1; **Insert inserts
  time in every staff**.
- **One core, every platform** → [ADR 11](docs/adr/011-one-core-every-platform.md): Android reuses the shared code; decide in
  core, draw in the interface.
- **Branches:** `desktop-feats` and `android-port` were merged into `main` and deleted **locally** on 2026-11-26.
- **Parked by you:** what "1.0" means and when to freeze; the first release and tag (ROADMAP QA6).

## Proposed, evidence in, waiting for your yes

| ADR | Question | Evidence | To accept |
|---|---|---|---|
| [8](docs/adr/008-render-first-playback.md) | Render score playback first, with a content-addressed cache? | Desktop gate **passed**: the slowest case renders 9.7× faster than it plays | PL1 for weak laptops and real phones |
| [10](docs/adr/010-extending-the-score-text.md) | Native LilyPond first; header fields and a self-contained no-op block for the rest; sidecar for library data? | Tested on LilyPond 2.24.4 and 2.26.0: no warnings; without the block, 10 errors | Your yes; then SC1 |
| *(no ADR yet)* | **OCR: build our own, or choose a ready one?** Own OCR is a research project. Audiveris (AGPL, needs Java) cannot be bundled or run on Android; homr is AGPL-3.0 by two listings; oemer's licence is unconfirmed | Nothing run yet | **IM1**, then one portable engine behind `OmrEngine`, Audiveris kept as an optional extra |

## Open

1. **Which instruments do the students play?** It decides Practice listening. A MIDI keyboard is exact; a piano heard by
   microphone needs polyphonic listening (hard); a violin or voice needs one-voice listening, which exists.
   *Recommendation:* name the first two; PR1 tests those.
2. *(Answered: OMR is the open row above. Android reads files from storage directly; the question was never file access, it
   was which program turns a picture into notes.)*
3. **Soundfont downloads on a phone** (Light 6 MB, Standard 32 MB, Best 216 MB). *Recommendation:* offer all three, default
   Standard, Best with its size and a Wi-Fi note, but PL1's memory numbers may remove Best on weak phones.
4. **Is recording→notation core?** *Recommendation:* label it Experimental; the bar is "never crashes, says what it could not do".
5. **Languages.** The docs claim ten and the app is English only (945 strings). *Recommendation:* English and Brazilian
   Portuguese first; eight more machine translations without a native reader will ship wrong strings.
6. **First-run setup.** *Recommendation:* the first step of the existing quest card, three choices (note names, theme,
   language), skippable, never a pop-up.
7. **The golden list for engraving:** 5 to 8 pieces and features (tuplets, cross-staff, dynamics between staves, pedal, lyrics)
   where "done" means no overlap. "Replicate this two-page score with all features" never ends. *Needed for EN3.*
8. **Delight features** (effects, fireworks, bouncing emoji, the mini-game) are about a seventh of the old roadmap.
   *Recommendation:* freeze them until verified.
9. **Release channels.** *Recommendation:* Windows installer, portable zip and the Store; Linux `.deb` and AppImage; Flatpak
   and Snap after the first release.
10. **iOS: a goal or dropped?** *Recommendation:* remove it from the stated requirements until someone owns it.
11. **Composition scope:** *Recommendation:* CO3 (out of range) is cheap and teaches; chord *symbols* are in (ED8); the rest later.
12. **Remote branches.** `main` is 93 commits ahead of `origin`, and `origin` still has `android-port` and two Dependabot
    branches. Pushing `main` publishes the work; deleting the Dependabot branches closes their two open pull requests.
    *Needs your word:* push `main` and delete the three remote branches, or leave the remote as it is.

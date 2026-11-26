# Euterpes behaviour spec (draft 1)

**What this is.** The intended behaviour of each page, section and control: the reference that future changes must not break, and the script
for manual checks. **What it is not (yet):** verified against the program. It is built from the docs, the roadmap and your own notes; **the app
was not run and no screenshots were reviewed.** Each contract says *intended*; where your notes say it is currently wrong, a **Known** line says so.
Open decisions are in `DECISIONS.md`; ADR references are in `docs/adr/`. Names were taken from `nav_rail.py`, `main_window.py` and `docs/options.md`; ribbon tab and
group names beyond Marks, View and Score were not enumerated and are marked `(enumerate)`.

## 0. The "old music teacher" test

A page passes only if all hold:
1. **One obvious way** to do the page's main job; the others are discoverable, not required.
2. **Plain words.** Music language on the main surface; "LilyPond", "SF2", "MIDI" only behind a visible *Advanced* or *Details*.
3. **State is always visible:** what is selected, which mode, what is playing, whether the mic/speaker is muted.
4. **Nothing destructive without Undo** (or a clear confirmation if Undo is impossible).
5. **Every control has a visible label or a tooltip of ≤ 6 words.** Icon-only buttons are not enough for primary actions.
6. **Mouse and keyboard reach the same things.** Targets ≥ 32 px; works at 100 % and 150 % scale; colour is never the only signal.
7. **Failure is explained in one sentence with a next step** (no stack traces, no silent no-ops).

## 1. Frame (every page)

**Title bar and menus:** File · Edit · View (with Theme of the program / of the score) · Playback · Help. On Windows the menus sit centred in the title row.

**Rail:** Write · Practice · Tuner · Metronome · Library, then Donate and Options at the foot.
- Exactly one page is active and highlighted. Switching never loses unsaved text, never changes scroll, zoom or selection of the page you left, and returns you to them.
- The metronome is **independent of the page**: it stops only on the end of a practice run, on the Tuner starting, or on Stop (G27).
- Every button has its tooltip; labels widen all buttons equally so none is cut off (any language).

**Bottom bar (transport):** play/stop, tempo %, count-in menu (*Off, 1 bar, 2 bars*), the resting pendulum, the sound drop-up, speaker mute, microphone mute.
- Speaker mute silences *the whole program* including the metronome; the speaker icon lights while the program is making sound; the idle mic icon is as bright as the speaker's (G25).
- Tempo % follows only while a piece plays. The box accepts Enter; the wheel never changes it by accident (number boxes ignore the wheel unless focused deliberately).
- The sound drop-up *changes the score* when one instrument is present (writes `midiInstrument`; one Undo), and offers *All staves as…* / *Voicing options…* with several [ROADMAP PL4].
- **Known:** playback lags at 140 % with the best soundfont [ROADMAP PL1/PL3].

**Quest card (intro):** quiet, lower right, never a modal; can be dismissed and reopened from Help. **First launch only** may it invite the 3-choice setup [DECISIONS 6].

**Dialogs:** a save question appears only when there are unsaved changes, with *Save · Don't save · Cancel* in that order, and the default is the safe one (Cancel). Error dialogs say what happened, what was kept, and what to try.

## 2. Write

**Job:** write and edit a score by text or by clicking, and hear it.
**Layout:** text editor | score (resizable sash; fold tab near the sash's foot) with the ribbon above and Undo/Redo above the ribbon (G20).

### 2.1 Ribbon
Tabs include **Score** (Instruments group: *Instruments…*, *Add instrument*, *Check ranges…*, *Extract part*), **Marks** (Annotations: 😀 emoji grid writes the pick above the note; ✏ Scribble greyed until A12), **View** (page mode), and a **Pedal** group in columns. `(enumerate the rest)`.
- A ribbon can be folded; whole tabs show or hide; a control that cannot apply right now is **greyed with a tooltip saying why**, never silently inert. **Known:** the Legato button seems to do nothing [ROADMAP ED3]: spec it as "applies a slur to the selection, greyed with no selection".
- At 150 % scale no group clips or overlaps [ROADMAP UI1].

### 2.2 Read and Edit ([ADR 9](docs/adr/009-three-modes.md), accepted)
**Read** (default; nothing in it can change the score): scroll, zoom; a click on a note or empty bar space puts the **playback start** there (a thin marker); **Space** plays from it; dragging across bars selects a loop; Practice works here. **Edit** (pencil toggle, key **E**, state always shown): a click selects, and **the start follows the selection**.

| You click (Edit) | Selects | Delete does |
|---|---|---|
| a note head | that note | leaves a rest of the same length (Overwrite) |
| empty space in a bar | the whole bar, tinted | removes the bar in every staff, closes the gap |
| a mark, text or chord symbol | that item | removes it |
| nothing | nothing | nothing |

Shift extends; Tab / Shift+Tab step to the next / previous note; Esc clears. **The status line always names the selection and what Delete will do.**

**Ribbon: two visibly separate groups.** *Place* (notes, rests, articulations, dynamics, text, chord symbols, fermatas) works by stamping; *Do to the selection* (transpose, length, tie, duplicate bar, time signature) acts at once. Tabs/controls that cannot apply are hidden or greyed with the reason in the tooltip.

**Placing, one rule:** click the **icon**, then the **position**. (1) The icon stays pressed, the pointer carries a miniature of it, and the status line says what is armed and how to stop. (2) Each click places one item = one Undo; the tool stays armed. (3) Stops on: the same icon again, **Esc**, **right-click**, or **Read**; another icon changes the tool. (4) Sweeping across notes stamps each. (5) A place that cannot take it shows "not here" and the reason.
**Drag and drop:** press on an icon and move > 4 px: a ghost follows; over the score a preview shows the result; release places **once** and disarms; Esc cancels. Press-release without moving = click (arms).
**Preview:** the ghost snaps to the exact pitch and slot (with stems) in one frame; after ~150 ms the affected line re-lays out (≤ 50 ms on a 2021 laptop; else ghost only).
**Keyboard:** armed + arrow keys move between valid targets, **Enter** places. **Touch:** tap arms (badge); press-and-hold previews; lift places.

**Overwrite / Insert** (toggle on the **Insert** key, shown in the status bar and ribbon). *Overwrite* (default): a note replaces the time it covers; the uncovered rest of a note becomes a rest; the bar never changes length; **a note longer than the space left is refused with the reason in the ghost**; Delete on a rest does nothing; marks on a deleted note go with it (Undo restores). *Insert:* a note pushes everything after it forward **in every staff** and bars re-flow (ties over barlines); Delete closes the gap in every staff.

**Chord symbols:** Chord icon, click a note, a text box opens above it; "Am7" + Enter; Tab goes to the next note; Esc cancels; names follow the note-name setting; double-click edits.

**Empty space** in Edit shows a faint ghost grid of rest positions at the current snap (not text) for vertical dragging, cut, copy, paste.

### 2.3 Bars (Edit)
**Create:** hover a barline → **⊕** (click inserts an empty bar in every staff); ⊕ after the last bar appends; **Ins** inserts before the selected bar. **Read:** selected bar tinted; status "Bar 14 of 32". **Update:** **Ctrl+D** duplicates, **Alt+←/→** moves, the ribbon changes time signature / key / repeat at that bar, *Clear bar* makes rests. **Delete:** removes it in every staff, closes the gap. Each is one Undo; other bars are untouched; staves stay aligned. Independent of Overwrite/Insert. **Known:** select/delete/duplicate do not work today [ROADMAP ED4].

### 2.4 Playback on the score
- The cursor sits on the note about to sound; during playback it advances exactly with the sound (the picture waits for the sound card's delay, *Picture behind the sound*).
- **Page mode:** one long scroll / pages / one line. **Follow the cursor** keeps the playing position visible in scroll and page views; the user can switch it off by scrolling manually and back on with one click [ROADMAP PL5].
- **Space the notes by time ("constant speed"):** x position is a linear function of time between tempo changes, so the cursor speed is constant for a constant tempo. At a tempo change or fermata it changes speed **only there**, and visibly says so. **Known:** wrong in Beethoven (bar 14 fast, bar 15 slow) [ROADMAP PL2].
- Tempo % from 25 to 400 works; at 400 % the cursor and sound stay together [C15].

### 2.5 Engraving
- **No two drawn marks overlap** on the golden pieces [ROADMAP EN3]: dynamics, hairpins, pedal, clef changes, tuplet numbers each get a box; collisions move the *later* item.
- Tuplet bracket: **drawn unless a single unbroken beam spans the whole group** [ROADMAP EN2].
- A dynamic that the source places between the staves applies to both; one placed in a staff applies to that staff only [ROADMAP EN1].
- Engraving a score never rewrites its text.

### 2.6 Text editor
Editing the text and editing the staff are the same document (ADR 3). Errors underline with a plain message and line; the score keeps its last good drawing. Code highlighting; text size and line-wrap from Options.

## 3. Practice

**Job:** play your part; the program plays the rest and judges you.
- **Mode:** *Wait for me* (the score waits at each note until you play the right one) or *Keep tempo* (it goes on and marks what you missed).
- **Input:** computer keys / on-screen piano, microphone, or a MIDI keyboard. The piano's C marks follow the chosen note names (Do/C).
- **Judging:** each note gets a verdict (right, early, late, wrong, missed) with a **colour and a shape or word**, never colour alone. Shadows show what you played; the held note's bar charges while the key is down.
- **Effects** (halo, glow, sparks, stars, hearts, fireworks, the note grows and shakes) are *decoration*: **all off by one switch**, and never hide the verdict.
- **Loop:** pick bars on the panel; starts slower and speeds up each pass; stored with the piece.
- **Record this run / Recordings…:** replay with marks and effects, a mistake list you can jump through, export WAV, MP3 and (with ffmpeg) MP4.
- **Delay calibration:** a wizard; "input delay" changes only judging, never the sound.
- **Failure states:** no microphone → says so and offers the keyboard; no MIDI device → lists none found, how to connect.

## 4. Tuner

**Job:** tell me whether I'm in tune, and let me hear the reference.
- **One dial:** the note wheel around the needle; the note is shown as one element, e.g. *C4 / B♯3*, in the user's note names (letters or Do-Re-Mi).
- **Goal lock:** with it *off*, the wheel follows the nearest note and the needle shows cents from it; with it *on*, the wheel is locked and the needle shows cents from the goal. Green zone **±5 cents**.
- Four step buttons: octave down, semitone down, semitone up, octave up. Arrow keys too.
- **A4 reference** field (400–480 Hz). **Listen** is the big button. *Tuning for* and *Sounds like* are separate captioned groups.
- **Reference sound:** *Instrument* (a soundfont) with **Long tone** and **Strike**, both using the chosen instrument. Under it, the dotted *Tuning evolution* chart with the ±5-cent band.
- **Starting the tuner stops the metronome.**

## 5. Metronome

- Tempo box and slider (the slider jumps to a click), beats per bar, accents, count-in, the pendulum swinging one way with the swinging ball lighting the wall it hits.
- Runs independently of the page (see Frame). **Known idea:** a mini-game [D14: deferred].

## 6. Library

- Pieces kept in the library folder (changeable in Options ▸ General). A new piece asks before replacing unsaved work. *Open* is hidden when it would do nothing. Each row: title, composer, last opened; actions Open, Rename, Delete (with Undo or a confirmation).
- **Add to the library:** from a file, from a scan, from a recording. The window says what format it understood and what it dropped.

## 7. Options (five pages)

General · Appearance · Score view · Practice · Sound. Every control sits in a **captioned group**; every change applies at once; **Close** only closes. Practice choices also on the panel are the *same* setting.
- Pages must pass the teacher test: a group never holds more than about 6 controls; advanced items (LilyPond path, soundfont files) sit behind *Advanced*.
- **Kept elsewhere, not repeated here:** window size and place, recents, zoom, folded ribbon, loop bars, the Metronome page's tempo, the Tuner's instrument/note.

## 8. Import and export

- Export formats: PDF, PNG/JPEG, SVG, MIDI, WAV, MP3, MusicXML, `.ly`. **Before a lossy export, a warning says what the format cannot hold** (switchable in Options). Optionally embeds a copy of the score so the file opens here again with nothing lost.
- Import: MusicXML, MIDI, scans via Audiveris (needs Java; says so if missing), recordings (WAV, MP3, FLAC, Ogg). **Audio→notation is Experimental** [DECISIONS 4] and says so.

## 9. First run and help

First launch lands on Write with the opening score. The quest card offers a **3-choice setup as its first step** (note names, theme, language) [DECISIONS 6]. Help menu: tutorial, keyboard shortcuts, docs, check for updates, privacy.

## 10. Cross-cutting invariants

- **Undo:** every edit from the staff, ribbon or Instruments window is one Undo; Redo restores it; the stack is bounded.
- **Persistence:** quitting never loses text; a crash restores the last autosave and says so.
- **Themes:** light, dark, sepia, midnight, black, high contrast, plus accent/text/link/selection colours; text on any coloured control is black or white, whichever reads better.
- **Languages:** every string translatable; right-to-left (Arabic) mirrors the layout; text never clips when longer.
- **Performance budgets (proposals):** key→sound ≤ 50 ms; **zero underruns** playing a 10-minute piece at 140 % with the best soundfont on a 4-core 2021 laptop (your i5-11300H); first window ≤ 3 s; a 40-bar edit re-engraves ≤ 100 ms.
- **Network:** only the update check, only if enabled (Privacy).
- **Accessibility:** keyboard-reachable everywhere; focus always visible; screen-reader names on every control (Linux Orca, M4).

## 11. How to extend this document

For each page add: *intent · states · every control (trigger → result → Undo?) · failure states · known issues*. Then turn each contract into either a UI test or a line in `CHECKS.md`. The pages with the least detail so far are **Library, Options, Instruments window, Recordings** and the **ribbon tabs not enumerated**; those need a pass with the program open.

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
- The sound drop-up *changes the score* when one instrument is present (writes `midiInstrument`; one Undo), and offers *All staves as…* / *Voicing options…* with several [C16].
- **Known:** playback lags at 140 % with the best soundfont [N1, ADR 8].

**Quest card (intro):** quiet, lower right, never a modal; can be dismissed and reopened from Help. **First launch only** may it invite the 3-choice setup [DECISIONS D12].

**Dialogs:** a save question appears only when there are unsaved changes, with *Save · Don't save · Cancel* in that order, and the default is the safe one (Cancel). Error dialogs say what happened, what was kept, and what to try.

## 2. Write

**Job:** write and edit a score by text or by clicking, and hear it.
**Layout:** text editor | score (resizable sash; fold tab near the sash's foot) with the ribbon above and Undo/Redo above the ribbon (G20).

### 2.1 Ribbon
Tabs include **Score** (Instruments group: *Instruments…*, *Add instrument*, *Check ranges…*, *Extract part*), **Marks** (Annotations: 😀 emoji grid writes the pick above the note; ✏ Scribble greyed until A12), **View** (page mode), and a **Pedal** group in columns. `(enumerate the rest)`.
- A ribbon can be folded; whole tabs show or hide; a control that cannot apply right now is **greyed with a tooltip saying why**, never silently inert. **Known:** the Legato button seems to do nothing [N3]: spec it as "applies a slur to the selection, greyed with no selection".
- At 150 % scale no group clips or overlaps [A16].

### 2.2 Modes: Play, Annotate, Edit ([ADR 9](docs/adr/009-three-modes.md), proposed)
A segmented control at the left of the ribbon (Ctrl+1/2/3) always shows the mode. **Esc** cancels the thing in progress (a drag, an armed stamp); a second Esc returns to Play. Switching modes never loses the selection, the Undo stack or the text.

| | Play (default) | Annotate | Edit |
|---|---|---|---|
| Click the staff | sets where playback starts | selects the note, bar or spot to annotate | puts the insertion caret |
| Can change the notes | no | **no** (a drag never moves a note) | yes |
| Ribbon tabs | Practice, View | Marks, View | Notes, Bars, Score |
| Drag | selects bars for a loop | moves a mark you placed | moves a note in time and pitch |

- Tabs that do not apply are hidden; controls that cannot apply now are greyed with the reason in the tooltip.
- **Annotate, placing a mark:** select a note then click a mark (attaches to it; one Undo; selection stays). With nothing selected, a mark **arms a sticky stamp** (a badge on the pointer); each click places one; Esc or right-click disarms. Dragging a mark from the ribbon works too, shown mid-drag in theme colours with a halo, lighter over invalid spots, snapping to valid anchors, committing on release.
- **Edit, notes:** a rhythmic value enters note input; a caret previews the pitch on hover and a click commits and advances. Dragging a note shows a ghost *and the stems*; a diagonal drag moves time and pitch; the ghost clears on release.
- **Empty bar space is a ghost grid, not text:** faint rest positions at the current snap give vertical dragging, cut, copy and paste exact targets; nothing is written until a note lands there.
- Pointer: no text cursor over the staff; an unavailable action never shows a "no" cursor without a reason in the status line.

### 2.3 Bars (Edit ▸ Bars) [N6]
A *Notes | Bars* switch in Edit's context strip. In *Bars*: hovering a barline shows **⊕** (click inserts an empty bar); click selects a bar, Shift extends; **Delete** removes it and closes the gap; **Ctrl+D** duplicates it; dragging moves it with a drop marker. Each is one Undo and leaves other bars untouched. **Known:** select/delete/duplicate do not work today.

### 2.4 Playback on the score
- The cursor sits on the note about to sound; during playback it advances exactly with the sound (the picture waits for the sound card's delay, *Picture behind the sound*).
- **Page mode:** one long scroll / pages / one line. **Follow the cursor** keeps the playing position visible in scroll and page views; the user can switch it off by scrolling manually and back on with one click [N8].
- **Space the notes by time ("constant speed"):** x position is a linear function of time between tempo changes, so the cursor speed is constant for a constant tempo. At a tempo change or fermata it changes speed **only there**, and visibly says so. **Known:** wrong in Beethoven (bar 14 fast, bar 15 slow) [N2].
- Tempo % from 25 to 400 works; at 400 % the cursor and sound stay together [C15].

### 2.5 Engraving
- **No two drawn marks overlap** on the golden pieces [A22, DECISIONS D13]: dynamics, hairpins, pedal, clef changes, tuplet numbers each get a box; collisions move the *later* item.
- Tuplet bracket: **drawn unless a single unbroken beam spans the whole group** [N5].
- A dynamic that the source places between the staves applies to both; one placed in a staff applies to that staff only [N4].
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
- Import: MusicXML, MIDI, scans via Audiveris (needs Java; says so if missing), recordings (WAV, MP3, FLAC, Ogg). **Audio→notation is Experimental** [DECISIONS D9] and says so.

## 9. First run and help

First launch lands on Write with the opening score. The quest card offers a **3-choice setup as its first step** (note names, theme, language) [DECISIONS D12]. Help menu: tutorial, keyboard shortcuts, docs, check for updates, privacy.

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

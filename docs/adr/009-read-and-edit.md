# ADR 9: Read and Edit; tools and stamps; overwrite only

Status: **accepted** (2026-11-26, the user). Replaces the first proposal of three modes (Play, Annotate, Edit).
The file keeps its old name so earlier links hold.

## Context

The user needs four things from one score window: **(a)** just check the score; **(b)** put the cursor in the
middle and play from there; **(c)** annotate, edit notes, put marks, comments and chord symbols above the
staff; **(d)** edit bars (add, copy, move, delete). The old Select and Write modes did not differ (every tool
worked in both), and it was unclear whether to click the staff or the symbol first. Euterpes is for a music
student who imports, annotates and practises a piece (ROADMAP).

## Decision

### 1. Two states

- **Read** (the default when a piece opens). Nothing in Read can change the score. You can scroll and zoom;
  **a click on a note or on the empty space of a bar puts the playback start there** (a thin marker); **Space**
  plays from it; dragging across bars selects a loop; Practice works here.
- **Edit** (a pencil toggle, key **E**; the state is always shown). A click **selects**; what is selected decides
  which commands are offered. **The playback cursor never moves in Edit** — it is placed in Read, so it is never
  in the way of editing (the user, 2026-11-27, replacing "the start follows the selection").

### 2. What a click selects in Edit

| You click | It selects | Delete does |
|---|---|---|
| a note head | that note | (Overwrite) leaves a rest of the same length |
| empty space inside a bar | the whole bar, tinted | removes the bar in every staff and closes the gap |
| a mark, text or chord symbol | that item | removes it |
| nothing | nothing | nothing |

Shift extends to a range; **Tab** and **Shift+Tab** move to the next or previous note; **Esc** clears the
selection. A status line always says what is selected and what Delete will do ("Bar 14 of 32 selected: Delete
removes the bar").

### 3. Four kinds of tool, and who goes first: "selection wins"

In Edit the pointer's resting tool is **Select**: a click selects, a drag draws a selection box, and **nothing the
pointer does at rest ever moves or changes a note**. Every change comes from one of four kinds of ribbon button:

| Kind | Examples | What it needs | How it works |
|---|---|---|---|
| **Place** | notes, rests, text, chord symbols | a position | **always arms** (the stamp of section 4) |
| **Mark** | *point:* staccato, accent, dynamics, fermata, fingering. *Span:* legato/slur, hairpin, pedal, 8va, trill line | notes | **selection wins** (below) |
| **Move** | the Move tool | a note to carry | arms; drag a note in time and pitch (Shift keeps one axis); the destination is replaced and the origin becomes a rest |
| **Change** | transpose, length longer/shorter, duplicate a bar, time signature, copy, paste, delete | a selection | plain buttons that act at once; **greyed with "Select notes first" when nothing is selected** |

**Selection wins (Mark tools).** If notes are selected when you click a Mark tool, it **applies to them at once**
(the button flashes and does not stay pressed; the status line says "Staccato applied to 4 notes"). If **nothing**
is selected, it **arms**: a point tool then marks each note you click or sweep over; a **span tool makes one mark
over the whole range**, from the first note you click to the last, or dragged across. To arm with a selection
present, press **Esc** first or **Shift+click** the icon.

**How you can tell.** Armed tools stay pressed and the pointer carries their miniature; Change buttons never stay
pressed. A **hint line under the ribbon** always says which rule applies now: *"Nothing selected: click a tool,
then the notes"*, or *"4 notes selected: tools apply to them"*.

### 4. Placing: one clear way, two ways to do it

**Click the icon, then the position (the stamp).**
1. Clicking an icon **arms** it. The icon stays pressed, the pointer carries a **miniature of the icon**, and the
   status line says what is armed and how to stop ("Placing: staccato. Click a note. Esc to stop").
2. Each click on the score places **one** item and one Undo. The tool stays armed.
3. It stops when you **click the same icon again**, press **Esc**, **right-click**, or switch to **Read**. Clicking
   another icon changes the tool.
4. Sweeping an armed **point** tool across notes marks each; a **span** tool makes one mark over the sweep (section 3).
5. A place that cannot take the item shows a "not here" pointer, and the status line gives the reason.

**Drag and drop.** Press on an icon and move more than 4 pixels: a **ghost of the icon** follows the pointer; over
the score a **preview shows how the score will look**; release places **once** and leaves nothing armed; Esc
cancels. Pressing and releasing on the icon without moving is a click (it arms).

**Preview that stays fast.** The ghost snaps at once to the exact pitch and slot and shows the stems. After a
pause of about 150 ms the **affected line** is laid out again to show the result; the budget is 50 ms on a
2021 laptop. If that cannot be met the ghost alone ships and this ADR says so.

**Keyboard path.** With a tool armed, the arrow keys move between valid targets and **Enter** places.

**Touch path** (no hover on a phone). Tap the icon to arm it (the icon stays pressed and a badge shows in the
corner). **Press and hold** a position to see the preview; **lift** to place. Dragging an icon works as above.

### 5. Overwrite only (Insert was dropped)

A placed or moved note covers its time: what was there is replaced, and the uncovered part of a note becomes a
**rest**. The **bar's length never changes.** A note **longer than the space left in its bar is refused**, with the
reason in the ghost (tying it over the barline comes later). **Delete on a note leaves a rest of the same length;
Delete on a rest does nothing.** Marks fixed to a deleted note go with it; Undo brings them back.
**Paste** overwrites from the start of the selection; if the passage does not fit, it is refused with the reason and
a button *Insert N bars first*.

*Why there is no Insert (push) mode:* pushing a note into a fixed-length bar makes the bar too long, which in a metered
piece is wrong; the real case, making room, is inserting whole bars (section 6). Reconsider only if real use shows a gap.

### 6. Bars (create, read, update, delete), in Edit

- **Create:** hovering a barline shows **⊕**; a click inserts an empty bar there in every staff; a ⊕ after the last
  bar adds one at the end; **Ins** inserts before the selected bar.
- **Read:** the selected bar is tinted; the status line says "Bar 14 of 32".
- **Update:** **Ctrl+D** duplicates; **Alt+←/→** moves; the ribbon changes the time signature, key or repeat at
  that bar; *Clear bar* makes it rests.
- **Delete:** **Delete** removes it in every staff and closes the gap.
- Each is one Undo and leaves the other bars' content alone.

### 7. Empty space

In Edit, the free time in a bar shows **faint rest positions at the current snap** (a ghost grid, not text) so
vertical dragging, cut, copy and paste have exact targets. Nothing is written into the `.ly` until a note lands.

### 8. In core, not in the interface

Which commands a selection enables, what Delete does and what a stamp may touch are computed in `core` and
returned as data ([ADR 11](011-one-core-every-platform.md)); Qt and Compose only draw it.

## Consequences

- The student's common path (open, mark up, practise) is safe: Read cannot damage a score, and in Edit nothing moves a
  note except the Move tool.
- The old click order (A25), bar tools (A6), the mid-drag stems and the empty-space dragging follow from this ADR.
  The old Select and Write modes are removed.
- Dropping Insert removes the hardest edit in the plan (every staff, re-barring to the end).
- Because the resting pointer only selects, a note cannot be moved by accident; moving is the Move tool.
- Phones and keyboard-only users have their own path from the start, not as an afterthought.
- To confirm with a prototype on a real import before the old modes are deleted.

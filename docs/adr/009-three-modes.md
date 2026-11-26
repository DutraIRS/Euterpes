# ADR 9: Read and Edit; placing with a stamp; overwrite and insert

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
  which commands are offered. **The playback start follows the selection.**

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

### 3. Two kinds of ribbon buttons, in two visibly separate groups

- **Place** holds things you put somewhere: notes, rests, articulations, dynamics, text, chord symbols, fermatas.
  They work by **stamping** (section 4).
- **Do to the selection** holds things you do to what is selected: transpose, change the length, tie, duplicate a
  bar, change the time signature. Plain buttons that act at once on the selection.

### 4. Placing: one clear way, two ways to do it

**Click the icon, then the position (the stamp).**
1. Clicking an icon **arms** it. The icon stays pressed, the pointer carries a **miniature of the icon**, and the
   status line says what is armed and how to stop ("Placing: staccato. Click a note. Esc to stop").
2. Each click on the score places **one** item and one Undo. The tool stays armed.
3. It stops when you **click the same icon again**, press **Esc**, **right-click**, or switch to **Read**. Clicking
   another icon changes the tool.
4. Sweeping the armed tool across several notes stamps each of them.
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

### 5. Overwrite and Insert (the "push" toggle)

A toggle on the **Insert** key, shown in the status bar and the ribbon: **Overwrite** (the default) or **Insert**.

- **Overwrite.** A placed note covers its time. What was there is replaced; the part of a note left uncovered
  becomes a **rest**. The bar's length never changes. A note **longer than the space left in its bar is refused**
  with the reason in the ghost (tying it over the barline comes later). **Delete on a note leaves a rest of the
  same length; Delete on a rest does nothing.** Marks fixed to a deleted note go with it; Undo brings them back.
- **Insert.** A placed note **pushes everything after it forward in every staff** (time is inserted everywhere, so
  the staves stay aligned), and the bars are re-flowed to the end of the piece, tying notes over barlines. Delete
  removes the note's time and closes the gap in every staff.
- Bar operations (section 6) are structural and **do not depend on this toggle**.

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

- The student's common path (open, mark up, practise) is safe: Read cannot damage a score, and in Edit a drag only
  moves a note that was already selected.
- A25 (click order), A6 (bar tools), the mid-drag stems and the empty-space dragging all follow from this ADR.
  The old Select and Write modes are removed.
- Insert is much harder than Overwrite (every staff, re-barring to the end), so it is built second (ROADMAP ED9).
- Phones and keyboard-only users have their own path from the start, not as an afterthought.
- To confirm with a prototype on a real import before the old modes are deleted.

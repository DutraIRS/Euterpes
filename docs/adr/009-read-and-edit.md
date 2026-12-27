# ADR 9: Read and Edit; tools and stamps; overwrite only

Status: **accepted** (2026-11-26, the user). Replaces the first proposal of three modes (Play, Annotate, Edit).
The file keeps its old name so earlier links hold.
**Amended (2026-11-27, the user):** *the selection never wins.* Every changing tool **arms first**,
then each click says where it applies (§3). An armed tool stops as standard tools do — clicking the
same icon again, **Esc**, a **right-click** — and choosing another tool changes the armed one (§4).
**Copy, Cut, Paste, Delete and Transpose** are *selection commands*: they live in their own group above
the ribbon, greyed without a selection, and never arm.
**Amended (2026-12-27):** a **right-click with no tool in hand opens a menu** of what can be done at that
place (§3); the playback cursor moves in Edit when it is asked to, never by a click that selects (§1);
the status line stands in the bottom bar, and what a click could not do is said at the click as well (§3).

## Context

The user needs four things from one score window: **(a)** just check the score; **(b)** put the cursor in the
middle and play from there; **(c)** annotate, edit notes, put marks, comments and chord symbols above the
staff; **(d)** edit bars (add, copy, move, delete). The old Select and Write modes did not differ (every tool
worked in both), and it was unclear whether to click the staff or the symbol first. Euterpes is for a music
student who imports, annotates and practices a piece.

## Decision

### 1. Two states

- **Read** (the default when a piece opens). Nothing in Read can change the score. You can scroll and zoom;
  **a click on a note or on the empty space of a bar puts the playback start there** (a thin marker); **Space**
  plays from it; dragging across bars selects a loop; Practice works here.
- **Edit** (a pencil toggle, key **E**; the state is always shown). A click **selects**; what is selected decides
  which commands are offered. **No click that selects moves the playback cursor in Edit**, so it is never in
  the way of editing (the user, 2026-11-27, replacing "the start follows the selection"). It moves on request:
  *Play from here* in the right-click menu, *Go to bar*, and the strip over the bottom bar (2026-12-27).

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

### 3. Tools arm; the selection never wins (amended 2026-11-27)

In Edit the pointer's resting tool is **Select**: a click selects, a drag draws a selection box, and
**nothing the pointer does at rest ever moves or changes a note**. Every change comes from a tool you
**arm first**, and then a place you click. **No changing tool ever looks at the selection.** One flow,
one mental model, for every kind:

| Kind | Examples | Once armed, a click… | Look |
|---|---|---|---|
| **Place** | notes, rests, text, chord symbols | puts the item there | stays **pressed**; the pointer carries the icon's miniature |
| **Mark** | *point:* staccato, accent, dynamics, fingering, accidentals. *Span:* legato/slur, hairpin, pedal, 8va, trill line | *point:* a click marks the note; a **drag while armed gathers the bunch** — a selection box — and marks every note in it, one Undo; the icon dropped on a note marks it and arms the tool (amended 2026-11-28). *Span:* **one** mark over the range, by dragging across, or by **clicking the first note and then the second**: after the first click the pointer changes to show the span is waiting for the second | as Place |
| **Move** | the Move tool | **grabs** what is under it: drag a note in time and pitch (Shift keeps one axis); the destination is replaced, the origin becomes a rest. **If the grabbed note is in the selection, the whole selection moves with it** | a **grabby hand**; the **hand cursor** while armed |
| **Change** | the duration tools: longer, shorter, a chosen length | rewrites the length of the clicked note | as Place |

**Arming is the same for every kind.** Clicking a tool arms it: it stays pressed, the pointer carries
its miniature, and the status line says what is armed. **An armed tool stops as standard tools do:**
clicking the same icon again, pressing **Esc**, or a **right-click** disarms it; clicking another
tool changes the armed one; switching to **Read** disarms it too, and so does leaving the **Write**
page (amended 2026-12-09, the user), which puts down an annotation tool as well. Placing never
disarms.

**A right-click with no tool in hand** opens a menu (amended 2026-12-27): play from here, loop from or to
this bar, and in Edit the commands for what is selected. The two meanings never mix, as a right-click that
puts a tool down opens no menu. The menu offers only what the ribbon and the menus have already.

**Selection commands.** Five commands need a selection and only a selection: **Copy, Cut, Paste,
Delete** and **Transpose** (the selection's transpose; key and general transpose keep their own places).
They never arm and never stay pressed. They sit in their own **group above the ribbon**, apart from the
tools, so the two models — *arm, then point* and *select, then command* — never mix. With nothing
selected they are greyed with "Select notes first". Delete does exactly what §2's table says.
The code and its tests define the details: the life of an armed tool and the two-click mode of
the span tools.

**How you can tell.** Armed tools stay pressed and the pointer carries their miniature; selection
commands are flat buttons that act at once. A **status line in the bottom bar** states what is in force,
for as long as it is: Read or Edit, the tool in hand by its name, the note a span still waits for, the bars
chosen. A click that can do nothing is answered beside the click too. (Amended 2026-11-28: the Move tool
and the Bar tools carry **no miniature** — they change the mouse cursor into a hand instead, the Move tool
an open hand, the Bar tools a pointing hand, over the whole score.)

### 4. Placing: one clear way, two ways to do it

**Click the icon, then the position (the stamp).**
1. Clicking an icon **arms** it. The icon stays pressed, the pointer carries a **miniature of the icon**,
   and the status line says what is armed ("Placing: staccato. Click a note.").
2. Each click on the score places **one** item and one Undo. The tool stays armed.
3. It stops when you **click the same icon again**, press **Esc**, **right-click**, switch to **Read**
   or leave the **Write** page. Clicking another icon changes the tool.
4. Sweeping an armed **point** tool across notes marks each, and **dragging a box over a bunch marks
   them all in one Undo** (the selection is gathered by the armed gesture; a selection made before
   arming is never consulted). A **span** tool makes **one** mark: over the sweep, or over **two
   clicked notes** — the first click changes the pointer to show the span is waiting for the second.
5. A place that cannot take the item shows a "not here" pointer, and the status line gives the reason.

**Drag and drop.** Press on an icon and move more than 4 pixels: a **ghost of the icon** follows the pointer; over
the score a **preview shows how the score will look**; release places **once** and the tool **becomes the armed
one** (it was chosen by being used, and only another tool un-arms it); **Esc** while dragging cancels. Pressing and
releasing on the icon without moving is a click (it arms).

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

### 6. Bars (create, read, update, delete), under the two Bar tools (amended 2026-11-27)

Bar editing is a tool like the others: the **Bar tools** — their icons beside the Move hand — arm, and
**while one is armed** the bar lines show their **⊕** handles. Without a Bar tool armed, the handles do
not appear and the score is not cluttered with them.

- **Create:** an armed click on a barline's **⊕** inserts an empty bar there — in every staff, or only
  where that staff's content moves, per the tool armed; the **⊕** after the last bar adds one at the
  end. **Ins** inserts before the selected bar.
- **Reorder (the hand, for bars):** an armed **drag of a bar sideways** reorders it — the same swap
  as Alt+←/→, but to whichever position the drag lands on (bars of different lengths refuse, as they
  do for Alt+arrows). The bars themselves never change length or content; only their order swaps.
- **Read:** an armed click on a bar (or a plain-pointer click on its empty space, §2) **selects** it:
  the bar is **tinted** and the status line says "Bar 14 of 32".
- **Update:** with a bar selected, **Ctrl+D** duplicates it, **Alt+←/→** moves it, *Clear bar* makes
  it rests, and the ribbon's time signature, key and repeat act at that bar.
- **Delete:** **Delete** — a selection command, above the ribbon (§3) — removes the selected bar and
  closes the gap.

Each is one Undo (L5) and leaves the other bars' content alone.

**Two Bar tools, side by side: "Bars, every staff" and "Bars, this staff".**
A checkbox is hidden state — the same click must not change meaning with an option somewhere else —
so the scope is a tool you can see armed. **The bar sequence stays shared**: there are never different
numbers of bars in different staves. A this-staff operation moves **only that staff's content**, and
**silence fills the rest**: after a this-staff insert, the other staves keep their music at its own
times and any bar a staff has no music for simply sounds nothing; after a this-staff delete, that
staff's later music closes the gap and the others keep theirs where it was. Clear bar in one staff
makes only its rests. **Icon design:** the every-staff tool draws the bar rectangle across **two
staff lines** (the brace cue: what happens to one happens to both); the this-staff tool draws the same
rectangle on **one staff line**. At 16 pixels they differ by the staff-line count, and the armed
pointer miniature and the hint line ("Bars, every staff — click ⊕ to insert" / "Bars, this staff")
say the scope in words besides.

### 7. Empty space

In Edit, the free time in a bar shows **faint rest positions at the current snap** (a ghost grid, not text) so
vertical dragging, cut, copy and paste have exact targets. Nothing is written into the `.ly` until a note lands.

### 8. In core, not in the interface

Which commands a selection enables, what Delete does and what a stamp may touch are computed in `core` and
returned as data ([ADR 11](011-one-core-every-platform.md)); Qt and Compose only draw it.

## Consequences

- The student's common path (open, mark up, practice) is safe: Read cannot damage a score, and in Edit nothing moves a
  note except the Move tool.
- The old click order (A25), bar tools (A6), the mid-drag stems and the empty-space dragging follow from this ADR.
  The old Select and Write modes are removed.
- Dropping Insert removes the hardest edit in the plan (every staff, re-barring to the end).
- Because the resting pointer only selects, a note cannot be moved by accident; moving is the Move tool.
- Phones and keyboard-only users have their own path from the start, not as an afterthought.
- A stale selection can never silently redirect a change: tools ignore it, and the only selection-first
  controls are the five commands above the ribbon, whose greying shows when they do nothing.
- To confirm with a prototype on a real import before the old modes are deleted.

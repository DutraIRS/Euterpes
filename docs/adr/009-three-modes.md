# ADR 9: Three modes: Play, Annotate, Edit

Status: **proposed** (2026-11-26). Needs the user's sign-off, then a click-through of the prototype.

## Context

The user cannot tell what Select and Write mode differ in, because every tool works in both (raw note,
2026-11-26); it is unclear whether to click the staff first or the symbol first (A25); bars cannot be
selected, deleted or duplicated (A6); and dragging vertically fails in empty bar space. Euterpes is for
**a music student who imports a piece, annotates it and practises it** (ROADMAP). That person annotates far
more often than they re-write music, and must never damage the notes by accident.

## Decision

The Write page has three modes, always visible in a segmented control at the left of the ribbon, with the
number keys **Ctrl+1, Ctrl+2, Ctrl+3**. **Esc** cancels the thing in progress (a drag, an armed stamp); a
second **Esc** returns to Play.

| | **Play** (the default) | **Annotate** | **Edit** |
|---|---|---|---|
| For | reading, listening, practising | fingerings, dynamics, words, colours, marks | correcting an import, writing music |
| Click the staff | sets where playback starts | selects the note, bar or spot to annotate | puts the insertion caret |
| Can change the notes | no | **no** (a drag never moves a note) | yes |
| Ribbon tabs shown | Practice, View | Marks, View | Notes, Bars, Score (Instruments) |
| Drag | selects bars for a loop | moves a mark you placed | moves a note in time and pitch |

Rules shared by all three:

1. **Tabs that do not apply are hidden; controls that cannot apply right now are greyed with the reason in
   their tooltip.** Nothing is silently inert.
2. **One way to place a mark** (Annotate): *select, then click*: a selected note takes the next mark you
   click. With nothing selected, a mark **arms a sticky stamp** (a badge on the pointer); each click
   places one; Esc or right-click disarms. Dragging a mark from the ribbon onto the score works as well,
   shown mid-drag in the theme's colours.
3. **Bars are an Edit sub-tool**, chosen by a *Notes | Bars* switch in the Edit context strip. In *Bars*:
   hovering a barline shows ⊕ (click inserts an empty bar); a bar selects by click, extends by Shift;
   **Delete** removes it and closes the gap; **Ctrl+D** duplicates it; dragging moves it with a drop
   marker. Each is one Undo and leaves other bars untouched.
4. **Empty space in a bar is a ghost grid, not text.** In Edit, the free time in a bar shows faint rest
   positions at the current snap, so vertical dragging, cut, copy and paste have exact targets. Nothing
   is written into the `.ly` until a note lands there (the text stays the truth, ADR 3).
5. **Modes are a view of one document.** Switching never loses the selection, the Undo stack or the text.
6. **Decide in core, draw in the interface** ([ADR 11](011-one-core-every-platform.md)): which commands a
   mode enables is computed in `core` and returned as data, so Qt and Compose show the same thing.

## Consequences

- The student's common path (open, mark up, practise) never needs Edit, so accidental damage to an imported
  score is impossible outside it.
- A25 and A6 become consequences of the modes, not separate designs. The old Select/Write modes go.
- The ribbon shows fewer tabs at a time, which helps the 150 % scale problem (A16).
- Cost: three contexts to learn; mitigated by the persistent control and the identical behaviour of Esc.
- To be checked with a prototype on a real import (scan or MusicXML) before the old modes are removed.

# ADR 10: How Euterpes adds to the score text

Status: **accepted** (2026-11-26, the user); the LilyPond side is **tested**; Euterpes' parser must now follow (ROADMAP SC1). Amends [ADR 6](006-score-format.md), which settled *what* goes in the
file; this settles *how* anything LilyPond lacks is written.

## Context

The idea on the table: hide Euterpes' own commands in LilyPond comments, or in no-op macros, so one `.ly`
stays the truth while it also feeds LaTeX and images. A discussion with an AI assistant recommended
no-op Scheme functions and **extracting them by running LilyPond itself** (a Guile hook). Comments detach
from the syntax tree and collide with commented-out code; no-op functions are sound. But extraction through
LilyPond fails Euterpes' own rule: it must read every construct **without LilyPond** (ADR 4, phones, the
live engraver). ADR 6 also says library data stays outside the score; PLAN §3's "structured comment at the
end of the file" contradicts it. ADR 6 is later and wins.

For the student (ROADMAP), almost every annotation is already native LilyPond.

## Decision

1. **Native first.** Fingerings, words, dynamics, articulations, colours (`\tweak color`), freehand scribbles
   (`\path`, ADR 6) and tags use LilyPond's own syntax. Nothing else is needed for annotating.
2. **File-level Euterpes data goes in custom `\header` fields.** LilyPond keeps unknown header fields without
   complaint (to be proved with a test on every supported version). Not comments.
3. **Anything Euterpes alone understands and attaches to music** (rare: the source of a maths picture, a
   macro) is a **no-op LilyPond function with plain-string arguments**, defined in a block at the top of
   the file that Euterpes writes and owns, so the file compiles on any LilyPond with no include. Never
   Scheme symbols or lists in what the user sees.
4. **Euterpes' own parser reads these calls.** It does not ask LilyPond to.
5. **Degrade gracefully.** In stock LilyPond the result shows something sensible (a maths picture, or its
   TeX as text), never an error.
6. **Comments are only for the managed block's markers.** Never for anything attached to a note, bar or
   voice.
7. **Round trip is safe.** Whatever Euterpes does not understand (a user's own macros included) is kept
   verbatim and never reflowed or dropped (ADR 3).
8. **Library data stays in a sidecar** beside the piece (ADR 6, 5). The "structured comment at the end of the
   file" of PLAN §3 is dropped.
9. **Two audiences.** Ribbon buttons write the common commands; a *Recipes* page lists everyday ones; the
   rule for advanced users is "define your own macro; Euterpes keeps it and ignores what it cannot draw".

## Tested on 2026-11-26

A file with custom `\header` fields (including hyphenated names), a no-op `define-void-function` and a
`define-music-function` (string arguments) in a block at the top, and calls at the top level, inside music and
around music:

| | LilyPond 2.24.4 (Guile 2.2) | LilyPond 2.26.0 (Guile 3.0) |
|---|---|---|
| The file with the block | exit 0, **0 warnings, 0 errors**, PDF made | exit 0, **0 warnings, 0 errors**, PDF made |
| The same file **without** the block | 10 errors (`unknown escaped string`) | 10 errors (`unknown command`) |

So decisions 2 and 3 hold, and the control shows the self-contained block is *necessary*, not decoration.

**Euterpes' own parser does not yet accept the file:** `euterpes-cli check` reports `Unexpected -` for hyphenated
header names and `Unexpected "math"` for each call with a string argument, although `render` still plays all the
notes (it is tolerant). Making it accept these quietly, and keep them verbatim, is ROADMAP SC1.

## Consequences

- No new file type and no parser for a second language.
- Maths, tables and LaTeX (ROADMAP L, A13) stay deferred; if built, they follow items 3 to 5.
- Exporting to LaTeX is a separate, later back end reading Euterpes' own model, not LilyPond's AST.
- LilyPond side proved (see *Tested*); Euterpes' parser must now accept the same file (ROADMAP SC1).

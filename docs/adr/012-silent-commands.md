# ADR 12: Silent commands

Status: **accepted** (2026-12-14); tested with LilyPond 2.26.0 and with Euterpes' parser. Makes
[ADR 10](010-extending-the-score-text.md) concrete: the first commands LilyPond runs as no-ops and
Euterpes' engraver follows.

## Context

Kallimacheia, the public-domain library, engraves old editions again from their scans: the same
layout to within a millimetre, in clean glyphs. Its files are plain LilyPond and must stay so
(ADR 6): anyone compiles them with LilyPond, and nothing of the edition lives outside the `.ly`
(ADR 3).

LilyPond has a spelling for almost everything a scan measures: the sheet and its margins
(`\paper`), the staff size, where each line stands on its page (`line-break-system-details`),
the breaks, the footers. Euterpes' engraver follows those. It has none for the one thing left:
where the bar lines of a line stand. LilyPond spaces a line itself, and gives no way to say
"this bar is 31.5 spaces wide".

## Decision

1. **Native first.** Whatever LilyPond can say, the file says in LilyPond, and Euterpes follows
   it. A silent command is added only where LilyPond has no spelling, and only once the native
   settings around it are followed.
2. **A silent command is a no-op LilyPond function with one plain-string argument** (ADR 10,
   item 3), named `euterpes-…`, registered in `core/lilypond/extensions.py` with the version that
   first read it and one line of documentation. The argument's grammar is numbers separated by
   spaces, with `|` between bars; nothing else has been needed.
3. **The block.** A file that calls a command defines it between `% euterpes-commands: begin`
   and `% euterpes-commands: end`, after `\version`. Euterpes writes the block
   (`extension_edits.ensure_block`), adds to it and never takes anything out of it; these two
   comments are the only ones it writes (ADR 10, item 6).
4. **Euterpes' parser reads the calls** into the syntax tree (`ExtensionNode`); the interpreter
   puts what they say into the score model; the engraver follows it. LilyPond is never asked.
5. **A call without its block is a warning**, because LilyPond could not run the file; `check`
   fails. A call Euterpes does not know, from a newer Euterpes, is kept as written and listed by
   `check --left-out`.
6. **Round trip is byte for byte.** No edit touches a call.
7. **Every command is proved with LilyPond.** The fixture `tests/fixtures/scores/extensions.ly`
   calls each one, and compiles on every installed LilyPond with 0 warnings
   (`pytest -m lilypond tests/core/lilypond/test_extensions.py`).

### The commands

| Command | Since | Says |
|---|---|---|
| `\euterpes-bars "e1 e2 … en"` | 1.3.0 | Written where a line's first bar begins, in the first voice of the first staff, as `line-break-system-details` is. `e_k` is where the bar line ending the line's k-th bar begins, in staff spaces from the left end of the line's staff lines (after the indent); one number per bar. The engraver spaces each bar's notes to that width and ends the line at the last edge. A count that is not the line's bars is a warning when the file breaks its lines by hand, and otherwise unused. |
| `\euterpes-places "x1 x2 \| x3 … xn"` | 1.3.0 | Written beside `\euterpes-bars`, whose bars it fills, `\|` between them. `x_k` is the middle of the note heads that begin together on any staff, or of the rest, in the same spaces: one number for each such moment of the bar. A bar with none, with another count than its moments, or with numbers outside its bar lines is spaced as if none were given. Constant-speed spacing follows neither command. |

Reserved, not read yet: the header fields `euterpes-music-font` and `euterpes-text-font`.

## Consequences

- A Kallimacheia file engraved by Euterpes reproduces its edition's horizontal layout; compiled
  by LilyPond, it is the same music, spaced LilyPond's way, and the file is not a line longer
  than the block.
- The tool that measures an engraved page against its scan (`tools/fidelity`) is to report bar
  lines in these units, so that a measurement becomes a line of the file.
- A new command costs a registry entry, a parser test and the LilyPond compile test; the syntax
  never grows beyond no-op functions with string arguments.

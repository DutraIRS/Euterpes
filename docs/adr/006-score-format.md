# ADR 6: The score format, LilyPond extended towards LaTeX

Status: **open, under discussion** (2026-11-22). Nothing here is decided. It records the
question, what is known, and what must be thought through before any code is written.

## The question

Euterpes' text mode and command line work on a text file that is the whole truth of a score
([ADR 3](003-text-is-truth.md)). Today that file is plain LilyPond. The goal is a file type
that has LilyPond's capabilities, all of LaTeX's, and some more. If plain LilyPond cannot
express all of LaTeX's features, the file becomes an extended LilyPond/LaTeX type.

It is not yet known whether LaTeX itself can express everything we want. A freehand scribble
over the score is the first example: it must stay attached to the music while the layout,
the zoom and the paper change.

## What each can do today

| Wanted | LilyPond | LaTeX | Notes |
|---|---|---|---|
| Notes, staves, lyrics, chords | yes | only through LilyPond (lilypond-book, lyluatex) or MusiXTeX | LilyPond is the engraver either way |
| Titles, paragraphs, fonts, styles | yes, in `\markup` (wordwrap, columns, italic, bold, sizes) | yes | the Seikilos page uses `\markup` today |
| Pictures | yes: `\image` (PNG, from 2.24) and `\epsfile` | yes: `\includegraphics` | the Seikilos drawing uses `\image` |
| Links | yes: `\with-url` | yes: `hyperref` | |
| Sections, lists, tables | crude, by hand in markup | yes | |
| Mathematics | no | yes | a core LaTeX strength |
| Footnotes, references, contents, headers and footers | page headers and footers only | yes | |
| Macros | yes: Scheme, music and markup functions | yes | two different languages |
| Freehand drawing | as vector paths: `\path` and `\postscript` in markup | as vector paths: TikZ | both can *draw* a scribble; neither *anchors* it to musical time across layouts |
| Practice data, recordings, sync with audio | no | no | data, not typesetting |
| Interactive things (playback marks, a cursor) | no | no | the program's own |

So "can it draw it" is mostly yes for both. The hard part is meaning: where a scribble belongs
(bar 12, beat 3, above the soprano) so that it moves with the music. Practice data and
recordings are not typesetting at all.

## Options

**A. Stay valid LilyPond.** Extensions go in forms LilyPond understands or ignores: markup,
custom `\header` fields, Scheme, or structured comments such as `%{ euterpes: ... %}`.
- For: one file; any LilyPond renders it; nothing to install; ADR 3 holds unchanged.
- Against: no mathematics, real tables, references or footnotes. A document is a score with
  text around it, not text with scores in it.

**B. A LaTeX document with LilyPond inside** (lilypond-book's `.lytex`, or lyluatex under
LuaLaTeX).
- For: all of LaTeX, a well-trodden format, real PDFs.
- Against: users need a TeX installation (several hundred megabytes). Euterpes would have to
  typeset LaTeX, or a subset of it, to show it live. Text-is-truth then spans two languages
  in one file.

**C. A new Euterpes format, a superset, exporting `.ly` and `.tex`.**
- For: freedom: scribbles anchored to music, practice data, recordings, anything.
- Against: lock-in, our own specification and parser to maintain. It loses "your score is
  just LilyPond", a promise the project makes today.

**D. Layers.** The `.ly` stays the score. A document file in the manner of lilypond-book
holds text, mathematics and scores in sequence. What neither expresses (scribbles anchored by
bar and beat, practice data) goes in a sidecar file beside it, or in structured comments.
- For: each part in the language made for it; LilyPond and LaTeX users keep their tools.
- Against: several files to keep together. The sidecar must survive edits that move bars.

## What must be weighed

- **The promise to users:** can a score always be opened by plain LilyPond, by LaTeX, or
  both?
- **Live view:** Euterpes draws scores itself. Showing LaTeX live means typesetting LaTeX,
  or a subset, ourselves, or running TeX in the background.
- **Installation and privacy:** a TeX engine is a large install the user makes. Nothing is
  downloaded behind their back, and nothing leaves the machine.
- **Anchoring:** how a scribble, a comment or a practice note stays on its music when bars are
  added, the paper changes or the score is transposed.
- **Editing:** every graphical edit must stay a precise text edit (ADR 3) in whatever format
  is chosen.
- **The command line:** the same file type must be readable and writable from the CLI.

## Before deciding

1. List every feature wanted (the roadmap's L section, A12 scribbles, A13 LaTeX in Write
   mode, practice notes), and for each say which option expresses it, and how.
2. Small experiments, not product code:
   - a scribble stored as a LilyPond `\path` attached to a note, re-laid on another paper;
   - the same in TikZ through lilypond-book;
   - a sidecar keyed by bar and beat surviving an inserted bar.
3. Decide, write the decision here, and only then build L2 to L7.

## Where it stands in the program today

- The file is plain LilyPond.
- Title-page text is `\markup`: words under the music are top-level `\markup` blocks, read
  as paragraphs. A picture in a header field is `\image`, drawn by Euterpes and printed the
  same way by LilyPond 2.24 and later.
- No LaTeX is read or written yet.

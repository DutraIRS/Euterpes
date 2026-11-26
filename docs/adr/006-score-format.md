# ADR 6: The score format stays LilyPond

Status: **accepted** (2026-11-22). The details of mathematics are still to be tried.
**Amended by [ADR 10](010-extending-the-score-text.md) (proposed, 2026-11-26):** how anything LilyPond lacks
is written; PLAN §3's "structured comment at the end of the file" for practice settings is dropped in favour
of item 5 below.

## Context

Euterpes' text mode and command line work on a text file that is the whole truth of a score
([ADR 3](003-text-is-truth.md)). The question was whether that file should grow into an
extended LilyPond/LaTeX type, so that a score could hold everything LaTeX can.

Two things were mixed up in that question, and separating them answers most of it.

**A score** is what is printed. Its file only has to organise and typeset music and the words
around it: titles, annotations, simple sections, tables, headers and footers, spacing,
margins, indentation, alignment, columns, macros, emoji, pictures and freehand scribbles.

**A library piece** is a score plus everything that is not typesetting: practice logs,
recordings, audio, playback settings, interactivity. That is data about the score, not its
appearance.

## Decision

1. **The score file is plain LilyPond.** Text markup and typesetting decide what the score
   looks like, and that is the file's only responsibility. Every score stays a file any
   LilyPond can read.
2. **What LilyPond lacks is mathematics.** Everything else in the list above it already does,
   or can do with markup and Scheme:

   | Wanted | In LilyPond |
   |---|---|
   | Titles, paragraphs, alignment, indentation, columns | `\header`, `\markup` (`\justify`, `\wordwrap`, `\fill-line`, `\column`, `\center-column`, `\hspace`, `\vspace`) |
   | Simple sections, tables | top-level `\markup` blocks; tables as columns of columns (or a small markup function) |
   | Headers, footers, page numbers, margins, spacing | the `\paper` block (`oddHeaderMarkup`, `top-margin`, `indent`, `markup-system-spacing` and so on) |
   | Macros | music and markup functions |
   | Emoji | text in a font that has them |
   | Pictures | `\image` (PNG) and `\epsfile` (EPS) |
   | Links | `\with-url` |
   | Freehand scribbles | `\path` in a markup attached to a note, so the scribble moves with its note |
   | Mathematics | **no** |

3. **Mathematics comes in as a picture.** A formula is written in TeX notation, typeset to a
   picture, and the score places it with `\image` or `\epsfile` like any other picture. The
   score's text keeps the TeX source beside the picture (in a markup function's argument or a
   structured comment), so the formula can be edited and typeset again. LilyPond keeps
   arranging everything around it.
4. **Not all of LaTeX.** If a LaTeX feature needs major gymnastics to fit into a score, it is
   left out. Real documents with scores inside are already served by `lilypond-book` for
   those who want them; Euterpes does not have to become one.
5. **Library data lives outside the score, stored as simply as possible.** A library piece is
   a folder: the `.ly`, and beside it a `metadata.json`, the recordings, the audio and the
   practice history. They are not part of the single source of truth for the score's
   appearance and can change without touching it. (This is close to what the library does
   today.)

## Every platform

All of this must work on Windows, Linux, Android and iOS. That constrains the design:

- **LilyPond and TeX do not run on Android or iOS.** Euterpes' own engraver draws the score
  on every platform, so it must read every construct the format allows. LilyPond engraving
  stays an extra for desktops that have it ([ADR 4](004-two-engravers.md)).
- **Mathematics therefore needs a typesetter that ships with Euterpes**, not a TeX
  installation. A small pure-Python one that turns TeX notation into SVG paths (as `ziamath`
  does, with its own maths font) would run everywhere. A TeX engine the user has installed can
  be an optional, better route on desktops. To be tried before building.
- **The picture formats must be ones both engravers can place.** PNG works in both today. A
  vector form (EPS for LilyPond's `\epsfile`, paths for Euterpes) keeps formulas sharp when
  printed.
- **Nothing is downloaded behind the user's back,** on any platform.

## Consequences

- ADR 3 holds unchanged: one `.ly` file is the score's truth; every graphical edit is a text
  edit in it.
- The roadmap's L section shrinks: no new file type. What remains is mathematics as pictures,
  the page furniture LilyPond already has (headers, footers, tables) read by Euterpes'
  engraver, and the Write-mode tools that write them.
- Scribbles (A12) are written as `\path` markups on notes.
- Practice logs, recordings and other data stay in the library folder, never in the score.

## Still to try

1. A formula typeset by a bundled pure-Python typesetter, placed with `\image` and printed by
   both engravers.
2. A scribble stored as a `\path` on a note, laid out again on another paper.
3. A table as a markup of columns, read and drawn by Euterpes.

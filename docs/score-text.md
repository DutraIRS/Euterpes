# Score text

A score is a LilyPond `.ly` text file. Euterpes uses that text as the only copy of the score and reads it into a model for drawing, playing and editing on the staff. Saving writes exactly the text you see. See [Writing music](writing.md) for how to edit it.

A minimal score:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

The bundled `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly` (*The Epitaph of Seikilos*, with a drawing over the composer's name, a page of words under the music, and its words in Greek and in Latin letters) is a larger example.

## What is understood

Euterpes reads the common part of LilyPond, including the ten pieces of the library:

- relative and absolute pitches, in any of LilyPond's note-name languages (also chosen with `\include "english.ly"`),
- chords, ties, slurs, tuplets (also `\scaleDurations`), grace notes, and several voices and staves (`\new Staff`, `\new PianoStaff`, `\parallelMusic`, `\change Staff`),
- clefs, keys, metres, tempo marks and repeats,
- files beside the score brought in with `\include`, shown and played; their notes are changed
  in their own file,
- `\break`, `\pageBreak` and `\noBreak`, and `\autoBreaksOff` (also `\autoLineBreaksOff` and
  `\autoPageBreaksOff`), after which lines and pages break only where the file says,
- the size, colour and style markup asks for, and markup commands a file makes for itself
  without Scheme,
- the sheet, staff size, spacing, page numbers and footer that `\paper` sets, and where each
  line stands (`line-break-system-details`): its `Y-offset` is measured as LilyPond measures
  it, from the top of the page's music area to the top of the line's ink, whatever the page
  holds above it, and `alignment-distances` space its staves,
- a top-level `\markup` before a `\score`, printed above its music,
- dynamics, articulations, fermatas, trills and the other common ornaments and marks,
- the sustain pedal (`\sustainOn`, `\sustainOff`), words at notes (`^"dolce"`, `-\markup`),
- a file's own short names for marks, read as the file defines them: with `sn = \sustainOn`
  and `sf = \sustainOff`, `\sf` lets the pedal go instead of meaning a sforzando,
- a picture over the composer's name: `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` in the `\header`, the PNG beside the score (16 is its height in
  staff spaces), the picture and the name centred on each other at the right margin; or
  over the title, as a `dedication`; LilyPond 2.24 and later print it too,
- words under the music: each top-level `\markup` after it is a paragraph, with room
  between paragraphs: `\justify-string` fills the width (Euterpes also indents its first
  line; LilyPond does not), `\wordwrap-string` sets it ragged, `\fill-line` centers one line,
  `\center-column { ... }` centers several lines kept together, each in its own `\italic`
  or `\bold`; `\with-url` makes a link that opens with a click,

- a preface: a `\bookpart` holding only markups takes pages of its own, `\pageBreak`
  starting the next, with `\box \column` framed and `\justify-line` spread over its
  `line-width`,
- staves hidden while empty, also on the first line, with
  `\with { \override VerticalAxisGroup.remove-first = ##t }`,
- how the bar numbers at the beginnings of the lines look, in `\context { \Score … }`:
  `\omit BarNumber`, and `\override BarNumber` with `font-size`, `font-series`, `font-shape`,
  `self-alignment-X` and `padding`,
- a bar's number where it is not the next in the count: `\set Score.currentBarNumber = #20`,
- a name in the `\header` on several lines: `composer = \markup \right-column { "Franz Schubert"
  "(1797-1828)" }`, or `\column` or `\center-column`,
- the pages' headers and footers (`oddHeaderMarkup`, `oddFooterMarkup`): lines in a `\column` as
  far apart as its `baseline-skip` says, `\pad-markup` for the room around them, `\hspace` before
  a line, and `\if \on-first-page`, `\unless \on-first-page` or `\if \on-last-page`,
- how the lyrics look, in `\context { \Lyrics … }`: `\override LyricText` with `font-size`,
  `font-series` and `font-shape`, and `\override VerticalAxisGroup` with
  `nonstaff-relatedstaff-spacing.basic-distance` (from the staff to the first verse),
  `nonstaff-unrelatedstaff-spacing.padding` (the room to the staff below the words) and
  `nonstaff-nonstaff-spacing.minimum-distance` (from verse to verse),
- where a line of dynamics and hairpins stands, from the middle of the staff:
  `\once \override DynamicLineSpanner.Y-offset = #-6`, and a dynamic moved from its note:
  `-\tweak extra-offset #'(1.5 . 0)\f`,
- how large a tempo mark is and where it stands: `\once \override Score.MetronomeMark.font-size`
  and `extra-offset`,
- how far from the clef the key signatures stand, for the whole score:
  `\override Score.Clef.space-alist.key-signature = #'(minimum-space . 3.5)`.

Slurs, ties, articulations, fermatas, trills and dynamics are drawn on the staff.

What Euterpes does not understand is kept in the text, never deleted, and listed as a problem: underlined in the text, explained when the mouse rests on it, and counted in the bottom bar. The rest of the score still shows and plays. Things the reader keeps but does not draw are not problems.

## Euterpes' own additions

A file may carry data Euterpes alone reads (for example where a picture came from), in two
LilyPond-safe ways:

- **custom `\header` fields**, whose names may be hyphenated (`euterpes-source = "..."`);
  LilyPond keeps unknown header fields without complaint, and
- **no-op functions with plain-string arguments**, defined in a block at the top of the file
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) and called at the top level,
  inside music or around music (`\euterpes-note "from page 12 of the scan"`). The file compiles
  on any LilyPond with no include, and Euterpes keeps each call and its arguments byte for byte.

Both read quietly: they are not problems, and no note is lost to them.

### Silent commands

Where LilyPond has no spelling for what a page needs, Euterpes' own commands say it: no-op
functions that LilyPond runs and ignores, and that Euterpes' engraver follows
([ADR 12](adr/012-silent-commands.md)). A file that calls one defines it in a block Euterpes
writes after `\version`, between `% euterpes-commands: begin` and `% euterpes-commands: end`.
Without the block LilyPond could not run the file, so `check` reports a warning.

| Command | Says |
|---|---|
| `\euterpes-bars "e1 e2 … en"` | Written where a line's first bar begins, like `line-break-system-details`: where the bar line ending each of the line's bars begins, in staff spaces from the left end of its staff lines (after the indent), one number per bar. Each bar's notes are spaced to its width, and the line ends at the last number. |
| `\euterpes-places "x1 x2 \| x3 … xn"` | Written beside `\euterpes-bars`: where the notes of the line stand, bar by bar, with a bar sign between bars. One number for each moment of the bar at which something begins on any staff: the middle of the note heads, or of the rest, in the same staff spaces. A bar with none, or with another count than its moments (one a note was added to), is spaced by Euterpes. |
| `\euterpes-space "n"` | Written at the top level, between scores and markups: `n` staff spaces more room there on Euterpes' page, or less if negative. LilyPond's page does not move; `\vspace` moves both. |

## Two engravers

The staff you edit is Euterpes' own live engraver: quick, and good enough to read and edit. For the page you print, LilyPond engraves the same text better. See [LilyPond engraving](lilypond.md).

## Safety

Euterpes' reader never runs Scheme code. LilyPond does, when it engraves, so do not engrave a score from an untrusted source unless you have read it. See [Privacy](privacy.md#safety-of-score-files).

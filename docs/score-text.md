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

The bundled `euterpes/resources/scores/welcome.ly` (the *Song of Seikilos*, with its words in Greek and in Latin letters) is a larger example.

## What is understood

Euterpes reads the common part of LilyPond, including the seven pieces of the library:

- relative and absolute pitches, in any of LilyPond's note-name languages (also chosen with `\include "english.ly"`),
- chords, ties, slurs, tuplets, grace notes, and several voices and staves (`\new Staff`, `\new PianoStaff`, `\parallelMusic`, `\change Staff`),
- clefs, keys, metres, tempo marks and repeats,
- dynamics, articulations, fermatas, trills and the other common ornaments and marks.

Slurs, ties, articulations, fermatas, trills and dynamics are drawn on the staff.

What Euterpes does not understand is kept in the text, never deleted, and listed as a problem: underlined in the text, explained when the mouse rests on it, and counted in the bottom bar. The rest of the score still shows and plays. Things the reader keeps but does not draw are not problems.

## Two engravers

The staff you edit is Euterpes' own live engraver: quick, and good enough to read and edit. For the page you print, LilyPond engraves the same text better. See [LilyPond engraving](lilypond.md).

## Safety

Euterpes' reader never runs Scheme code. LilyPond does, when it engraves, so do not engrave a score from an untrusted source unless you have read it. See [Privacy](privacy.md#safety-of-score-files).

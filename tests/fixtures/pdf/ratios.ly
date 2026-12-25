\version "2.24.0"
\header { title = "Ratios" }
\score {
  \new Staff \relative c'' {
    \time 4/4 \override TupletNumber.text = #tuplet-number::calc-fraction-text
    \tuplet 3/2 { c4 d e } \tuplet 3/2 { f8 e d } c4 | \tuplet 5/4 { c16 d e f g } \tuplet 6/4 { f16 e d c b a } g2 |
    \tuplet 7/4 { c4 d e f g f e } | \tuplet 11/8 { c16 d e f g a b c b a g } c,2 |
    \override TupletNumber.text = #(tuplet-number::append-note-wrapper tuplet-number::calc-fraction-text (ly:make-duration 3 0))
    \tuplet 3/2 { c8 d e } \tuplet 3/2 { f8 e d } c2 \bar "|."
  }
}

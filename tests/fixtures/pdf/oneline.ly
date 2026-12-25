\version "2.26.0"
% A tambourine's staff of one line between a transposed flute part and a piano's right hand,
% whose low chords stand so close that their ledger lines are cut short.
\header { tagline = ##f }
\paper { indent = 0 ragged-right = ##t }
\score {
  <<
    \new Staff \transpose bes c' { \key ees \major \time 2/4 r8 bes'16 c'' ees''8 d'' | c''2 | }
    \new RhythmicStaff { \time 2/4 r8 c'16 c' c'8 c' | c'8 c' r c' | }
    \new Staff {
      \key ees \major \time 2/4
      r8 <aes bes d'>16 <aes bes d'> <aes bes d'>8 <aes bes d'> | <aes bes d'>8 r r4 \bar "|."
    }
  >>
  \layout { \context { \Score \override SpacingSpanner.spacing-increment = #0.6 } }
}

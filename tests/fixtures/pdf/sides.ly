\version "2.26.0"
\new PianoStaff <<
  \new Staff \relative c'' {
    \time 4/4 \dynamicUp
    c4\p\< d e f\! | g2\f e\pp | \dynamicDown c4\mf d e\< f | g1\! |
  }
  \new Staff \relative c {
    \clef bass \dynamicUp \set Staff.pedalSustainStyle = #'bracket
    c2\sfz\sustainOn c\<\sustainOff\sustainOn | c\!\sustainOff g\fp |
    \set Staff.pedalSustainStyle = #'mixed
    c4\p\sustainOn c \dynamicDown c\f c\sustainOff |
    \tupletDown \tuplet 3/2 { c4 d e } c2 |
  }
>>
\layout { \context { \Score \override SpacingSpanner.base-shortest-duration = #1/32 } }

\version "2.26.0"
\header { title = "Without Metre" }
\score { \new PianoStaff << \new Staff \with { \omit TimeSignature } \relative c'' { \time 4/4 g4 a b c | d2 b | \time 3/4 c4 b a | \time 5/4 g4 a b c d | \time 4/4 g,1 \bar "|." }
\new Staff \with { \omit TimeSignature } \relative c { \clef bass c2 e | g4 f e d | c2. | b2 g2. | c1 } >> \layout { } }
\score { \new Staff \with { \omit BarLine } \relative c'' { \time 2/4 g8 a b c | d4 b | c8 b a g | g2 } \layout { indent = 0 } }

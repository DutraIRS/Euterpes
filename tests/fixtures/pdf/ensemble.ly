\version "2.26.0"
\score {
  \new StaffGroup <<
    \new Staff \with { instrumentName = "Violin 1" shortInstrumentName = "Vl. 1" } \relative c'' { \time 4/4 \key d \major d4 cis b a | g2 fis | \break e4 fis g a | b2 a | \bar "|." }
    \new Staff \with { instrumentName = "Clarinet in B" shortInstrumentName = "Cl." } \relative c' { \key d \major fis4 a g fis | e2 d | cis4 d e fis | g2 fis | }
    \new GrandStaff \with { instrumentName = "Harp" } <<
      \new Staff \relative c' { \key d \major d8 fis a fis e a cis a | b,4 e d2 | a'8 e cis e d fis a fis | d4 g fis2 | }
      \new Staff \relative c { \key d \major \clef bass d2 a | e' b | a d | g, d' | }
    >>
  >>
}

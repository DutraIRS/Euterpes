\version "2.26.0"
#(set-global-staff-size 16)
one = \relative c'' { \key d \major \time 4/4 d4 e fis g | a2 b | cis4 b a g | fis1 \break | R1*4 \break | d4 e fis g | a2 b | cis4 b a g | fis1 \break | R1*4 \bar "|." }
two = \relative c'' { \key d \major R1*4 | a8 b cis d e fis g a | b2 a | g4 fis e d | cis1 | R1*4 | a8 b cis d e fis g a | b2 a | g4 fis e d | d1 }
three = \relative c' { \clef alto \key d \major d2 fis | e d | e4 fis g a | a1 | R1*4 | fis2 e | d e | a4 g fis e | d1 | d4 d e e | fis fis g g | a a g g | fis1 }
four = \relative c { \clef bass \key d \major d2 cis | cis b | a4 b cis e | d1( | a'2 g) | d fis | e gis | a1 | d,2 cis | cis b | a4 b cis e | d1 | a2 g | d' fis, | e' a, | d1 }
\score { << \new StaffGroup << \new Staff \with { instrumentName = "Flute" shortInstrumentName = "Fl." } \one \new Staff \with { instrumentName = "Oboe" shortInstrumentName = "Ob." } \two >>
 \new StaffGroup << \new Staff \with { instrumentName = "Viola" shortInstrumentName = "Va." } \three \new Staff \with { instrumentName = "Cello" shortInstrumentName = "Vc." } \four >> >> \layout { \context { \Staff \RemoveEmptyStaves } } }

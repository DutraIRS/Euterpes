\version "2.26.0"
\new PianoStaff <<
  \new Staff \relative c'' {
    \time 4/4
    \repeat tremolo 8 { c16 e } |
    \repeat tremolo 8 { <c g'>32 e } \repeat tremolo 4 { c16 g } |
    c4:16 d4:32 e2:8 |
    \repeat tremolo 4 { d16 f } e2 |
    \repeat tremolo 2 { c16 a } e4 c2 |
    c'1:32 |
  }
  \new Staff {
    \clef bass
    \repeat tremolo 16 { c32 g } |
    c4:32 c:16 c2 |
    \repeat tremolo 4 { c16 e } \repeat tremolo 4 { d16 f } |
    <c g>1:32 |
    c1:16 |
    c1 |
  }
>>

\version "2.26.0"
<<
  \new Staff \relative c'' {
    \time 4/2 \key f \major
    c\breve | bes1 a2 g | a\breve | g1 g | \cadenzaOn a\longa \bar "|."
  }
  \addlyrics { A -- ve ma -- ri -- a, a -- men, men. }
  \new Staff \relative c' {
    \time 4/2 \key f \major \clef "treble_8"
    a1 c | d1. c2 | c\breve | d1 c | c\longa |
  }
  \new Staff \relative c {
    \time 4/2 \key f \major \clef bass
    f1 a | g f2 c | f\breve | bes,1 c | f\longa |
  }
>>

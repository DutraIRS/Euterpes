% F193
\version "2.24.0"
\new PianoStaff <<
  \new Staff = "up" { s1 }
  \new Staff = "down" { \clef bass \new Voice {
    c4 \change Staff = "up" c''^> d''_> \change Staff = "down" e } }
>>

% F017
\version "2.24.0"
\new PianoStaff <<
  \new Staff = "up" { \ottava #1 c'''4 d''' e''' f''' \ottava #0 }
  \new Staff = "down" { \clef bass \ottava #1 c'4 d' e' f' \ottava #0 }
>>

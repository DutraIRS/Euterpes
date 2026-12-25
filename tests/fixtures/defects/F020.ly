% F020: a beam across two staves; its slope comes from the end notes.
\version "2.24.0"
\new PianoStaff <<
  \new Staff = "up" \relative c'' { \time 2/4 c8[ \change Staff = "down" g d' \change Staff = "up" e'] }
  \new Staff = "down" { \clef bass s2 }
>>

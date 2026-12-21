% F079: a chord split across two staves (cross-staff).
\version "2.24.0"
\new PianoStaff << \new Staff = "up" { \crossStaff { <c' e'>1 } } \new Staff = "down" { \clef bass s1 } >>

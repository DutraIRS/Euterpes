% F138
\version "2.24.0"
\new PianoStaff <<
  \new Staff = "up" { c''4 d'' e'' f'' }
  \new Staff = "down" { \clef bass c4^\markup "simile" d e f }
>>

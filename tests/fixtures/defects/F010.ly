% F010
\version "2.24.0"
\new PianoStaff <<
  \new Staff = "up" { s1 }
  \new Staff = "down" { \clef bass \new Voice {
    \change Staff = "up"
    \once \override TextSpanner.bound-details.left.text = "8"
    c''4\startTextSpan d'' e'' f''\stopTextSpan } }
>>

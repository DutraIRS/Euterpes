% F178: fingering stacks follow the staff of the voice; staves must not collide.
\version "2.24.0"
\new PianoStaff <<
  \new Staff { \clef treble <c''_1 e''_3 g''_5>4 }
  \new Staff { \clef bass <c^1 e^3>4 }
>>

% F171: fingerings of a chord cross-staff sit next to the heads.
\version "2.24.0"
\new PianoStaff <<
  \new Staff = "up" { \clef treble s1 | }
  \new Staff = "down" { \clef bass \autoBeamOff
    \change Staff = "up" <c'_1 e'^3>4 \change Staff = "down" <c e>^1 s2 }
>>

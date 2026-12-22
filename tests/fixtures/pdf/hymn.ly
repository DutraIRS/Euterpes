\version "2.24.0"
\paper { indent = 0 }
\new PianoStaff \with { \consists "Span_stem_engraver" } <<
  \new Staff \fixed c' <<
    \new Voice = "high" { \voiceOne g2( a) | g4 g a a | g1 | \oneVoice d8 d d d e4 e | }
    \new Voice = "low" { \voiceTwo e4 f f e | e e f f | e2 d | s1 | }
  >>
  \new Lyrics \lyricsto "low" { One two three four, five six se -- ven, eight nine. }
  \new Lyrics \lyricsto "low" { Un deux trois quatre, cinq six sept __ _ huit neuf. }
  \new Staff \fixed c {
    \clef bass c1 | c2 d | c1 |
    \autoBeamOff \stemUp \crossStaff { a8 a a a } g2 |
  }
>>

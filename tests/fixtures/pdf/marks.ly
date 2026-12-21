\version "2.24.0"
\paper { indent = 0 tagline = ##f }
\score {
  \new PianoStaff <<
    \new Staff {
      \clef treble \time 4/4
      c''4-.\p d''4->\< e''4-- f''4\! |
      g''2\fermata\mf \ottava 1 c'''4 d'''4 \ottava 0 |
      <c'-1 e'-3 g'-5>2\> e''4-2 c''4\!\pp \bar "|."
    }
    \new Staff {
      \clef bass
      c2\sustainOn g2\sustainOff |
      c1 |
      c2 g,2 \bar "|."
    }
  >>
}

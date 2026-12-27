\version "2.26.0"

\header {
  title = "Cancion de Cuna"
  composer = "Johannes Brahms (1833-1897)"
}

\score {
  <<
    \new Staff \fixed c' {
      \time 3/4 \clef treble \repeat volta 2 { \partial 4 e8\turn e |
      g4. e8 e4 |
      g2 e8 g |
      c'4 b4. a8 |
      a4 g d8 e |
      f4 d d8 e |
      f4 r d8 f |
      b a-. g4 b |
      c' r c8~ c |
      c'2 a8 f |
      g2 e8 c |
      f4 g a |
      e8 g4. c8 c |
      c'2 a8 f |
      g2 e8 c |
      f g16( f) e4 d |
      c2 r4 |
      }
    }
    \addlyrics { N.C.CEm _ _ _ _ CEm _ _ CEm _ _ DmG _ _ _ DmG _ _ _ DmG _ _ _ G _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ F _ _ c _ _ Dm _ EmG7 _ C }
    \addlyrics { _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ Mutopia _ _ Typeset _ using LinPond _ Diego _ GuiIIen _ Mutopia -- _ "2014/08/05" -- _ _ "481" }
    \addlyrics { _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ Placed in the public domain by the typesetter _ _ free to _ distribute, _ modify, and }
  >>
  \layout { }
  \midi { }
}

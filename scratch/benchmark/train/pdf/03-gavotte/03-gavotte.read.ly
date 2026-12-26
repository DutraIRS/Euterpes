\version "2.26.0"

\header {
  title = "Gavotte"
  subtitle = "from the Aylesford Pieces"
  composer = "Georg Friedrich Händel (1685-1759)"
  copyright = "Public Domain"
}

\score {
  <<
    \new PianoStaff <<
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \time 4/4 \clef treble \key g \major \repeat volta 2 { \partial 4 g8 a |
          b4-. a8 g d'4 e'8 fis' |
          g'2. g'8 fis' |
          fis' e' e' d' d' c' c' b |
          a2. g8 a |
          b4-. a8 g d'4-. e'8 fis' |
          g'2. a'8 g' |
          fis'4-. e'8 d' fis'4-. e'8 d' |
          d'2. r4 |
          } \repeat volta 2 { fis'8 g' r2. |
          a'4 g'8 fis' g' fis' g' a' |
          b'2. b'8 dis' |
          e' dis' e' fis' g'4 fis'8 e' |
          e'2. g'8 fis' |
          fis' e' e' d' d' c' c' b |
          c'2. e'8 d' |
          d' c' c' b b a a g |
          fis2. g8 d |
          e4-. a8 e fis4-. b8 fis |
          g4-. c'8 g a4 d'8 a |
          b4 a8 g b4 a8 g |
          g2. r4 |
          }
        }
        \new Voice { \voiceTwo
          \repeat volta 2 { s4 |
          s2 b4 a |
          b2. d'4 |
          s g fis g |
          fis2. s4 |
          s2 b4 a |
          b2. e'4 |
          <a d'> b <a d'> <a cis'> |
          <fis a>2. s4 |
          } \repeat volta 2 { d'~ s2. |
          d'1 |
          d'2. b4~ |
          b c' b <a dis'> |
          <g b>2. d'4 |
          g g fis g |
          e2. b4 |
          fis g d cis |
          d2. fis,8 d |
          c4 a,8 e d4 b,8 fis |
          b,4 c8 g d4 d8 a |
          g fis e4 <d g> <c fis> |
          <b, d>2. s4 |
          }
        }
      >>
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \clef bass \key g \major \repeat volta 2 { r4 |
          g,-. g,,-. g,-. fis,-. |
          e,-. e,,-. e,-. b,,-. |
          c,-. b,,-. a,,-. g,,-. |
          d,-. a,,-. d,,-. r |
          g,-. g,,-. g,-. fis,-. |
          e,-. e,,-. e,-. cis,-. |
          d,-. g,-. a,-. a,,-. |
          d,-. a,,-. d,,-. r |
          } \repeat volta 2 { d~ r2. |
          d1 |
          g,4-. g,,-. g,-. b,-. |
          c-. a,-. b,-. b,,-. |
          e,-. e,,-. e,-. b,,-. |
          c,-. b,,-. a,,-. g,,-. |
          a,,-. e,-. a,-. g,-. |
          a,-. g,-. fis,-. e,-. |
          d,-. d,,-. d,-. b,,-. |
          c,-. c,,-. d,-. d,,-. |
          e,-. e,,-. fis,-. fis,,-. |
          g,-. c,-. d,-. d,,-. |
          g,-. d,-. g,,-. r |
          }
        }
        \new Voice { \voiceTwo
          \repeat volta 2 { s4 |
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          } \repeat volta 2 { d,4 s2. |
          fis,4 d,-. e,-. fis,-. |
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          }
        }
      >>
    >>
  >>
  \layout { }
  \midi { }
}

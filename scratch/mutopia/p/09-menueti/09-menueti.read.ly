\version "2.26.0"

\header {
  title = "Menuet I"
  subtitle = "from the Aylesford Pieces"
  composer = "Georg Friedrich Händel (1685-1759)"
  copyright = "Public Domain"
}

\score {
  <<
    \new PianoStaff <<
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \time 3/8 \clef treble \key f \major \repeat volta 2 { <f d'>8 a <a f'>-. |
          <a e'> a <a g'>-. |
          <a f'>-. <bes g'>16 f' <g e'> d' |
          <a cis'> d' e'8 a-. |
          a16 bes <f c'>8-. <e bes>-. |
          <f a> <g c'>-. <a f'> |
          a-. bes16 a g a |
          f4. |
          } \repeat volta 2 { <a f'>8 c' <c' a'>-. |
          <c' g'> c' <c' bes'>-. |
          <c' a'>-. bes'16 a' g' f' |
          e' f' g'8-. <g c'>-. |
          <a d'>16 e' <d' f'>8-. <c' e'>-. |
          <f d'> <d' g'> <a d' f'>-. |
          <g bes e'>-. <f a d'>-. <e a cis'>-. |
          } \alternative { { <f a d'>4.-. |
          } { <f a d'>\fermata |
          } } \bar "|."
        }
        \new Voice { \voiceTwo
          \repeat volta 2 { s4. |
          s |
          s |
          s |
          s |
          s |
          f8 d e |
          s4. |
          } \repeat volta 2 { s |
          s |
          s |
          s |
          s |
          s |
          s |
          } \alternative { { s |
          } { s |
          } }
        }
      >>
      \new Staff \fixed c' {
        \clef bass \key f \major \repeat volta 2 { d,8-. f,-. d,-. |
        cis,-. cis-. a,-. |
        d-. g,-. bes,-. |
        a,-. a,,-. g,-. |
        f,-. a,-. g,-. |
        f,-. e,-. d,-. |
        c,-. bes,,-. c,-. |
        f,,-. f,-. e,-. |
        } \repeat volta 2 { f,-. a,-. f,-. |
        e,-. e-. c-. |
        f-. e-. d-. |
        c-. c,-. e,-. |
        f,-. d,-. a,-. |
        bes,-. bes,,-. f,-. |
        g,-. a,-. a,,-. |
        } \alternative { { d,-. a,-. g,-. |
        } { d,4.\fermata |
        } }
      }
    >>
  >>
  \layout { }
  \midi { }
}

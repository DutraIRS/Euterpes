\version "2.26.0"

\header {
  title = "Kinderscenen"
  subtitle = "Von fremden Ländern und Menschen"
  composer = "Robert Alexander Schumann"
  opus = "Kinderscenen"
  copyright = "Public Domain"
}

\score {
  <<
    \new PianoStaff <<
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \time 2/4 \clef treble \key g \major \repeat volta 2 { b4 \tuplet 3/2 { g' } \tuplet 3/2 { r8 } |
          fis'8.(-. e'16 d'4) |
          b g' |
          fis'8.(-. e'16 d'4) |
          b g' |
          e'8. d'16 c'4 |
          a d' |
          b2 |
          } <g b>4\p <a c'> |
          <fis a> s |
          <e g> <e a> |
          <dis fis> s |
          e( fis |
          g8. a16 s4 |
          d')(\p g' |
          fis'8. e'16 d'4) |
          b(-. g' |
          fis'8. e'16)( d'4) |
          b(-. g' |
          e'8.\caesura d'16 c'4 |
          a-. d' |
          b2) |
          \bar "|."
        }
        \new Voice { \voiceTwo
          \repeat volta 2 { s2 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          } s |
          s |
          s |
          s |
          s |
          s4 s16 b8.-. |
          s2 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
        }
        \new Voice { \voiceThree
          \repeat volta 2 { s4 ges8 s |
          s4 fis8 s |
          s4 g8 s |
          s4 fis8 s |
          s4 g8 s |
          s4 g8 s |
          s4 g8 s |
          s4 g8 s |
          } s4 e8 s |
          s4 d8 <g b> |
          s4 c8 s |
          s4 b,8 <d g> |
          s4 c8 s |
          s4 s16 d8 s16 |
          s4 g8 s |
          s4 fis8 s |
          s4 g8 s |
          s4 fis8 s |
          s4 g8 s |
          s4 g8 s |
          s4 g8 s |
          s4 g8_"2" s |
        }
      >>
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \clef bass \key g \major \repeat volta 2 { s2 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          } s |
          s4 d,8.-. c,16 |
          s2 |
          s4 b,,8. a,,16 |
          s2 |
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
        \new Voice { \voiceTwo
          \repeat volta 2 { b,8 d s4 |
          a,8 d s4 |
          b,8 d s4 |
          a,8 d s4 |
          b,8 d s4 |
          g,8 e s4 |
          g,8 c s4 |
          d,8 b, s g,-. |
          } e, b, s4 |
          d,8 a, s4 |
          c,8-. g, s4 |
          b,,8 fis, s4 |
          c,8 g, s4 |
          b,,8.)(-. g,8) s8. |
          b,8 d( s4 |
          a,8 d s4 |
          b,8 d( s4 |
          a,8 d s4 |
          b,8 d s4 |
          g,8 e s4 |
          g,8 c s4 |
          d,8 b, s4 |
        }
        \new Voice { \voiceThree
          \repeat volta 2 { g,8 r cis,4 |
          d,8 r fis, r |
          g, r cis, r |
          d, r fis, r |
          g, r <b,, g,~> r |
          <c, g,> r e, r |
          d,4-. r8 r |
          g,,-.\sustainOn \tuplet 3/2 { r } \tuplet 3/2 { s4.. } |
          } e,4( a,, |
          s4. b,,8-. |
          c,4( fis,, |
          s4. g,,8 |
          c,4( c, |
          s8. a,,8)\sustainOn g,,\sustainOff a,16 |
          g,8-. s4. |
          d,8 r fis, r |
          g, s4. |
          d,8 r fis, r |
          g, r <b,, g,~> r |
          <c, g,> r e, r |
          d, r fis, c |
          <g,, d,>2\sustainOn |
        }
        \new Voice { \voiceFour
          \repeat volta 2 { s4 bes,8 e |
          s4 c8 d |
          s4 bes,8 e |
          s4 c8 d |
          s4 g,8 d |
          s4 g,8 c |
          s4 \grace d,8 fis, c |
          s2 |
          } s4 a,,8 a, |
          s4. b,,8) |
          s4 fis,,8 fis, |
          s4. g,,8) |
          s4 d,8 a,( |
          s2 |
          s4 bes,8 e |
          s4 c8 d |
          s4 bes,8 e |
          s4 c8 d |
          s4 g,8 d |
          s4 g,8 c |
          s2 |
          s8 b,4~ b,8\sustainOff |
        }
        \new Voice { \voiceFour
          \repeat volta 2 { s2 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          } s |
          s |
          s |
          s |
          s |
          s |
          s4 cis,8) r |
          s2 |
          s4 cis,8) r |
          s2 |
          s |
          s |
          s |
          s |
        }
      >>
    >>
  >>
  \layout { }
  \midi { }
}

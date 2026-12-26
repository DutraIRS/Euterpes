\version "2.26.0"

\header {
  title = "PPPP"
  subtitle = "P"
  composer = "PPP"
  opus = "dim."
}

\score {
  <<
    \new PianoStaff <<
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \numericTimeSignature \time 2/2 \clef treble d'8(-- a\p r2. |
          \tempo "Vivace" 2 = 63 c'8-- g d d'-. e'-> a' g'-> e' |
          s1 |
          f'4-- c' g g'8-. a'-> |
          f'4-- c' g g'8-- d'-. |
          e'4 c' f d'8 e' |
          d'4 c' f c'8 d' |
          e'4 c'-- f-- c'\f |
          e' b-- g s |
          R1 |
          g'4-. d' g e'8 g |
          e'4 b e s |
          s1 |
          fis'4 a s2 |
          e'4-- g s2 |
          s1 |
          s2.. e'8 |
          d' g d e' g d' g d |
          <g g'>4 d' g <a a'>8 d' |
          s1 |
          s |
          <c c'>8 g d d' e' a' g' e' |
          \clef bass <c c'>4 g-. d <d d'>8 a |
          c4 g,-. d, d8 a, |
          c4 g, c, d8 a, |
          r4 \grace e,4~ <e, g, b, e> r2 |
          \bar "|."
        }
        \new Voice { \voiceTwo
          s1 |
          s |
          c'8 g d d' a-. c' g c |
          s1 |
          s |
          s |
          s |
          s |
          s2 d'8 b-. g'-. d' |
          g'4 d' g a'( |
          s1 |
          s2 b'4 s |
          s8 e'4 b'8 e' a' e' a) |
          s c'4 s2 s8 |
          s4 bes dis'8-. e' g' f' |
          s2.. e'8 |
          d' fis d e' fis d' fis d |
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
        }
        \new Voice { \voiceThree
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2 a'4 b' |
          s1 |
          s2.. e'8\pp |
          s1 |
          s4 eis'8-._"cresc.—" fis' a' g' b)-- f'((-- |
          s1 |
          d'8 as d e' g-- d' g d |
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
        }
        \new Voice { \voiceFour
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2. e'4) |
          s1 |
          s |
          s |
          s2.. a8)) |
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
          s |
        }
        \new Voice { \voiceFour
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
          s |
          a'4 b s2 |
          s1 |
          s |
          s |
          s |
          s |
          s |
          s4 g' s d' |
          s g'-. s d' |
          s1 |
          s |
          s |
          s |
          s |
        }
        \new Voice { \voiceFour
          s1 |
          s |
          s2.. g'8)(-- |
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
          s |
          s |
        }
      >>
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \numericTimeSignature \clef bass s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2. g,,4 |
          s1 |
          s |
          s2. a,,8( e, |
          d \grace d,4(-. g,,8) f,) a,,( e, c \grace d,4(( g,,8)) e,) |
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
          s |
          s |
        }
        \new Voice { \voiceTwo
          s8 g,,4 s2 s8 |
          f,4 s2. |
          f,4 s2. |
          bes,4 s2. |
          bes,4 s2. |
          a,4 s2. |
          R1 |
          a,,4( f, c) r |
          f, b, b,-. f, |
          f, g, r g,, |
          f, g, s2 |
          b,4 d r r |
          s1 |
          s |
          bes,4( g,) d,,8( d, a, d |
          d,4 c) g,, g,( |
          d, c) a,, fis,( |
          d, c) g,, g,( |
          f, b, d r8 s |
          <g,, f, g,>4 s g, s |
          <g,, f, g,> s g, s |
          <f, g,> g,, s2 |
          <f, g,>4( g,,) s2 |
          g,,4) s2. |
          g,,4) s2. |
          s4 <e, g, c e> r2 |
        }
        \new Voice { \voiceThree
          s1 |
          s8 g,4 s2 s8 |
          s g,4) s2 s8 |
          s2. r4 |
          s2. f,,4 |
          s2. r4 |
          f, s2. |
          s1 |
          s |
          s |
          s2.. g,,8 |
          s1 |
          s |
          c8 a,) e,,( e, b, r g,) cis, |
          s1 |
          s8 as,4( r8\sustainOn s2 |
          s8 fis,4 r8 s2 |
          s8 g,4 r8 s2 |
          s2.. g,,8 |
          s1 |
          s |
          s4. d4 s4. |
          s1 |
          s2. e,4( |
          s2. e,4 |
          s1 |
        }
        \new Voice { \voiceFour
          s1 |
          s2 s8 r4 g,,8( |
          s2 g,,4 g,-. |
          s1 |
          s2.. c,8 |
          s1 |
          s2. r4 |
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2 s8 d,4 b,8( |
          s2 s8 d,4 b,8( |
          s2 s8 d,4 g,,8 |
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
        }
        \new Voice { \voiceFour
          s1 |
          s |
          s2 s8 e,4 s8 |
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
          s |
          s2.. c8) |
          s2.. c8) |
          s2.. c8) |
          s1 |
          s |
          s |
          s |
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

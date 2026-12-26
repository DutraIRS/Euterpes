\version "2.26.0"

\header {
  title = "Kinderscenen"
  subtitle = "Traümerei"
  composer = "Robert Alexander Schumann"
  opus = "Kinderscenen"
  copyright = "Public Domain"
}

\score {
  <<
    \new PianoStaff <<
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \time 4/4 \clef treble \key f \major \partial 4 c4(\p |
          \repeat volta 2 { f2~-> f8)\p\<^\markup { \italic "2" } e( f a |
          c' f')\! f'2( e'8 d' |
          c' f') g( a bes-. d') f( <e g> |
          <f a>-. c' <e g>2 r4 |
          f2~ f8\< e( f a |
          c'( a'))\! a'4.( g'8 f' e' |
          f' a' d' f')(-. e'4. es'8 |
          d'4-. \tuplet 3/2 { e')(-. } \grace c'4~-. \tuplet 3/2 { c'2) } s4 |
          } f2~^"(a tempo)" f8)\< e((-. f)) a(\! |
          c'-. es') es'2( d'8 c' |
          bes d' g a)( bes4)( s |
          g4.(-. d8~ d4) r8 f( |
          bes2~ bes8) a(-. bes d' |
          f' bes')-^ bes'2( a'8) g' |
          f' a' d'( e'-. f'4. e'8 |
          d'4. a8~^\markup { \bold "3 r1" } a4 g) |
          \grace c4( f2~)^\markup { \bold "25(a tempo" } f8\< e(-. f a |
          c' f')\! f'2( e'8 d' |
          c' f') g( a bes d') f-. <e g> |
          \key f \major <f a>-. c' <e g>2 r4 |
          f2~ f8)\< e( f a |
          c' a')(\caesura\! a'4.(-.^"ritardando" g'8 f' d'^"3 2" |
          c' f') g(-. a bes d') g(( <fis a> |
          <g bes> d') d( <c e> <c f>2) |
          \bar "|."
        }
        \new Voice { \voiceTwo
          s4 |
          \repeat volta 2 { r <f, c>2. |
          r4 f2.~ |
          f4 e2 c4~ |
          c c2 s4 |
          r <f, c>2. |
          r4 <g a~>2 s4 |
          a4. as4( s4. |
          f2) s |
          } r4 <f, c>2. |
          c'8 bes a2 a4 |
          g4. es8 d g bes, c)( |
          s4. c8 bes,4 s |
          r <bes, f>2. |
          f'4 e'2 e'4 |
          d'4. bes8( a d')( f g^"4 35" |
          f a s2. |
          s1 |
          r4 f2.~ |
          f4 e2 c4 |
          c c2 s4 |
          r <f, c>2. |
          r4 <f~ g d'>2. |
          f4 e2 d4~ |
          d bes, a,2\fermata |
        }
        \new Voice { \voiceThree
          s4 |
          \repeat volta 2 { s1 |
          s |
          s |
          s |
          s |
          s |
          s2 g8 c' e fis |
          s4. s32 s128 e4 r8 c(-. s16 s64 } s1 |
          s |
          s2.. a8 |
          s1 |
          s |
          s |
          s |
          s4. g8( f4) e |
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
          s4 |
          \repeat volta 2 { s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          } s |
          s2 s8 fis s4 |
          s1 |
          s |
          s |
          s2 s8 cis' s4 |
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
      >>
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \clef bass \key f \major s4 |
          \repeat volta 2 { r1 |
          s |
          s |
          s |
          r |
          s |
          s |
          s |
          } r |
          s |
          s |
          s |
          s |
          s |
          s |
          s4 d8) <cis e> d4 c8 r |
          r1 |
          s |
          s |
          \key f \major s |
          r |
          s |
          s |
          s |
        }
        \new Voice { \voiceTwo
          r4 |
          \repeat volta 2 { s1 |
          <f,, c, a,>4\sustainOn\sustainOff d2( c8 bes, |
          a,4) bes,8(-. a, g,4) f,8(-. g, |
          a,4 g,2) s4 |
          s1 |
          <f,, c, a,>4) e2. |
          d4. s2 s8 |
          b, g a, b, s2 |
          } s1 |
          r8 c, d,2~ d,8 fis, |
          g,4. <c, fis,>4 s4. |
          bes,8-. d g,) a,~ a, g, g,, a,, |
          bes,,,4)-.\sustainOn <f, d>2.\sustainOff |
          r8 g,-. a,2~-. a,8\< cis-.\! |
          d4. <g, cis>8 <a, d>4. bes,8 |
          s1 |
          s |
          s4 \grace bes,,8 \grace f,8~ f,2.\sustainOff |
          c,4 c,2 a,,8 c, |
          a,4( g,2) s4 |
          s1 |
          <f,, c, a,>4)\sustainOff <g,, b,, b,>2.\fermata\sustainOn\sustainOff |
          <c, a, c>4 bes,8(-. a, g,4) s |
          <g, bes,>-. c,\sustainOn s2 |
        }
        \new Voice { \voiceThree
          s4 |
          \repeat volta 2 { s1 |
          s4 \grace bes,,16 \grace f,16~ f,2.\sustainOff |
          c,4 c,2\p a,,8(\< c, |
          f,4)\! c, d, c,8 bes,, |
          s1 |
          s4 \grace cis,8 \grace a,8~ a,2.~\sustainOff |
          <d, a,>4. <f, c~>8 <g, c>4. a,8 |
          g,2 s |
          } s1 |
          s8 g, fis,( a, d~) s4. |
          d s2 s8 |
          d,4. d,8~( d, g, g,, a,, |
          s1 |
          s8 d cis(-. e a~) s4. |
          a s2 s8 |
          a,2~ a,8 bes,~ bes, c, |
          s1 |
          <f,, c, a,>4)\sustainOn\sustainOff d2( c8 bes, |
          a,4)-. bes,8( a, g,4) f,8-. g, |
          f,4-. c,(( d,) c,8 bes,, |
          s1 |
          s |
          s4 c,2 <bes,, g,>8 <d, a,> |
          s4 <c,~ g,> <f,, c,>2\fermata |
        }
        \new Voice { \voiceFour
          s4 |
          \repeat volta 2 { s1 |
          s |
          s |
          s |
          s |
          s |
          s2.. c8(-. |
          s4. s32 s128 c8) r r4 s16 s64 } s1 |
          s |
          s2 <d, g,>4. es,8 |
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
          s4. c,,4\sustainOff s4. |
        }
        \new Voice { \voiceFour
          s4 |
          \repeat volta 2 { s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s4. s32 s128 c,8( d, bes,, g,, s16 s64 } s1 |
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
    >>
  >>
  \layout { }
  \midi { }
}

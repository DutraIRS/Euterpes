\version "2.26.0"

\header {
  title = "Vals no. 3"
  composer = "J. Brahms (1833-1897)"
  opus = "Op. 39"
}

\score {
  <<
    \new Staff \with { instrumentName = "Solo guitar" } \fixed c' <<
      \new Voice = "staff1voice1" { \voiceOne
        \time 3/4 \clef "treble_8" \key f \major \repeat volta 2 { r4 a4. e8 |
        e4. a,8 a, e |
        a4. e8 e( f) |
        e4. a,8 a, d |
        a4. <c e>4 g8 |
        g4. f8 bes, f |
        \key c \major e4. d8 c-.^\markup { \bold "4" } c' |
        } \alternative { { g4 <b, d> <b, d gis> |
        } { <g,, b, d>4. a,,8 g,, f,, |
        } } \repeat volta 2 { g4. <e, g, b,>4 f8 |
        d'4. b8 g-. f |
        e4. d8 c c' |
        b4. g8 e d |
        c e c' \tuplet 3/2 { b r <c a> } s |
        r d a <a, f> r <b, d> |
        r e c' <c e> b <d e>-. |
        } \alternative { { r c e c'( b a) |
        <g,, b, d>4. a,,8 g,, f,, |
        } { r4 <c e a>\fermata r |
        } } \bar "|."
      }
      \new Voice { \voiceTwo
        \repeat volta 2 { s4 a,, <a, c> |
        a,, <e, a,> r |
        a,, <a, c> <a, c> |
        d, <f, a,> r |
        c, s2 |
        bes,,4 <f, g,> <f, g,> |
        d, <g, b,> fis, |
        } \alternative { { g,,4. f,,8 e,, e, |
        } { s2 a4 |
        } } \repeat volta 2 { e,, s2 |
        g,4^"2 1" <g, b,> g, |
        c, <e, g,> <e, g,> |
        e,,-. <g, b,> <g, b,> |
        a,,4. b,,8 s4 |
        a,4. f,8 d,4 |
        c,2 d,4 |
        } \alternative { { a,,2 s4 |
        s2 a4 |
        } { a,,2.-. |
        } }
      }
      \new Voice { \voiceThree
        \repeat volta 2 { s2. |
        s |
        s |
        s |
        s |
        s |
        s |
        } \alternative { { s |
        } { s |
        } } \repeat volta 2 { s |
        s |
        s |
        s |
        s4.. s64 a,,4 s32 s128 s2. |
        s |
        } \alternative { { s |
        s |
        } { s |
        } }
      }
    >>
    \new Lyrics \lyricsto "staff1voice1" { _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ I _ _ _ _ P. _ Bozzo }
    \new Lyrics \lyricsto "staff1voice1" { _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ in _ by _ the _ _ free to _ modify, _ and perform }
  >>
  \layout { }
  \midi { }
}

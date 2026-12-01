\version "2.26.0"

\header {
  title = "Piano Concerto No. 2, I. Moderato"
  composer = "Sergei Rachmaninoff"
  opus = "Op. 18"
  source = "A public-domain printed score, read by the PDF import of Euterpes"
  copyright = "Public domain"
}

\score {
  <<
    \new Staff \with { instrumentName = "Flauti" } \fixed c' {
      \time 2/2 \clef treble \tempo "Moderato" 4 = 80 \key es \major R1 |
      R |
      R |
      R |
      R |
      R |
      R |
      R^\markup { \bold "rit." } |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      \key es \major R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      \key c \major R |
      R |
      R |
      R |
    }
    \new Staff \with { instrumentName = "Oboi" } \fixed c' {
      \clef treble \key es \major R1 |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      \key es \major R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      \key c \major R |
      R |
      R |
      R |
    }
    \new Staff \with { instrumentName = "Clarinetti in B♭" } \fixed c' {
      \transposition bes \clef treble \key f \major R1 |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      \key es \major R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      \key c \major R |
      R |
      R |
      R |
    }
    \new Staff \with { instrumentName = "Fagotti" } \fixed c' {
      \clef bass \key es \major R1 |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      \key es \major R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      \key c \major R |
      R |
      R |
      R |
    }
    \new Staff \with { instrumentName = "Corni in F" } \fixed c' {
      \transposition f \clef treble R1 |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      \key es \major R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      \key c \major R |
      R |
      R |
      R |
    }
    \new Staff \fixed c' {
      \clef treble R1 |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      \key es \major R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key f \major R |
      R |
      R |
      R |
      \key c \major R |
      R |
      R |
      R |
    }
    \new Staff \with { instrumentName = "Trombe in B♭" } \fixed c' <<
      \new Voice { \voiceOne
        \transposition bes \clef treble R1 |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key f \major R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key f \major R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key f \major R |
        R |
        R |
        R |
        R |
        \key es \major R |
        R |
        R |
        R |
        \key f \major R |
        R |
        R |
        R |
        \grace d1 r |
        bes2( a |
        bes) bes,4( r |
        r4. r2 r8 |
        \key f \major r1 |
        r |
        r |
        f2 e |
        e-- es |
        e(-- d |
        r1 |
        r |
        \key f \major d4 r2 r4 |
        R1 |
        R |
        R |
        \key c \major R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        d2 s |
        s1 |
        s |
        s |
        s |
        cis\f |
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
    \new Staff \with { instrumentName = "Tromboni" } \fixed c' <<
      \new Voice { \voiceOne
        \clef tenor \key es \major R1 |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \clef treble \key f \major R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key f \major R |
        R |
        R |
        R |
        bes,4\> c\! r2 |
        d\< bes\f |
        bes a\caesura |
        g4( f r2 |
        \key f \major d2. e4 |
        cis8\p r r2 r4 |
        R1 |
        R |
        R |
        \clef bass \key es \major R |
        R |
        R |
        R |
        \key f \major R |
        R |
        R |
        R |
        \key es \major f,2( g,4 as, |
        \grace bes,\breve) s1 |
        as,2( as,,) |
        \grace as,,1 r |
        \key es \major bes,,\> |
        c,-- |
        c,\p\< |
        f, |
        b,,2( bes,, |
        <bes,, g,>-. as,,) |
        \grace as,,\breve-.\< r1 |
        g,, |
        c,4-. r r2 |
        R1 |
        \grace c,\breve s1 |
        d, |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        s2 e(\! |
        f d~) |
        d s |
        d4^\markup { \bold "I Clar." } s2. |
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
        \grace f,,1 s |
        fes,,2( es,,) |
        \grace as,,\breve s1 |
        \grace d,,1 s |
        g,,\> |
        s |
        f,,\p\< |
        g,,\f |
        s |
        s |
        \grace des,,1 s |
        g,,\> |
        c,( |
        f,,) |
        fis,,(\p |
        g,,)\> |
        s |
        s |
        s |
        s |
      }
    >>
    \new Staff \with { instrumentName = "Tuba" } \fixed c' <<
      \new Voice { \voiceOne
        \clef bass \key es \major R1 |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \clef treble \key f \major R |
        R |
        R |
        R |
        bes,4)^\markup { \bold "1 Clar." } c a,2 |
        d4(\< e)( des2(\f |
        f2.)-. bes,4~)\> |
        bes,2( a,) |
        \key f \major c4 bes,\! r2 |
        d2.(\ff e4) |
        d2.( e4) |
        d2. c4 |
        \clef bass \key es \major R1 |
        r2 fes,\f |
        c)( bes, |
        <f, as,> s |
        \key es \major <c, es, es,>( a,,4 d, |
        R1 |
        R |
        R |
        R |
        \clef treble R |
        R |
        R |
        R |
        r |
        r |
        R |
        \grace fes4( <bes, d d>2) a4 r |
        \key c \major R1 |
        R |
        es'2( d' |
        \grace cis'1)-> r |
        c'\> |
        b-. |
        \grace des'4(-- c'1) |
        b4 a s2 |
        a as-- |
        <f a> r |
        r1 |
        f-. |
        g2 fis4)( f |
        e2 e |
        e1 |
        d4 r2 r4 |
        r2 \grace g1 r2 |
        r1 |
        d( |
        d2 d4 r |
      }
      \new Voice { \voiceTwo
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
        <bes, d>2 c |
        g,\> s |
        s1 |
        R |
        R |
        s |
        s2 b,( |
        es, e,\> |
        f, g,, |
        s2. d,8) r |
        g,,) r r2 s4 |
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
        bes\f |
        \grace a1 s |
        \grace as1 s |
        s |
        g\p |
        \grace <es g>4 f1\f |
        d2.( des4) |
        des1(-. |
        s |
        s |
        d( |
        bes,2) e( |
        bes,1\p |
        a,4) s2. |
        s1 |
        s |
        s |
        b,2~) b,4 s |
      }
    >>
    \new Staff \with { instrumentName = "Timpani" } \fixed c' <<
      \new Voice { \voiceOne
        \clef bass R1 |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \clef treble \key f \major R |
        d2.(--\ff e4) |
        d4.( e4) r4. |
        d( c4 r4. |
        \clef bass \key es \major R1 |
        r2 <as,, f,>(\f |
        <g,, es, g,> <f,, b,,>) |
        c,1 |
        \key es \major \grace c,1\> \tuplet 3/2 { as,,2\! } \tuplet 3/2 { r1 } |
        R |
        R |
        R |
        \clef treble \key c \major R |
        r2 r4 f |
        <g bes>2 g |
        <es g> \grace c4. fis2\sustainOn |
        g4-. r2 s4 |
        R1 |
        R |
        R |
        R |
        \clef bass \key es \major R |
        R |
        R |
        R |
        r |
        r |
        b,,( |
        b,,2 <c, e,> |
        \clef treble R1 |
        R |
        es'2\f d'-. |
        \grace c'1\ff r |
        \grace c'1 r |
        es'2( d'4-. r |
        c'1) |
        R |
        a2\sustainOn as8 s4. |
        a2-. g4 r |
        g2--\< r |
        f1--\> |
        g4 r r2 |
        R1 |
        R |
        R |
        \clef bass \key es \major c,4(\p f,2) r4 |
        f,2 s |
        bes,4) r2 s4 |
        R1 |
      }
      \new Voice { \voiceTwo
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
        R |
        s |
        s |
        s |
        s |
        s |
        es,,2 r |
        s1 |
        s |
        s |
        s |
        s |
        s2 a |
        g g(\> |
        <d es>) s |
        bes,2. r8 s |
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
        f,,2) s |
        s1 |
        s |
        s |
        s |
        \grace f1\> s |
        \grace f1-. s |
        g\p\< |
        bes4\f a2 s4 |
        R1 |
        a2 s |
        s1 |
        s |
        g4-- s2. |
        s1 |
        s |
        s |
        c,4 r2 s4 |
        r8 g,4( as, s4. |
        R1 |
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
        s2. <f a>4 |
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
        s2 as |
        s1 |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        R |
        s |
        s |
      }
    >>
    \new PianoStaff <<
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \clef treble r1 |
          r |
          r4*4 |
          r1 |
          \grace a1-. r |
          r |
          r4*4 |
          \grace c'1-> s |
          \grace c'1-> r |
          \clef treble \key es \major s |
          s |
          r |
          s |
          s |
          r2 r |
          s1 |
          s |
          \key es \major s |
          s |
          s |
          s |
          s |
          s |
          r |
          s |
          \key es \major r4 es'2.( |
          <bes es' g'>4\mf bes8 es' g' <f' as'>4 as8( |
          as' f' es' f' d' as) r4 |
          s1 |
          s |
          s |
          c'8 f es f)( es c r4 |
          s1 |
          s2 d4 s |
          \key es \major r8 s2.. |
          <b f'>4 f) s2 |
          r8 s2.. |
          <c' g'>4 g) s2 |
          r8 r2.. |
          r8 s2.. |
          s1 |
          s |
          \key es \major s |
          s |
          s |
          s |
          s |
          r |
          s |
          s |
          \key es \major s |
          s |
          <c es>4 r2 d4 |
          <g, b,> r2. |
          <e, bes, c>4\p s2 as4)( |
          as s2. |
          bes2 s |
          as2. f8 des |
        }
        \new Voice { \voiceTwo
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          as-. |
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
          s |
          s |
          s |
          s |
          s4.. <b, f>4 <b, f>8 f( <b f'>16 |
          s4 <b, f> <b, g>8 <d' es'>( g) s |
          s4. <des g>4 g, s8 |
          s4. <c g>4 <g c'>8( c) <g' as'>( |
          s1 |
          s4.. <des as>4 r8 s8. |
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
          s2 g4(\mf c) |
          f8 c bes, s2 s8 |
          g4 c bes, c |
          s1 |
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
          s |
          s |
          s |
          s4.. b,4 s s16 |
          s2. \grace es'\breve s4 |
          s2. <des g>8 g( |
          s2.. es'8 |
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
          s4. f4) g s8 |
          s1 |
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
          s4 s16 g,4 c es8. |
          s2 s16 \grace d4 es s8. |
          s1 |
          s2 es4) s |
          s1 |
          s |
          s2 bes,4 f |
          s2 d4 c |
          s2 \grace <bes, d>4 f s |
          s1 |
          s4 s16 g,4 \grace bes,8( es4) b,8. |
          s2 \tuplet 3/2 { g,4 c es } |
          s2. d4 |
          s1 |
          s |
          s4. des8 c f \grace g4( as8) s |
          s2 c'4 f' |
          s1 |
          s |
          s4. d'8 as' g'8. g' |
          s4. g,8 c bes, g4 |
          s4. g,8 des g) s4 |
          s1 |
          s4. d8 c d \grace <g as>4 as8) s |
          s4. es8 d f g) s |
          s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s2. c4 |
          s1 |
          s2.. bes,8 |
          s2. des4\< |
          s2. es4 |
          s2. g4 |
          s1 |
          s2. c4 |
          s2 s16 d4..\caesura |
          s2. d4 |
          s2. es4 |
          s1 |
          s |
          s |
          s |
          s |
          s4. des8 c s4. |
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
          s |
          s4 s32 d4( c d8.. |
          s2 c4) es |
          s1 |
          s |
          s |
          s4 c s2 |
          s1 |
          s |
          s |
          s2 g,4 c |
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
          s2 s8 c4 f8 |
          s1 |
          s4. bes,4 f-- des8 |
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
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2.. s16 d |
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
        \new Voice = "staff12voice1" { \voiceOne
          \clef treble r1 |
          r |
          s |
          r |
          s |
          r |
          s |
          s |
          r |
          \clef bass \key es \major s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          \key es \major s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          \key es \major s |
          r |
          s2. g,,4 |
          s1 |
          s |
          s |
          r2. as,8 es, |
          s1 |
          s |
          \key es \major s |
          s2 g, |
          s1 |
          s |
          s |
          s |
          s |
          s |
          \key es \major s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          \key es \major s |
          s |
          r4 f,, es, r |
          r c g,, f, |
          r <g,, g, as,> es, s |
          s1 |
          r |
          s |
        }
        \new Voice { \voiceTwo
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
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2. \grace es,4( s |
          s4. as,8 f,-. c,) f,,4 |
          s1 |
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
          s |
          s |
          s |
          s2 s8. as,4 f,,16 |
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
          s2.. c,8 |
          s1 |
          s |
        }
        \new Voice { \voiceFour
          s1 |
          s |
          as, |
          \grace f,,1 s |
          a, |
          \grace f,,1\breathe s |
          as,( |
          as,-> |
          s |
          g,16-> g,4 s2 s8. |
          g,16( <g,, as, as,>4\arpeggio <c, bes,> s as,8.-> |
          f,4-> g, <c, as,> bes,( |
          g,,-. <c, bes, bes,> \grace c8 \grace <c d>8 s4 g,16 g,,8. |
          f,,4-. d, s2 |
          g,,4 s2. |
          g,,4 es, s2 |
          es,,4 c, s2 |
          f,,4-. <c, bes,> s as,, |
          g,, c, g,, <d, bes,> |
          g,16 g,4 s \grace <bes, c>8 s4.. |
          g,,4-. <c, bes,> s2 |
          bes,4( c, d, s |
          g,,-. c, s2 |
          es,,4( c, es, as, |
          f,,8 c,-. f, s2 g,,8( |
          g,,4 c, s2 |
          s1 |
          r2 s |
          d,,8 bes,, as, s2 s8 |
          es,, bes,, g, s2 s8 |
          es,,( es, g, s4. as,,4 |
          s1 |
          f,,8 c, as, s2 d,8( |
          g,,( d, g, s2 g,8( |
          des,,8.\ff as,,8( des, as, as,, des,)-. f,,8. |
          bes,,8 f,, g,( d, g,, s4. |
          es,,8 bes,,( es, bes, bes,, es, bes,) d,,( |
          d, g,, d,,) bes, e, bes,, s4 |
          f,,8.\caesura c,8( f, c, f, es,,4( as,,16 |
          fes,,8. bes,,8( des, bes, des, bes,,) s8. |
          as,,4 s2. |
          d,,4 a,, fis, s |
          g,, s2. |
          bes,4.\mf <g,, c c>4 e, s8 |
          <f,, c>4 <c, c c> f, s |
          g,, f, bes, s |
          es,, b,, g, s |
          as,, es, bes,2 |
          des,,4( <as,, c d> f, s |
          c16 d,4 f, s4.. |
          g,,4 c, g, s |
          f,, c, f, s |
          s1 |
          s |
          s4 <f, g,> c, d,,8( c, |
          s1 |
          s |
          f,,8 c, f, s2 s8 |
        }
        \new Voice { \voiceFour
          s1 |
          s |
          \grace c,1 s |
          s |
          \grace c,1 s |
          s |
          d,) |
          s |
          s |
          s16 <g,, as, as,>4\mf c, s4.. |
          s2. s16 <g,, bes,>8. |
          s4 g,,_":.'-" s2 |
          s2. g,4(-. |
          as,32 <c, bes, bes,>4 s2 s8.. |
          g,4 <c, as, as,> \grace <bes, c>4(-. s2 |
          bes,16 s2.. s16 |
          s1 |
          s |
          g,4 s2. |
          s16 g,,4-. c, g,,-. d,8. |
          s1 |
          s |
          as,2 s |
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
          s2.. s16 c, |
          s2 g,8 f, g,,) g,,( |
          s1 |
          s2 s8 c bes, \grace <d, es,>4 c,8) |
          s1 |
          s2 s8. es,,8-. bes,,( es,16 |
          r8 es,4 as, s4. |
          s1 |
          r8 f,4 s2 s8 |
          s1 |
          bes,32(\p s2.. s16. |
          s1 |
          s |
          s |
          s |
          s |
          s |
          bes,4.( s2 s8 |
          s1 |
          s |
          s |
          s |
          s |
          s |
        }
        \new Voice { \voiceFour
          s1 |
          s |
          f,, |
          s |
          f,, |
          s |
          \grace c,1 s |
          s |
          s |
          s |
          s |
          s |
          s2. d,,4-. |
          s1 |
          s |
          s |
          s |
          s |
          s |
          s2 s16 as,4. s16 |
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
          s2.. s16 es, |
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
        }
        \new Voice { \voiceFour
          s1 |
          s |
          s |
          s |
          s |
          s |
          \grace f,,1-. s |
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
    \new Staff \with { instrumentName = "Violino I" } \fixed c' {
      \clef treble \key es \major R1 |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key es \major R |
      <c d>2(\ff d4) r |
      d r2. |
      bes,4-. r2. |
      bes,4\> r2. |
      c4(\< d)\! es( d) |
      <es f>2( d4) r |
      c2 bes, |
      \key es \major bes,4 r8 r4 r4. |
      d4 r2. |
      <c d>2(--\caesura d4) r |
      bes, r2. |
      bes,4 r2. |
      as2 r |
      as\caesura g |
      f4( es) d2 |
      \key es \major <c d>( d4 r |
      b,8)\p r r2 r4 |
      R1 |
      R |
      R |
      R |
      R |
      R |
      c4\f d( es) r |
      \key es \major f2.( es4) |
      d2 es4( f) |
      r1 |
      g2 g4 r |
      as( f) g( as) |
      bes( as) bes2 |
      \grace c'1\< r |
      c'4 r2. |
      \key es \major bes2 as4( bes) |
      c'2. bes4 |
      <as c'>2-.\p g4 r |
      f(\f g) as bes |
      g2.( ges4) |
      ges( f) ges( as) |
      f1\< |
      g2(-. f4) r |
      \key es \major f( e) es2~(\trill |
      es4 d) des( b,) |
      <c d>2(\p bes,4) r |
      b,2.( c4) |
      r1 |
      c4 r2 r4 |
      R1 |
      R |
    }
    \new Staff \with { instrumentName = "Violino II" } \fixed c' {
      \clef treble \key es \major R1 |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      R |
      \key es \major R |
      \grace d8.~ d4 r2. |
      <c d>2( d4) r |
      bes, r2. |
      bes,4\> r2. |
      c4(\< d)\! es( d) |
      <es f>2( d4) r |
      c2 bes, |
      \key es \major bes,4 r8 r4 r4. |
      d4 r2. |
      \grace <bes, d>4(-- d) r2. |
      bes,4 r2. |
      bes,4 r2. |
      as2~\< r |
      as g\> |
      f4( es) d2 |
      \key es \major c2.( d4 |
      b,8)\p r r2 r4 |
      R1 |
      R |
      R |
      R |
      R |
      R |
      c4\f d( es) r |
      \key es \major f2. es4 |
      d2 es4 f |
      g1~ |
      g2 f4( g) |
      as( f) g( as) |
      bes( as) bes2 |
      \grace c'\breve\caesura r1 |
      d'2(\f c'4) r |
      \key es \major as\> bes\! r2 |
      c'2. bes4 |
      g\! r2. |
      f4(\f g) as bes |
      g2.( ges4) |
      ges( f) ges( as) |
      \grace f\breve\< r1 |
      g2.( f4) |
      \key es \major f( e) es2~( |
      es4 d) des( b,) |
      <c d>2(\p bes,4) r |
      b,2.( c4)\< |
      c1\mf\> |
      r |
      c4 r2 r4 |
      R1 |
    }
    \new Staff \with { instrumentName = "Viola" } \fixed c' <<
      \new Voice = "staff15voice1" { \voiceOne
        \clef alto \key es \major R1 |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key es \major R |
        \grace f8 d1\ff |
        c2(\caesura d4) r |
        c2(-- bes,4) r |
        as,(\> bes,)( g,2)\! |
        c4((\< d))\! es( d) |
        es2.( d4)\> |
        c2 bes, |
        \key es \major bes,4\> as, g,( f,)\! |
        d-^ r2. |
        c( d4) |
        bes, r2. |
        as,4(\> bes,)( g,2)\! |
        c\< as~\! |
        as g\> |
        f4( es) d2 |
        \key es \major R1 |
        bes,8\p r f,2~(\p r4 |
        f,2 es,)\< |
        f,1(\> |
        \grace g,1) r |
        g,2(_"V" as, |
        as, g,)\< |
        as,1(\> |
        g,2)\< d,4.\f es,8 |
        \key es \major <f, g,>2 es,4 r |
        d,2 es,4 f, |
        r1 |
        r |
        as,4( f,) g,( as,) |
        bes,( as,) bes,2 |
        c1 |
        d2\ff c4 r |
        \key es \major bes,2 as,4(\> bes,)\! |
        c2 bes,4 r |
        <f, as, bes,>2\p\< g,4)\! r |
        f,(\f g,) as,( bes,) |
        g,2.( ges,4) |
        ges,(\p f,) ges,( as,) |
        f,1\< |
        g,2.( f,4) |
        \key es \major f,( e,) es,2~(-. |
        es,4 d,) des,( d,) |
        es,1\p |
        f,2( g,) |
        c,4 r r2 |
        R1 |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        c2-.\ff d4 s |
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
        c2 d4 s |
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
    \new Staff \with { instrumentName = "Violoncello" } \fixed c' <<
      \new Voice = "staff16voice1" { \voiceOne
        \clef bass \key es \major R1 |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key es \major R |
        c,,4 r2 g,,4 |
        c,, g,, r2 |
        d,,4 r2. |
        f,,4 g,, r2 |
        as,,4 r2. |
        g,,4 f,, r2 |
        es,,4 e,, r r |
        \key es \major f,, r as,, r |
        g,, r r2 |
        c,,4 g,, r2 |
        c,,4 d,, r2 |
        f,,4 g,, r2 |
        c,4 r fes,, r |
        es,, e,, r2 |
        f,,4 r g,, r |
        \key es \major r2 r |
        r8. g,4( as,2~ r16 |
        as,4 f,) g,( as,) |
        <bes, c>2 as,4) r |
        g,( as,) bes,2 |
        bes,4 b, c2~( |
        c4 as,) bes,( c) |
        \grace c4.~ c4 r2. |
        r1 |
        \key es \major f,2( es,4) r |
        d,2 es,4( f,) |
        \grace g,\breve r1 |
        f,4( g,) r2 |
        as,4( f,) g,( as,) |
        bes,( as,) bes,2 |
        r1 |
        d2.(\sf c4) |
        \key es \major bes,2 as,4(\> bes,)\! |
        \grace c4.( bes,4) r2. |
        as,(\p g,4) |
        <f,, f,> g,) as,( bes,) |
        g,2.( ges,4) |
        ges,(-. f,) ges,( as,) |
        f,1\< |
        g,2.( f,4)\> |
        \key es \major f,( e,) es,2 |
        es,4 d, des,( f,,) |
        fis,,1\p |
        g,, |
        c,4 r8 d,4-. r4. |
        r2 e,4 r |
        d, e, r2 |
        f,4 r2 r4 |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        r2 s |
        s1 |
        s |
        bes,, |
        \grace es,1 s |
        \grace es,\breve s1 |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        f,,4-> s2. |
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
        s4.. c,2~ s16 |
        \grace c,1 s |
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
    \new Staff \with { instrumentName = "Contrabbasso" } \fixed c' <<
      \new Voice = "staff17voice1" { \voiceOne
        \transposition c \clef bass \key es \major R1 |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key es \major R |
        c,4\ff g,, r2 |
        c,4 g,, r2 |
        c,4 r2. |
        f,4 g, r r |
        c, r as, r |
        g, f, r2 |
        es,4 r e, r |
        \key es \major f,_\markup { \italic "dim." } r as, r |
        c, g,, r2 |
        c,4 g,, r2 |
        c,4 d, r2 |
        f,4 r g, r |
        c, fes, r2 |
        es,4 e, r2 |
        f,4 g, r r |
        \key es \major c, r a,,\p d, |
        g,, r f,2~\p |
        f, c, |
        r1 |
        r8 r2.. |
        es,2( as,~ |
        as, es,) |
        r1 |
        \grace g,1 r |
        \key es \major r |
        r |
        \grace es,\breve r1 |
        \grace e,1 r |
        r |
        <es, fes,>2\caesura es,) |
        r1 |
        d,\ff |
        \key es \major \grace g,1 r |
        c, |
        f,\< |
        g,\f |
        es, |
        bes,2(_\markup { \italic \bold "dim." } as,) |
        des,1\< |
        g,,\> |
        \key es \major c, |
        f,, |
        fis,,\p |
        g,, |
        c,4 r d,\p r |
        r2 e,4 r |
        d, e, r2 |
        f,4 r2 r4 |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        \grace es,1 s |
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
        \grace bes,1 s |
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
  \layout { }
  \midi { }
}

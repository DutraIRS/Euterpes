\version "2.26.0"

\header {
  title = "Symphony No. 5, I. Allegro con brio"
  composer = "Ludwig van Beethoven"
  opus = "Op. 67"
  source = "A public-domain printed score, read by the PDF import of Euterpes"
  copyright = "Public domain"
}

\score {
  <<
    \new Staff \with { instrumentName = "Flauti" } \fixed c' <<
      \new Voice = "staff1voice1" { \voiceOne
        \time 2/4 \clef treble \key es \major R2^\markup { \bold "Allegro con brio." } |
        R\fermata |
        R |
        R |
        R\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key bes \major R |
        R |
        R |
        R |
        r8 d''-.\p <d'' f''> <d'' f''> |
        <c'' es''>4\f r |
        c'' r |
        r8 r4. |
        r8 a'\ff g'4 |
        f'2 |
        s |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \clef bass r8 e4-- e8 |
        e4 s |
        <d f>\sf r |
        e2((->\f |
        r |
        r |
        \grace e4))( <e g>2 |
        <f a> |
        \clef treble <d'' f''>4) <c'' e''> |
        <a' c'' e''>2\sf |
        r |
        <c'' e''> |
        r |
        <a' ges''>4 r |
        R2 |
        b'4 r |
        r2 |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        c''4 s |
        s2 |
        s |
        f'~ |
        f'-. |
        s |
        s |
        s |
        s |
        s |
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
        R |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        b'4 s |
        s2 |
        s |
        s |
        R |
        s |
      }
      \new Voice { \voiceThree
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
        s |
        s |
        s |
        s |
        s |
        s |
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
        s |
        s |
        s |
        s |
        s |
        s |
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
    \new Staff \with { instrumentName = "Oboi" } \fixed c' <<
      \new Voice { \voiceOne
        \clef treble \key es \major R2 |
        R\fermata |
        R |
        R |
        R\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key es \major R |
        R |
        R |
        R |
        r8 \tuplet 3/2 { <d' g'>-. <d' g'> <d' f'> } r |
        <c' es'> r4. |
        <c' fis'>4 r |
        c'2 |
        r8 g'4-. as'8\p |
        f'2( |
        f'-. |
        R |
        R |
        \key bes \major R |
        R |
        R |
        R |
        R |
        r8 f' f' f' |
        es'4 s |
        R2 |
        R |
        <es' g'~> |
        <es' g'>4 r8 r |
        <f' a'>4\sf r |
        <e' g'>-. <f' a'> |
        <f' a'>\sf r |
        <f' a'>-.\sf \clef bass r |
        <g, b,>2~\f |
        <g, b,~> |
        <g, b,~> |
        <g, b,> |
        r8 <a, b,>4. |
        \clef treble \key bes \major <f' g'>4 <es' g'> |
        <es' ges'~>2 |
        r |
        es'( |
        <es' g'> |
        <es' ges'>4 r |
        R2 |
        <bes f'>4 r |
        R2 |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s4. as'8 |
        f'2-. |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        R |
        R |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
      }
    >>
    \new Staff \with { instrumentName = "Clarinetti in B♭" } \fixed c' <<
      \new Voice = "staff3voice1" { \voiceOne
        \transposition bes \clef treble \key f \major r8 a a a |
        f2 |
        r8 g g g |
        e2~ |
        e\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        r8 r4 <a, c>8 |
        <f a>4-.\f r |
        <d gis> r |
        \grace d4 <c e> r |
        r8 b\ff b b |
        <e g>2( |
        g) |
        R |
        R |
        \key f \major R |
        R |
        R |
        R |
        R |
        r8 e'-. e' e' |
        d'4 s |
        R2 |
        R |
        R |
        R |
        <g bes>4\sf r |
        \grace <e g>2-. <f a>4 <g b> |
        <g b>-.\sf r |
        <e g>-. r |
        <f a e'>2 |
        <f~ a> |
        <f a e' e'> |
        <f a> |
        \grace <d f>4( g2~) |
        \key f \major <e g>4) <d f> |
        <d a a f'~>2\ff |
        <f a f'~> |
        <f a f'~> |
        <a f'> |
        a |
        R |
        c'4 r |
        R2 |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
        s8 a\ff a a |
        s2 |
        s8 g g g |
        e2~ |
        e |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s4 b |
        s2 |
        g)-. |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        R |
        R |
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
        R |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        c'4 s |
        s2 |
        s |
        s |
        R |
        s |
      }
      \new Voice { \voiceThree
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
    \new Staff \with { instrumentName = "Fagotti" } \fixed c' <<
      \new Voice { \voiceOne
        \clef bass \key bes \major R2 |
        R\fermata |
        R |
        R |
        R\fermata |
        R |
        c~\p |
        c |
        c)( |
        c |
        b,( |
        bes, |
        bes, |
        \key bes \major r |
        c |
        b, |
        c |
        b,8 b, b, b, |
        c4 r |
        a,, r |
        g,, r |
        r8 a,, a,, a,, |
        f,,2~ |
        f,,-. |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \grace bes,1 s2 |
        <a, c~>\pp |
        <a, c>4 r |
        b, r |
        <c, g,>-. <c, g,> |
        <c, f,>-.\sf r |
        <c, c>8-.\sf r4. |
        <c, e,~>2-.\f |
        <c,~ e,> |
        <c, e, g,>( |
        <b,,~ d,> |
        <b,, d,>( |
        \clef bass <b,, d,>4) <c, e,> |
        <f,, c, e, g, as,~>2 |
        <e, as,> |
        r |
        <e, a,> |
        <e, a,>4 r |
        R2 |
        <d, f,>4 r |
        R2 |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        b,8 b,\p b, b, |
        c4\f s |
        a,, s |
        g,, s |
        s8 a,,\ff a,,-. a,, |
        s2 |
        f,,-. |
        s |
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
        b,4-.\sf s |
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
      }
    >>
    \new Staff \with { instrumentName = "Corni in E♭" } \fixed c' <<
      \new Voice { \voiceOne
        \transposition es \clef treble r2 |
        R\fermata |
        R |
        R |
        R\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        r8 e' e' e' |
        e'4 r |
        <c c'>-. r |
        <e e'> r |
        r8 f' f' f' |
        d'2~ |
        d' |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        r8 <e e'>\p <e e'> <e e'> |
        <e e'>4 r |
        <d' f'~>2 |
        <d' f'>4 r |
        R2 |
        R |
        R |
        R |
        R |
        <d' f'>4\sf r |
        <d c'~ e'~>2 |
        <c' e'~> |
        <c' e'~> |
        <c' e'> |
        <d' e'~> |
        <d' e'>4) <c' e'> |
        <d c' es'~> r |
        <c' es'>2~ |
        <c' es'~> |
        <c' es'> |
        <c' es'>4 r |
        R2 |
        <g d'>4 r |
        r8 g'-.\ff g' g' |
        c'2-. |
        d'-.\sf |
        g~-. |
        g |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s8 e'\p e'\pp e'-.\p |
        e'4\f s |
        s2 |
        s |
        s8 f'4\ff s8 |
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
        s |
        s |
        s |
        s |
        s |
        s |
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s4 f' |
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
        s |
        s |
        s |
        s |
        s |
        s |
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
    \new Staff \with { instrumentName = "Trombe in C" } \fixed c' <<
      \new Voice { \voiceOne
        \clef treble R2 |
        R\fermata |
        R |
        R |
        R\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        r8 <g, g>\p <g, g> <g, g> |
        <c c'>4\f r |
        <c c'> r |
        <g, g> r\fermata |
        R2 |
        R |
        R\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        <c c'>4\f r |
        <c c'>-.\f r |
        R2 |
        R |
        <c c'>8 <c c'> <g, g>4 |
        R2 |
        r4 <c c'>8 <c c'> |
        <c~ c' e'~>2-. |
        <c c' e'> |
        <c c'>-. |
        <c c' e'> |
        <c c'>4 r |
        R2 |
        R |
        R |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
        s |
        R |
        s |
        s |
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
      }
    >>
    \new Staff \with { instrumentName = "Timpani" } \fixed c' <<
      \new Voice { \voiceOne
        \clef bass R2 |
        R\fermata |
        R |
        R |
        R\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \tuplet 3/2 { r8 \tuplet 3/2 { g,,8*3/2\caesura\p g,,-^\pp g,,-. } } \tuplet 3/2 { r4 } |
        c,\f r |
        c, r |
        g,,-. r |
        R2 |
        R |
        R\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        c,4\f r |
        c,\f r |
        R2 |
        R |
        r4 c,8 c, |
        R2 |
        c,8 c, r4 |
        r2 |
        r |
        r |
        r |
        c,4 r |
        R2 |
        R |
        R |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
        s |
        R |
        s |
        s |
        s |
        s |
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
        s |
        s |
        s |
        s |
        s |
        s |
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
    \new Staff \with { instrumentName = "Violino I" } \fixed c' <<
      \new Voice { \voiceOne
        \clef treble \key es \major <f as as c'>2\caesura |
        es\fermata |
        r8 f f f |
        d2 |
        d\fermata |
        R |
        R |
        r8 es'\p es' es' |
        c'2~ |
        c'4 r |
        R2 |
        r8 f' f' f' |
        d'2 |
        \key bes \major d'8 g' g' f' |
        es'2 |
        d'8 g' g' f' |
        es'2( |
        d'8)\pp g'\pp g' f' |
        es'4\f r |
        <a, f c'> r |
        <g, d b> r |
        r8 a a a |
        f2~-. |
        f\fermata |
        r8 a\p a a |
        f2~ |
        \key es \major f~ |
        f |
        es8 as as as |
        f2~ |
        f~ |
        f |
        es8 g c' c' |
        c'2 |
        b8 b b d' |
        d'2 |
        c'8 c'-. c' es' |
        es'(\sf d') d'-. f'-. |
        g'4-. b'-. |
        b'8(-.\sf a') a'-. c''-. |
        c''(-.\sf b') b'-. d''-. |
        c''\f e'' e'' e'' |
        c'' g' g' g' |
        e' c'4 g8 |
        e-. c c c |
        b' g' f' f' |
        \clef treble \key es \major d b, c c |
        c\ff es'' es'' r |
        c'' a' a' a' |
        ges' es' es' es' |
        c' <a, a> <a, a> <a, a> |
        <a, as>4 r |
        R2 |
        r |
        R |
        R |
        R |
        R |
        d'4 es' |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        bes4 es' |
        s2 |
      }
    >>
    \new Staff \with { instrumentName = "Violino II" } \fixed c' <<
      \new Voice { \voiceOne
        \clef treble \key es \major es'4 r8 g\ff |
        r2 |
        r8 f f f |
        d2~-. |
        d\fermata |
        r8 g\p g g |
        es2-. |
        es~ |
        es~ |
        es8 g g g |
        d2~ |
        d |
        g |
        \key es \major g~ |
        g8 es es f |
        g2~ |
        g8 es es f |
        \tuplet 3/2 { g d'-. d' } g r |
        <c g es'>4\f r |
        <as, fis c'> r |
        \grace as4( <g, d b> r |
        r8 as\ff as as |
        f2~ |
        f\fermata |
        R |
        r8 d\p d d |
        \key bes \major b,2 |
        bes,-> |
        c4 r |
        r8 d d d |
        r2 |
        bes, |
        c8 g g es |
        f2~\pp |
        f8 a a f-. |
        g2~ |
        g8 g g es-. |
        a-.\sf a a f |
        b-. b g c' |
        f-.\sf f f c |
        a-.\sf a a f |
        g\f <e c'> <e c'> <e c'> |
        <e c' e' g'>2 |
        r |
        <e c' e'> |
        b8 g f f |
        \key es \major d8. bes,8 c c16 |
        c'8 es' es' es' |
        c' a a a-. |
        ges es es es |
        c <a, a> <a, a> <a, a> |
        <as, a>4 r |
        R2 |
        <bes, f bes>4 r |
        R2 |
        R |
        R |
        g(-.\p |
        as) |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
      }
    >>
    \new Staff \with { instrumentName = "Viola" } \fixed c' <<
      \new Voice = "staff10voice1" { \voiceOne
        \clef treble r2 |
        r |
        r8 e e e |
        c2~ |
        c\fermata |
        R |
        r8 g'\p g' g' |
        f'2~\caesura |
        f'~ |
        f'4 r |
        r8 g' g' g' |
        f'2 |
        <c' e'> |
        \clef alto d |
        e8 e e f |
        g2~ |
        g8-. e e f |
        \tuplet 3/2 { g4 d8 } r4 |
        e r |
        a, r |
        g, r |
        r8 a,\ff a, a, |
        f,2~ |
        f,\fermata |
        R |
        R |
        r8 a,\p a, a, |
        g,2~ |
        g,4 r |
        R2 |
        r8 a,\p a, a,-. |
        r2 |
        \grace f,4( g,8) e e c |
        d2~ |
        d8 f f d |
        e2~ |
        e8 e e c-. |
        f-. f b, r |
        g-^\sf g g bes, |
        c-. c c a, |
        f\sf f f d |
        e\f <c, e,> <c, e,> <c, e,> |
        <c, e, d>2 |
        <c, e,> |
        <c, e, d d> |
        r |
        \key es \major <d, f,>8 <d, f,> <c, es,> <c, es,> |
        <c, es,>4\ff <es, ges,>8 <es, ges,> |
        r2 |
        r |
        r |
        <es, ges,>4 r |
        R2 |
        f,4 r |
        R2 |
        R |
        R |
        es(\p |
        f) |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
      }
    >>
    \new Staff \with { instrumentName = "Violoncello" } \fixed c' <<
      \new Voice { \voiceOne
        \clef bass \key es \major r8 g,,\ff g,,-. g,, |
        es,,2\fermata |
        r8 f,, f,, f,, |
        d,,2~ |
        d,,-. |
        R |
        r |
        c |
        c~ |
        c |
        b, |
        bes, |
        bes, |
        \key es \major b, |
        c |
        b, |
        c |
        b,8 b,-> b, b, |
        c4\f r |
        as,, r |
        g,, r |
        r8 as,,\ff as,, as,, |
        f,,2~ |
        f,,\fermata |
        R |
        R |
        \key c \major R |
        r8 g,,\p g,, g,, |
        c,4 r |
        R2 |
        R |
        r8 g,,\p g,, g,,\caesura |
        c,4 r |
        r8 c, c, c, |
        c,4 r |
        r8 c, c, c, |
        c,4 r |
        c,-.\sf r |
        c,\sf c, |
        c,-.\sf r |
        c,\sf r |
        c,2~\f |
        c,~ |
        <c,~ e,> |
        c,8 c, c, c, |
        g,,2~-. |
        \key es \major g,,8 g,, c, c, |
        c,2-. |
        r |
        c, |
        r |
        c,4 r |
        R2 |
        d,4 r |
        R2 |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
      }
    >>
    \new Staff \with { instrumentName = "Contrabbasso" } \fixed c' <<
      \new Voice = "staff12voice1" { \voiceOne
        \transposition c \clef bass \key es \major es,2 |
        es,\fermata |
        r8 f, f, f, |
        d,2 |
        d,\fermata |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        R |
        \key es \major R |
        R |
        R |
        R |
        r8 \tuplet 3/2 { b,,\p b,, b,,-. } r |
        c,4\f r |
        as,, r |
        g,, r |
        r8 as,,\ff as,, as,, |
        f,,2 |
        r |
        R |
        R |
        R |
        r8 g,,\p g,, g,, |
        c,4 r |
        R2 |
        R |
        r8 g,,\p g,, g,,-. |
        c,4 r |
        r8 c,-. c, c,-. |
        c,4 r |
        \grace bes,,4( c,8)-. c, c,-. r |
        c,4-. r |
        c,\sf r |
        c,-.\sf c,-.\sf |
        c,\sf r |
        c,\sf r |
        c,2~\f |
        c,~ |
        <c,~ e,> |
        c,8 c, c, c, |
        g,,2~ |
        g,,8 g,, c, c, |
        r2 |
        r |
        r |
        r |
        c,4-> r |
        R2 |
        d,4 r |
        R2 |
        R |
        R |
        R |
        R |
      }
      \new Voice { \voiceTwo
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
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
        s |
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
      }
    >>
  >>
  \layout { }
  \midi { }
}

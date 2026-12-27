\version "2.26.0"

\header {
  title = "Waltz"
  composer = "Johannes Brahms"
  opus = "Op 39, No. 15"
  copyright = "Public Domain"
}

\score {
  <<
    \new PianoStaff <<
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \time 3/4 \clef treble \key as \major <es c'>4. <c as>8 <c as> <es c'> |
          <es c'>4. <c as>8 <c as> <es c'> |
          des' es'16 des' c'4 bes |
          <es as c'>4. as8 as <c' es'> |
          <as c' f'>4. <as c'>8 <as c'> es'-. |
          <as c' f'>4. <as c'>8 <as c'> es' |
          g' f' es'4 d' |
          <g c' es'>4. <es g>8 <es g> c' |
          <es c'>4. <c as>8 <c as> <es c'> |
          <es c'>4. <c as>8 <c as> <es c'> |
          des' es'16 des' c'4 bes |
          <es as c'>4. as8 as <c' es'> |
          <as c' f'>4. <as c'>8 <as c'> es' |
          <as c' f'>4. <as c'>8 <as c'> es' |
          g' f' es'4 d' |
          <g c' es'>4. <es g c'>8 <es g c'> es' |
          <es g bes des' es'>4. <es g bes>8 <es g bes> <des' es'> |
          <es as c' es'>4. <as c'>8 <as c'> es' |
          s2. |
          <as des' f' as'>4. <as des' f'>8 <as des' f'> as' |
          <as bes d' f' bes'>4. <bes d' f'>8 <bes d' f'> as' |
          as' g' f'4 es' |
          <es c'>4. <c as>8 <c as> <es c'> |
          \key as \major <es c'>4. <c as>8 <c as> <es c'> |
          des' es'16 des' c'4 bes |
          <es as c'>4. as8 as <c' es'> |
          <as c' f'>4. <as c'>8 <as c'> es' |
          <as c' f'>4. <as c'>8 <as c'> es' |
          as' es' des'4 bes |
          <c es as> r8 <es as c'> <es as c'> es' |
          <es g bes des' es'>4. <es g bes>8 <es g bes> <des' es'> |
          <es as c' es'>4. <as c'>8 <as c'> es' |
          <as c' es' ges' as'>4. <as c' es'>8 <as c' es'> ges' |
          <as des' f' as'>4. <as des' f'>8 <as des' f'> as' |
          <as bes d' f' bes'>4. <bes d' f'>8 <bes d' f'> as' |
          as' g' f'4 es' |
          <es' c''> r8 <c as>-. <es c'> s |
          <es' c''>4 \tuplet 3/2 { r8 <c as> <es c'> } \tuplet 3/2 { <c' as'> <es' c''> <c' as'> } |
          des'' es''16 des'' c''4 bes' |
          <es' as' c''> r8 <c as>-. <es c'> s |
          <as' f''>4 s2 |
          <as' f''>4 s2 |
          as''8 es'' des''4 bes' |
          as' s2 |
        }
        \new Voice { \voiceTwo
          s2. |
          s |
          <f as>4 <es as> <des as> |
          s2. |
          s |
          s |
          <g c'>4 <g c'> <f b> |
          s2. |
          s |
          s |
          <f as>4 <es as> <des as> |
          s2. |
          s |
          s |
          <g c'>4 <g c'> <f b> |
          s2. |
          s |
          s |
          s |
          s |
          s |
          <bes des'>4 <as des'> <g des'> |
          s2. |
          s |
          <f as>4 <es as> <des as> |
          s2. |
          s |
          s |
          as4 g <des es> |
          s2. |
          s |
          s |
          s |
          s |
          s |
          <bes des'>4 <as des'> <g des'> |
          s2 \tuplet 3/2 { <c' as'>8 <es' c''> <c' as'> } |
          s2. |
          <f' as'>4 <es' as'> <des' as'> |
          s2 <c' as'>8 <es' c''> |
          <f' c''>4 r8 <c as>-. <es c'> s |
          s2 <c' as'>8 <es' c''> |
          <as' c''>4 <des' g'> <bes des'> |
          <as c'> r r |
        }
        \new Voice { \voiceThree
          s2. |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2 <c' as'>8 <es' c''> |
          <f' c''>4 r8 <c as>-. <es c'> s |
          s2. |
          s |
        }
        \new Voice { \voiceFour
          s2. |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2 <as c' es'>8 <as c' es'> |
          s2. |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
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
          \clef bass \key as \major as,,4 <es, as, c> <c, es, as,> |
          as,,, <es, as, c> <c, es, as,> |
          as,, <des, f, des> <f, as,> |
          as,,, <es, as, c> <c, es, as,> |
          f,, <f, as, c f> <as,, es, c> |
          f,, <f, as, c f> <as,, es, c> |
          es,, <es, g, c> <g,, f, b,> |
          c,, <es, g, c> <c, es,> |
          as,, <es, as, c> <c, es, as,> |
          as,,, <es, as, c> <c, es, as,> |
          as,, <des, f, des> <f, as,> |
          as,,, <es, as, c> <c, es, as,> |
          f,, <f, as, c f> <as,, es, c> |
          f,, <f, as, c f> <as,, es, c> |
          es,, <es, g, c> <g,, f, b,> |
          c,, <es, g, c> <c, es, g,> |
          es,, <es, g, des> <es, g,> |
          as,, <es, as, c> <es, as,> |
          as,,, <as, c ges> s |
          des,, <as, des f> <as, des> |
          <bes,,, bes,,> <as, bes, d f> <f, bes, d> |
          es,, <es, bes, des> <es, bes, es> |
          as,, <es, as, c> <c, es, as,> |
          \key as \major as,,, <es, as, c> <c, es, as,> |
          as,, <des, f, des> <f, as,> |
          as,,, <es, as, c> <c, es, as,> |
          f,, <f, as, c f> <as,, es, c> |
          f,, <f, as, c f> <as,, es, c> |
          c,, es,, <es, g,> |
          as,, <es, as,> <es, as, c> |
          es,, <es, g, des> <es, g,> |
          as,, <es, as, c> <es, as,> |
          as,,, <as, c ges> <as, c> |
          des,, <as, des f> <as, des> |
          <bes,,, bes,,> <as, bes, d f> <f, bes, d> |
          es,, <es, bes, des> <es, bes, es> |
          as,,, <es, as, c> <c, es, as,> |
          as,,, <es, as, c> <c, es, as,> |
          des,, <des, as,> <f, as,> |
          as,,, <es, as, c> <c, es, as,> |
          f,, <f, as, c> <as,, es, as,> |
          f,, <f, as, c> <as,, es, as,> |
          c,, es,, <es, g, des> |
          as,,, <es, as, c> r |
        }
        \new Voice { \voiceTwo
          s2. |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2 s8 <as, c> |
          s2. |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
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

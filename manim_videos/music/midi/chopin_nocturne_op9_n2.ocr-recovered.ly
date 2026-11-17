\version "2.26.0"

\score {
  <<
    \new Staff \fixed c' {
      \time 4/4 \clef treble \key es \major R4 R4*37/6 R1. R R R R R R R R R R \key es \major R4*10 R4*11/2 R1. R R R R R4*13/2 R4*11 R1. R R R \key es \major R R4*11/2 R1. R4*13/2 R4*47/8 R1. <ces' ces''>2.-^ <bes bes'>-^-.\mp ces''16 bes' c'' a'-. ces'' bes' c'' a' ces'' bes' c'' a' ces'' bes' c'' a' bes'4 c'' a' ces''16 bes' a' ces'' bes' c'' a' ces'' bes'\pp c'' a' R4*47/4 R1. R |
      \bar "|."
    }
    \new Staff \fixed c' {
      \clef bass \key es \major R4 R4*37/6 R1. R R R R R R R R R R \key es \major R4*10 R4*11/2 R1. R R R R R4*13/2 R4*11 R1. R R R \key es \major R R4*11/2 R1. R4*13/2 R4*47/8 R1. bes,,,8 bes,,\ff f, as, d-- bes, as,, c, f,2.-. R4*47/4 R1. R r4 r32. r1 |
      r2.. r128
    }
    \new PianoStaff <<
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \clef treble \key es \major bes4 g'4.~\p g'8 f'-. g' |
          f'4.-. r r32 r128 g'4-. c'8 c''4 g'8 bes'4. as'4-. g'8 f'4. g'4 d'8 es'4. c' bes8\f d'' c'' bes'16 as' g' as' c' d' es'4. r4 bes8 g'4.\p f'16 g' f' e' f' g' f'8-. es'4~-> es'16 f' es' d' es' f' g' b c' des'-> c' f'->\pp e'-. as'-.-> g' des'' c'' g' bes'4. as'4-. g'8 f'4. g'8-. g' d' es'4.-. c' bes8\sf d''-. c''-. bes'16-. as'-. g'-. as'-. c' d' es'4.~ es'8 d' es' f'4.\p g'4 f'8 f'4.\pp c' es'8-.\p es'-. es'-.\p es'-. d'16-.\p es' f'16.-- es'32-- es'4. bes bes'\f a'4 g'8 <a f'>4. <bes d'> <g es'> <a d'>8-. <a c'>-. <a d'>-. \tuplet 6/4 { <f bes>-. <fis b>-.\p <e b>-. <e bes c'>-.\pp <f a c'>-. <as d'>-. } \key es \major r4 f'2.\sf g' r8. r64 r2. r32 r128 g'16-. b c' des' c' f' \tuplet 6/4 { e'-. as' g'-. des'' c'' g' } bes'4. as'4 g'8 f'4.\p e'4 r8. r64 r2 r8 r32 r128 bes8 d'' cis''-. c''32-. b'-. bes'-. a'-. as'-. f' d'-. ces'->-. bes d' g'-. f'-. es' r2 r32. r8 r32 r128 f'4.\p g'4 f'8 f'4. c' es'8-.\p es'-.\mp es'-. es'-. r2. r16 r64 r8 r32 r128 bes'4.-.\f a'4 g'8 <a f'>4. <bes d'> <g es'> <a d'>8-. <a c'>-. <a d'>-. <f bes>-. <fis b>-.\pp <e b>-.\pp <e bes c'>4-. <as d'>-. f'2.\sf g'2 g'4\p a16 bes ces'-> bes cis' d' g'16.-> f'16 r2 r8 r32. r32 r128 g'16 b c' des'-> c' f'-> e' as'-> g' des'' c'' g' bes'4. as'4 g'8 f'4.-. e'4 r2. r16 r64 r32 r128 bes16-. d''8 cis''16-. c''-. b'32-. bes'16 a' as'32 a bes-. b c' cis' d' g' f' es' r8 r32. r2 r32 r128 es'4.-.\p f'8 es' f' g'2. \key es \major es'4.~\pp es'16 f' es' f' es' f'\p g'4 es'8-.\p es''-. d''-. c''-. bes'4 as'8 c'\pp d' es' f'16 es' d' es' g''-.\p f''-. es''-. d''-. c''-. r ces''8-- bes'-- beses'-- beses'16 as' as' g' g'16. f'32 es'2.->-. es'4.~\p es'16 f' es' f' es' f' es' f' g'4. r4 r8 es' as16 bes\f as g as ces' es' as' es'' f''32 \tuplet 6/4 { g'8 es' } r16 r128 r2 r128 <ces' ces''>8 <bes bes'> <beses beses'>-. <as as'> <g g'> <d d'> <es es'> <es' es''>4.-> <f f'>8 <c' c''> R4*63/4 ces''16 bes' c'' as' ces'' bes' c'' as' ces'' bes'\p as' bes'4 as' bes' d'' c'' bes'16-. as' as' g' f'-. d' es' c' bes'8 as' c' d' <g es'> bes g' <g es'> bes g' <g es'> bes g' <g es'> bes g' <g es'>4. <g' es''> <g, es>2.\fermata |
        }
        \new Voice { \voiceTwo
          s1 |
          s4 s32 s128 es'4 bes8 s4 s16 s64 s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s32 s128 es'4 g'\p a16 bes ces'-- bes cis' d' g'16. f'32 f'4 es'8~-> es'16 f' es' d' es' f' s8. s64 s1 |
          s2 s32 s128 g'8-. g'-> d' es'4. c' s4 s16 s64 s4. s32 s128 es'4.~ es'8 d' es' s2. s16 s64 s1 |
          s32 s128 es'8 d'16 es' f'16. es'16 s2 s32. s1 |
          s |
          s2.. s32 s128 <f a c'>4-. s2. s16 s64 s1 |
          s4 s32 s128 f'4 es'8~-> es'16 f' es' d' es' f' s2.. s16 s64 s2.. s32 s128 g'8-. g' d' es'4.-. c' s2. es'-> s4.. s64 s1 |
          s |
          s2 s8. s64 a'8\mp s s32 s128 s1 |
          s |
          s |
          s |
          s |
          s128 \tuplet 6/4 { <es' es''>4-> } s2. s16 s128 s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2.. s128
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
          s4. s32 s128 es'4. bes s2. s16 s64 s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s4 s128 \tuplet 6/4 { <d' d''>8 <c' c''> } s2 s16 s128 s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2.. s128
        }
      >>
      \new Staff \fixed c' <<
        \new Voice { \voiceOne
          \clef bass \key es \major r8 r es,,-.\sfz \tuplet 6/4 { <g, es> <bes, es g> } r4.. r64 r2. r32 r128 c,,8-. <g, e> <bes, e g> c,-. <g, e> <c e bes> f,,-. <f, des> <bes, des e> f,,-. <f, c> <as, c f> bes,,-. <f, d> <bes, d as> b,,-. <g, f> <d f g> c,-. <g, es> <c es g> a,,-. <ges, es> <c es ges> bes,,-. <f, es> <bes, es as> bes,,,-. <f, d> <bes, as> es,,-.\sfz <g, es> <bes, es g> es,-. <g, es> <bes, es g> es,-. <g, es> <bes, es g> es,-. <as, d> <ces d as> es,-. <g, es> <bes, es g>\fermata\p d,-. <g, es> <bes, es g> c,-. <g, e> <bes, e g> c,-. <g, e> <c e bes> f,,-. <f, des> <bes, des e> f,,-. <f, c> <as, c f> bes,,-. <f, d> <bes, d as> b,,-. <g, f> <d f g> c,-. <g, es> <c es g> a,,-.\p <ges, es> <c es ges> bes,,-. <f, es> <bes, es as> bes,,,-.\fermata <f, d> <bes, as> es,,-.\sfz <g, es> <bes, es g> es,-. <g, es> <bes, es g> bes,,-. <f, d> <bes, d f> bes,,-. <f, d> <bes, d f> a,,-. <f, c> <c f> a,,-. <f, c> <c f> as,,-. <es, c> <as, c es> as,,,-. <es, ces> <as, ces es> es,,-.\sfz <g, es> <bes, es g> es,-. <g, es> <bes, es g> e,, <e, des> <bes, des g> e,, <e, c> <bes, c g> f,,-. <f, es> <c es f> g,,-. <g, d> <bes, d g> c,,-.\sfz <g, es> <c es g> f,,-. <f, es> <c es f> <bes, d>-. <a, dis>-. gis,-. g,-. <f, c es>-. <bes, f>-. \key es \major r2 r8. r64 r4 r32 r128 es,,8-. <g, es> <bes, es g> es,-. <as, d> <bes, d as> es,-. <g, es> <bes, g> d,-. <g, es> <bes, es g> c,-. <g, e> <bes, e g> c,-. <g, e> <c e bes> r4.. r64 r8 r32 r128 bes,,8-. <f, d> <bes, d as> b,,-. <g, f> <d f g> c,-. <g, es> <c es g> a,,-. <ges, es> <c es ges> bes,,-. <f, es> <bes, es as> bes,,,-.\sfz <f, d> <bes, d as> es,,-. <g, es> <bes, g> es,-. <g, es> <bes, g> bes,,-. <f, d> <bes, d f> bes,,-. <f, d> <bes, d f> a,,-. <f, c> <c f> a,,-. <f, c> <c f> as,,-. <es, c> <as, c es> as,,,-. <es, ces> <as, ces es> es,,-. <g, es> <bes, es g> es,-. <g, es> <bes, es g> e,, <e, des> <bes, des g> e,, <e, c> <bes, c g> f,,-. <f, es> <c es a> g,,-. <g, d> <bes, d bes> c,,-. <g, es> <c es g> f,,-. <f, es> <c es f> <bes, d>-. <a, dis>-. gis,-. g,-. <f, c es>-. <bes, f>-. r2. r16 r64 r2 r32 r128 es,,8-.\sfz <g, es> <bes, es g> es,-. <as, d> <bes, d as> es,-. <g, es> <bes, es g> d,-. <g, es> <bes, es g> c,-. <g, e> <bes, e g> c,-. <g, e> <c e bes> f,,-. <f, bes, des> <bes, des e> f,,-. <f, c> <as, c f> bes,,-. <f, d> <bes, d as> b,,-. <g, f> <d f g> c,-. <g, es> <c es g> a,,-. <ges, es> <c es ges> bes,,-. <f, es> <bes, es as> bes,,,-. <f, d> <bes, d as> es,,-. <g, es> <bes, es g> es,-. <g, es> <bes, es g> es,,-. <as, ces es> <ces es as> es,-. <as, ces es> <ces es as> es,,-. <g, es> <bes, es g> es,-. <g, es> <bes, es g> \key es \major es,,-. <as, ces es> <ces es as> es,-. <as, ces es> <ces es as> es,,-. <g, bes, es> <bes, es g> es,-. <g, es> <bes, es g> \tuplet 3/2 { es,-. <f, d> <bes, as> } es,-. <f, d> <bes, as> es,-. <g, es> <bes, g> a,,-. <f, es> <c es f> bes,,-. <f, es> <bes, es as> bes,,,-. <f, d> <bes, d as> es,,-. <g, es> <bes, es g> es,-. <g, es> <bes, es g> as,,,-.\sfz <es, as, ces> <as, ces es> <ces es as> <as, ces es> <es, as, ces> r2. r16 r64 r32 r128 as,,,8-.\sfz <es, as, ces> <as, ces es> <es, as, ces> <as, ces es> <es, as, ces> r8. r64 r2 r128 bes,,8-. <f, bes, es> <bes, es as> b,,-.\fermata <g, f> <d f g> c,-. <g, es> <c g> a,,-. <c es> <c es f> R4*63/4 r32. r1 |
          r |
          r2.. r128 es,,8-!-.\fermata bes, bes,, es, bes, bes,,8. r4 r32. r4. r128 <es, bes,>4.-. <g,, d,> <es,, bes,,>2\fermata r4 |
        }
        \new Voice { \voiceTwo
          s2 s8 es,-. <as, d> <ces d as> |
          es,,-.\sfz \tuplet 6/4 { <g, es> <bes, es g> } d,,4-. \tuplet 6/4 { <g, es> } s s32 s128 s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s4. s32 s128 f,,8-. <f, des> <bes, des e> f,,-. <f, c> <as, c f> s2. s16 s64 s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s4 s32 s128 es,,8-.\sfz <g, es> <bes, es g> es,-. <g, es> <bes, es g> s2 s8.. es,,8-.\sfz <g, es> <bes, es g> a,, <f, es> <ces es f> s4.. s32. s2. s128 f,4 s2.. s16.. s1 |
          s |
          s |
          s |
          s |
          s |
          s128 bes,4 s2 s8.. s64 s1 |
          s2.. s128
        }
        \new Voice { \voiceThree
          s1 |
          s2 s32 s128 <bes, es g>4 s8. s64 s1 |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2 s8 s128 es,,8 bes, bes,, es, bes, bes,, s2 s16.. s2.. s128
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
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s2. s128 bes,4 s2.. s16.. s2.. s128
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
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s |
          s8 s128 bes,4 s2 s16.. s2.. s128
        }
      >>
    >>
  >>
  \layout { }
  \midi { }
}

\version "2.26.0"
\score { \new PianoStaff << \new Staff = "a" \relative c''' { \key des \major \time 6/8 \tempo "Lent et doux" \ottava #1 <des f as>8\pp( <c es ges> <des f as> <es ges bes>4.) | \ottava #0 <bes, des ges>4.~ q8 r r | \repeat tremolo 12 { as32 des } | r16 des, f as des f as f des as f des | <es as c>2.\fermata }
 \new Staff = "b" \relative c' { \key des \major r8 as( bes ces4 bes8 | as4.~ as8) r r | \clef bass r8 f,( as des4.) | \clef treble r4 r8 <f as des>4.-\markup \italic "m.g." | <as, es' ges>2. }
 \new Staff = "c" \relative c, { \clef bass \key des \major <des as'>2.~ | q4.~ q8 r r | <ges des'>2. | <des des'>2.\sustainOn | <as as,>2.\sustainOff \bar "|." } >> }

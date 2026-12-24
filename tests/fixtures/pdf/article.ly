\version "2.26.0"
\header { title = "On the Second Subject" author = "A. Writer" tagline = ##f }
\markup \vspace #1
\markup \justify { The second subject of the first movement is stated first by the violins, over a held bass, and has the rhythm of the opening turned about. Example 1 gives it as it stands in the first edition; the slurs are those of the autograph, and the dynamic marks between brackets are the present writer's. }
\markup \vspace #1
\score { \new Staff \relative c'' { \time 3/4 \key ees \major g4(\p bes ees | d2 c4) | bes( aes g | f2.) } \layout { indent = 0 ragged-right = ##t } }
\markup \fill-line { \italic "Ex. 1: bars 41 to 44" }
\markup \vspace #1
\markup \justify { In the recapitulation it returns in the tonic, a fifth lower, and the bass moves in quavers. It will be seen that the third bar has now an appoggiatura, which the earlier editions print as a plain crotchet (see Example 2). }
\markup \vspace #1
\score { \new PianoStaff << \new Staff \relative c' { \time 3/4 \key ees \major c4(\p ees aes | g2 f4) | \appoggiatura f8 ees4( des c | bes2.) } \new Staff { \clef bass \key ees \major aes,8 c ees c aes, c | bes, ees g ees bes, d | c ees aes ees c ees | g, bes, ees bes, g,4 } >> \layout { indent = 0 ragged-right = ##t } }
\markup \fill-line { \italic "Ex. 2: bars 163 to 166" }
\markup \justify { Nothing of this is in the sketches. }

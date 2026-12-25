\version "2.26.0"
\header { title = "Intervals and Scales" composer = "Exercise sheet 4" tagline = ##f }
\score { \new Staff { \omit Staff.TimeSignature \time 8/1 \clef treble \key c \major c'1 d' e' f' g' a' b' c'' \bar "|." } \header { piece = "1. The major scale" } \layout { indent = 0 } }
\score { \new Staff { \omit Staff.TimeSignature \time 4/1 <c' e'>1_"M3" <d' f'>_"m3" <c' g'>_"P5" <b f'>_"d5" \bar "||" <c' a'>1_"M6" <e' c''>_"m6" <c' b'>_"M7" <d' c''>_"m7" \bar "|." } \header { piece = "2. Intervals" } \layout { indent = 0 } }
\score { \new PianoStaff << \new Staff = "u" \new Voice = "s" { \key g \major \time 4/4 <b' d''>2 <c'' e''> | <a' d''> <g' b'> | <c'' e''>2 <b' d''>4 <a' c''> | <g' b'>1 \bar "|." }
 \new Lyrics \lyricmode { "I"2 "IV" "V7" "I" "IV" "I6/4"4 "V7" "I"1 }
 \new Staff { \clef bass \key g \major g2 c' | fis g | c d4 d, | g,1 } >> \header { piece = "3. A cadence" } \layout { indent = 0 } }

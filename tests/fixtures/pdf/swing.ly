\version "2.26.0"
\header { title = "Blue Corner" composer = "Trad." tagline = ##f }
sw = \markup { \rhythm { 8[ 8] } = \rhythm { \tuplet 3/2 { 4 8 } } }
<< \new ChordNames \chordmode { f2:7 bes:7 | f1:7 | bes:9 | f2:7 d:7.9- | g:m7 c:13 | f1:6 }
\new Staff { \time 4/4 \key f \major \tempo \markup { Medium Swing ( \sw ) }
 r8 c''-. aes' f' \tuplet 3/2 { bes'8 b' c'' } r4 | ees''4-> r8 c''~ 2 | \improvisationOn b'4 b' b'8 b'4. \improvisationOff | aes'8 a' c'' d'' ees'' d'' c'' a' | bes'4\staccato d''8 f'' e''4-^ r | f''1\fermata \bar "|." } >>

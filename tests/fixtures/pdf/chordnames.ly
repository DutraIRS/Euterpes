\version "2.24.0"
\header { title = "Lead" composer = "Somebody" }
\score {
  <<
    \new ChordNames \chordmode { c2 a:m7 | bes:7 fis:m7.5- | g:7.9- ees/g | f:9 c:maj7 }
    \new Staff { \time 4/4 \tempo "Swing" c''4 d'' e'' f'' | r4 c'' e''2 | f'' e'' | a'4 c'' bes' a' }
  >>
  \layout { }
}

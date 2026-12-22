\version "2.26.0"
\paper { indent = 0 }
\new Staff {
  \time 4/4
  \tempo "Andante" 4 = 60
  \repeat percent 2 { << { c''4 d'' } \\ { e'2 } >> } |
  \tempo "Allegro" 4 = 120
  << { \repeat percent 2 { c''4 d'' } } \\ { g'1 } >> |
  \tempo \breve = 60
  \repeat percent 4 { e''4 } |
  \break
  c''4( d'') e''2 |
  \ottava #1 \repeat percent 2 { c''''4 d'''' e'''' f'''' } |
  \ottava #0 c''4 d'' e'' f'' |
  \ottava #1 g''''1 |
  \ottava #0 c''4 d''( e'' f'') |
  \break
  \time #'((3 2) . 8) c''4. d''4 |
  \time #'((3 . 8) (2 . 4)) c''4. d''2 |
  c''4. d''2 |
}
\layout { ragged-right = ##f }

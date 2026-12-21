% F161: each new \score shows its time signature; \omit Staff.TimeSignature hides it.
\version "2.24.0"
\score { \new Staff { \time 3/4 c''4 d'' e'' | f''2. | } }
\score { \new Staff { \time 3/4 g''4 a'' b'' | c'''2. | } }
\score { \new Staff { \omit Staff.TimeSignature \time 3/4 c'''4 b'' a'' | g''2. | } }

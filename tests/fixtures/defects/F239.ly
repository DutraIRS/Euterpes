% F239: six 4/4 bars of eighths; where the line breaks without \euterpes-bars
\version "2.24.0"
\paper { line-width = 180\mm }
\score { \new Staff { \time 4/4 \repeat unfold 6 { c'8 d' e' f' g' a' b' c'' } } }

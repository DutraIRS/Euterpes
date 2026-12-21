% F028: a line width that differs from score to score (page to page)
\version "2.24.0"
\paper { left-margin = 20\mm }
\score { \new Staff { c'1 d' e' f' g' a' b' c'' } \layout { line-width = 150\mm ragged-right = ##f } }
\pageBreak
\score { \new Staff { c'1 d' e' f' g' a' b' c'' } \layout { line-width = 100\mm ragged-right = ##f } }

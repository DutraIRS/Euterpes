% F044: zero-size translated markup on a note counts as ink when a system's Y-offset places it
\version "2.24.0"
\score { {
  \once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 20))
  c'1^\markup \with-dimensions #'(0 . 0) #'(0 . 0) \translate #'(0 . 6) "label" } }

% F198: the same Y-offset for the first line stands at the same height as in LilyPond
\version "2.24.0"
\paper { top-margin = 10\mm left-margin = 15\mm line-width = 180\mm indent = 0\mm }
\score {
  \new Staff {
    \once \override Score.NonMusicalPaperColumn.line-break-system-details =
      #'((Y-offset . 20))
    c'1 d'1
  }
}

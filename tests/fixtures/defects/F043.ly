% F043: Y-offset of each line is absolute from the page top
\version "2.24.0"
\score { \new Staff { c'1 } }
\markup "between the scores"
\score {
  \new Staff {
    \once \override Score.NonMusicalPaperColumn.line-break-system-details =
      #'((Y-offset . 60))
    d'1
  }
}

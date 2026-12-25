% F300: Y-offset of the first system under a tall heading moves it linearly
\version "2.24.0"
\header { title = \markup \fontsize #8 "A Tall Heading" }
\score {
  \new Staff {
    \once \override Score.NonMusicalPaperColumn.line-break-system-details =
      #'((Y-offset . 20))
    c'1
  }
}

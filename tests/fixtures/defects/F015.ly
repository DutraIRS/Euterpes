% F015: first-page footnotes and the plate number, one footer
\version "2.24.0"
\paper {
  oddFooterMarkup = \markup \column {
    \if \on-first-page \fill-line { "(1) A footnote on the first page." }
    \fill-line { \null "15538" }
  }
}
\score { \new Staff { c'1 \pageBreak d'1 } }

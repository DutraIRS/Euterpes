% F012: footers that differ on odd and even pages, and on the last page
\version "2.24.0"
\paper {
  oddFooterMarkup = \markup { \fill-line { "odd page footer" } }
  evenFooterMarkup = \markup { \fill-line { "even page footer" } }
}
\score { \new Staff { c'1 \pageBreak d'1 } }

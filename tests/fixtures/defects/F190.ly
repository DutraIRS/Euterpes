% F190: the even header page number printed bold and upright
\version "2.24.0"
\paper {
  evenHeaderMarkup = \markup { \fill-line { \bold \fromproperty #'page:page-number-string \null } }
  oddHeaderMarkup = \markup { \fill-line { \null \bold \fromproperty #'page:page-number-string } }
}
\score { \new Staff { c'1 \pageBreak d'1 \pageBreak e'1 } }

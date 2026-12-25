% F248: header fill-line with null and a page number
\version "2.24.0"
\paper { oddHeaderMarkup = \markup \fill-line { \null \bold \fromproperty #'page:page-number-string } }
{ c'1 \pageBreak c'1 }

% F247: bold lost in footer markup and page number of a header
\version "2.24.0"
\paper { oddFooterMarkup = \markup \fill-line { \null \bold "plate 7" \null }
         oddHeaderMarkup = \markup \fill-line { \null \bold \fromproperty #'page:page-number-string } }
{ c'1 }

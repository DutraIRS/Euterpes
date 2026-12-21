% F014: hspace, overlay, combine in markups
\version "2.24.0"
{ c'1^\markup \line { "a" \hspace #8 "b" }
  d'1^\markup \overlay { "xxxxxxxx" \translate #'(2 . 0) "yy" }
  e'1^\markup \combine "AAAAAAAA" "bb" }

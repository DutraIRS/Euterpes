% F144: negative hspace in a line
\version "2.24.0"
{ c'1 }
\markup \line { "abc" \hspace #-3 "def" }
\markup \line { "abc" \hspace #0 "def" }

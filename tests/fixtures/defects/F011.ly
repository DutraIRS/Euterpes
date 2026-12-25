% F011: justify-line and fill-line in a score's markup
\version "2.24.0"
\score { { c'1 } }
\markup \override #'(line-width . 60) \justify-line { "one" "two" "three" }
\markup \override #'(line-width . 60) \fill-line { "one" "two" "three" }

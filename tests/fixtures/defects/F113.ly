% F113: justify-line width against line-width
\version "2.24.0"
{ c'1 }
\markup \override #'(line-width . 80) \justify-line { "alpha" "beta" "gamma" "delta" }

% F142: justify-line under fontsize in column or line
\version "2.24.0"
{ c'1 }
\markup \override #'(line-width . 80) \fontsize #1 \justify-line { "a" "b" "c" }

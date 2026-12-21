% F214: one styled word styles the whole line
\version "2.24.0"
{ c'1 }
\markup \override #'(line-width . 100) \justify-line { "a" \italic "parler" "b" }

% F240: a markup after the last system that does not fit below it
\version "2.24.0"
\score { \new Staff { \repeat unfold 9 { c'1 \break } } }
\markup \vspace #30
\markup "A closing remark."

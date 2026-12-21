% F170: italic of one word inside a justified markup
\version "2.24.0"
{ c'1 }
\markup \override #'(line-width . 80) \justify { "See" \italic "No. 5" "of the book" }

% F334: vspace after the line in a footer column
\version "2.24.0"
\paper { oddFooterMarkup = \markup \column { "line" \vspace #3 } }
{ c'1 }

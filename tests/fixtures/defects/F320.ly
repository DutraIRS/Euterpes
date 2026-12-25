% F320: if on-first-page before an unbraced markup
\version "2.24.0"
\paper { oddFooterMarkup = \markup \if \on-first-page \bold "x" } { c''1 \pageBreak c''1 }

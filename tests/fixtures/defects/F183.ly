% F183: an odd-page footer with a plate number, and a footnote near it
\version "2.24.0"
\paper {
  oddFooterMarkup = \markup { \fill-line { "15538" \null } }
}
\score { \new Staff { c'1 } }
\markup "(1) a footnote under the music"

% F262: a long note beside four sixteenths: the sixteenths keep their share of the width.
\version "2.24.0"
\new Staff {
  \time 3/4
  << { c''2 r4 } \\ { r4 d''16 e'' f'' g'' a''4 } >> |
  c''4 d''16 e'' f'' g'' a''4 |
}

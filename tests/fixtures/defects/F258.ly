% F258: a short last line on a \magnifyStaff staff is spread (ragged-right = ##f) like LilyPond's.
\version "2.24.0"
\paper { ragged-right = ##f  ragged-last = ##f  left-margin = 15\mm  right-margin = 15\mm }
\new Staff \with { \magnifyStaff #4/5 } {
  c''4 d'' e'' f'' | g''4 a'' b'' c''' | d'''1 | \break
  c'''4 b'' a'' g'' | f''1 |
}

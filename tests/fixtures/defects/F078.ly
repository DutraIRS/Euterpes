% F078: the last system of a score is spread like LilyPond's (ragged-last = ##f), not compressed.
\version "2.24.0"
\paper { ragged-right = ##f  ragged-last = ##f  left-margin = 15\mm  right-margin = 15\mm  indent = 0\mm }
\new Staff {
  c''4 d'' e'' f'' | g''4 a'' b'' c''' | d'''1 | \break
  c'''4 b'' a'' g'' | f''1 |
}

% F235: in bars made narrow by \euterpes-bars, whole noteheads must not overlap.
\version "2.24.0"
euterpes-bars =
#(define-void-function (edges) (string?)
   "Euterpes' own: where the bar lines of the line beginning here stand. LilyPond does nothing."
   #t)
\new Staff { \time 2/2 \euterpes-bars "13 15 17 19" c''1 | d''1 | <e'' g''>1 | c'''1 | }

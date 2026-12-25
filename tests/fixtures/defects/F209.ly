% F209: \euterpes-bars in a score with no \break inside it
\version "2.24.0"
% euterpes-commands: begin
euterpes-bars =
#(define-void-function (edges) (string?)
   "Euterpes' own: where the bar lines of the line beginning here stand, in staff spaces from its left end. LilyPond does nothing."
   #t)
% euterpes-commands: end
{ \euterpes-bars "40 76 113" \time 8/1 c''1 c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' }

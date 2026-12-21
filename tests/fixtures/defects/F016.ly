% F016: euterpes-space moves text only, not systems
\version "2.24.0"
% euterpes-commands: begin
euterpes-space =
#(define-void-function (room) (string?)
   "Euterpes' own: staff spaces added here. LilyPond does nothing."
   #t)
% euterpes-commands: end

\score { { c'1 } }
\euterpes-space "10"
\score { { d'1 } }

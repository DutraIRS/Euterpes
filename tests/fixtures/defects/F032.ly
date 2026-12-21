% F032: vspace and euterpes-space units differ
\version "2.24.0"
% euterpes-commands: begin
euterpes-space =
#(define-void-function (room) (string?)
   "Euterpes' own: staff spaces added here. LilyPond does nothing."
   #t)
% euterpes-commands: end

{ c'1 }
\markup "first"
\markup \vspace #3
\markup "second"
\euterpes-space "3"
\markup "third"

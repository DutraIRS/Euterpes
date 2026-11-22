\version "2.26.0"
\header {
  % A picture above the title: a PNG beside the score, as LilyPond 2.24 and later print it.
  dedication = \markup \image #Y #16 "seikilos.png"
  title = "The Epitaph of Seikilos"
  subtitle = "Epitaph from Tralles, first or second century"
  composer = "Seikilos"
}

% Welcome to Euterpes. This is the oldest whole song that has come down to us,
% carved on a tombstone. Edit the text and the score follows.
% Press Play below, or Ctrl+Space. Click a note to find it in the text.
%
% "As long as you live, shine; let nothing grieve you at all.
%  Life is short, and time asks for its due."

\relative c'' {
  \key d \major
  \time 6/8
  \tempo 4. = 50
  a8 e'4 e4. |
  cis8( d e) d4. |
  cis4 d8 e d( cis) |
  b8 a4 b8( g4) |
  a8 cis e d cis( d) |
  cis8 a4 b8( g4) |
  a8 cis b d e cis |
  a8 a4 a8( fis e) |
  \bar "|."
}
\addlyrics {
  Ὅ -- σον ζῇς φαί -- νου
  μη -- δὲν ὅ -- λως σὺ λυ -- ποῦ
  πρὸς ὀ -- λί -- γον ἔσ -- τι τὸ ζῆν
  τὸ τέ -- λος ὁ χρό -- νος ἀπ -- αι -- τεῖ.
}
\addlyrics {
  Hó -- son zêis, phaí -- nou
  mē -- dèn hó -- lōs sù lu -- poû
  pròs o -- lí -- gon és -- ti tò zên
  tò té -- los ho khró -- nos ap -- ai -- teî.
}

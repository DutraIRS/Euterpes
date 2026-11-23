\version "2.26.0"
\header {
  title = "The Epitaph of Seikilos"
  subtitle = "Epitaph from Tralles, first or second century"
  % A picture centred over the composer's name: a PNG beside the score, as LilyPond 2.24
  % and later print it. The number is its height in staff spaces.
  composer = \markup \center-column { \image #Y #16 "seikilos.png" "Seikilos" }
}

% Welcome to Euterpes. This is the oldest whole song that has come down to us,
% carved on a tombstone. Edit the text and the score follows.
% Press Play below, or Ctrl+Space. Click a note to find it in the text.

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

% Words under the music: each \markup after the score is a paragraph, set apart by the
% padding in \paper. A \center-column keeps its lines together (\fill-line centres it on
% the page); \justify-string fills the width, its first line indented.

\paper {
  score-markup-spacing.padding = #3
  markup-markup-spacing.padding = #2
}

\markup \fill-line {
  \center-column {
    \italic "As long as you live, shine; let nothing grieve you at all."
    \italic "Life is short, and time asks for its due."
  }
}

\markup \justify-string "The epitaph of Seikilos is the oldest whole piece of music that has come down to us with its notation. It is carved on a small marble column, a gravestone, found in 1883 near Aydın in Turkey, where the city of Tralles stood. Signs above the letters of the song give the pitch of each note, and marks over the signs give its length. The stone is now in the National Museum of Denmark, in Copenhagen."

\markup \justify-string "Before the song, the stone speaks for itself in a couplet, an elegiac distich:"

\markup \fill-line {
  \center-column {
    "Εἰκὼν ἡ λίθος εἰμί. τίθησί με Σεικίλος ἔνθα"
    "μνήμης ἀθανάτου σῆμα πολυχρόνιον."
    \italic "I am a stone, an image: Seikilos sets me here,"
    \italic "a lasting sign of undying remembrance."
  }
}

\markup \justify-string "After the song comes a dedication, read “Seikilos to Euterpe”: Euterpe is perhaps his wife; she is also the muse of music and lyric poetry, after whom this program is named."

\markup \fill-line { \with-url "https://en.wikipedia.org/wiki/Seikilos_epitaph" "More about it: the Seikilos epitaph on Wikipedia" }

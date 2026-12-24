\version "2.26.0"
\header { title = "Worksheet 7: Note names and counting" tagline = ##f }
\markup { "Name: ______________________" \hspace #20 "Date: ______________" }
\markup \vspace #1
\score { << \new Staff = "a" \relative c' { \time 4/4 \override Staff.TimeSignature.stencil = ##f e4 g b d | f c a f' | c, d e f | g a b c \bar "|." }
 \new Lyrics \lyricmode { \override LyricHyphen.stencil = ##f "___"4 "___" "___" "___" "___" "___" "___" "___" "___" "___" "___" "___" "___" "___" "___" "___" } >> \header { piece = "1. Write the name of each note under it." } \layout { indent = 0 } }
\score { << \new RhythmicStaff { \time 2/4 c4 c8 c | c c c4 | c8. c16 c4 | c2 \bar "|." } \new Lyrics \lyricmode { "1"4 "2"8 "+" "1" "+" "2"4 "1"8. "e"16 "2"4 "1"2 } >> \header { piece = "2. Count aloud and clap." } \layout { indent = 0 } }
\score { \new Staff { \time 4/4 s1 | s1 | s1 | s1 \bar "|." } \header { piece = "3. Write a melody of your own." } \layout { indent = 0 } }
\score { \new Staff { \time 3/4 \clef bass c4 e g | b, d g | r e c | r2. \bar "|." } \header { piece = "4. Add the missing rests." } \layout { indent = 0 } }

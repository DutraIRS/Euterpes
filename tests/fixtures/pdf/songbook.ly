\version "2.26.0"
\paper { indent = 0 }
mel = \relative c'' { \key f \major \time 3/4 c4 a f | g2 a4 | bes g e | f2. \bar "|." }
wo = \lyricmode { \set stanza = "1." The sun is low, the day is done and gone }
\header { title = "Songs" }
\markup \justify { Sing these songs slowly at first, in one breath for each line, and keep to the words; then faster, day by day, until they run without any effort and as evenly as a string of pearls. }
\score { << \new Staff \new Voice = "v" \mel \new Lyrics \lyricsto "v" \wo >> \header { piece = "1. Evening" } }
\markup { \column { "2. The stars come out above the hill," "The river runs, the wind is still," "And all the birds are sleeping." } \hspace #8 \column { "3. The lamp is lit, the door is barred," "The moon looks in upon the yard," "Her quiet watch is keeping." } }
\markup \vspace #1
\score { << \new Staff \new Voice = "v" \mel \new Lyrics \lyricsto "v" \wo \new Lyrics \lyricsto "v" { \set stanza = "2." _ The run -- ning stream is clear, the air is still } >> \header { piece = "2. Morning" } }
\markup \fill-line { \null \italic \column { "2. The stars come out above the hill," "The river runs, the wind is still," "And all the birds are sleeping." } \null }
\markup \vspace #1
\markup \fill-line { \column { \column { "3. The holly bears a blossom" "As white as lily flower" } \vspace #0.5 \column { "4. The holly bears a berry" "As red as any blood" } } \column { \column { "5. The holly bears a prickle" "As sharp as any thorn" } \vspace #0.5 \column { "6. The holly bears a bark" "As bitter as any gall" } } }

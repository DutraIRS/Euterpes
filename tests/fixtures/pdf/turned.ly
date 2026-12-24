\version "2.26.0"
% Stems turned against the pitch, voices that change sides, and rests set at another height.
\paper { #(set-paper-size "a6landscape") indent = 0 tagline = ##f }
\score {
  \new PianoStaff <<
    \new Staff {
      \time 4/4
      \stemUp d''4 e'' \stemNeutral c'' f' |
      <<
        { \voiceTwo e'4 f' g' a' }
        \new Voice { \voiceOne c''4 g''\rest e'' r }
      >> |
      \oneVoice r4 a''4\rest \stemDown c' d' |
    }
    \new Staff {
      \clef bass
      c4 r d'\rest e |
      << { e4 \stemDown f \stemUp g a } \\ { c2 c4 r } >> |
      c1 |
    }
  >>
}

\version "2.24.0"
\header { title = "Signs" }
\score {
  \new Staff \relative c'' {
    \time 4/4 c4\snappizzicato d\halfopen e\thumb f\stopped | c\slashturn d\haydnturn e\lineprall f\prallprall |
    c2\veryshortfermata d\shortfermata | e\longfermata f\verylongfermata | c\henzeshortfermata d\henzelongfermata |
    c4\signumcongruentiae d\accentus e\ictus f\espressivo | c\upprall d\downprall e\upmordent f\downmordent | c\pralldown d\prallup e\prallmordent f\reverseturn |
    c\lheel d\rheel e\ltoe f\rtoe | c1\open | d\flageolet | c2\varcoda d | c2 \breathe d |
    \override BreathingSign.text = \markup \musicglyph "scripts.tickmark" c2 \breathe d | \override BreathingSign.text = \markup \musicglyph "scripts.rvarcomma" c2 \breathe d \bar "|."
  }
}

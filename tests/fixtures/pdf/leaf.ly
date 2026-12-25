\version "2.24.0"
#(set! paper-alist (cons '("leaf" . (cons (* 150 mm) (* 130 mm))) paper-alist))
\paper {
  #(set-paper-size "leaf")
  indent = 0
  first-page-number = 16
  print-first-page-number = ##t
  oddHeaderMarkup = \markup \fill-line { "" \italic "Somebody & Nobody" }
  evenHeaderMarkup = \oddHeaderMarkup
  oddFooterMarkup = \markup \fill-line {
    \italic "www.example.org" \italic "Twelve Studies" \fromproperty #'page:page-number-string
  }
  evenFooterMarkup = \oddFooterMarkup
}
\header {
  title = "Study 12"
  subtitle = "Estudo 12"
  subsubtitle = "Anonymous (1756–1791) · An Air"
}
\markup \column {
  "Work on the tone, first as written and then, one octave higher,"
  "as softly as you can. Listen to a good singer before you play it:"
  "the first of them breathes where the second does not."
}
\markup \italic \column {
  "Trabalhe a sustentação do som, primeiro na altura escrita, depois"
  "uma oitava acima, com a afinação de um cantor. Ouça antes de tocar:"
  "o primeiro respira onde o segundo não respira."
}
\score {
  \fixed c' {
    \override Score.BarNumber.font-shape = #'italic
    \time 6/8 \key f \major
    \tempo "Andante" 4. = 44-52
    f4. bes8 c' d' | b!4. c' | R2. | \break
    bes!4. bes8 a g | cis'4. c'!8 c' c' | f2. \bar "|."
  }
}

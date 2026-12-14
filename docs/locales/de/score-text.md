# Partiturtext

Eine Partitur ist eine LilyPond-Textdatei `.ly`. Euterpes verwendet diesen Text als einzige Kopie der Partitur und liest ihn in ein Modell ein, um im Notensystem zu zeichnen, abzuspielen und zu bearbeiten. Beim Speichern wird genau der Text geschrieben, den du siehst. Wie du ihn bearbeitest, steht unter [Musik schreiben](writing.md).

Eine minimale Partitur:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Das mitgelieferte `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly` (*Das Epitaph des Seikilos*, mit einer Zeichnung über dem Namen des Komponisten, einer Seite Text unter der Musik und seinem Liedtext in Griechisch und in lateinischen Buchstaben) ist ein größeres Beispiel.

## Was verstanden wird

Euterpes liest den gängigen Teil von LilyPond, darunter die zehn Stücke der Bibliothek:

- relative und absolute Tonhöhen, in jeder der Notennamen-Sprachen von LilyPond (auch gewählt mit `\include "english.ly"`),
- Akkorde, Haltebögen, Bögen, N-Tolen (auch `\scaleDurations`), Vorschlagsnoten sowie mehrere Stimmen und Notensysteme (`\new Staff`, `\new PianoStaff`, `\parallelMusic`, `\change Staff`),
- Schlüssel, Tonarten, Taktarten, Tempoangaben und Wiederholungen,
- Dateien neben der Partitur, mit `\include` eingebunden, angezeigt und abgespielt; ihre Noten
  werden in der eigenen Datei geändert,
- `\break` und `\pageBreak`,
- Größe, Farbe und Stil, die ein Markup verlangt, und Markup-Befehle, die eine Datei sich ohne
  Scheme selbst definiert,
- Blatt, Notensystemgröße, Abstände, Seitenzahlen und Fußzeile, die `\paper` festlegt,
- ein `\markup` auf oberster Ebene vor einem `\score`, über dessen Musik gedruckt,
- Dynamik, Artikulationen, Fermaten, Triller und die anderen gängigen Verzierungen und Zeichen,
- das Haltepedal (`\sustainOn`, `\sustainOff`), Wörter an Noten (`^"dolce"`, `-\markup`),
- eigene Kurznamen einer Datei für Zeichen, gelesen so, wie die Datei sie definiert: Mit `sn = \sustainOn`
  und `sf = \sustainOff` hebt `\sf` das Pedal auf, statt ein Sforzando zu bedeuten,
- ein Bild über dem Namen des Komponisten: `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` im `\header`, die PNG-Datei neben der Partitur (16 ist ihre Höhe in
  Linienabständen), Bild und Name aufeinander zentriert am rechten Rand; oder
  über dem Titel, als `dedication`; LilyPond 2.24 und neuer druckt es ebenfalls,
- Text unter der Musik: Jedes `\markup` auf oberster Ebene danach ist ein Absatz, mit Abstand
  zwischen den Absätzen: `\justify-string` füllt die Breite (Euterpes rückt außerdem die erste
  Zeile ein, LilyPond nicht), `\wordwrap-string` setzt ihn im Flattersatz, `\fill-line` zentriert eine Zeile,
  `\center-column { ... }` zentriert mehrere zusammengehaltene Zeilen, jede in ihrem eigenen `\italic`
  oder `\bold`; `\with-url` erzeugt einen Link, der sich per Klick öffnet,
- Notensysteme, die ausgeblendet werden, solange sie leer sind, auch in der ersten Zeile, mit
  `\with { \override VerticalAxisGroup.remove-first = ##t }`.

Bögen, Haltebögen, Artikulationen, Fermaten, Triller und Dynamik werden im Notensystem gezeichnet.

Was Euterpes nicht versteht, bleibt im Text erhalten, wird nie gelöscht und als Problem aufgeführt: im Text unterstrichen, erklärt, wenn die Maus darauf ruht, und in der unteren Leiste gezählt. Der Rest der Partitur wird trotzdem angezeigt und gespielt. Was der Leser behält, aber nicht zeichnet, ist kein Problem.

## Euterpes’ eigene Ergänzungen

Eine Datei kann Daten enthalten, die nur Euterpes liest (etwa woher ein Bild stammt), auf zwei
für LilyPond unbedenkliche Arten:

- **eigene `\header`-Felder**, deren Namen Bindestriche enthalten dürfen (`euterpes-source = "..."`);
  LilyPond behält unbekannte Header-Felder ohne Beschwerde, und
- **wirkungslose Funktionen mit einfachen Zeichenketten als Argumenten**, definiert in einem Block am Anfang der Datei
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) und aufgerufen auf oberster Ebene,
  innerhalb von Musik oder um Musik herum (`\euterpes-note "from page 12 of the scan"`). Die Datei lässt sich
  mit jedem LilyPond ohne Include kompilieren, und Euterpes behält jeden Aufruf und seine Argumente Byte für Byte.

Beide werden still gelesen: Sie sind keine Probleme, und keine Note geht durch sie verloren.

## Zwei Notensetzer

Das Notensystem, das du bearbeitest, ist Euterpes’ eigener Live-Notensatz: schnell und gut genug zum Lesen und Bearbeiten. Für die Seite, die du druckst, setzt LilyPond denselben Text besser. Siehe [Notensatz mit LilyPond](lilypond.md).

## Sicherheit

Euterpes’ Leser führt nie Scheme-Code aus. LilyPond tut es beim Setzen; setze daher keine Partitur aus einer nicht vertrauenswürdigen Quelle, ohne sie gelesen zu haben. Siehe [Datenschutz](privacy.md#safety-of-score-files).
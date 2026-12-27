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
- `\break`, `\pageBreak` und `\noBreak` sowie `\autoBreaksOff` (auch `\autoLineBreaksOff` und `\autoPageBreaksOff`), nach dem Zeilen und Seiten nur dort umbrechen, wo die Datei es sagt,
- Größe, Farbe und Stil, die ein Markup verlangt, und Markup-Befehle, die eine Datei sich ohne
  Scheme selbst definiert,
- Blatt, Notensystemgröße, Abstände, Seitenzahlen und Fußzeile, die `\paper` festlegt, und wo jede Zeile steht (`line-break-system-details`): Ihr `Y-offset` wird gemessen, wie LilyPond ihn misst, vom oberen Rand des Musikbereichs der Seite bis zur Oberkante der Tinte der Zeile, was immer die Seite darüber enthält, und `alignment-distances` legt die Abstände ihrer Notensysteme fest,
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
- ein Vorwort: Ein `\bookpart`, der nur Markups enthält, bekommt eigene Seiten, `\pageBreak` beginnt die nächste, mit `\box \column` im Rahmen und `\justify-line` über seine `line-width` verteilt,
- Notensysteme, die ausgeblendet werden, solange sie leer sind, auch in der ersten Zeile, mit
  `\with { \override VerticalAxisGroup.remove-first = ##t }`,
- wie die Taktzahlen an den Zeilenanfängen aussehen, in `\context { \Score … }`: `\omit BarNumber` und `\override BarNumber` mit `font-size`, `font-series`, `font-shape`, `self-alignment-X` und `padding`,
- die Nummer eines Takts, wo sie nicht die nächste der Zählung ist: `\set Score.currentBarNumber = #20`,
- ein Name im `\header` auf mehreren Zeilen: `composer = \markup \right-column { "Franz Schubert" "(1797-1828)" }`, oder `\column` oder `\center-column`,
- die Kopf- und Fußzeilen der Seiten (`oddHeaderMarkup`, `oddFooterMarkup`): Zeilen in einer `\column` so weit auseinander, wie ihr `baseline-skip` sagt, `\pad-markup` für den Raum um sie herum, `\hspace` vor einer Zeile und `\if \on-first-page`, `\unless \on-first-page` oder `\if \on-last-page`,
- wie der Liedtext aussieht, in `\context { \Lyrics … }`: `\override LyricText` mit `font-size`, `font-series` und `font-shape` und `\override VerticalAxisGroup` mit `nonstaff-relatedstaff-spacing.basic-distance` (vom Notensystem zur ersten Strophe), `nonstaff-unrelatedstaff-spacing.padding` (der Raum bis zum Notensystem unter dem Text) und `nonstaff-nonstaff-spacing.minimum-distance` (von Strophe zu Strophe),
- wo eine Zeile aus Dynamikzeichen und Gabeln steht, von der Mitte des Notensystems aus: `\once \override DynamicLineSpanner.Y-offset = #-6`, und ein von seiner Note verschobenes Dynamikzeichen: `-\tweak extra-offset #'(1.5 . 0)\f`,
- wie groß eine Tempoangabe ist und wo sie steht: `\once \override Score.MetronomeMark.font-size` und `extra-offset`,
- wie weit vom Schlüssel die Vorzeichnungen stehen, für die ganze Partitur: `\override Score.Clef.space-alist.key-signature = #'(minimum-space . 3.5)`.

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

### Stumme Befehle

Wo LilyPond keine Schreibweise für das hat, was eine Seite braucht, sagen es Euterpes’ eigene Befehle: wirkungslose Funktionen, die LilyPond ausführt und übergeht und denen Euterpes’ Notensetzer folgt ([ADR 12](adr/012-silent-commands.md)). Eine Datei, die einen davon aufruft, definiert ihn in einem Block, den Euterpes nach `\version` schreibt, zwischen `% euterpes-commands: begin` und `% euterpes-commands: end`. Ohne den Block könnte LilyPond die Datei nicht ausführen, daher meldet `check` eine Warnung.

| Befehl | Sagt |
|---|---|
| `\euterpes-bars "e1 e2 … en"` | Steht dort, wo der erste Takt einer Zeile beginnt, wie `line-break-system-details`: wo der Taktstrich beginnt, der jeden Takt der Zeile beendet, in Linienabständen vom linken Ende ihrer Notenlinien (nach dem Einzug), eine Zahl je Takt. Die Noten jedes Takts werden auf seine Breite verteilt, und die Zeile endet bei der letzten Zahl. |
| `\euterpes-places "x1 x2 \| x3 … xn"` | Steht neben `\euterpes-bars`: wo die Noten der Zeile stehen, Takt für Takt, mit einem Taktzeichen zwischen den Takten. Eine Zahl für jeden Zeitpunkt des Takts, an dem in irgendeinem Notensystem etwas beginnt: die Mitte der Notenköpfe oder der Pause, in denselben Linienabständen. Einen Takt ohne Zahlen oder mit einer anderen Anzahl als seine Zeitpunkte (einen, dem eine Note hinzugefügt wurde) verteilt Euterpes selbst. |
| `\euterpes-space "n"` | Steht auf oberster Ebene, zwischen Partituren und Markups: `n` Linienabstände mehr Raum dort auf Euterpes’ Seite, oder weniger, wenn negativ. Die Seite von LilyPond bewegt sich nicht; `\vspace` bewegt beide. |

## Zwei Notensetzer

Das Notensystem, das du bearbeitest, ist Euterpes’ eigener Live-Notensatz: schnell und gut genug zum Lesen und Bearbeiten. Für die Seite, die du druckst, setzt LilyPond denselben Text besser. Siehe [Notensatz mit LilyPond](lilypond.md).

## Sicherheit

Euterpes’ Leser führt nie Scheme-Code aus. LilyPond tut es beim Setzen; setze daher keine Partitur aus einer nicht vertrauenswürdigen Quelle, ohne sie gelesen zu haben. Siehe [Datenschutz](privacy.md#safety-of-score-files).
# Notentext und Bearbeitung

Eine Partitur ist eine LilyPond-Textdatei `.ly`. Euterpes verwendet diesen Text als kanonisches Dokument und parst ein unterstütztes Teilset für Anzeige und Wiedergabe. So muss kein separates bearbeitbares Partiturmodell gepflegt werden, das vom Dateiinhalt abweichen könnte.

## Bearbeitungsmodell

Öffne oder schreibe die Partitur im Texteditor. Die Live-Ansicht spiegelt den geparsten Text wider; sie ist kein unabhängiger Noteneditor. Beim Speichern bleibt dein Text erhalten, statt aus der gerenderten Ansicht neu erzeugt zu werden. Versteht der Parser eine Konstruktion nicht, kann ihre Darstellung unvollständig sein. Sichere wichtige Partituren vor der Bearbeitung.

Eine minimale Partiturstruktur:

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

Dies veranschaulicht LilyPond-Notation und garantiert nicht, dass der aktuelle Parser jeden Befehl unterstützt. Ein Projektbeispiel ist `euterpes/resources/scores/welcome.ly`.

## Notensatz

Die integrierte Partiturfläche bietet die unmittelbare interaktive Ansicht. Ist LilyPond installiert, kann die Anwendung damit eine gesetzte Vorschau erzeugen. Es sind getrennte Renderer: Die Live-Ansicht bevorzugt Reaktionsgeschwindigkeit, LilyPond liefert das druckreife Ergebnis.

## Kompatibilität und Sicherheit

Euterpes liest den geläufigen Teil von LilyPond, darunter die zehn mitgelieferten Stücke der
Bibliothek. Dazu gehören unter anderem Tuplets, auch über `\scaleDurations`.

Euterpes implementiert nicht die gesamte LilyPond-Sprache. Komplexes Scheme, benutzerdefinierte Engraver und nicht unterstützte Befehle werden vom Live-Parser möglicherweise nicht dargestellt. LilyPond-Quelltext kann beim Kompilieren Scheme-Code ausführen. Kompiliere Partituren aus nicht vertrauenswürdigen Quellen nur nach Prüfung. Importer und unterstützte Formate sind noch in Entwicklung; das genaue Verhalten eines Checkouts zeigen Anwendung und Repository-Tests.
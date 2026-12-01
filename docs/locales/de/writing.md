# Musik schreiben

Eine Partitur in Euterpes ist eine LilyPond-Textdatei `.ly`. Auf der Seite **Schreiben** bearbeitest du sie auf zwei nebeneinander liegenden Wegen: im Text und im Notensystem. Beide verändern denselben Text und können jederzeit gewechselt werden.

![Die Seite Schreiben](../website/assets/screenshots/write-light.png)

## Der Text ist maßgeblich

Euterpes hält keine separate Partiturkopie, die später in die Datei zurückgeschrieben wird. Ein Klick oder Zug im Notensystem wird als kleine Textänderung ausgeführt, als hättest du sie getippt. Der übrige Dateiinhalt bleibt exakt erhalten: Kommentare, Abstände und unbekannte Befehle.

Auch eine Bearbeitung im Notensystem nimmt **Strg+Z** deshalb wie jede Texteingabe zurück, pro Aktion ein Schritt. **Rückgängig** und **Wiederholen** stehen nach den Ribbon-Tabs neben Neu, Öffnen und Speichern und sind in jedem Tab verfügbar.

## Im Text schreiben

Schreibe LilyPond. Eine minimale Partitur:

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

Nach kurzer Tippause folgt das Notensystem. Die untere Leiste spielt die sichtbare Musik.

**Probleme.** Unlesbarer Inhalt wird im Text unterstrichen; der Maus-Hinweis erklärt warum. Das Warnsymbol der unteren Leiste zählt und findet Probleme. Ein Problem verhindert Anzeige und Wiedergabe des übrigen Inhalts nicht. Bewahrte, aber nicht gezeichnete Bestandteile gelten nicht als Fehler. [Partiturtext](score-text.md) listet die verstandene Syntax.

**Text und Notensystem gemeinsam.** Ein Klick auf eine Note wählt ihren Text; der Textcursor hebt die zugehörige Note hervor.

**Text ausblenden.** Die Schaltfläche links, **Strg+T** oder der Tab am Trenner schiebt den Text mit seiner letzten Breite weg oder zurück. *Ansicht ▸ Text anzeigen* tut dasselbe. Die Schriftgröße steht in Optionen.

## Im Notensystem schreiben

### Lesen und Bearbeiten

Stücke öffnen im Modus **Lesen**: Klick, Ziehen und Tastatur ändern die Partitur nicht. Ein Notenklick setzt den Start der Wiedergabe. **E** oder der Stift neben Rückgängig wechselt zu **Bearbeiten**, wo Auswahl, Palette, Tasten und Ziehen die Partitur verändern. **E** wechselt wieder zurück. Der Wiedergabecursor bewegt sich im Bearbeitungsmodus nicht. Ein Änderungsversuch im Lesemodus meldet „E drücken, um die Partitur zu ändern“. Werkzeuge zum Setzen wechseln automatisch in den Bearbeitungsmodus.

### Auswählen

- Klicke eine Note oder Pause an; eine Note erklingt dabei.
- Ziehe ein Rechteck, um alles Berührte auszuwählen.
- Mit **Umschalt** oder **Strg** und Klick wird die Auswahl erweitert oder verkleinert.
- **Strg+A** wählt alle Noten und Pausen (*Bearbeiten ▸ Alle Noten auswählen*).
- Ein Klick auf ein leeres Notensystem hebt die Auswahl auf, sofern kein Notenwert gewählt ist.

**Wiedergabestart.** Im Modus **Lesen** setzt ein Klick bei angehaltener oder pausierter Wiedergabe den Cursor. Im Bearbeitungsmodus bewegt der Cursor sich nicht. Der Zeiger zeigt die Aktion: Kreuz zum Schreiben, sonst Pfeil.

### Verschieben

- Ziehe eine Note nach oben oder unten. Loslassen ändert die Tonhöhe im Text. Aus einer Mehrfachauswahl werden alle verschoben.
- **Auf** und **Ab** bewegen einen Schritt, **Strg+Auf** und **Strg+Ab** eine Oktave.
- Seitliches Ziehen auf einen anderen Schlag der Stimme tauscht gegen eine gleich lange Note/Pause; der alte Ort wird Pause, damit der Takt voll bleibt. Ein Rückgängig stellt alles her. Der Zug muss überwiegend seitwärts sein.

### Die Palette

Die Palette liegt über dem Notensystem:

- **Schreiben**: Mausmodus, Notenwerte, Pausen, Vorzeichen, Zwischenablage und Wörter.
- **Zeichen**: Artikulationen, Verzierungen, Dynamik, Zeichen, Ausdruck, Tempo, Wiederholungen und Pedale.
- **Partitur**: Schlüssel, Tonart, Taktart, Takte und Titel.
- **Instrumente**: System hinzufügen, Tonumfang prüfen, Stimme herauslösen und transponieren.
- **Ansicht**: Zoom, Seiten-, Darstellungs- und Textmodi.

Neu, Öffnen, Speichern, Rückgängig und Wiederholen stehen nach den Tabs; Import, Aufnahme und Export rechts. Ein angeklicktes Symbol wird scharfgeschaltet und dann auf Noten angewendet oder gezogen. Wiederholtes Anwenden desselben Zeichens, Worts, Emojis oder Probezeichens entfernt es. Ein Vorzeichen betrifft im Akkord die angeklickte Note. **Text** und **Akkord** funktionieren ebenso. Tonart, Schlüssel oder Taktart können an beliebiger Stelle eines Takts abgelegt werden.

| Gruppe | Zeichen |
|---|---|
| Notenwerte | ganze, halbe, Viertel-, Achtel-, Sechzehntel-, Zweiunddreißigstelnote (Tasten 1 bis 6) |
| Punkt und Bogen | Punkt (`.`), Bindung zur nächsten Note |
| Pausen | gleich lang (Entf); ganz bis 32tel, ändern die Auswahl zur entsprechenden Pause |
| Vorzeichen | Kreuz (`+`), b (`-`), Auflösung (`=`), Doppelkreuz/-b; erzwungen (`!`) oder eingeklammert als Warnzeichen (`?`) |
| Artikulation | Staccato, Staccatissimo, Akzent, Tenuto, Marcato, Portato; Fermaten |
| Verzierungen | Triller, Mordent, Pralltriller, Doppelschlag, Arpeggio; Wiedergabe einschließlich Verzierungsnoten |
| Streicher und Bläser | Abstrich, Aufstrich, Flageolett, Bartók-Pizzicato, gestopft, offen |
| Oktave | 8va und 8vb: erste und letzte Note anklicken; wiederholtes Anwenden entfernt das Zeichen |
| Dynamik | ppp bis fff, sfz und fp; Crescendo/Decrescendo als Keil oder Wort mit Linie; Wiedergabe folgt ihnen |
| Ausdruck | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, beliebige Wörter; Symbol- und Emoji-Auswahl mit **☺** |
| Tempo | Wort, Viertel pro Minute oder beides, etwa `\tempo "Allegro" 4 = 132`; *rit.*, *accel.*, *a tempo* |
| Wiederholung | ausgewählte Takte, zwei Endungen, Segno, Coda, *D.C. al Fine*, *D.S. al Coda*, *Fine* |
| Pedal | Haltepedal (*Ped.*), loslassen (`✱`), Wechsel; Sostenuto; Una corda und tre corde |
| Triole und Vorschlag | **Triole** teilt die Note in drei; Vorschläge stehen eine Stufe darüber vor der Note |
| Fingersatz | 0 bis 5; wird in MusicXML ausgetauscht |
| Glissando | Linie zur nächsten Note, in Halbtönen gespielt |
| Tremolo | Striche am Hals in Achteln, Sechzehnteln oder Zweiunddreißigsteln |
| Zäsur und Atem | Zäsurschlag mit Schlag Stille; kurze Atempause |
| Taktstriche | doppelter und Schlussstrich |
| Schlüssel | Violin, Tenor, Bass, Alt |
| Taktarten | 2/4, 3/4, 4/4, 6/8 |

Die Wahl eines Notenwerts ändert die Auswahl und bestimmt neue Noten.

### Neue Noten

- Mit gewähltem Wert auf eine freie Stelle klicken.
- Mit **A** bis **G** eine Note dieses Werts nach der Auswahl einfügen.
- Einen Notenwert aus der Palette auf das System ziehen.

### Mehrere Noten bearbeiten

Auswählen und anschließend:

| Ziel | Aktion |
|---|---|
| Kopieren, Ausschneiden, Einfügen | **Strg+C**, **Strg+X**, **Strg+V**; eingefügte Noten folgen der Auswahl. |
| Duplizieren | **Strg+D** |
| Löschen | **Entf** oder **Rücktaste** ersetzt durch Pausen. |
| Transponieren | *Bearbeiten ▸ Transponieren…* (**Strg+Umschalt+T**) nach Intervall oder *In eine Tonart*. |
| Titel | *Partitur ▸ Titel* oder Doppelklick: Widmung, Titel, Untertitel, Komponist und Katalognummer im `\header`. Ein Bild über dem Komponisten bleibt. |

Jede Aktion ist ein Rückgängig-Schritt und verändert nichts außerhalb der Auswahl. Dasselbe findet sich im Menü *Bearbeiten*.

## Ganze Takte

Aktiviere ein **Takt**-Werkzeug (*Schreiben ▸ Takte*): **Alle Systeme** oder **Dieses System**. **⊕** über Taktstrichen fügt einen leeren Takt ein. Ziehen verschiebt Takte; Klick wählt, Umschalt-Klick erweitert auf einen Bereich. Anschließend funktionieren Taktaktionen oder Tasten:

| Ziel | Aktion |
|---|---|
| Leeren Takt davor einfügen | **Einfg** |
| Leeren Takt am Ende | *Taktaktionen ▸ Leeren Takt am Ende hinzufügen* |
| Duplizieren | **Strg+D** |
| Löschen | **Entf** |
| Leeren und Pausen behalten | *Taktaktionen ▸ Leeren: Pausen* |
| Früher oder später | **Alt+Links**, **Alt+Rechts** |

Auf einem System verschiebt sich dessen spätere Musik; Pausen gleichen unterschiedliche Systemlängen aus. Zeichen zwischen Takten behalten ihre Stelle. Jede Operation ist ein Rückgängig-Schritt und wird nur angewendet, wenn danach jeder Takt vollständig ist. Ungewöhnlich strukturierte Musik wie über Taktstriche laufende Stimmen oder `\parallelMusic` muss im Text bearbeitet werden.

## Tonarten, Taktarten und Schlüssel

Ziehe Schlüssel oder Taktart auf eine Note, um `\clef` oder `\time` einzusetzen. Eine Tonart wählst du auf der Partitur-Palette in **Tonart**; sie wird am Taktanfang als etwa `\key d \major` geschrieben. Tonart- und Taktartwechsel gelten für alle Systeme; transponierende Instrumente erhalten die lesbare Tonart, Schlüssel nur ihr eigenes System. Ganze Instrumentensysteme ergänzt *Instrument hinzufügen* ([Komposition](composition.md)).

## Während des Schreibens spielen

Mit **Strg+Leertaste** jederzeit abspielen. Leere Systemzeilen werden ausgelassen.

## Partiturseiten

Die Partitur kann eine Seite anzeigen (**Ansicht ▸ Jeweils eine Seite anzeigen**, Strg+Umschalt+P), mit **Strg+Links** und **Strg+Rechts** blättern oder dem Cursor auf einer langen Zeile folgen. Optionen wählen A3, A4, A5, Letter, Legal, Tabloid oder eigene Millimetermaße sowie Hoch-/Querformat. Zeilen enden an Taktstrichen. Standard ist A4 mit 2 cm Rand; *An Fenster anpassen* nutzt stattdessen die Fenstergröße. Die Bildschirmseite ist eine Druckvorschau; *Als PDF exportieren* verwendet dasselbe Papier.

## Druckqualität

Der editierbare Satz stammt vom schnellen internen Notensetzer. Mit installiertem [LilyPond](https://lilypond.org/) bietet *Export* zusätzlich PDF, PNG, SVG und Druckvorschau. Fehlt LilyPond, gib seinen Ort in Optionen an. Fehlermeldungen enthalten **Zur Zeile**. Siehe [Notensatz mit LilyPond](lilypond.md).

## Sicherheit

LilyPond-Dateien können Programme (Scheme) enthalten. Euterpes' eigener Leser führt sie nicht aus, LilyPond aber beim Satz. Setze keine Partitur aus unbekannter Quelle, ohne sie geprüft zu haben.

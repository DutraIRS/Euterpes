# Musik schreiben

Eine Partitur in Euterpes ist eine LilyPond-Textdatei `.ly`. Auf der Seite **Schreiben** bearbeitest du sie auf zwei nebeneinander liegenden Wegen: im Text und im Notensystem. Beide verändern denselben Text und können jederzeit gewechselt werden.

![Die Seite Schreiben](../website/assets/screenshots/write-light.png)

## Der Text ist maßgeblich

Euterpes hält keine separate Musikkopie, die später in die Datei zurückgeschrieben wird. Ein Klick oder Zug im Notensystem wird als kleine Textänderung ausgeführt, als hättest du sie getippt. Der übrige Dateiinhalt bleibt exakt erhalten: Kommentare, Abstände und unbekannte Befehle. Freihand- und Textanmerkungen sind eine Ausnahme: Sie werden in einer separaten Begleitdatei gespeichert.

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
- Ziehe eine Note **seitwärts** zu einem anderen Schlag ihrer Stimme und in derselben Bewegung nach oben oder unten, um ihre Tonhöhe zu ändern. Gehört sie zu mehreren aufeinanderfolgenden ausgewählten Noten, bewegen sie sich gemeinsam: Sie nimmt den Platz der gleich langen Note oder Pause dort ein und ihr alter Platz wird zur Pause, damit der Takt vollständig bleibt. Ein Rückgängig stellt alles her. Für eine zeitliche Verschiebung muss der Zug mehr als eine Notenbreite seitwärts gehen; ein überwiegend senkrechter Zug verändert nur die Tonhöhe.

### Die Palette

Die Palette liegt über dem Notensystem:

- **Schreiben**: Mausmodus, Takte, Anmerkungen, Zwischenablage und Wörter.
- **Noten**: Notenwerte, Pausen und Vorzeichen (unter Android bleiben sie auf Schreiben).
- **Zeichen**: Artikulationen, Verzierungen, Dynamik, Zeichen, Ausdruck, Tempo, Wiederholungen und Pedale.
- **Partitur**: Schlüssel, Tonart, Taktart, Takte und Titel.
- **Instrumente**: System hinzufügen, Tonumfang prüfen, Stimme herauslösen und transponieren.
- **Ansicht**: Zoom, Seiten-, Darstellungs- und Textmodi.

Neu, Öffnen, Speichern, Rückgängig und Wiederholen stehen nach den Tabs; Import, Aufnahme und Export rechts. Ein angeklicktes Symbol wird scharfgeschaltet und dann auf Noten angewendet oder gezogen. Wiederholtes Anwenden desselben Zeichens, Worts, Emojis oder Probezeichens entfernt es. Ein Vorzeichen betrifft im Akkord die angeklickte Note. **Text** und **Akkord** funktionieren ebenso. Tonart, Schlüssel oder Taktart können an beliebiger Stelle eines Takts abgelegt werden.

### Anmerkungen

Wähle auf dem Tab **Schreiben** in **Anmerkungen** **Freihand** und ziehe, um zu zeichnen, oder
**Textblock** und klicke, um mehrere Zeilen einzugeben. Textblöcke umbrechen am rechten
Seitenrand. **LaTeX-Block** akzeptiert ein LaTeX-Textfragment, auch Formeln wie `$x^2$`; zum
Anlegen oder Bearbeiten muss `pdflatex` lokal installiert sein. Euterpes nutzt das LaTeX-Programm aus den Optionen (Allgemein ▸ LaTeX), sonst `pdflatex` oder `xelatex`, wenn installiert; fehlt beides, bietet Euterpes unter Windows an, ein kleines (Tectonic) herunterzuladen, nur wenn du zustimmst. Es holt beim ersten Mal die TeX-Pakete, die ein Block braucht, aus dem Internet. Wähle **Anmerk. verschieben**, um
eine Markierung zu ziehen, doppelklicke einen Text- oder LaTeX-Block, um ihn zu bearbeiten, oder
wähle ihn aus und drücke Entf, um ihn zu entfernen. Mit Rechtsklick oder Escape beendest du das
Werkzeug.

Mit **Freihand** werden in **Schreiben ▸ Anmerkungen** die Bedienelemente für Stiftfarbe, -breite
(in Notensystemabständen) und Deckkraft aktiviert. Die Standardbreite ist 0,2; die Pfeile ändern
die Breite um 0,1 und die Deckkraft um 10 %. Jeder Strich behält seine eigenen Einstellungen,
auch in gerenderten Exporten.

**Text an Note** und **Emoji an Note** in derselben Gruppe setzen Markierungen über einer Note,
statt Anmerkungsblöcke frei auf der Seite zu platzieren.

Unter Android verwende **Schreiben ▸ Anmerkungen**, um zu zeichnen oder einen Textblock zu
platzieren. Wähle **Anmerkungen verschieben**, um eine Markierung auszuwählen und zu ziehen;
benutze die Bearbeiten- und Löschen-Schaltflächen für die ausgewählte Markierung. Der Dialog
**Stift** setzt Farbe, Breite und Deckkraft. Bestehende LaTeX-Blöcke werden angezeigt und
exportiert; sie lassen sich nur am Desktop anlegen und bearbeiten.

Anmerkungen werden separat neben der Partitur als `<score filename>.annotations.json` gespeichert;
behalte beide Dateien zusammen. Sie sind kein LilyPond-Text und nehmen an Rückgängig im
Partiturtext nicht teil. Siehe [Exporte](import-export.md#export), welche Formate sie enthalten.

| Gruppe | Zeichen |
|---|---|
| Notenwerte | ganze, halbe, Viertel-, Achtel-, Sechzehntel-, Zweiunddreißigstelnote (Tasten 1 bis 6) |
| Punkt und Bogen | Punkt (`.`), Bindung zur nächsten Note |
| Pausen | gleich lang (Entf); ganz bis 32tel, ändern die Auswahl zur entsprechenden Pause |
| Vorzeichen | Kreuz (`+`), b (`-`), Auflösung (`=`), Doppelkreuz/-b; erzwungen (`!`) oder eingeklammert als Warnzeichen (`?`) |
| Artikulation | Staccato, Staccatissimo, Akzent, Tenuto, Marcato, Portato; Fermaten |
| Verzierungen | Triller, Mordent, Pralltriller, Doppelschlag, Arpeggio und Zäsur; die Wiedergabe spielt die Noten der Verzierungen. Ein mit Vorzeichen geschriebener Doppelschlag zeigt diese an. |
| Trillerlinie | **tr~** benötigt eine erste und eine letzte Note (zuerst erste, dann letzte anklicken): *tr* über der ersten und eine Wellenlinie bis zur letzten. |
| Streicher und Bläser | Abstrich, Aufstrich, Flageolett, Bartók-Pizzicato, gestopft, offen und Atemzeichen |
| Oktave | 8va und 8vb: erste und letzte Note anklicken; wiederholtes Anwenden entfernt das Zeichen |
| Dynamik | ppp bis fff, sfz und fp; Crescendo/Decrescendo als Keil oder Wort mit Linie; Wiedergabe folgt ihnen |
| Ausdruck | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, beliebige Wörter; Symbol- und Emoji-Auswahl mit **☺** |
| Tempo | Wort, Viertel pro Minute oder beides, etwa `\tempo "Allegro" 4 = 132`; *rit.*, *accel.*, *a tempo* |
| Wiederholung | ausgewählte Takte, zwei Endungen, Segno, Coda, *D.C. al Fine*, *D.S. al Coda*, *Fine* |
| Pedal | Haltepedal (*Ped.*), loslassen (`✱`) und wechseln; Sostenuto; Una corda und tre corde. Das Pedallinien-Werkzeug zeichnet das Pedal als Linie von der ersten zur letzten angeklickten Note. |
| Zweitonstrémolo | **a~b** benötigt zwei aufeinanderfolgende Noten gleicher Dauer (erst die erste, dann die zweite anklicken) und schreibt sie als Tremolo zwischen den beiden mit `\repeat tremolo`; bei denselben zwei Noten wird es erneut entfernt. Es wird als eines gezeichnet und als abwechselnde Noten gespielt. |
| Zweite Stimme | **2.** legt den Takt der angeklickten Note als zwei Stimmen an: Der Takt bleibt wie zuvor, und eine zweite Stimme mit nach unten gerichteten Hälsen enthält eine Pause, in die du Noten klicken kannst. |
| Triole und Vorschlag | **Triole** teilt die Note in drei; Vorschläge stehen eine Stufe darüber vor der Note |
| Fingersatz | 0 bis 5; wird in MusicXML ausgetauscht |
| Glissando | Linie zur nächsten Note, in Halbtönen gespielt |
| Tremolo | Striche am Hals, als Achtel, Sechzehntel oder Zweiunddreißigstel gespielt; ein Tremolo zwischen zwei Noten ist das Zweitonstrémolo oben. |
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

Die Partiturzeilen erhalten Abstand nach dem Gezeichneten: Berühren Noten, Zeichen oder Wörter
eines Systems die des darunterliegenden Systems, wird diese Zeile mit mehr Platz neu gezeichnet.
Der Instrumentenname steht bei jeder Zeile links und überschneidet keine Klammern; ein mehrwortiger
Name kann in zwei Zeilen stehen, wenn die Spalte dadurch schmaler wird. Ein Wort, das ein
Legatobogen kreuzen würde, wird aus dessen Weg verschoben, und ein Oktavzeichen über mehreren
Stimmen eines Systems wird nur einmal gezeichnet.

## Partiturseiten

Die Partitur kann eine Seite anzeigen (**Ansicht ▸ Jeweils eine Seite anzeigen**, Strg+Umschalt+P), mit **Strg+Links** und **Strg+Rechts** blättern oder dem Cursor auf einer langen Zeile folgen. Optionen wählen A3, A4, A5, Letter, Legal, Tabloid oder eigene Millimetermaße sowie Hoch-/Querformat. Zeilen enden an Taktstrichen. Standard ist A4 mit 2 cm Rand; *An Fenster anpassen* nutzt stattdessen die Fenstergröße. Die Bildschirmseite ist eine Druckvorschau; *Als PDF exportieren* verwendet dasselbe Papier.

## Druckqualität

Der editierbare Satz stammt vom schnellen internen Notensetzer. Mit installiertem [LilyPond](https://lilypond.org/) bietet *Export* zusätzlich PDF, PNG, SVG und Druckvorschau. Fehlt LilyPond, gib seinen Ort in Optionen an. Fehlermeldungen enthalten **Zur Zeile**. Siehe [Notensatz mit LilyPond](lilypond.md).

## Sicherheit

LilyPond-Dateien können Programme (Scheme) enthalten. Euterpes' eigener Leser führt sie nicht aus, LilyPond aber beim Satz. Setze keine Partitur aus unbekannter Quelle, ohne sie geprüft zu haben.

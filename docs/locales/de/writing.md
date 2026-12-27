# Musik schreiben

Eine Partitur in Euterpes ist eine LilyPond-Textdatei `.ly`. Auf der Seite **Schreiben** bearbeitest du sie auf zwei nebeneinander liegenden Wegen: im Text und im Notensystem. Beide verändern denselben Text, sodass du jederzeit wechseln kannst.

![Die Seite „Schreiben“](../../../website/assets/screenshots/write-light.png)

## Der Text ist maßgeblich

Euterpes hält keine separate Musikkopie, die später in die Datei zurückgeschrieben wird. Ein Klick oder Zug im Notensystem wird als kleine Textänderung ausgeführt, als hättest du sie getippt. Der übrige Dateiinhalt bleibt exakt erhalten: Kommentare, Abstände und unbekannte Befehle. Freihand- und Textanmerkungen sind eine Ausnahme: Sie werden in einer separaten Begleitdatei gespeichert.

Auch eine Bearbeitung im Notensystem nimmt **Strg+Z** deshalb wie jede Texteingabe zurück, pro Aktion ein Schritt. Die Pfeile **Rückgängig** und **Wiederherstellen** stehen ganz links im Menüband vor seinen Reitern, neben Neu, Öffnen und Speichern, sodass sie in jedem Reiter da sind; sie sind ausgegraut, solange es nichts rückgängig zu machen oder wiederherzustellen gibt. Lass die Maus auf einem der beiden ruhen, um zu lesen, welchen Schritt er nimmt; die untere Leiste sagt, was rückgängig gemacht oder wiederhergestellt wurde. Was du direkt nach einer Bearbeitung im Notensystem tippst, ist ein eigener Schritt.

## Eine neue Partitur

*Datei ▸ Neu* (**Strg+N**) bietet eine leere Partitur an oder eine **wie die geöffnete**: dieselben Notensysteme, Instrumente, Schlüssel, Ton- und Taktart, mit so vielen Takten, wie du verlangst, und einer Pause in jedem.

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

**Probleme.** Was Euterpes nicht lesen kann, wird im Text unterstrichen. Halte die Maus über die Unterstreichung, um zu lesen, warum. Ein Symbol in der unteren Leiste zählt die Probleme; ein Klick darauf springt zum nächsten, ein Klick mit gedrückter **Umschalt**taste zum vorherigen. Ein Fenster sagt, was dort nicht stimmt, und hat ebenfalls *Vorheriges Problem* und *Nächstes Problem*. Ein Problem verhindert Anzeige und Wiedergabe des übrigen Inhalts nicht. Bewahrte, aber nicht gezeichnete Bestandteile gelten nicht als Probleme. [Partiturtext](score-text.md) listet die verstandene Syntax.

**Text und Notensystem gemeinsam.** Ein Klick auf eine Note wählt ihren Text; der Textcursor hebt die zugehörige Note hervor. Was eine Bearbeitung im Notensystem im Text geändert hat, ist farbig hinterlegt, bis du etwas anderes tust.

**Wörter und Takte finden.** **Strg+F** öffnet unter dem Text eine Leiste, die Wörter darin sucht, und die Partitur zeigt jede Stelle; **F3** geht zur nächsten und **Umschalt+F3** zur vorherigen. **Strg+H** ersetzt sie auch, einzeln oder alle; alle zusammen sind ein Schritt für Rückgängig. **Strg+G** fragt nach der Nummer eines Takts und geht dorthin, im Text und in der Partitur. Alle drei stehen im Menü *Bearbeiten*.

**Text ausblenden.** **Strg+T**, die Lasche am Trenner neben dem Text oder **Text** im Reiter Ansicht schiebt den Text nach links weg und mit seiner letzten Breite wieder zurück. *Ansicht ▸ Text anzeigen* tut dasselbe. Ziehe am Trenner, um den Text breiter oder schmaler zu machen. Die Textgröße stellst du unter *Optionen ▸ Erscheinungsbild ▸ Textgröße des Editors* ein.

## Im Notensystem schreiben

### Lesen und Bearbeiten

Ein Stück öffnet sich im Modus **Lesen**: Nichts, was du im Notensystem tust, ändert es – kein Klick, kein Ziehen, keine Taste. Ein Klick auf eine Note verschiebt die Stelle, an der die Wiedergabe beginnt, damit du von dort aus zuhören kannst. Drücke **E** oder *Bearbeiten* in der Gruppe **Maus** links im Menüband, um zu **Bearbeiten** zu wechseln, wo Klicks auswählen und Palette, Tasten und Ziehen die Partitur ändern; **E** (oder *Ansicht*) führt wieder zu Lesen zurück. Diese Gruppe steht dort auf jedem Reiter. In Bearbeiten bewegt ein Klick den Wiedergabecursor nie, damit er nicht im Weg ist. Versuchst du in Lesen eine Änderung, steht in einem kleinen Schild an der angeklickten Stelle und in der unteren Leiste „Drücke E, um die Partitur zu ändern“; ein Klick auf ein Werkzeug, das aktiv bleibt – ein Zeichen, ein Vorzeichen, ein Notenwert, Verschieben oder ein Taktmodus –, wechselt stattdessen zu Bearbeiten und aktiviert es dort.

Die untere Leiste sagt immer, was ein Klick in die Partitur gerade tut: Lesen oder Bearbeiten, das Werkzeug in der Hand oder auf welche Note ein Bindebogen noch wartet.

Lass in Bearbeiten die Maus auf einer Note ruhen, um ihren Namen, ihren Takt und ihren Schlag zu lesen („D5 · Takt 14, Schlag 2“). *Optionen ▸ Barrierefreiheit ▸ Unter der Maus* schaltet das aus.

**Klicke mit der rechten Maustaste** in die Partitur oder drücke die **Menütaste**, um zu sehen, was dort möglich ist: ab hier wiedergeben, eine Schleife ab oder bis zu diesem Takt; in Lesen auch das Stück üben und in Bearbeiten transponieren, Wörter schreiben, eine Pause daraus machen oder duplizieren. Solange du ein Werkzeug in der Hand hast, legt ein Rechtsklick es stattdessen ab.

### Auswählen

- Klicke eine Note oder Pause an, um sie auszuwählen. Ein Klick auf eine Note lässt sie auch erklingen.
- Ziehe ein Rechteck über das Notensystem, um alles auszuwählen, was es berührt.
- Mit **Umschalt** oder **Strg** und Klick fügst du eine Note der Auswahl hinzu oder nimmst sie heraus.
- **Strg+A** wählt alle Noten und Pausen (*Bearbeiten ▸ Alle Noten auswählen*).
- Ein Klick auf eine leere Stelle des Notensystems hebt die Auswahl auf, wenn in der Palette kein Notenwert gewählt ist.

**Wo die Wiedergabe beginnt.** Im Modus **Lesen** verschiebt ein Klick auf eine Note oder auf das leere Notensystem bei gestoppter oder pausierter Musik den Wiedergabecursor dorthin, und die Wiedergabe beginnt dort. In **Bearbeiten** wählen Klicks aus und lassen den Cursor, wo er ist; *Ab hier wiedergeben* im Menü eines Rechtsklicks und der [Streifen über der unteren Leiste](playback.md#eine-partitur-abspielen) bewegen ihn. Der Mauszeiger zeigt, was ein Klick tun wird: ein Kreuz, wo er eine Note schreibt, sonst der einfache Pfeil (über einer Note wählt er aus; auf dem leeren Notensystem verschiebt er in Lesen den Wiedergabecursor). Der Textcursor ist für Text da, den du tippst, nie für das Notensystem.

### Verschieben

- Wähle das Werkzeug **Verschieben** (die Hand in der Gruppe **Maus**), drücke dann auf eine Note und ziehe sie nach oben oder unten. Sie rückt stufenweise über das Notensystem; beim Loslassen ändert sich die Tonhöhe im Text. Sind mehrere Noten ausgewählt, drücke auf eine davon, um alle zu verschieben.
- **Hoch** und **Herunter** verschieben die Auswahl um einen Schritt, **Strg+Hoch** und **Strg+Herunter** um eine Oktave.
- Ziehe eine Note **seitwärts** zu einem anderen Schlag ihrer Stimme und in derselben Bewegung nach oben oder unten, um ihre Tonhöhe zu ändern. Gehört sie zu mehreren aufeinanderfolgenden ausgewählten Noten, bewegen sie sich gemeinsam: Sie nimmt den Platz der gleich langen Note oder Pause dort ein und ihr alter Platz wird zur Pause, damit der Takt vollständig bleibt. Ein einziges Rückgängig nimmt das zurück. Für eine zeitliche Verschiebung muss der Zug mehr als eine Notenbreite seitwärts gehen; ein überwiegend senkrechter Zug verändert nur die Tonhöhe.

### Die Palette

Die Palette liegt über dem Notensystem, in den Reitern des Menübands:

- **Schreiben**: Mausmodus, Takte, Anmerkungen, Zwischenablage und Wörter (Liedtext).
- **Noten**: Notenwerte, Pausen und Vorzeichen (unter Android bleiben sie auf Schreiben).
- **Zeichen**: alles, was zum Spielen und Lesen an Noten geschrieben wird: Artikulationen, Verzierungen, Dynamik, Streicher und Bläser, Fingersatz, Oktavzeichen, Ausdruck, Tempo, Wiederholungen und die Pedale.
- **Partitur**: wie das Stück angelegt ist: Schlüssel, Tonart, Taktart und Titel.
- **Instrumente**: das Notensystem eines Instruments hinzufügen, Tonumfänge prüfen, eine Stimme extrahieren und transponieren.
- **Ansicht**: Zoom, wie die Partitur angezeigt wird, die Seiten und der Text.

Neu, Öffnen, Speichern, Rückgängig und Wiederherstellen stehen ganz links vor den Reitern, Importieren, Aufnehmen und Exportieren ganz rechts, in jedem Reiter. **Ausschneiden**, **Kopieren**, **Einfügen**, **Duplizieren**, **Löschen** und **Transponieren** stehen nach Rückgängig und Wiederherstellen, grau, solange keine Note ausgewählt ist. In einem schmalen Fenster zeigen Importieren, Aufnehmen und Exportieren nur ihre Symbole, und diese sechs machen den Reitern Platz; das Menü *Bearbeiten* hat sie ebenfalls.

### Anmerkungen

Wähle im Reiter **Schreiben** in **Anmerkungen** **Freihand** und ziehe, um zu zeichnen, oder
**Textblock** und klicke, um mehrere Zeilen einzugeben. Textblöcke umbrechen am rechten
Seitenrand. **LaTeX-Block** akzeptiert ein LaTeX-Textfragment, auch Formeln wie `$x^2$`; zum
Anlegen oder Bearbeiten braucht es ein LaTeX-Programm: das in den Optionen genannte (Allgemein ▸
LaTeX), sonst `pdflatex` oder `xelatex`, wenn installiert. Fehlt beides, bietet Euterpes unter Windows an,
ein kleines (Tectonic) herunterzuladen, nur wenn du zustimmst; es holt beim ersten Mal die TeX-Pakete, die ein Block braucht, aus dem Internet.
Ein Werkzeug hier zu aktivieren wechselt von Lesen zu Bearbeiten, und Rückgängig nimmt eine Markierung zurück. Wähle **Anmerk. versch.**, um
eine Markierung zu ziehen, doppelklicke einen Text- oder LaTeX-Block, um ihn zu bearbeiten, oder
wähle ihn aus und drücke Entf, um ihn zu entfernen. Mit Rechtsklick oder Esc beendest du das
Werkzeug.

Mit **Freihand** werden in **Schreiben ▸ Anmerkungen** die Bedienelemente für Stiftfarbe, -stärke
(in Linienabständen) und Deckkraft aktiviert. Die Standardstärke ist 0,2; die Pfeile ändern
die Stärke um 0,1 und die Deckkraft um 10 %. Jeder Strich behält seine eigenen Einstellungen,
auch in gerenderten Exporten.

**Tinte in Text**, das unter der Stiftfarbe erscheint, solange **Freihand** gewählt ist, liest alles, was Sie geschrieben haben, seit Sie den Stift gewählt haben, und die Wörter werden zum Berichtigen angezeigt; **OK** setzt sie als Textblock an die Stelle der Handschrift, **Abbrechen** lässt sie stehen, und einmal Rückgängig bringt die Striche zurück. Gelesen wird auf Ihrem Computer, mit dem Wortleser, der zu Euterpes gehört. Er liest lateinische und griechische Buchstaben, Chinesisch und Japanisch, keine kyrillische, arabische oder koreanische Schrift.

**Text an der Note** und **Emoji an der Note** in derselben Gruppe setzen Markierungen über einer Note,
statt Anmerkungsblöcke frei auf der Seite zu platzieren.

Unter Android verwende **Schreiben ▸ Anmerkungen**, um zu zeichnen oder einen Text- oder
LaTeX-Block zu platzieren. Wähle **Anmerkungen verschieben**, um eine Markierung auszuwählen und zu ziehen;
benutze die Bearbeiten- und Löschen-Schaltflächen für die ausgewählte Markierung. Der Dialog
**Stift** setzt Farbe, Breite und Deckkraft. Ein Telefon hat kein LaTeX-Programm, also zeichnet
es einen LaTeX-Block selbst: die Formeln (`$…$`, `$$…$$`, `\[…\]`, `equation`, `align`, `gather`)
als MathML über die Web-Ansicht des Telefons, die Wörter mit den üblichen Textbefehlen
(`\textbf`, `\emph`, Größen, Akzente, `\\`, Listen). Alles andere wird mit Namen abgelehnt, damit
du es berichtigen kannst. Der Block wird als Bild in der Größe des Desktop-Bildes gespeichert und
sieht auf beiden gleich aus; Formeln können etwas anders aussehen als bei TeX.

Anmerkungen werden separat neben der Partitur als `<score filename>.annotations.json` gespeichert;
behalte beide Dateien zusammen. Sie sind kein LilyPond-Text und nehmen an Rückgängig im
Partiturtext nicht teil. Siehe [Exporte](import-export.md#export), welche Formate sie enthalten. Am
Desktop bleibt eine Markierung bei der Note, die ihr am nächsten ist, wenn vor dieser Note Musik
hinzugefügt oder entfernt wird.

Klicke auf ein Symbol, um es zu aktivieren, und dann auf die Noten, zu denen es gehört, oder ziehe es auf eine Note. Dasselbe Zeichen, dieselben Wörter, dasselbe Emoji oder Studierzeichen ein zweites Mal entfernt es wieder. Ein Vorzeichen ändert die eine Note eines Akkords, die du anklickst. **Liedtext** und **Akkord** funktionieren genauso: Klicke auf die Schaltfläche, dann auf eine Note, und tippe. Tonart, Schlüssel oder Taktart können an beliebiger Stelle eines Takts abgelegt werden.

| Gruppe | Symbole |
|---|---|
| Notenwerte | ganze, halbe, Viertel-, Achtel-, Sechzehntel-, Zweiunddreißigstelnote (Tasten 1 bis 6) |
| Punkt | Punkt (.), in der Gruppe *Note* nach den Notenwerten: Er verlängert die Note um die Hälfte ihres Werts |
| Pausen | eine Pause gleicher Länge (Entf); ganze, halbe, Viertel-, Achtel-, Sechzehntel- und Zweiunddreißigstelpausen, die die Auswahl in eine Pause dieses Werts verwandeln |
| Vorzeichen | Kreuz (+), b (-), Auflösungszeichen (=), Doppelkreuz, Doppel-b; das Vorzeichen in jedem Fall gedruckt (!) oder eingeklammert als Erinnerungsvorzeichen (?). Ein Auflösungszeichen auf einer Note ohne Vorzeichen druckt ein Erinnerungs-Auflösungszeichen. |
| Artikulationen | Legato: ein Bogen von der ersten angeklickten Note bis zur letzten (über Noten, die schon einen Bogen haben, ein Phrasierungsbogen, `\(` … `\)`); Staccato, Staccatissimo, Akzent, Tenuto, Marcato, Portato; Fermate, kurz und lang |
| Verzierungen | Triller, Mordent, Pralltriller, Doppelschlag, Arpeggio und Zäsur. Die Wiedergabe spielt die Noten der Verzierungen. Ein mit Vorzeichen geschriebener Doppelschlag wird mit ihnen gezeichnet. |
| Trillerlinie | **tr~** benötigt eine erste und eine letzte Note (zuerst erste, dann letzte anklicken): *tr* über der ersten und eine Wellenlinie bis zur letzten. |
| Streicher und Bläser | Abstrich, Aufstrich, Flageolett, Bartók-Pizzicato, gestopft, offen und Atemzeichen |
| Oktave | 8va und 8vb: Klicke die erste Note an, dann die letzte. Die Noten klingen wie zuvor und werden eine Oktave versetzt gedruckt; dasselbe noch einmal über denselben Noten entfernt das Zeichen. |
| Dynamik | ppp bis fff, sfz und fp; Crescendo und Decrescendo, als Gabeln oder als *cresc.* und *dim.* mit gestrichelter Linie. Die Wiedergabe folgt ihnen. Sind mehrere Noten ausgewählt, reicht eine Gabel von der ersten bis zur letzten. Für *p* < *f*: Wähle die Noten aus, wähle Crescendo, klicke dann die erste Note an und wähle *p*, dann die letzte und wähle *f*. |
| Ausdruck | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, kursiv an der ausgewählten Note; **Text an der Note**, das *T* unter Anmerkungen, schreibt beliebige andere Wörter; sein Feld hat wie das Titelfeld eine Schaltfläche **☺**, die ein Raster mit Symbolen und Emojis öffnet (Musikzeichen, Pfeile, Mathematik und Griechisch, Buchstaben mit Akzenten, Emojis), die du in den Text klicken kannst |
| Tempo | eine Tempoangabe an der ausgewählten Note: ein Wort (Allegro, Andante … oder ein eigenes), Viertel pro Minute oder beides, geschrieben als `\tempo "Allegro" 4 = 132`; die Wahl eines Worts schlägt sein übliches Tempo vor. *rit.*, *accel.* und *a tempo* kursiv. |
| Wiederholungen | Wiederholungszeichen und Wiederholung mit zwei Volten: aktiviert wie ein Bogen; klicke die Note an, mit der die Wiederholung beginnt, dann die, mit der sie endet (bei zwei Volten ist der Takt dieser letzten Note die erste Volta und der Takt danach die zweite); Segno; Coda; *D.C. al Fine*, *D.S. al Coda* und *Fine* an der ausgewählten Note |
| Pedal | das Haltepedal treten (*Ped.*), lösen (✱) oder wechseln (lösen und wieder treten) an der ausgewählten Note; dasselbe noch einmal entfernt es. Noten klingen weiter, bis das Pedal gelöst wird, und das Pedal eines Klaviers hält beide Hände. Das **Sostenuto**-Pedal (*Sost. Ped.* und sein Lösen) hält nur die Noten, die schon klingen, wenn es getreten wird. **Una corda** und **tre corde** treten und lösen das Leisepedal: Darunter angeschlagene Noten klingen leiser. Jedes Pedal ist eigenständig: Eines zu setzen lässt die anderen unberührt. Das Pedallinien-Werkzeug zeichnet das Pedal als Linie von der ersten angeklickten Note bis zur letzten. |
| Zweiton-Tremolo | **a~b** benötigt zwei aufeinanderfolgende Noten gleicher Dauer (erst die erste, dann die zweite anklicken) und schreibt sie als Tremolo zwischen den beiden mit `\repeat tremolo`; dasselbe noch einmal auf denselben beiden Noten entfernt es wieder. Es wird als ein Zeichen gezeichnet und erklingt als die beiden Noten im Wechsel. Klickst du stattdessen die letzte Note einer längeren Folge an, wird die Folge paarweise genommen, ein Tremolo für je zwei Noten, wie Streicherstimmen ein wanderndes Tremolo notieren. |
| Zweite Stimme | **2nd** legt den Takt der angeklickten Note als zwei Stimmen an: Der Takt bleibt wie zuvor, und eine zweite Stimme mit nach unten gerichteten Hälsen enthält eine Pause, in die du Noten klicken kannst. |
| Triolen und Vorschlagsnoten | **Triole** teilt eine Note in eine Triole gleicher Länge. Die beiden Vorschlagsnoten-Werkzeuge schreiben eine vor eine Note, eine Stufe darüber. |
| Fingersatz | Zahlen 0 bis 5 über einer Note, gesetzt aus der Gruppe Fingersatz im Reiter Zeichen auf die angeklickte Note; wird über MusicXML ausgetauscht |
| Glissando | eine Linie von einer Note zur nächsten, gespielt als Gleiten durch die Halbtöne dazwischen; gesetzt im Reiter Zeichen |
| Tremolo | Striche durch den Hals, gespielt als wiederholte Note; gesetzt im Reiter Zeichen in Achteln, Sechzehnteln oder Zweiunddreißigsteln. Ein Tremolo zwischen zwei Noten ist das Zweiton-Tremolo oben. |
| Zäsur und Atemzeichen | Eine Zäsur wird durch die oberste Linie gezeichnet und als ein Schlag Stille gehört; ein Atemzeichen ist als kurzes Absetzen vor der nächsten Note zu hören. Beide sind im Reiter Zeichen. |
| Taktstriche | doppelter Taktstrich und Schlussstrich, geschrieben am Ende des Takts der angeklickten Note |
| Schlüssel | Violin-, Tenor-, Bass-, Altschlüssel |
| Taktarten | 2/4, 3/4, 4/4, 6/8, 5/4, 7/8 und *Andere Taktart…* für jede andere, etwa 3+2/8 |

Die Wahl eines Notenwerts ändert die ausgewählten Noten auf diesen Wert, und **neue Noten erhalten diesen Wert**.

### Neue Noten

- Klicke mit gewähltem Notenwert auf eine freie Stelle des Notensystems: Dort wird eine Note geschrieben, in eine Pause oder nach der letzten Note. Über oder unter dem Notensystem werden die Hilfslinien, die die Note bräuchte, blass unter dem Mauszeiger gezeichnet, sodass du vor dem Klick siehst, wo sie landet.
- Drücke **A** bis **G**, um diese Note im gewählten Wert nach der Auswahl einzufügen.
- Ziehe einen Notenwert aus der Palette auf das Notensystem, um dort, wo du ihn ablegst, eine Note zu schreiben.

### Mehrere Noten bearbeiten

Auswählen und anschließend:

| Ziel | Aktion |
|---|---|
| Kopieren, Ausschneiden, Einfügen | **Strg+C**, **Strg+X**, **Strg+V**. Noten werden nach der ausgewählten Note eingefügt. |
| Duplizieren | **Strg+D** fügt direkt nach der Auswahl eine Kopie ein. |
| Löschen | **Entf** oder **Rücktaste** verwandelt die Noten in Pausen. |
| Transponieren | *Bearbeiten ▸ Transponieren…* (**Strg+Umschalt+T**), um ein Intervall aufwärts oder abwärts oder *In eine Tonart*, für die ausgewählten Noten oder die ganze Partitur. |
| Titel | *Partitur ▸ Titel* oder Doppelklick auf die Titel oben auf der Seite: Widmung, Titel, Untertitel, Komponist und Katalognummer (*Op.*, *BWV*), geschrieben in den `\header`. Ein Bild über dem Namen des Komponisten bleibt. Ein Rückgängig nimmt die Änderung zurück. |

Jede Aktion ist ein Schritt für Rückgängig, und keine Note außerhalb der Auswahl ändert sich.

All das findet sich auch im Menü *Bearbeiten*.

## Ganze Takte

Aktiviere ein **Takt**-Werkzeug (*Schreiben ▸ Takte*): **Alle Notensysteme** oder **Dieses Notensystem**, um die Musik eines einzelnen Systems allein zu verschieben. Über jedem Taktstrich erscheint ein **⊕** (bei *Dieses Notensystem* über jedem System): Ein Klick darauf schreibt dort einen leeren Takt. **Ziehe** einen Takt auf einen anderen, um ihn an diese Stelle zu verschieben. Klicke auf einen Takt, um ihn auszuwählen; **Umschalt** und ein Klick auf einen anderen Takt wählt alle Takte dazwischen, und das Ziehen eines davon verschiebt sie alle. Verwende dann *Taktaktionen* unter den beiden Werkzeugen oder die Tasten:

| Ziel | Aktion |
|---|---|
| Davor einen leeren Takt einfügen | **Einfg** |
| Am Ende einen leeren Takt hinzufügen | *Taktaktionen ▸ Am Ende einen leeren Takt hinzufügen* |
| Duplizieren | **Strg+D** |
| Löschen | **Entf** |
| Leeren, sodass Pausen bleiben | *Taktaktionen ▸ Leeren: Pausen* |
| Früher oder später verschieben | **Alt+Links**, **Alt+Rechts** |

Auf einem System verschiebt ein eingefügter, duplizierter oder gelöschter Takt die spätere Musik dieses Systems, und Pausen füllen das Ende jedes Systems, das zu kurz wird. Zeichen zwischen Takten, etwa ein Tonartwechsel oder ein Wiederholungszeichen, bleiben stehen, wenn Takte verschoben werden. Jede Aktion ist ein Rückgängig-Schritt.

Jede Änderung wird geprüft: Wenn danach nicht jeder Takt jedes Systems genau seine Noten enthält, wird nichts geändert, und die untere Leiste meldet das. Das passiert bei mancher ungewöhnlich geschriebenen Musik, etwa bei Stimmen, die über Taktstriche laufen, oder `\parallelMusic`, und wenn eine Verschiebung einen Takt an die Stelle eines Takts anderer Länge setzen würde. Ändere solche Takte im Text.

## Tonarten, Taktarten und Schlüssel

Ziehe einen Schlüssel oder eine Taktart aus der Palette auf eine Note, um `\clef` oder `\time` davor zu setzen. Für eine neue Tonart wähle eine in der Gruppe **Tonart** im Reiter Partitur und klicke auf eine Note (sieben gängige Tonarten oder *Andere Tonart…* für alle dreißig); sie wird als `\key d \major` am Anfang dieses Takts geschrieben. Ein Tonart- oder Taktartwechsel gilt für alle Systeme der Partitur, und das System eines transponierenden Instruments erhält die Tonart, die es liest (klingendes D-Dur ist E-Dur für eine Klarinette in B); ein Schlüssel ändert nur sein eigenes System. Ganze Instrumentensysteme fügst du mit **Instrument hinzufügen** im Reiter Instrumente hinzu ([Komposition](composition.md)).

## Während des Schreibens spielen

Spiele jederzeit ab: mit der **Leertaste**, solange du in der Partitur arbeitest, mit **Strg+Leertaste** überall, auch im Text. Systeme ohne Note in einer Zeile werden in dieser Zeile weggelassen, wie es das Präludium von Rachmaninow verlangt, und Klicks finden trotzdem das richtige System.

Die Partiturzeilen erhalten Abstand nach dem Gezeichneten: Berühren Noten, Zeichen oder Wörter
eines Systems die des darunterliegenden Systems, wird diese Zeile mit mehr Platz neu gezeichnet.
Der Instrumentenname steht links bei der ersten Zeile, der Kurzname, sofern die Datei einen angibt,
bei den späteren, und überschneidet keine Klammern; ein mehrwortiger
Name kann in zwei Zeilen stehen, wenn die Spalte dadurch schmaler wird. Ein Wort, das ein
Legatobogen kreuzen würde, wird aus dessen Weg verschoben, und ein Oktavzeichen über mehreren
Stimmen eines Systems wird nur einmal gezeichnet.

## Partiturseiten

Die Partitur kann jeweils eine Seite zeigen (**Ansicht ▸ Jeweils eine Seite anzeigen**, Strg+Umschalt+P) und mit **Strg+Links** und **Strg+Rechts** neben den Seitenpfeilen über der Partitur umblättern, oder dem Cursor entlang einer Musikzeile folgen. Eine Seite ist ein Blatt Papier: *Optionen ▸ Partituransicht ▸ Papier* wählt es – A3, A4, A5, Letter, Legal oder Tabloid, ein selbst in Millimetern vermessenes Blatt, hochkant oder quer –, und die Seiten brechen an Taktstrichen um, sodass eine Musikzeile nie zerschnitten wird. Das Papier ist A4 mit 2 cm Rand, bis du ein anderes wählst; *An Fenster anpassen* gibt den Seiten stattdessen die Größe des Fensters.

*Ansicht ▸ An Breite anpassen* (**Strg+0**) zoomt so, dass die Zeilen einer Seite das Fenster von einer Seite zur anderen füllen und die Seitenränder nicht zu sehen sind. **Strg** und das Mausrad zoomen ebenfalls, und die Note unter dem Mauszeiger bleibt, wo sie ist.

Die Bildschirmseite ist eine Vorschau des Drucks: *Als PDF exportieren* legt ihre Seiten auf dasselbe Papier, in derselben Größe, in der ein Drucker sie drucken würde.

## Notensatz in Druckqualität

Das Notensystem, das du bearbeitest, ist Euterpes’ eigener schneller Notensatz. Ist [LilyPond](https://lilypond.org/) installiert, bietet *Exportieren* zusätzlich von LilyPond gesetzte PDF-, PNG- und SVG-Dateien sowie eine Druckvorschau. LilyPond wird an den üblichen Orten gesucht; wird es nicht gefunden, gib seinen Ort in den Optionen an. Kann LilyPond eine Partitur nicht setzen, zeigt ein Fenster, was es gemeldet hat, mit einer Schaltfläche **Zur Zeile gehen**. Siehe [Notensatz mit LilyPond](lilypond.md).

## Sicherheit

LilyPond-Dateien können Programme (Scheme) enthalten. Euterpes’ eigener Leser führt sie nicht aus, LilyPond aber beim Satz. Setze keine Partitur von jemandem, dem du nicht vertraust, ohne sie vorher gelesen zu haben.

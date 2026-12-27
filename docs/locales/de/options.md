# Optionen

**Optionen** (das Zahnrad unten in der Seitenleiste, *Hilfe ▸ Optionen…* oder **Strg+,**) enthält sämtliche Einstellungen von Euterpes. Wie in den Einstellungsfenstern von Windows wartet eine Änderung, bis du **Anwenden** (ausgegraut, bis sich etwas geändert hat) oder **OK** drückst, das anwendet und schließt; **Abbrechen**, Esc oder die Schließen-Schaltfläche des Fensters verwerfen, was nicht angewendet wurde. So setzt das schrittweise Ändern einer Zahl, etwa der Druckgröße der Partitur, eine große Partitur nur einmal neu. Schaltflächen, die sofort mit Dateien arbeiten, etwa eine Soundfont hinzufügen, herunterladen oder löschen oder den Ordner der Bibliothek wählen, wirken weiterhin sofort. Einstellungen, die du auch anderswo findest, etwa die Übungsschalter in der Übungsleiste oder den Seitenmodus im Reiter Ansicht, sind dieselbe Einstellung: Änderst du sie an einer Stelle, folgt die andere.

## Allgemein

- **Sprache** der Oberfläche. Sie gilt ab dem nächsten Start.
- **Notennamen**: **Buchstaben** (C D E F G A B), **Deutsche Buchstaben** (C D E F G A H, mit B für B♭) oder **Solfège** (Do Re Mi Fa Sol La Si, wobei Do immer C ist). Das ändert die Namen, die das Programm anzeigt, etwa die Note, die du ziehst, die Tonarten im Fenster Transponieren, das Stimmgerät (auch sein A4) und die Listen der Noten außerhalb des Tonumfangs. Der Text der Partitur behält die Notennamen von LilyPond.
- **Bibliothek**: Ort deiner Stücke. **Ändern…** verschiebt sie in einen anderen Ordner (siehe [Bibliothek](library.md)).
- **Mit dem zuletzt geöffneten Stück beginnen**, anfangs aus; andernfalls öffnet das Programm *Das Epitaph des Seikilos*.
- **Beim Start nach Updates suchen**: die einzige Anfrage, die Euterpes von sich aus stellt (siehe [Datenschutz](privacy.md)).
- **Eine Kopie der Partitur in exportierten Dateien behalten**, anfangs an: Eine PDF-, Bild-, MIDI-, MusicXML- oder Audiodatei öffnet sich dann hier ohne Verlust wieder ([Import und Export](import-export.md#a-copy-of-the-score-in-every-file)). Wer die Datei von dir bekommt, erhält die Kopie ebenfalls.
- **Vor dem Export mitteilen, was ein Format nicht speichern kann**, anfangs an ([Was jedes Format enthält](import-export.md#what-each-format-holds)).
- **LaTeX-Programm (optional)**: das Programm, das LaTeX-Textblöcke setzt (pdflatex, xelatex oder tectonic), wenn Euterpes es nicht selbst findet.

## Erscheinungsbild

- **Design** des Programms: Windows folgen (unter Linux Systemeinstellung folgen), Hell, Dunkel, Sepia, Mitternacht, Schwarz oder Hoher Kontrast. **Schwarz** ist das dunkle Design auf echtem Schwarz: Auf einem OLED-Bildschirm sind schwarze Pixel ausgeschaltet, was Strom spart und in einem dunklen Raum am tiefsten wirkt.
- **Akzentfarbe**, **Textfarbe**, **Linkfarbe** und **Auswahlfarbe**: deine eigenen Farben über dem jeweils gewählten Design. Die Linkfarbe gilt für Links, etwa auf den Karten des Tutorials; die Auswahlfarbe gilt für ausgewählten Text und für ausgewählte Noten in der Partitur. Solange du sie nicht wählst, nehmen Links und Auswahl die Akzentfarbe an. Klicke auf das Farbfeld, um eine Farbe zu wählen; das Programm übernimmt sie mit Anwenden und behält sie, auch wenn du das Design wechselst. **Farbe des Designs verwenden** stellt die eigene Farbe des Designs wieder her. Text auf dem Akzent und auf der Auswahl wird schwarz oder weiß, je nachdem, was sich besser liest.
- **Design der Partitur**: die Papier- und Tintenfarben der Partitur, unabhängig vom Design des Programms.
- **Textgröße des Editors** und, ob lange Zeilen **am Fensterrand umbrechen**.

## Barrierefreiheit

- **Größe des Programms**, von 100 % bis 200 % in Schritten von 10 %: das ganze Programm, seine Fenster und seine Texte, größer oder kleiner gezeichnet. Sie gilt ab dem nächsten Start, wie die Sprache, und das Programm bietet an, neu zu starten, wenn du eine wählst. Eine Größe, die in der Umgebung mit `QT_SCALE_FACTOR` festgelegt ist, hat Vorrang vor dieser Auswahl; das Programm fragt deshalb nichts, solange eine gesetzt ist.
- **Ruhige Bewegung**, ein einziger Schalter, der jede Bewegung anhält, die das Programm von sich aus macht: Die Note am Cursor hört auf zu pulsieren, der Akkord, auf den die Musik beim Üben wartet, behält seine Größe, statt zu atmen, getroffene Noten schütteln sich nicht und brechen nicht aus (kein Lichtring, kein Leuchten, keine Funken, Sterne, Herzen oder Feuerwerke), ein hüpfender Cursor steht als Punkt oder Emoji still, und der Rand des Scheinwerfers der Anleitung bleibt ruhig, statt zu pulsieren. Was die Musik selbst tut, bleibt unberührt: Der Cursor folgt weiterhin der Musik, und das Pendel des Metronoms hat seinen eigenen Schalter.
- **Farben der Bewertung**: wie das Üben zeigt, wie eine Note gelaufen ist, in der Partitur und in den Zählern im Bereich links. Die Farben des Designs sind Grün für im Takt, Bernstein für zu früh oder zu spät, Rot für falsch und Violett für ausgelassen. Der andere Satz, für Augen, die Rot und Grün nicht unterscheiden, nimmt **Blau** für im Takt, **Gelb oder Ocker** für zu früh oder zu spät und **Orange** für falsch – ein Satz für helle Designs und einer für dunkle. Eine ausgelassene Note behält in beiden ihre Farbe.
- **Unter der Maus: die Note benennen, auf der die Maus ruht**, anfangs an: In Bearbeiten nennt ein kleines Schild den Namen der Note, ihren Takt und ihren Schlag.

Die Designs stehen auf der Seite „Erscheinungsbild“, und die Farben der Noten zum leichteren Lesen auf der Seite „Partituransicht“. Das Bedienelement, auf das die Tastatur wirkt, ist immer zu sehen: Schaltflächen, Kontrollkästchen, Listenzeilen und Reiter tragen einen Ring, wenn sie den Fokus haben, und die Textfelder behalten ihre Unterstreichung.

## Partituransicht

- **Papier**, quer oder nicht, oder eine **benutzerdefinierte** Größe; **Seitenränder**; der **Abstand zwischen Musikzeilen**, **zwischen Notensystemen**, **zwischen Titel und Untertitel** und **über dem Komponisten**. Die Seitenansicht und ein PDF-Export folgen diesen Werten. Legt eine Datei eigene Abstände zwischen Zeilen oder Notensystemen oder in ihrem `\paper`-Block ein eigenes Blatt und eigene Ränder fest, gelten diese, auf dem Bildschirm wie im PDF.
- **Druckgröße der Partitur** ändert die tatsächliche Größe der Musik auf Papier und im PDF, unabhängig vom Bildschirmzoom. 100 % ist die Größe, die die Datei mit `set-global-staff-size` festlegt, sonst die automatische Größe; ein größerer Prozentsatz kann mehr Seiten brauchen. Ein System, das zu hoch für das gewählte Blatt ist, wird passend verkleinert.
- **Seitenzahlen, Kopf- und Fußzeile**: wo die Seitenzahl steht (oben rechts, oben oder unten in der Mitte, unten rechts oder keine), die Nummer der ersten Seite und ob diese eine trägt, eine **Kopfzeile** für die Seiten nach der ersten und eine **Fußzeile** für jede Seite. In Kopf- und Fußzeile stehen `{title}`, `{composer}` und `{page}` für Titel, Komponist und Seitenzahl. Was die Datei selbst festlegt, hat Vorrang: `first-page-number` und `print-first-page-number`, der Platz, an den ihr Kopf- oder Fußzeilen-Markup die Seitenzahl setzt (keine, wenn sie die Kopfzeilen ohne Seitenzahl neu definiert), und die Zeilen ihres `oddFooterMarkup`, die die hier eingetragene Fußzeile ersetzen.
- Instrumentnamen folgen der Datei, wie LilyPond sie druckt: der `instrumentName` eines Notensystems steht vor der ersten Zeile, sein `shortInstrumentName` (aus dem `\with`-Block oder einem `\set Staff.shortInstrumentName` am Anfang) vor den späteren, und ohne Kurznamen steht dort nichts. Die erste Zeile beginnt um das `indent` aus dem `\paper`-Block der Datei vom Rand eingerückt, die anderen um `short-indent`, sofern die Datei diese festlegt; sonst wird jede Zeile so weit eingerückt, wie ihre eigenen Namen es brauchen. **Volle Instrumentnamen wiederholen, wenn es keinen Kurznamen gibt**, anfangs aus, setzt den vollen Namen vor jede Zeile eines Notensystems ohne Kurznamen.
- **Partitur anzeigen als** eine lange Bildlaufseite, einzelne Seiten oder eine Zeile, in der die Musik am Cursor vorbeizieht.
- **Noten nach Zeit verteilen**, damit sich der Cursor gleichmäßig bewegt.
- **Noten zum leichteren Lesen einfärben**: *Kreuze und Bs einfärben* malt jede alterierte Note – ihren Kopf, ihr Vorzeichen, ihren Hals, ihr Fähnchen, ihre Punkte und ihr eigenes Stück eines Balkens – in der Farbe der Kreuze oder der Bs; *Jede Note nach ihrem Namen einfärben* malt jedes C, D und so weiter in einer eigenen Farbe. Eine Note in einem Akkord behält ihre Farbe an ihrem eigenen Kopf, es sei denn, alle Noten des Akkords teilen sie. Jede Farbe lässt sich mit einem Farbfeld ändern.

## Üben

- **Übungsmodus**: *Warte auf mich* (die Partitur wartet auf jede richtige Note) oder *Tempo halten*.
- **Spielen mit**: den Bildschirm- und Computertasten, dem Mikrofon oder einem MIDI-Keyboard, das in der Übungsleiste gewählt wird.
- **Meine Stimme ebenfalls abspielen**, **meine gespielten Noten erklingen lassen**, **eine richtige Note in beliebiger Oktave akzeptieren**, **jeden Übungsdurchlauf aufnehmen, um ihn erneut anzusehen**.
- Was die Partitur beim Spielen zeigt: die gespielten Noten als **Schatten**, das **Pulsieren** der Note am Cursor, **wie lange jede Note gehalten wurde**.
- **Eine Schleife beginnt langsamer und wird dann schneller**: wo eine langsame Schleife beginnt und um wie viel schneller jeder Durchgang ist. Die Takte der Schleife gehören zum Stück und werden in der Übungsleiste gewählt.
- **Timing**: die **Eingabeverzögerung** und das **Pendel**, das mit den Klicks schwingt sowie das **Metronom hinter der Partitur** mit seiner Größe.
- **Die getroffene Note**: Ihr Kopf **pulsiert**, oder die **ganze Note wächst und wackelt** und kehrt dann zur normalen Größe zurück.
- **Ausbrüche bei jeder getroffenen Note**: ein sich ausdehnender Lichtring, eine leuchtende Aura, fliegende Funken, funkelnde Sterne, schwebende Herzen. **Feuerwerk** hat eine eigene Gruppe.
- **Effektfarben**: Lichtring und Leuchten nehmen stets die Farbe des Notenergebnisses an; Funken, Sterne, Herzen und Feuerwerk nehmen die gewählte **Palette** an: Regenbogen (alle Farben, von Note zu Note wechselnd), warm, kühl, Pastell, Gold oder **meine eigenen drei Farben**, die du mit Farbfeldern wählst.
- **Der Cursor**: sein Stil (ein senkrechter Strich, ein Punkt, ein hüpfender Punkt, ein Emoji oder ein hüpfendes Emoji), sein Emoji und seine Größe.

## Klang

- **Das gesamte Programm stummschalten** und **das Mikrofon geschlossen halten**, egal was danach fragt. Die beiden Schaltflächen rechts in der unteren Leiste tun dasselbe.
- **Mikrofon**: das, welches zuhört, oder *Wie das System*. Ein später angeschlossenes Mikrofon erscheint in der Liste, nachdem das Programm neu gestartet wurde.
- **Vorzähler vor Wiedergabe**, in Takten: Bei 0 beginnt die Musik sofort.
- **Tonhöhe von A4 für das Stimmgerät**, von 400 bis 480 Hz.
- **Cursor verzögern, damit er zum Klang passt**: wie lange der Cursor, die Pendel und die anderen
  Schlaganzeigen warten, bis der Klang zu hören ist. Eine Soundkarte spielt den Klang etwas später, als er ihr
  übergeben wird; ohne diese Einstellung läuft der Cursor also über eine Note oder erreicht das Pendel seine Seite,
  kurz bevor du sie hörst. **Automatisch** wartet so lange, wie die Soundkarte angibt; wirkt der Klang trotzdem
  verspätet, erhöhe den Wert (bis 500 ms), während Musik oder Metronom spielen, bis beides zusammenfällt.
  Es ändert nichts daran, wann Noten erklingen oder wie dein Spiel beim Üben bewertet wird.
- **Soundfonts** für die Musik und den Stimmton (siehe [Eigene Soundfonts](soundfonts.md)) und wo LilyPond liegt (siehe [Notensatz mit LilyPond](lilypond.md)).

## Dort gespeichert, wo du sie verwendest

Manche Einstellungen merkt sich die Seite, die sie verwendet, und sie werden in den Optionen nicht wiederholt: Größe und Position des Fensters, die zuletzt verwendeten Dateien, der Zoom, der Text neben der Partitur und seine Breite, das eingeklappte Menüband, ob die Einstellungen hinter Einrichtung im Reiter Üben gezeigt oder eingeklappt sind, die Takte einer Schleife, die Einstellungen jeder Übung auf der Seite „Üben“, Tempo und Schläge der Seite „Metronom“, Instrument, Note und Vergleich der Seite „Stimmgerät“ sowie der Fortschritt im Abenteuer.

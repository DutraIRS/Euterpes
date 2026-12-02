# Optionen

**Optionen** (Zahnrad am Fuß der Seitenleiste, *Hilfe ▸ Optionen…* oder **Strg+,**) enthält sämtliche Einstellungen von Euterpes. Änderungen gelten sofort und werden gespeichert; **Schließen** schließt lediglich das Fenster. Auch andernorts verfügbare Einstellungen, etwa Übungsschalter oder Seitenmodus, bezeichnen dieselbe Einstellung und bleiben synchron.

## Allgemein

- **Programmdesign**: Windows folgen, hell, dunkel, Sepia, Mitternacht, Schwarz oder hoher Kontrast. **Schwarz** ist das dunkle Design auf echtem Schwarz: OLED-Pixel sind ausgeschaltet, sparen Strom und wirken im dunklen Raum besonders tief.
- Eigene **Akzent-**, **Text-**, **Link-** und **Auswahlfarbe** über dem gewählten Design. Links sowie Auswahl in Text und Partitur verwenden bis zur eigenen Festlegung die Akzentfarbe. Über das Farbfeld kannst du wählen; die Änderung gilt sofort, bleibt gespeichert und übersteht Designwechsel. **Farbe des Designs verwenden** setzt die jeweilige Vorgabe zurück. Text auf Akzent- oder Auswahlfläche wird passend schwarz oder weiß.
- **Sprache** der Oberfläche; sie gilt ab dem nächsten Start.
- **Notennamen** als **Buchstaben** (C D E F G A B) oder **Solfège** (Do Re Mi Fa Sol La Si; Do ist immer C). Das ändert angezeigte Namen in Noten, Transposition, Stimmgerät und Tonumfangslisten sofort. Der Partiturtext behält LilyPonds Namen.
- **Bibliothek**: Ort deiner Stücke. **Ändern…** verschiebt sie in einen anderen Ordner (siehe [Bibliothek](library.md)).
- **Textgröße des Editors** und, ob lange Zeilen **am Fensterrand umbrechen**.
- **Beim Start nach Updates suchen**: die einzige Netzwerknutzung von Euterpes (siehe [Datenschutz](privacy.md)).
- **Kopie der Partitur in exportierte Dateien aufnehmen** ist anfangs aktiv: PDF, Bild, MIDI, MusicXML oder Audio öffnen sich dadurch ohne Verlust erneut ([Import und Export](import-export.md#a-copy-of-the-score-in-every-file)). Empfänger erhalten die Kopie ebenfalls.
- **Vor dem Export in ein Format dessen Verluste nennen** ist anfangs aktiv ([Inhalt der Formate](import-export.md#what-each-format-holds)).

## Partituransicht

- **Partiturdesign**: Papier- und Tintenfarbe unabhängig vom Programm.
- **Papier**, quer oder nicht, oder **benutzerdefinierte** Größe; **Seitenränder**; Abstände **zwischen Zeilen**, **Notensystemen**, **Titel und Untertitel** sowie **über dem Komponisten**. Seitenansicht und PDF folgen diesen Werten.
- **Druckgröße der Partitur** ändert die tatsächliche Größe der Musik auf Papier und im PDF, unabhängig vom Bildschirmzoom. 100 % ist die automatische Größe; ein größerer Prozentsatz kann mehr Seiten brauchen. Ein System, das zu hoch für das gewählte Blatt ist, wird passend verkleinert.
- **Seitenzahlen, Kopf- und Fußzeile**: wo die Seitenzahl steht (oben rechts, oben oder unten in der Mitte, unten rechts oder keine), die Nummer der ersten Seite und ob diese eine trägt, eine **Kopfzeile** für die Seiten nach der ersten und eine **Fußzeile** für jede Seite. In Kopf- und Fußzeile stehen `{title}`, `{composer}` und `{page}` für Titel, Komponist und Seitenzahl.
- **Instrumentnamen nach der ersten Seite abkürzen**, anfangs aus: nutzt auf späteren Seiten den in Anführungszeichen gesetzten `shortInstrumentName` aus dem `\with`-Block eines Systems oder ein `\set Staff.shortInstrumentName` am Anfang, in der Seitenansicht und im PDF. Jedes System der ersten Seite behält den vollen `instrumentName`; ein Notensystem ohne Kurznamen behält seinen vollen Namen.
- Anzeige als langer Durchlauf, einzelne Seiten oder eine Zeile, die am Cursor vorbeizieht.
- **Noten nach Zeit verteilen**, sodass der Cursor gleichmäßig läuft.
- **Noten zum Lesen einfärben**: *Kreuze und Bs* färbt jede veränderte Note einschließlich Kopf, Vorzeichen, Hals, Fähnchen, Punkt und Balkenabschnitt; *Noten nach Namen färben* gibt jedem C, D usw. eine eigene Farbe. Im Akkord bleibt die Farbe am einzelnen Kopf, sofern nicht alle Köpfe dieselbe Farbe haben. Jede Farbe lässt sich ändern.

## Üben

- **Übungsmodus**: *Auf mich warten* oder *Tempo halten*.
- **Spielen mit** Bildschirm-/Computertasten, Mikrofon oder MIDI-Keyboard.
- Eigene Stimme mitspielen, gespielte Noten anklingen lassen und richtige Noten in jeder Oktave akzeptieren.
- Anzeige gespielter Noten als **Schatten**, Puls der Note am Cursor und **gehaltene Dauer**.
- **Eine Schleife startet langsamer und wird schneller**: Anfang und Beschleunigung pro Durchlauf.
- **Timing**: Eingangsverzögerung und klicksynchrones Pendel.
- **Gespielte Note** pulsiert, oder die ganze Note **wächst und zittert**.
- Effekte jeder gespielten Note: Halo, Aura, Funken, Sterne, Herzen und **Feuerwerk**.
- Effektfarben: Halo und Leuchten zeigen die Bewertung; übrige Effekte verwenden die gewählte Palette: Regenbogen, warm, kühl, Pastell, Gold oder drei eigene Farben.
- **Cursor**: Balken, Punkt, springender Punkt, Emoji oder springendes Emoji; Emoji und Größe.

## Klang

- **Ganzes Programm stummschalten** und **Mikrofon geschlossen halten**; die beiden rechten Schalter der unteren Leiste tun dasselbe.
- **Vorzähler vor dem Abspielen**, in Takten; 0 startet sofort.
- **A4-Tonhöhe des Stimmgeräts**, 400 bis 480 Hz.
- **Bild verzögert gegenüber dem Klang**: Cursor, Pendel und Taktansichten warten entsprechend auf den hörbaren Klang. **Automatisch** richtet sich nach der Soundkarte; falls nötig, erhöhe die Verzögerung bis 500 ms während Wiedergabe oder Metronom. Zeitpunkt der Noten und Bewertung des Spiels bleiben unverändert.
- **Soundfonts** für Musik und Stimmton (siehe [Eigene Soundfonts](soundfonts.md)) und der LilyPond-Ort (siehe [Notensatz mit LilyPond](lilypond.md)).

## Am Verwendungsort gespeichert

Einige Seiten merken eigene Einstellungen und wiederholen sie nicht in den Optionen: Fenstergröße und -position, zuletzt verwendete Dateien, Zoom, Partiturtext und dessen Breite, eingeklappte Werkzeugleiste, Schleifentakte, Tempo und Schläge des Metronoms, Instrument, Note und Vergleich des Stimmgeräts sowie der Abenteuerfortschritt.

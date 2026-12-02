# Üben

Öffne **Üben** (**Strg+2**). Euterpes spielt die übrige Musik, während du deine Stimme spielst, und bewertet den Durchlauf.

![Die Seite Üben](../website/assets/screenshots/practice-light.png)

## Anordnung

Der Ribbon-Tab **Üben** enthält **Deine Stimme**, **Die Musik**, **Du spielst mit** und **Auf der Partitur**. Links befinden sich Schleife, Start, **So lief es** und **Als Nächstes üben**. Der Tab am Trenner klappt das Feld ein und aus; Ziehen ändert seine Breite. Beides wird gespeichert.

## Durchlauf starten

1. Wähle unter **Deine Stimme** ein System: *Rechte Hand*, *Linke Hand*, nach dem Namen seines Instruments (*Flöte*, *Horn in F*) oder – ohne Instrumentennamen – nach Nummer und Schlüssel. Jeweils nur eine Stimme.
2. Unter **Die Musik**:
   - **Auf mich warten** hält an jeder Note an, bis du sie spielst. Vorzeitig angeschlagene Tasten zählen für die Note weder als richtig noch als falsch: Die Musik wartet bei jeder Note, unabhängig davon, wie viele Tasten du vorweg drückst.
   - **Tempo halten** läuft weiter. Jede Note wird als *richtig*, *früh*, *spät*, *falsch* oder *verpasst* bewertet.
3. Unter **Du spielst mit** wähle Bildschirm-/Computertasten, ein MIDI-Keyboard oder *Mikrofon (eine Stimme)*. **Erneut nach MIDI-Keyboards suchen** aktualisiert die Liste.
4. Klicke **Übung starten** oder Abspielen (**Strg+Leertaste**). Auf dieser Seite beginnt Abspielen einen Durchlauf. Stop (**Strg+.**) beendet ihn samt Metronom. **Neu starten** (**Strg+R**) beginnt am Anfang oder am Schleifenanfang; unvollständige Durchläufe zählen nicht.

Der Cursor springt zur ersten Note. Bei gehaltenem Tempo werden Noten live bewertet und am Ende gezählt. Unter **Du spielst mit** stehen außerdem **Meine Stimme mitspielen**, **Meine gespielten Noten anhören** und **Jede Oktave zulassen**.

### Bildschirmtasten

Eine Klaviatur erscheint. Klicke sie oder nutze die Computertasten: **A W S E D F T G Y H U J** ergeben C bis H einer Oktave, **K O L P ; '** setzen sie fort, **Z** und **X** wechseln die Oktave. Siehe [Tastenkürzel](keyboard-shortcuts.md#the-on-screen-keyboard).

### Mikrofon

Das Mikrofon verfolgt eine Stimme. Es öffnet nur während Übung oder Stimmgerät und speichert Gehörtes nicht. Der Mikrofon-Schalter unten stummschaltet es programmbreit. Siehe [Datenschutz](privacy.md).

## Eingangsverzögerung

Jede gespielte Note erreicht Euterpes mit einigen Millisekunden Verzögerung.

1. Klicke den Metronomknopf neben der Eingangsliste.
2. Tippe eine Note oder Taste im Klickrhythmus.
3. Der Median zwischen Klick und Anschlag wird als Verzögerung gespeichert.

Die Meldung lautet „Eingangsverzögerung: n ms. Für das Üben eingestellt.“ Manuell lässt sie sich unter *Optionen ▸ Eingangsverzögerung beim Üben* von 0 bis 400 ms setzen. Erhöhe sie, wenn rechtzeitig gespielte Noten als spät gelten.

## Schleife

Wähle Noten und klicke auf **Schleife**; deren Takte wiederholen sich. Alternativ halte **Alt** und klicke oder ziehe über Takte oder setze *Von Takt* und *bis* im linken Feld; dann **Schleife** oder **Takte wiederholen**. Ohne Notenauswahl gelten diese gewählten Takte, sonst 1 bis 4.

Die Takte sind schattiert; am Ende springt auch die normale Wiedergabe zurück. **Langsamer beginnen, dann schneller** startet bei einem Prozentwert und erhöht jeden Durchlauf bis 100 %. Das Tempo-Feld gilt wieder, wenn die Schleife aus ist. Bei **Auf mich warten** wartet die Musik in jeder Runde; bei **Tempo halten** wird jede Runde einzeln bewertet.

## Anzeige beim Spielen

Unter **Auf der Partitur**:

- **Was ich gespielt habe als Schatten anzeigen** markiert jede gespielte Note in Blau mit einem Längenbalken. Richtige, frühe, späte und falsche Noten werden räumlich unterschieden.
- **Aktuelle Note pulsieren lassen** lässt die Note am Cursor einmal wachsen und schrumpfen; im Wartemodus atmet der Akkord bis zum Spielen.
- **Notenlängen als Balken anzeigen** zeichnet einen Klavierrollen-Balken in Bewertungsfarbe.

## Wie ein Rhythmusspiel

Wähle **Folgen** im Tab Ansicht (oder *Ansicht ▸ Cursor auf einer Zeile folgen*): Die Partitur wird zu einer endlosen Zeile an einem stehenden Cursor. Mit **Springender Punkt** (*Optionen ▸ Üben ▸ Cursorstil*) landet ein Ball auf jeder Note. Balken, Punkt, springender Punkt oder Emoji gelten sofort bei Wiedergabe und Übung.

*Optionen ▸ Üben* wählt auch Effekte. **Notenkopf pulsieren** lässt die Note wachsen. Weitere Treffer erzeugen Halo, Aura, Funken, Sterne, Herzen oder **Feuerwerk**. Halo und Aura zeigen grün/richtig oder orange/früh bzw. spät; übrige Effekte nutzen die Palette. Falsche und verpasste Noten erzeugen keinen Ausbruch.

## Durchlauf aufnehmen und ansehen

Aktiviere **Diesen Durchlauf aufnehmen**. Beim Ende wird jeder Durchlauf mit gespielten Noten gespeichert; Neustart verwirft unfertige Aufnahmen, nach 30 Minuten wird beendet.

**Aufnahmen…** öffnet gespeicherte Durchläufe:

- links auswählen, **Umbenennen…** oder **Löschen**;
- **Abspielen** wiederholt Cursor, Bewertungen, Schatten und Effekte; der Regler springt zu beliebiger Zeit;
- die Liste nennt frühe, späte, falsche und verpasste Noten mit Zeit und Takt;
- andere Systeme und Metronom werden wie damals gehört; Mikrofoneingang als `microphone.wav`, Keyboard als Programmsound;
- **Audio exportieren…** schreibt WAV/MP3, **Video exportieren…** MP4 mit laufender Partitur. Video benötigt [ffmpeg](https://ffmpeg.org/) im PATH; Euterpes lädt es nie selbst.

Jede Aufnahme liegt als Ordner in `Documents\Euterpes\Recordings\<piece>` mit `take.json` und gegebenenfalls `microphone.wav`.

## Als Nächstes üben

Abgeschlossene Durchläufe füllen eine kleine Fehlerstatistik mit bis zu drei Vorschlägen: schwierige Stimme/Takte mit **Diese Takte schleifen**, eine Stimme, in der du deutlich häufiger scheiterst als in den anderen (übe zuerst nur sie), die Gewohnheit, früh oder spät zu spielen (übe mit dem Metronom), oder häufige Fehlerarten wie Sprünge ab Sexte, Vorzeichen, punktierte/synkopierte Rhythmen, schnelle Passagen, Hilfslinien, Akkorde oder Tonartvorzeichnung. Frühe/späte Noten zählen nicht als Fehler; sie werden getrennt gezählt, um zu erkennen, ob du dazu neigst zu eilen oder zu zögern (mindestens 5 frühe oder späte Noten, ein Viertel der gespielten).

Ein einzelner Fehler ist kein Muster: Eine Art benötigt mindestens 8 Versuche und 3 Fehler, ein Takt Fehler in zwei Durchläufen. Sonst erscheint „Übe weiter; Vorschläge erscheinen hier.“

Gespeichert werden nur Zahlen, nie gespielte Noten oder Stücknamen; ein Hash trennt Stücke. Alte Zähler verblassen, höchstens 200 Stücke bleiben. Die Datei ist `practice-progress.json` im lokalen Datenordner. **Meinen Verlauf vergessen** löscht sie.

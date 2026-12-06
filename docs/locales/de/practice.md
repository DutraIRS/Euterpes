# Üben

Öffne **Üben** (**Strg+2**). Euterpes spielt die übrige Musik, während du deine Stimme spielst, und sagt dir, wie es lief.

![Die Seite „Üben“](../../../website/assets/screenshots/practice-light.png)

## Wo was ist

Die Einstellungen eines Durchlaufs liegen im Reiter **Üben** des Menübands (er erscheint nur auf dieser Seite, neben Ansicht): **Stimme**, **Tempo**, **Eingabe** und **In der Partitur**. Der Bereich links, an der Stelle, wo auf der Seite „Schreiben“ der Text steht, enthält **Schleife**, **Üben beginnen**, **Wie es lief** und **Was als Nächstes zu üben ist**. Seine Lasche am Trenner klappt ihn ein und wieder aus, und Ziehen am Trenner stellt seine Breite ein; beides wird gespeichert.

## Einen Durchlauf starten

1. **Stimme.** Wähle das Notensystem, das du spielst: *Rechte Hand*, *Linke Hand* oder ein System nach dem Namen seines Instruments (*Flute*, *Horn in F*) oder, wenn es keinen hat, nach seiner Nummer und seinem Schlüssel. Jeweils eine Stimme.
2. **Tempo.** Wähle, wie sich die Musik verhält:
   - **Warte auf mich** hält an jeder Note an, bis du sie spielst. Tasten, die du anschlägst, bevor die Musik bei einer Note ankommt, zählen für sie nicht, weder richtig noch falsch: Die Musik wartet an jeder Note, egal wie viele Tasten du vorweg anschlägst.
   - **Tempo halten** läuft im Tempo weiter, das in der unteren Leiste eingestellt ist. Jede Note wird als *richtig*, *zu früh*, *zu spät*, *falsch* oder *ausgelassen* bewertet.
3. **Eingabe.** Wähle *Bildschirm- und Computertasten*, ein MIDI-Keyboard (aufgeführt als *MIDI: Name*; **Erneut nach MIDI-Keyboards suchen** aktualisiert die Liste) oder *Mikrofon (eine Stimme)*.
4. Drücke **Üben beginnen** oder Wiedergeben in der unteren Leiste (**Strg+Leertaste**): Auf der Seite „Üben“ startet das einen Durchlauf. Stopp (**Strg+.**) beendet ihn und mit ihm das Metronom. **Neu starten** neben Stopp (**Strg+R**) beginnt den Durchlauf von vorn oder am Anfang der Schleife, mit gelöschten Markierungen; der unfertige Durchlauf zählt nicht für deinen Verlauf.

**Du solltest sehen:** Der Cursor springt zu deiner ersten Note. Bei Tempo halten wird jede Note beim Spielen in der Partitur markiert, und wenn du aufhörst, sagt eine Zusammenfassung, wie viele der erwarteten Noten du getroffen hast und welcher Anteil pünktlich war.

Ebenfalls in der Gruppe **Eingabe**:

- **Meine Stimme ebenfalls hören** spielt deine Stimme mit dem Rest mit.
- **Meine gespielten Noten erklingen lassen** lässt die Noten erklingen, die du spielst (standardmäßig an).
- **Jede Oktave zählt** akzeptiert die richtige Note in jeder Oktave. Nützlich mit dem Mikrofon oder für eine Stimme eine Oktave entfernt.

### Bildschirmtasten

Mit *Bildschirm- und Computertasten* erscheint eine Klaviatur. Klicke darauf oder spiele auf den Tasten des Computers: **A W S E D F T G Y H U J** sind eine Oktave ab C, **K O L P ; '** setzen sie fort, **Z** und **X** gehen eine Oktave nach unten und oben. Siehe [Tastenkürzel](keyboard-shortcuts.md#the-on-screen-keyboard).

### Mikrofon

Das Mikrofon folgt jeweils einer Stimme. Es ist nur offen, während Üben (oder das Stimmgerät) zuhört, und was es hört, wird nie gespeichert. Die Mikrofonschaltfläche in der unteren Leiste schaltet es für das ganze Programm stumm. Siehe [Datenschutz](privacy.md).

## Eingabeverzögerung

Jede Note, die du spielst, erreicht das Programm ein paar Millisekunden zu spät, und die Verzögerung ist je nach Eingabe verschieden.

1. Drücke die Metronom-Schaltfläche neben der Eingabeliste.
2. Tippe im Takt der Klicks auf eine beliebige Note oder Taste.
3. Der Median des Abstands zwischen Klick und Tippen wird gemessen und als Eingabeverzögerung eingestellt.

**Du solltest sehen:** „Eingabeverzögerung: n ms. Sie ist für das Üben eingestellt.“ Du kannst sie auch von Hand unter *Optionen ▸ Eingabeverzögerung beim Üben* einstellen (0 bis 400 ms). Erhöhe sie, wenn pünktlich gespielte Noten als zu spät gelten.

## Schleife

Wiederhole die Takte, die dir schwerfallen.

**Am schnellsten:** Wähle die Noten aus (eine anklicken, eine andere mit Umschalt anklicken) und drücke dann die Schaltfläche **Schleife** in der unteren Leiste. Die Takte, in denen diese Noten stehen, werden wiederholt.

**Andere Wege:** Halte **Alt** gedrückt und klicke oder ziehe über die Takte der Partitur, oder stelle im Bereich links *Ab Takt* und *bis* ein; drücke dann **Schleife** oder setze den Haken bei **Takte wiederholen**. Ohne ausgewählte Noten wiederholt Schleife die so gewählten Takte (Takt 1 bis 4, wenn nie welche gewählt wurden).

Die wiederholten Takte werden in der Partitur schattiert, und die Wiedergabe springt jedes Mal an ihren Anfang zurück, wenn sie ihr Ende erreicht, auch bei der normalen Wiedergabe.

Setze den Haken bei **Langsamer beginnen, dann schneller werden**: *Beginnen bei* legt einen Prozentsatz des notierten Tempos fest und *Schneller um* den Schritt, um den es *jedes Mal* schneller wird, bis 100 Prozent. Das Feld Tempo gilt wieder, wenn die Schleife aus ist.

Bei **Warte auf mich** wartet die Musik bei jedem Durchgang an den Noten der Schleife. Bei **Tempo halten** wird jeder Durchgang für sich bewertet, und die Markierungen zeigen den laufenden Durchgang. Nur Noten innerhalb der Schleife zählen für das Ergebnis.

## Was die Partitur beim Spielen zeigt

Unter **In der Partitur** gibt es drei Schalter, jeder für sich und gespeichert:

- **Mein Spiel als Schatten anzeigen** umkreist jede Note, die du spielst, in Blau, in der Tonhöhe und in dem Moment, in dem du sie gespielt hast, mit einem dünnen blauen Balken darunter, so lang, wie du die Taste gehalten hast. Eine richtig gespielte Note wird um den notierten Kopf herum umkreist, sodass du ihn ebenfalls siehst; zu frühe, zu späte und falsche Noten stehen abseits. Tasten, die während des Vorzählens gedrückt werden, hinterlassen keinen Schatten.
- **Aktuelle Note pulsieren lassen** lässt die Note am Cursor einmal anschwellen und schrumpfen. Bei Warte auf mich atmet der Akkord, auf den die Musik wartet, bis du ihn spielst.
- **Notenlängen als Balken anzeigen** zeichnet hinter jede Note einen Balken, so lang, wie die Note dauert, wie bei einer Pianorolle, gefärbt danach, wie du sie gespielt hast.

## Wie ein Rhythmusspiel

Für das Gefühl eines Rhythmusspiels wähle **Folgen** im Reiter Ansicht des Menübands (oder *Ansicht ▸ Cursor in einer Zeile folgen*): Das Stück wird zu einer endlosen Zeile quer durch die Mitte der Ansicht, Schlüssel, Tonart und Taktart bleiben links stehen, und die Takte gleiten auf einen Cursor zu, der stillsteht. Mit dem Cursor **Hüpfender Punkt** (*Optionen ▸ Üben ▸ Cursorstil*) landet ein Ball auf jeder Note, wenn sie fällig ist. Der Cursorstil (ein senkrechter Strich, ein Punkt, der hüpfende Punkt oder ein Emoji) gilt sofort, sobald er gewählt ist, beim Abspielen der Partitur ebenso wie beim Üben.

*Optionen ▸ Üben* wählt auch die **Effekte**. An der getroffenen Note lässt **Den Kopf jeder getroffenen Note pulsieren lassen** ihren Kopf einmal anschwellen, und **Die ganze getroffene Note vergrößern und schütteln** schüttelt die ganze Note; das Pulsieren der Note am Cursor, während sie wartet, ist ein eigener Schalter oben: **Note am Cursor pulsieren lassen**. Die anderen brechen aus jeder getroffenen Note hervor: ein sich ausdehnender Lichtring, eine leuchtende Aura, fliegende Funken, funkelnde Sterne, schwebende Herzen oder **Feuerwerk** (Funken, die aufsteigen, einen Bogen schlagen und fallen), einzeln oder zusammen. Lichtring und Aura zeigen, wie die Note lief: grün, wenn sie richtig und pünktlich war, bernsteinfarben, wenn sie richtig, aber zu früh oder zu spät war. Funken, Sterne, Herzen und Feuerwerk leuchten in allen Farben. Eine falsche oder ausgelassene Note bricht nicht aus, und ihre Farbe in der Partitur sagt, was passiert ist.

## Einen Durchlauf aufnehmen und wieder ansehen

Setze den Haken bei **Diesen Durchlauf aufnehmen** über *Üben beginnen* und übe dann wie gewohnt. Wenn der Durchlauf endet, wird er gespeichert, sofern du etwas gespielt hast. Ein Neustart verwirft die unfertige Aufnahme. Eine Aufnahme wächst nach 30 Minuten nicht weiter.

**Aufnahmen…** öffnet die gespeicherten Durchläufe:

- Wähle links einen aus. **Umbenennen…** gibt ihm einen Namen; **Löschen** entfernt ihn vom Computer.
- **Wiedergeben** lässt die Partitur so laufen, wie sie lief: der Cursor, die Farbe jeder Note, wie sie bewertet wurde, die gespielten Noten als Schatten und die gewählten Effekte. Ziehe den Regler zu einem beliebigen Moment.
- Die Liste unter der Partitur enthält jede Note, die zu früh, zu spät, falsch oder ausgelassen war, mit Zeit und Takt. Ein Klick auf eine springt eine Sekunde davor.
- Du hörst die anderen Notensysteme und das Metronom so, wie sie klangen. Mit dem Mikrofon hörst du deine eigene Aufnahme, mit einem Keyboard die gespielten Noten im Klang des Programms.
- **Audio exportieren…** schreibt diese Mischung als WAV oder MP3. **Video exportieren…** schreibt ein MP4 der laufenden Partitur mit dem Klang. Dafür muss [ffmpeg](https://ffmpeg.org/) installiert und im PATH sein; Euterpes lädt es nie herunter, und ohne es bleibt die Schaltfläche grau.

Jede Aufnahme ist ein Ordner in `Documents\Euterpes\Recordings\<piece>` mit `take.json` (der Partiturtext, wie er war, die Noten, die Markierungen) und, mit dem Mikrofon, `microphone.wav`.

## Was als Nächstes zu üben ist

Jeder beendete Durchlauf ergänzt einen kleinen Verlauf darüber, wo Noten danebengingen. Der Bereich macht daraus bis zu drei Vorschläge: eine Hand und Takte, die immer wieder danebengehen (mit einer Schaltfläche **Diese Takte in Schleife spielen**), eine Stimme, die viel häufiger danebengeht als die anderen (übe sie zuerst allein), die Gewohnheit, zu früh oder zu spät zu spielen (übe mit dem Metronom), oder eine Art von Noten, die häufiger danebengeht als der Rest: Sprünge ab einer Sexte, Noten mit Vorzeichen, punktierte oder synkopierte Rhythmen, schnelle Passagen, Noten auf Hilfslinien, Akkorde oder eine Tonartvorzeichnung.

Zu frühe und zu späte Noten zählen nicht als Fehler, nur falsche und ausgelassene; sie werden getrennt gezählt, um zu erkennen, ob du zum Eilen oder Schleppen neigst (mindestens 5 zu frühe oder zu späte Noten, ein Viertel der gespielten). Ein einzelner Ausrutscher ist kein Muster: Eine Art von Noten braucht mindestens 8 Versuche und 3 Fehler, und ein Takt muss in zwei Durchläufen danebengegangen sein. Bis genug da ist, sagt der Bereich „Übe weiter, dann erscheinen hier Vorschläge.“

Gespeichert werden nur Zählungen: nie die Noten, die du gespielt hast, und nie der Name des Stücks (ein Stück wird an einem Hash seiner Noten erkannt). Alte Zählungen verblassen, und höchstens 200 Stücke werden gemerkt. Die Zählungen stehen in `practice-progress.json` im lokalen Datenordner. **Meinen Verlauf löschen** löscht die Datei.

# Wiedergabe und Metronom

![Die untere Leiste und die Seite „Metronom“](../../../website/assets/screenshots/metronome-light.png)

## Eine Partitur abspielen

Drücke **Leertaste** in der Partitur, **Strg+Leertaste** überall oder die grüne Schaltfläche Wiedergeben. Der Cursor folgt der Musik; drücke noch einmal, um zu pausieren. Du kannst während der Wiedergabe scrollen (mit dem Mausrad, den Bildlaufleisten, der mittleren Maustaste, den Seitenpfeilen): Die Ansicht bleibt, wo du sie hingesetzt hast, und folgt dem Cursor wieder, sobald er wieder zu sehen ist oder nach vier Sekunden ohne Berührung. **Strg+.** stoppt und kehrt zum Anfang zurück.

Um anderswo zu beginnen, klicke mit der rechten Maustaste auf die Musik und wähle *Ab hier wiedergeben*, oder klicke in Lesen eine Note an und drücke Wiedergeben. Der **Streifen über der unteren Leiste** zeigt das ganze Stück und wie weit es ist; die Takte, die sich wiederholen, sind schattiert. Lass die Maus darauf ruhen, um zu lesen, welcher Takt dort ist, klicke, um zu diesem Takt zu gehen, oder ziehe, um dich durch das Stück zu bewegen, auch während der Wiedergabe.

Der Klang kommt von einem integrierten Synthesizer, der kein gesampeltes Orchester ist. Um etwas anderes zu hören, füge [deine eigene Soundfont](#your-own-soundfont) hinzu.

Notierte Positionen sind in Euterpes exakte Bruchteile einer ganzen Note; erst an der Soundkarte werden sie zu Sekunden, damit Wiederholungen, N-Tolen und Tempowechsel im Gleichschritt bleiben.

Die Partitur spielt so, wie ein Musiker sie liest: Wiederholungen und ihre Volten, und das erste *D.C.* (da capo) oder *D.S.* (dal segno), das an einer Note steht. Am Ende dieses Takts springt die Musik zum Anfang oder zum Segno zurück und spielt ohne ihre Wiederholungen weiter (jede einmal, mit ihrer letzten Volta); bei *al Fine* hält sie am Ende des mit *Fine* bezeichneten Takts, bei *al Coda* springt sie beim ersten Coda-Zeichen zum zweiten. Ein *D.S.* ohne Segno in der Partitur wird so gespielt, wie es dasteht.

Die Leiste am unteren Rand enthält:

| Element | Funktion |
|---|---|
| Wiedergeben, Stopp | Starten, pausieren und stoppen. |
| Tempo | Die Geschwindigkeit in Prozent des notierten Tempos, 25 bis 400. Die Partitur bleibt unverändert. |
| Metronom | Startet und stoppt das Metronom. Sein Pfeil öffnet die Seite „Metronom“ und stellt den Vorzähler ein. Sein Symbol, ein kleines Pendel, schwingt, solange das Metronom tickt. |
| Schleife | Takte wiederholen: die der ausgewählten Noten oder sonst die mit Alt und Ziehen über die Partitur (oder in der Übungsleiste) ausgewählten Takte. Sie werden schattiert, und die Schaltfläche nennt sie („Takte 5 bis 8“); ein Klick darauf beendet die Schleife. Siehe [Üben](practice.md#loop). |
| Konstante Geschwindigkeit | Die Noten nach der Zeit verteilen, sodass sich der Cursor in jeder Zeile des Stücks gleich schnell bewegt. Der dichteste Takt des Stücks bestimmt die Geschwindigkeit, sodass sich dichte Musik auf mehr Zeilen verteilt, statt sich zu drängen; nur ein Takt, der für eine Zeile zu lang ist, wird gestaucht. |
| Mikrofon | Mikrofon geschlossen halten, egal was danach fragt. |
| Klang | Das gesamte Programm stummschalten. |

Tempowörter werden wiedergegeben: *rit.*, *rall.* und *ritardando* verlangsamen, *accel.* und
*stringendo* beschleunigen allmählich von ihrer Note bis zu *a tempo*, dem nächsten Tempowechsel
oder einem solchen Wort, einem Doppel-, Schluss- oder Wiederholungstaktstrich oder dem Ende. *poco*
macht die Änderung geringer, *molto* größer. Metronom und Üben folgen mit.

Noten unter einem Legatobogen klingen verbunden: Jede klingt kurz in die nächste hinein, wie beim Legato eines Spielers, und die letzte Note unter dem Bogen endet pünktlich.

**Wiedergabe ▸ Solo** spielt nur ein Notensystem, etwa eine Hand eines Klavierstücks; **Alle
Stimmen** blendet die anderen wieder ein, ebenso wie das Öffnen eines anderen Stücks. Exportiertes
Audio enthält stets alle Notensysteme.

Nicht unterstützte Partitursyntax, Artikulationen oder Dynamik klingen möglicherweise nicht wie erwartet. Maßgeblich ist immer der Text.

## Das Metronom

Es gibt ein Metronom mit einem Schalter: Die Schaltfläche **Metronom** in der unteren Leiste und **Start** und **Stopp** auf der Seite **Metronom** (**Strg+4** oder der Pfeil der Schaltfläche) sind derselbe Schalter. Schaltest du es an einer Stelle aus, ist es überall aus. Beim Start von Euterpes ist es immer aus.

Solange es an ist, klickt es mit der Partitur, wenn sie spielt, auf jeden Schlag mit dem Akzent auf dem ersten jedes Takts, und folgt dabei Taktart, Auftakten und Tempowechseln der Partitur. Erreicht die Partitur ihr Ende, tickt es allein im Tempo der Seite „Metronom“ weiter. **Stopp** stoppt Partitur und Metronom zusammen, ebenso das Ende eines Übungsdurchlaufs.

**Die Seite „Metronom“** hat ein großes schwingendes Pendel, das Tempo mit seinem italienischen Namen, **−** (langsamer) und **+** (schneller), Schläge pro Takt und **Tippen** (tippe das gewünschte Tempo, und das Metronom folgt). Du kannst auch den Pendelstab greifen: Die Höhe, auf die du ihn ziehst, bestimmt das Tempo (höher ist langsamer, wie beim Gewicht eines mechanischen Metronoms), und beim Loslassen startet das Metronom in diesem Tempo und schwingt von der Seite aus, auf der du losgelassen hast. Ein Klick auf den schwingenden Stab stoppt es. Die Tempi reichen von 30 bis 250 pro Minute. **Ansicht** zeigt den Schlag statt mit dem Pendel auf andere Weise: als **Takt aus Schlägen** (eine Marke für jeden Schlag, die sich über den Takt füllt), als **schwingende Kugel** (sie erreicht bei jedem Klick ein Ende), als **Kreis** (ein Segment, das über den Takt zum vollen Kreis wächst, mit einem Strich für jeden Schlag) oder als **Vieleck** (eine Figur mit einer Seite für jeden Schlag: Eine Kugel rollt in jedem Schlag eine Seite entlang und stößt beim Klick an die nächste, die aufleuchtet; am Ende des Takts ist sie wieder dort, wo sie begann). Der erste Schlag eines Takts leuchtet in der Akzentfarbe. Die Seite merkt sich die Ansicht.

**Vorzähler vor Beginn der Partitur** (auf der Seite oder *Vorzähler vor Wiedergabe* im Pfeil der Schaltfläche in der unteren Leiste) legt fest, wie viele Takte, bis zu vier, das Metronom klickt, nachdem du Wiedergeben gedrückt hast und bevor die Musik von vorn beginnt. Standardmäßig steht es auf *Aus*: Die Musik beginnt sofort.

Solange das Metronom tickt, schwingt auf jeder Seite das kleine Pendel auf seiner Schaltfläche in der unteren Leiste. Das kleine Pendel lässt sich in den Optionen abschalten.

Das Metronom kann auch groß und blass **hinter der Partitur** schwingen, sodass Sie den Schlag sehen, ohne von den Noten wegzuschauen. Setzen Sie im Pfeil der Schaltfläche in der unteren Leiste den Haken bei *Hinter der Partitur zeigen* und stellen Sie dort die **Größe** ein: Es ist zu sehen, solange das Menü offen ist, sodass Sie die Größe beim Wählen sehen. Danach erscheint es immer, wenn das Metronom tickt, in der Ansicht, die auf der Metronom-Seite gewählt ist. Beides steht auch in den Optionen.

## Deine eigene Soundfont

In *Optionen ▸ Klang* kannst du eine SoundFont-2-Datei (`.sf2`) hinzufügen.

1. Wähle **Soundfont hinzufügen…** und dann die Datei.
2. Wähle unter **Klang der Musik**, welches Instrument die Musik spielt, und unter **Klang des Stimmtons**, welches den Ton des Stimmgeräts erzeugt (oder lass sie bei *Integrierter Synthesizer* und *Einfacher Stimmton*).
3. **Eine Kopie im eigenen Ordner des Programms behalten** kopiert die Datei in den Datenordner von Euterpes. Andernfalls bleibt die Datei, wo sie ist, und wird von dort gelesen.
4. Unter **Deine Soundfonts** kehrt **Verwenden** neben *Integrierter Synthesizer* zu ihm zurück, und **Verwenden** neben einer früher hinzugefügten Datei nimmt wieder diese. **Löschen** (bei einer Kopie) oder **Aus Liste entfernen** nimmt eine Datei aus der Liste; deine Originaldatei bleibt unberührt.

Ein Notensystem, das seinen eigenen Klang nennt (LilyPonds `midiInstrument`, das [einem Notensystem ein Instrument geben](composition.md) schreibt), spielt diesen General-MIDI-Klang deiner Soundfont; jedes andere Notensystem und eines, dessen Klang der Datei fehlt, spielt das Instrument, das du gewählt hast. Der integrierte Synthesizer hat einen Klang für alles.

Exportierte WAV-, FLAC-, MP3- und Ogg-Vorbis-Dateien verwenden den gewählten Klang. Ohne Soundfont funktioniert alles mit dem integrierten Synthesizer. Eine Datei, die nicht verwendet werden kann, wird mit Begründung abgelehnt.

## Den Klang exportieren

*Als WAV exportieren*, *Als FLAC exportieren*, *Als MP3 exportieren* und *Als Ogg Vorbis exportieren* berechnen die Aufführung im Hintergrund, wobei die untere Leiste den Fortschritt zeigt, und schreiben die Datei nur dorthin, wo du sie haben willst. Siehe [Import und Export](import-export.md#audio).

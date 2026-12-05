# Häufige Fragen

### Ist Euterpes kostenlos?

Ja. Es ist kostenlos und quelloffen und als Gemeingut unter [der Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE) veröffentlicht. Du kannst es mit **Spenden** (Ko-fi) im Programm oder auf der [Website](https://dutrairs.github.io/Euterpes/) unterstützen.

### Ist es für den Alltag bereit?

Ja. Euterpes 1.0 ist die stabile Version und die Tests sind gründlich. Sichere Partituren, die dir wichtig sind.

### Braucht es Internet?

Nein. Alles funktioniert offline. Die einzige eigene Anfrage ist eine kleine Update-Prüfung beim Start, die du abschalten kannst. Siehe [Datenschutz](privacy.md).

### Unterstützt es jede LilyPond-Datei?

Nein. Euterpes liest den gängigen Teil von LilyPond. Alles andere bleibt im Text erhalten, wird nie gelöscht und als Problem angezeigt. Siehe [Partiturtext](score-text.md).

### Brauche ich LilyPond?

Nein. Euterpes zeichnet, spielt, exportiert und bearbeitet Partituren ohne LilyPond. LilyPond ist optional, für druckreifes PDF, PNG und SVG und eine Druckvorschau. Siehe [Notensatz mit LilyPond](lilypond.md).

### Warum ist die Wiedergabe stumm?

Prüfe, ob Windows ein aktives Ausgabegerät hat, ob Euterpes im Lautstärkemixer nicht stummgeschaltet ist und ob der **Lautsprecher**-Schalter in der unteren Leiste nicht auf stumm steht (**Strg+Umschalt+K** schaltet ihn um).

### Die Partitur folgt meiner Eingabe nicht

Sie folgt einen Moment, nachdem du aufgehört hast zu tippen. Ist eine Zeile unterstrichen, gibt es im Text ein Problem; halte die Maus darüber.

### Kann ich einen Scan, eine MIDI-Datei oder MusicXML importieren?

Ja: *Datei ▸ Importieren…*. MusicXML, MIDI und LaTeX werden direkt gelesen. Scans (PDF, PNG, JPG, TIFF) liest [homr](https://github.com/liebharc/homr), das mit Euterpes geliefert wird; das ist experimentell, also vergleiche das Ergebnis mit der Seite. Siehe [Import und Export](import-export.md).

### Kann ich ein Stück einspielen und die Noten bekommen?

Ja, mit MIDI-Keyboard, Bildschirmtasten oder Mikrofon: *Datei ▸ Über Tastatur oder Mikrofon aufnehmen…*. Siehe [Ins Notenbild aufnehmen](recording.md).

### Kann ich mit Mikrofon oder MIDI-Keyboard üben?

Ja. Wähle auf der Seite „Üben“ unter *Eingabe* ein MIDI-Keyboard oder das Mikrofon (jeweils eine Stimme). Zählen pünktlich gespielte Noten als zu spät, miss die Eingabeverzögerung. Siehe [Üben](practice.md).

### Kann ich eigene Instrumentenklänge benutzen?

Ja: *Optionen ▸ Klang* fügt eine SoundFont-2-Datei (`.sf2`) hinzu. Siehe [Wiedergabe und Metronom](playback.md#your-own-soundfont).

### Wird mein Mikrofon aufgezeichnet?

Nein. Das Mikrofon wird nur geöffnet, solange Stimmgerät, Üben oder Aufnahme zuhören. Der Klang wird beim Eintreffen analysiert und nie gespeichert oder gesendet. Siehe [Datenschutz](privacy.md#the-microphone).

### Sucht Euterpes nach Updates?

Ja, einmal beim Start: eine Anfrage nach einer kleinen Datei auf der Projektwebsite, ohne Angaben zu dir oder deinen Partituren. Eine neuere Version erzeugt einmal einen Hinweis. Abschalten mit *Hilfe ▸ Beim Start nach Updates suchen*.

### Wie deinstalliere ich es, und was passiert mit meinen Dateien?

Über *Einstellungen ▸ Apps*. Das Deinstallationsprogramm fragt, ob deine Bibliothek und alle Daten von Euterpes gelöscht werden sollen; Vorgabe ist, sie zu behalten. Anderswo gespeicherte Partituren bleiben immer erhalten. Siehe [Erste Schritte](getting-started.md#uninstalling).

### Welche Sprachen spricht es?

Das Programm und seine Dokumentation gibt es auf Arabisch, Deutsch, Englisch, Spanisch, Französisch, Italienisch, Japanisch, Koreanisch, brasilianischem Portugiesisch, Russisch und vereinfachtem Chinesisch. Das Programm folgt der Systemsprache, und in den *Optionen* kannst du eine andere wählen.

### Wo melde ich einen Fehler?

*Hilfe ▸ Ein Problem melden…* öffnet das Formular im [GitHub-Issue-Tracker](https://github.com/DutraIRS/Euterpes/issues), und *Hilfe ▸ Protokollordner öffnen* zeigt das Protokoll des Programms, das nur auf deinem Computer liegt. Erscheint ein Fehlerfenster, kopiert **Auf GitHub melden…** einen Bericht zum Einfügen ins Issue. Gib die Schritte zur Reproduktion an und, wenn möglich, eine kleine Partitur.

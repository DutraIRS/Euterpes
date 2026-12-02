# Import und Export

## Import

*Datei ▸ Importieren…* (**Strg+I**) oder **Import** in der Werkzeugleiste. Das Ergebnis öffnet sich als **neue, ungespeicherte Partitur** in LilyPond-Text. Speichere es, um es zu behalten. Bei ungespeicherten Änderungen an der geöffneten Partitur fragt Euterpes vorher nach.

| Importiert | Dateitypen | Hinweis |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (komprimiert) | Direkt gelesen. |
| MIDI | `.mid`, `.midi` | Auf ein Raster quantisiert: Akkorde, Pausen, Bindungen über Taktstriche. |
| LilyPond | `.ly`, `.ily` | Eigener Text unverändert; muss UTF-8 sein. |
| LaTeX | `.tex`, `.lytex` | Enthaltenes LilyPond; bei mehreren Stücken fragt Euterpes *Welches?*. |
| Scan oder Bild gedruckter Musik | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Mit [Audiveris](https://audiveris.github.io/audiveris/) gelesen. |
| Aufnahme | `.wav`, `.mp3`, `.flac`, `.ogg` | Eine Stimme; siehe [Aufnahmen](#recordings-experimental). |

Eine exportierte Datei kann den Partiturtext zum erneuten Öffnen enthalten; siehe [Eine Kopie der Partitur in jeder Datei](#a-copy-of-the-score-in-every-file). Separate Anmerkungen gehören nicht zu dieser Kopie.

### Scans und Audiveris (experimentell)

Gedruckte Musik wird durch **Audiveris** gelesen, ein freies AGPL-Programm, das samt benötigter englischer Texterkennungsdaten mit Euterpes kommt. Nichts muss installiert oder hochgeladen werden. Aus dem Quellcode lädt `python tools/fetch_engines.py` beides; andernfalls wird lokal installiertes Audiveris verwendet.

Ein Fenster zeigt den Fortschritt. **Im Hintergrund fortsetzen** verschiebt ihn in die untere Leiste, wo du abbrechen kannst und anschließend **Öffnen** auf dich wartet. Die offene Partitur wird nie ungefragt ersetzt. Mehrere Seiten werden parallel gelesen. Eine Seite dauert Sekunden; eine mehrseitige Orchesterpartitur etwa ein bis zwei Minuten.

Enthält ein PDF seine Wörter als Text, werden auch Titel, Untertitel, Komponist und Katalognummer gelesen; gestrichelte *cresc.*- oder *dim.*-Linien, die als Tenuto gelesen wurden, werden korrigiert. Ein für Gitarre benannter Part erhält einen Violinschlüssel mit kleiner 8, da Gitarrenmusik eine Oktave tiefer klingt als notiert.

Ein PDF mit einer Seite, bei der Audiveris stoppt oder die es nicht verwenden kann, wird seitenweise gelesen: Eine fehlerhafte Seite wird in einer anderen Größe erneut gezeichnet, und die gelesenen Seiten werden zusammengefügt; so geht wegen einer einzigen schlechten Seite nicht mehr das ganze Stück verloren. Allein stehende Staccato-Punkte werden als Flecken aufgefasst und entfernt, und eine Fermate unter einer Note bleibt eine Fermate.

Erkennung ist nie perfekt, besonders bei vollen Orchesterseiten. Jeder Takt wird an seine Taktart angepasst: Ein falsch erkannter Wert beeinflusst nur diesen Takt; Überzähliges entfällt und Fehlendes wird Pause. Vergleiche das Ergebnis mit der Seite, berichtige den Text (siehe [Musik schreiben](writing.md)) und höre zur Prüfung ab.

### Aufnahmen (experimentell)

Euterpes hört die Aufnahme wie das Stimmgerät das Mikrofon und notiert eine erkannte Stimme: Tonhöhe, Beginn und Dauer. Tempo wird aus den Positionen, Tonart aus den Noten ermittelt; die Takte sind 3/4, wenn lange/laute Noten auf jedem dritten Schlag liegen, sonst 4/4, gezählt ab der ersten Note. Ein Auftakt erfordert eine Verschiebung der Takte. Wieder angeschlagene und gehaltene Noten werden am Anschlag unterschieden. Am besten funktioniert je ein Instrument oder Sänger; Akkorde und mehrere Instrumente werden zu einer Zeile. Die Verarbeitung findet auf diesem Computer im Hintergrund statt. MP3, FLAC und Ogg werden durch das mitgelieferte miniaudio (MIT) dekodiert.

### Ins Notenbild aufnehmen

Du kannst das Stück auch direkt einspielen; siehe [Ins Notenbild aufnehmen](recording.md).

## Export

Klicke in der Werkzeugleiste auf **Export** oder öffne *Datei ▸ Export*. Die Datei wird nur am gewählten Ort geschrieben.

| Menüpunkt | Ergebnis |
|---|---|
| Als PDF exportieren | Partitur im internen Notensatz auf dem Papier aus Optionen. |
| Als PNG-Bild exportieren | Dieselbe Partitur als Bild. |
| Als JPEG-Bild exportieren | Dieselbe Partitur als JPEG. |
| Als SVG-Bild exportieren | Dieselbe Partitur als skalierbare Zeichnung. |
| Als MIDI exportieren | Aufführung als Standard-MIDI mit Tempomarken und Taktarten. |
| Als WAV exportieren | Aufführung als 16-Bit-Audio. |
| Als MP3 exportieren | Aufführung als Mono-MP3 mit 192 kbit/s und 44,1 kHz. |
| Als MusicXML exportieren | Partitur für andere Notationsprogramme. |
| Kopie als LilyPond speichern | Text unverändert. |

Bei installiertem LilyPond gibt es zusätzlich *Mit LilyPond als PDF/PNG/SVG exportieren* und eine Druckvorschau; siehe [Notensatz mit LilyPond](lilypond.md).

Die normalen PDF-, PNG-, JPEG- und SVG-Exporte enthalten sichtbare Anmerkungen. LilyPond-Exporte
und die Vorschau nicht; Euterpes warnt vor dem Auslassen von Anmerkungen. Andere Formate und die
eingebettete Partiturkopie bewahren keine Anmerkungen. Behalte die Begleitdatei
`<Partiturdateiname>.annotations.json`, um sie erneut bearbeiten zu können. Unter Android
unterscheidet die Warnung außerdem sichtbare von bearbeitbaren Anmerkungen; sie lässt sich in den
Exportoptionen ausschalten.

### Audio

WAV und MP3 werden im Hintergrund mit Fortschritt und dem integrierten Synthesizer oder der gewählten [Soundfont](playback.md#your-own-soundfont) berechnet. MP3 kodiert LAME über das mitgelieferte `lameenc` (LGPL, in `THIRD_PARTY_NOTICES.md`); fehlt es, meldet der Menüpunkt dies.

### MusicXML

Der Export enthält Noten, Bindungen, Akkorde, Tuplets, Vorschlagsnoten, Stimmen, Klaviersysteme, Tonarten, Schlüssel, Taktarten, Tempo, Dynamik, Keile, Artikulationen, Legatobögen, Gesangstext, Textzeichen, Haltepedal, Taktstriche, Wiederholungen mit Volten, Systemnamen und alle Kopfzeilenfelder. Unter der Musik gesetzte Wörter (`\markup`) und Bilder haben in MusicXML keinen Platz. Beim Wiedereinlesen bleiben Noten und Zeichen wie geschrieben erhalten. Wiederholungen kehren als `\repeat volta` mit `\alternative` zurück und klingen wie notiert. Zeichen ohne Notenbeginn werden bei anderen Programmen auf unsichtbare Pausen gesetzt.

MIDI enthält Noten, Tempo, Takt, Tonart, Titel, Instrument und Klang (`midiInstrument`) jedes Systems sowie Gesangstext, jedoch keine Bögen, Schlüssel, Tuplets, Vorschlagsnoten oder enharmonische Schreibweisen.

### Was jedes Format enthält

Vor dem Schreiben eines verlustbehafteten Formats listet Euterpes für diese Partitur die Verluste auf. Klicke **Exportieren** oder **Abbrechen**. *Nicht mehr anzeigen* beendet die Liste; *Optionen ▸ Allgemein ▸ Vor dem Export Einschränkungen nennen* aktiviert sie wieder.

### Eine Kopie der Partitur in jeder Datei

Jede exportierte Datei trägt den LilyPond-Text an einer privaten, von anderen Programmen ignorierten Stelle: Anhang `score.ly` im PDF, Textblock in PNG, Kommentar in JPEG, MusicXML und SVG, Extrasspur in MIDI, Block in WAV und Tag in MP3. Beim Import kommt die Partitur samt Kommentaren exakt zurück, selbst über eine Kette von Formaten.

Unter Android enthalten PDF-Exporte den eingebetteten Partiturtext nicht. Die eingebettete Kopie
enthält auf keiner Plattform Anmerkungen.

Die Kopie enthält einen Fingerabdruck des übrigen Inhalts. Ändert ein anderes Programm die Datei, wird die Kopie ungültig und Euterpes liest die Datei normal; externe Bearbeitungen werden nicht rückgängig gemacht. Empfänger erhalten die Kopie ebenfalls. Abschaltbar in *Optionen ▸ Allgemein ▸ Kopie der Partitur in exportierte Dateien aufnehmen* oder mit `--no-copy` an der Kommandozeile.

### Aus Skripten

Dieselben Importe und Exporte funktionieren ohne Fenster; siehe [Kommandozeile](command-line.md).

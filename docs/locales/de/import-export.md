# Import und Export

## Import

*Datei ▸ Importieren…* (**Strg+I**) oder **Importieren** in der Werkzeugleiste. Das Ergebnis öffnet sich als **neue, ungespeicherte Partitur** in LilyPond-Text. Speichere es, um es zu behalten. Bei ungespeicherten Änderungen an der geöffneten Partitur fragt Euterpes vorher nach.

Du kannst auch eine Datei aus dem Explorer oder einem Dateimanager auf das Fenster ziehen: Eine LilyPond-Datei wird geöffnet, jede andere Datei aus der Tabelle unten wird importiert.

| Importiert | Dateitypen | Hinweis |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (komprimiert) | Direkt gelesen. |
| MEI | `.mei` oder `.xml` | Notensysteme, Noten, Akkorde, Pausen, Vorzeichen, Haltebögen, Bögen, N-Tolen, Tonarten, Schlüssel, Taktarten, Tempo, Dynamik, Gabeln, Artikulationen, Wörter, Liedtext, Wiederholungen und Volten. Jedes `mdiv` ist ein eigenes Stück. |
| ABC | `.abc` | Jede Melodie einer Melodiensammlung: Titel, Komponist, Taktart, Grundnotenlänge, Tempo, Tonart und Modus, Noten, punktierte Paare (Broken Rhythm), Akkorde, Haltebögen, Bögen, N-Tolen, Vorschlagsnoten, Verzierungen, Wiederholungen mit nummerierten Volten, Liedtext (`w:`) und Stimmen (`V:`), jede Stimme in einem eigenen Notensystem. Akkordsymbole und Stimmüberlagerungen (`&`) werden ausgelassen. Enthält die Datei mehrere Melodien, fragt Euterpes *Welches?*. |
| MIDI | `.mid`, `.midi` | Auf ein Raster quantisiert: Akkorde, Pausen, Haltebögen über Taktstriche. |
| LilyPond | `.ly`, `.ily` | Eigener Text unverändert; muss UTF-8 sein. |
| LaTeX | `.tex`, `.lytex` | Enthaltenes LilyPond; bei mehreren Stücken fragt Euterpes *Welches?*. |
| Ein PDF aus einem Notenprogramm | `.pdf` | Aus seinen eigenen Zeichen gelesen, in Sekunden, wenn es von LilyPond, Sibelius oder Euterpes erzeugt wurde. Ein PDF, das mehrere Stimmen nacheinander druckt, jede unter dem Titel, fragt *Welches?*. Andere werden als Scans gelesen. |
| Scan oder Bild gedruckter Musik | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Mit [homr](https://github.com/liebharc/homr) gelesen. |
| Aufnahme | `.wav`, `.mp3`, `.flac`, `.ogg` | Eine Stimme; siehe [Aufnahmen](#recordings-experimental). |

Eine exportierte Datei kann den Partiturtext zum erneuten Öffnen enthalten; siehe [Eine Kopie der Partitur in jeder Datei](#a-copy-of-the-score-in-every-file). Separate Anmerkungen gehören nicht zu dieser Kopie.

### Scans und homr (experimentell)

Gedruckte Musik wird durch **homr** gelesen, ein freies AGPL-Programm, das samt der Modelle, mit denen es liest, mit Euterpes kommt. Nichts muss installiert oder hochgeladen werden. Es liest Noten und Zeichen. Eine ebenfalls mitgelieferte Texterkennung (RapidOCR, Apache 2.0, samt ihren Modellen; auch hier muss nichts installiert oder hochgeladen werden) liest die Wörter über dem ersten Notensystem der ersten Seite: den Titel, den Komponisten, eine Katalognummer, einen Untertitel und die Tempobezeichnung (*Allegretto*). Auf jeder Seite liest sie außerdem die Wörter über, unter und zwischen den Notensystemen (*dolce*, *cresc.*, *poco rit.*, *a tempo*) und setzt jedes an die Note, bei der es beginnt. Euterpes findet auch die Gabeln, Crescendo und Decrescendo, und setzt jede von der Note, an der sie beginnt, bis zu der Note, an der sie endet, auch über einen Zeilenwechsel hinweg. Auch das Haltepedal wird gelesen: *Ped.*, wo es getreten, und der Stern, wo es losgelassen wird. Gelesen werden auch die Fingersätze, die Ziffern über und unter den Noten, und jeder wird seiner Note gegeben, darüber oder darunter; eine Taktzahl oder eine Seitenzahl wird nicht dafür gehalten. Die unter der Musik gedruckten Sätze, ihre Fußnoten, werden als Text hinter sie gesetzt, und eine über dem ersten Notensystem gedruckte Anweisung vor sie: Beide sind `\markup`-Blöcke in der Datei, außerhalb von `\score`, so wie LilyPond sie druckt. Die Fußzeile der Seite, die Copyright-Zeile und die Plattennummer, wird ausgelassen. Eine Seite einer Schule, die eine Übung beendet und die nächste beginnt, wird als zwei Partituren gelesen, nacheinander in der Datei, wie ein Buch sie druckt; die Nummer der neuen Übung und ihre Anweisung stehen als `\markup`-Blöcke dazwischen, die Nummer fett und zentriert, die Anweisung im Blocksatz; die zweite Partitur trägt die geltende Tonart, Taktart und die Schlüssel, und ihre erste Zeile steht dort, wo die Seite sie hat. Die Zeilen der Seite bleiben erhalten: Jede Notenzeile nach der ersten beginnt mit einem `\break` und jede Seite nach der ersten mit einem `\pageBreak`, sodass die Partitur so angeordnet ist wie die Seite. Auch die Arten der Taktstriche werden von der Seite gelesen: ein Doppelstrich, ein Schlussstrich und die Taktstriche einer Wiederholung mit ihren Punkten, jeder dort geschrieben, wo ein Takt an ihm endet; homr liest die Wiederholungen und übersieht die meisten Doppelstriche. Ebenso wird das Layout der Seite gelesen: das Blatt und die Notensystemgröße aus der Auflösung des Bildes (die Seiten eines PDFs werden mit 300 dpi gezeichnet; ein eigenes Bild nennt seine Auflösung in seiner Datei oder hat keine, und dann bleiben nur die Abstände auf der Seite erhalten), die Ränder aus den Notensystemen, wo jede Zeile steht (`line-break-system-details`, mit dem Abstand zwischen den Notensystemen einer Zeile) und wo ihre Taktstriche stehen (`\euterpes-bars`, siehe [score-text.md](score-text.md)), sodass die umgewandelte Partitur so gesetzt wird wie die Seite. Liedtext und Instrumentennamen werden nicht aus einem Bild gelesen. Aus dem Quellcode lädt `python tools/fetch_engines.py` die Modelle.

Ein Fenster zeigt den Fortschritt. **Im Hintergrund fortsetzen** verschiebt ihn in die untere Leiste, wo du abbrechen kannst und anschließend **Öffnen** auf dich wartet. Die offene Partitur wird nie ungefragt ersetzt. Eine Seite dauert etwa fünfzehn bis dreißig Sekunden.

Enthält ein PDF seine Wörter als Text, werden auch Titel, Untertitel, Komponist und Katalognummer gelesen; gestrichelte *cresc.*- oder *dim.*-Linien, die als Tenuto gelesen wurden, werden korrigiert. Eine für Gitarre benannte Stimme erhält einen Violinschlüssel mit kleiner 8, da Gitarrenmusik eine Oktave tiefer klingt als notiert.

Wenn eine Seite gelesen ist, nennt Euterpes die Takte, die mit ihr zu vergleichen sind: jene, in denen ein Notensystem einen Zeitpunkt ohne Note und ohne Pause hat, was eine gedruckte Seite nie offen lässt, und jene, die mehr enthalten, als die Taktart sagt. Etwas in ihnen wurde wahrscheinlich falsch gelesen; auch ein Takt, der nicht genannt wird, kann einen Fehler enthalten.

Derselbe Hinweis in der unteren Leiste nennt die Seiten, die weniger ergaben, als sie enthalten: *Von Seite 2 von piece.pdf wurde keine Musik gelesen.* für eine ausgelassene Seite und *Seite 2 von piece.pdf wurde nur zum Teil gelesen: Einige ihrer Wörter oder Zeichen können fehlen.* für eine Seite, auf der ein Leser ihrer Wörter oder Zeichen versagt hat.

Ein PDF wird seitenweise gelesen, und die gelesenen Seiten werden zusammengefügt: Eine Seite, auf der homr keine Musik findet, etwa ein Titelblatt, wird ausgelassen, die übrigen bleiben erhalten. Staccato-Punkte bleiben erhalten, außer einem einzelnen Punkt an einem der beiden Enden eines Legatobogens, denn er ist die als Punkt fehlgelesene Spitze des Bogens; eine Fermate unter einer Note bleibt eine Fermate.

Erkennung ist nie perfekt, besonders bei vollen Orchesterseiten. Jeder Takt wird an seine Taktart angepasst: Ein falsch erkannter Wert beeinflusst nur diesen Takt; Überzähliges entfällt und Fehlendes wird Pause. Ergeben die meisten Takte eines Abschnitts zusammen eine andere Taktart als die erkannte, wird diese übernommen; eine Seite, die ohne Taktstriche gedruckt ist, behält jede gedruckte Zeile ganz, ohne Taktstriche und Taktangaben. Vergleiche das Ergebnis mit der Seite, berichtige den Text (siehe [Musik schreiben](writing.md)) und höre zur Prüfung ab.

### Aufnahmen (experimentell)

Euterpes hört die Aufnahme wie das Stimmgerät das Mikrofon und notiert eine erkannte Stimme: Tonhöhe, Beginn und Dauer. Tempo wird aus den Positionen, Tonart aus den Noten ermittelt; die Takte sind 3/4, wenn lange/laute Noten auf jedem dritten Schlag liegen, sonst 4/4, gezählt ab der ersten Note. Ein Auftakt erfordert eine Verschiebung der Takte. Wieder angeschlagene und gehaltene Noten werden am Anschlag unterschieden. Am besten funktioniert je ein Instrument oder Sänger; Akkorde und mehrere Instrumente werden zu einer Zeile. Die ersten zwanzig Minuten werden aufgeschrieben. Die Verarbeitung findet auf diesem Computer statt, im selben Fenster wie bei einem Scan: Es zeigt, wie viel schon angehört wurde, **Im Hintergrund fortsetzen** verlegt sie in die untere Leiste, und **Abbrechen** beendet sie. MP3, FLAC und Ogg werden durch das mitgelieferte miniaudio (MIT) dekodiert.

### Ins Notenbild aufnehmen

Du kannst das Stück auch direkt einspielen; siehe [Ins Notenbild aufnehmen](recording.md).

## Export

Klicke in der Werkzeugleiste auf **Exportieren** oder öffne *Datei ▸ Exportieren*. Die Datei wird nur am gewählten Ort geschrieben.

| Menüpunkt | Ergebnis |
|---|---|
| Als PDF exportieren | Partitur im internen Notensatz auf dem Blatt aus dem `\paper`-Block der Datei, sonst auf dem Papier aus Optionen. |
| Als PNG-Bild exportieren | Dieselbe Partitur als Bild. |
| Als JPEG-Bild exportieren | Dieselbe Partitur als JPEG. |
| Als SVG-Bild exportieren | Dieselbe Partitur als skalierbare Zeichnung. |
| Als MIDI exportieren | Aufführung als Standard-MIDI-Datei mit den Tempoangaben und Taktarten der Partitur, damit ein anderes Programm (oder Euterpes beim Wiedereinlesen) die Taktart und die notierten Längen findet. |
| Als WAV exportieren | Aufführung als 16-Bit-Audio. |
| Als FLAC exportieren | Dieselben Samples, verlustfrei auf etwa die Hälfte komprimiert, mit dem programmeigenen Encoder. |
| Als MP3 exportieren | Aufführung als Mono-MP3 mit 192 kbit/s und 44,1 kHz. |
| Als Ogg Vorbis exportieren | Aufführung als Ogg Vorbis, ein kleines, offenes Format, das freie Player lesen, mit etwa einem Sechstel der Größe des WAV. |
| Als MusicXML exportieren | Partitur für andere Notationsprogramme. |
| Kopie als LilyPond speichern | Text unverändert. |

Bei installiertem LilyPond gibt es zusätzlich *Als PDF/PNG/SVG mit LilyPond exportieren* und eine Druckvorschau; siehe [Notensatz mit LilyPond](lilypond.md).

Von einer Datei mit mehreren Partituren (`\book`) zeigt und exportiert die App die erste;
[`euterpes-cli export`](command-line.md) druckt alle in eine PDF.

Die normalen PDF-, PNG-, JPEG- und SVG-Exporte enthalten sichtbare Anmerkungen. LilyPond-Exporte
und die Vorschau nicht; Euterpes warnt vor dem Auslassen von Anmerkungen. Andere Formate und die
eingebettete Partiturkopie bewahren keine Anmerkungen. Behalte die Begleitdatei
`<Partiturdateiname>.annotations.json`, um sie erneut bearbeiten zu können. Unter Android
unterscheidet die Warnung außerdem sichtbare von bearbeitbaren Anmerkungen; sie lässt sich in den
Exportoptionen ausschalten.

### Audio

WAV, FLAC, MP3 und Ogg Vorbis werden im Hintergrund mit Fortschritt und dem integrierten Synthesizer oder der gewählten [Soundfont](playback.md#your-own-soundfont) berechnet. FLAC schreibt das Programm selbst (nur mit numpy, 16 Bit mono, die Samples genau so, wie das WAV sie enthält). MP3 kodiert LAME über `lameenc`, Ogg Vorbis libsndfile über `soundfile`; beide werden mitgeliefert (LGPL, in `THIRD_PARTY_NOTICES.md`), und fehlt eines davon, meldet sein Menüpunkt dies.

### MusicXML

Der Export enthält Noten, Haltebögen, Akkorde, N-Tolen, Vorschlagsnoten, Stimmen, Klaviersysteme, Tonarten, Schlüssel, Taktarten, Tempo, Dynamik, Gabeln, Artikulationen, Bögen, Liedtext, Wörter an Noten, das Haltepedal, Taktstriche, Wiederholungen mit ihren Volten, die Namen der Notensysteme und alle Kopfzeilenfelder. Unter der Musik gesetzte Wörter (`\markup`-Absätze) und Bilder haben in MusicXML keinen Platz. Liest Euterpes die Datei wieder ein, kommen Noten und Zeichen so zurück, wie sie geschrieben waren: Eine Dynamik oder Gabel auf einer unsichtbaren Pause (`s`, wie Pianisten sie zwischen die Noten schreiben) kommt auf einer unsichtbaren Pause zurück, und Vorschlagsnoten behalten ihre. Wiederholungen kehren als `\repeat volta` mit `\alternative` zurück und klingen wie notiert. Zeichen ohne Notenbeginn werden bei anderen Programmen auf unsichtbare Pausen gesetzt.

MIDI enthält Noten, Tempo, Taktart, Tonart, Titel, Instrument und Klang (`midiInstrument`) jedes Systems sowie den Liedtext, jedoch keine Bögen, Schlüssel, N-Tolen, Vorschlagsnoten oder die Schreibweise der Noten.

### Was jedes Format enthält

Bevor Euterpes ein Format schreibt, das nicht alles in deiner Partitur speichern kann, listet es auf, was für diese Partitur verloren ginge: den Text unter der Musik bei MusicXML, die Bögen und Schlüssel bei MIDI, alles Geschriebene bei einer Aufnahme. Drücke **Exportieren**, um fortzufahren, oder **Abbrechen**. Setze den Haken bei *Nicht mehr anzeigen*, um die Liste abzuschalten; *Optionen ▸ Allgemein ▸ Vor dem Export mitteilen, was ein Format nicht speichern kann* bringt sie zurück.

### Eine Kopie der Partitur in jeder Datei

Jede Datei, die Euterpes exportiert, trägt auch den LilyPond-Text deiner Partitur, an einer Stelle, an der das Format private Daten aufbewahrt und andere Programme sie ignorieren: ein Anhang `score.ly` im PDF (PDF-Reader können ihn speichern), ein Textblock in PNG, Kommentare in JPEG, MusicXML und SVG, eine Extraspur in MIDI, ein Block in WAV, ein Kommentar in FLAC und Ogg Vorbis und ein Tag in MP3. Importierst du eine solche Datei, bekommst du deine Partitur exakt zurück, samt Kommentaren, selbst über eine Kette von Formaten (ein exportiertes MIDI, geöffnet, als MP3 exportiert und wieder geöffnet).

Unter Android enthalten PDF-Exporte den eingebetteten Partiturtext nicht. Die eingebettete Kopie
enthält auf keiner Plattform Anmerkungen.

Die Kopie enthält einen Fingerabdruck des übrigen Inhalts. Ändert ein anderes Programm die Datei, wird die Kopie ungültig und Euterpes liest die Datei normal; externe Bearbeitungen werden nicht rückgängig gemacht. Empfänger erhalten die Kopie ebenfalls. Abschaltbar in *Optionen ▸ Allgemein ▸ Eine Kopie der Partitur in exportierten Dateien behalten* oder mit `--no-copy` an der Kommandozeile.

### Aus Skripten

Dieselben Importe und Exporte funktionieren ohne Fenster; siehe [Kommandozeile](command-line.md).

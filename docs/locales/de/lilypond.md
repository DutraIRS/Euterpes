# Notensatz mit LilyPond

Euterpes zeichnet die Partitur während der Eingabe selbst und live. Für die gedruckte Seite kann es die Partitur auch an [LilyPond](https://lilypond.org) übergeben, das Notensatzprogramm, für das Partituren in diesem Format gemacht sind. LilyPond ist **optional**: Euterpes lädt es weder herunter noch installiert es; alle übrigen Funktionen arbeiten ohne LilyPond.

## Ergebnis

Wenn Euterpes LilyPond findet, erhält das Menü **Exportieren** vier Einträge:

- **Als PDF mit LilyPond exportieren** sowie entsprechende Einträge für **PNG** und **SVG**.
- **Druckvorschau mit LilyPond**: die Seiten in einem scrollbaren Fenster. Zoomen, die Breite anpassen, und durch Klicken nahe einer Note an die entsprechende Stelle im Editor springen. (LilyPond verknüpft Noten mit dem Text; Euterpes wählt den Link, der dem Klick am nächsten liegt. Klicke deshalb nahe an den Notenkopf.)

Der Notensatz dauert einige Sekunden bis eine Minute und läuft im Hintergrund. Eine Datei wird nur am gewählten Ort erstellt. Bei mehreren Seiten entstehen `name-1.png`, `name-2.png` usw.

Lehnt LilyPond die Partitur ab, zeigt ein Fenster seine Meldung und die betroffenen Zeilen. **Zur Zeile gehen** wählt diese Stelle im Text.

Ohne LilyPond werden diese Einträge ausgeblendet. Der integrierte PDF-, PNG- und SVG-Export bleibt stets verfügbar.

Eine von LilyPond gesetzte Datei enthält wie Euterpes-eigene Exporte auch eine Kopie der Partitur und öffnet sich deshalb ohne Verlust erneut in Euterpes; siehe [Eine Kopie der Partitur in jeder Datei](import-export.md#a-copy-of-the-score-in-every-file).

## Euterpes sagen, wo LilyPond liegt

Euterpes sucht nacheinander am unter **Optionen** gewählten Ort, im `PATH`, in den üblichen Windows-Installationsordnern (`Program Files\LilyPond*` sowie `Programs\LilyPond*` im lokalen App-Datenordner) und nach `lilypond.exe` in einem von dir gewählten Ordner. Der Teil **LilyPond** in *Optionen ▸ Klang* zeigt, ob und wo LilyPond gefunden wurde, erlaubt die Auswahl von Datei oder Ordner und bietet **Erneut suchen** nach einer Installation. Hast du einen Ort gewählt, an dem nichts liegt, verwendet Euterpes nicht stillschweigend ein anderes Programm.

Auf der Kommandozeile: `euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`.

## Sicherheit

LilyPond führt eine Partitur als Programm aus: Dateien können andere Dateien mit `\include` einbinden und Scheme-Code (`#( ... )`) enthalten. Euterpes:

- fragt vor dem Satz einer Partitur mit `\include` oder Scheme-Code nach einer Bestätigung, damit eine heruntergeladene Partitur nicht unangekündigt Code ausführt. Bestätige nur Partituren, die du selbst geschrieben hast oder deren Quelle du vertraust: Der Code erhält denselben Zugriff auf deinen Computer wie du;
- startet LilyPond ohne Shell, mit Zeitbegrenzung (das Programm wird bei zu langer Laufzeit beendet), in einem temporären Ordner, der danach stets entfernt wird; die Partitur wird als Datei in diesem Ordner übergeben.

LilyPond hat keinen sicheren Modus mehr: Seine Entwickler haben ihn in Version 2.23.12 entfernt, weil er sich nicht sicher machen ließ, und spätere Versionen brechen mit einem Fehler ab, wenn er angefordert wird. Euterpes verlangt den sicheren Modus (`-dsafe`) nur von einer älteren LilyPond-Version, die ihn noch hat.

Nichts wird versendet.

## Grenzen

- Point-and-Click verwendet die Links, die LilyPond in seine SVG-Seiten schreibt. Partituren mit `\pointAndClickOff` erzeugen keine Links; die Vorschau zeigt dann nur die Seiten.
- Die Vorschau ist eine Momentaufnahme: Nach Änderungen am Text öffne sie erneut.

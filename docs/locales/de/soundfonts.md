# Eigene Soundfonts

Euterpes spielt mit einem kleinen integrierten Synthesizer und benötigt sonst nichts. Für einen natürlicheren Klang kannst du eine der kostenlosen Soundfonts herunterladen, die „Optionen“ anbietet, oder eine beliebige eigene SoundFont-2-Datei (`.sf2`) verwenden. Das Programm liefert keine Soundfont mit und lädt eine nur auf Wunsch herunter.

## Über das Installationsprogramm

Das Windows-Installationsprogramm bietet auf der Seite „Sound“ eine von drei kostenlosen General-MIDI-Soundfonts oder keine Soundfont an. Die Seite Sound des Installationsprogramms gibt es nur auf Englisch, daher heißen seine Auswahlmöglichkeiten hier so, wie es sie zeigt:

| Auswahl | Soundfont | Größe | Lizenz |
|---|---|---|---|
| None | integrierter Synthesizer | kein Download | |
| Light | TimGM6mb | etwa 6 MB | GPL 2 |
| Standard (recommended) | GeneralUser GS 2.0.3 | etwa 32 MB | GeneralUser-GS-Lizenz |
| Best | MuseScore General | etwa 216 MB | MIT |

Die Datei wird während der Installation mit Fortschrittsanzeige von einer festen Adresse heruntergeladen und mit der SHA-256-Prüfsumme einer bekannten Version der Datei geprüft. Eine nicht passende Datei wird abgelehnt. Sie wird im Ordner `Soundfonts` der lokalen Euterpes-Daten gespeichert, für Musik und den Ton des Stimmgeräts (dessen Flügelklang) ausgewählt und unter *Deine Soundfonts* in den Optionen aufgelistet. Schlägt der Download fehl oder wird er abgebrochen, wird Euterpes mit dem integrierten Synthesizer installiert.

Eine stille Installation lädt ohne ausdrückliche Auswahl nichts herunter: `/SOUNDFONT=light`, `standard` oder `best`.

## Über die Optionen herunterladen

Öffne die Optionen und wähle „Klang“. Unter *Kostenlose Soundfonts zum Herunterladen* stehen dieselben drei Auswahlen des Installationsprogramms (Leicht, Standard und Optimal; in der Tabelle oben Light, Standard und Best), jeweils mit Größe und Lizenz.

Darunter, unter *Nur zum Spaß*, stehen verspielte, die das Installationsprogramm nicht anbietet:

| Soundfont | Größe | Lizenz | Was sie ist |
|---|---|---|---|
| Chiptune: THV bChipFreak | etwa 1 MB | CC BY 4.0, Jayvee Enaguas | 8-Bit-Stil, jedes General-MIDI-Instrument als Rechteck-, Sägezahn- und Rauschwelle (noch in Arbeit) |
| Toy keyboard: Hi-Fi Toy Keyboard | etwa 9 MB | CC0 | Spielzeugharfe, Akkordeon, Flöte, Celesta und mehr |
| Cartoon: LibreAnimals | etwa 1 MB | CC0 | eine Handvoll Klänge aus Cartoon-Spielen: Klavier, Marimba, Unterwasserharfe, Chor |

Sie passen nicht zu jedem Stück (die Cartoon-Soundfont hat vier Instrumente, die anderen lassen einige General-MIDI-Instrumente aus, die dann als Klavier spielen).

- **Herunterladen** holt die Datei mit Fortschrittsanzeige und **Abbrechen** von einer festen Adresse (für die drei des Installationsprogramms dessen eigene) und behält sie nur, wenn ihre SHA-256-Prüfsumme stimmt. Sie spielt die Musik sofort (mit dem Flügelklang); danach steht auf der Schaltfläche *In Verwendung*.
- **Verwenden** wechselt zurück zu einer zuvor heruntergeladenen Soundfont, ohne sie erneut herunterzuladen. Beim Wechsel werden die anderen nicht gelöscht.
- **Löschen** entfernt sie nach Rückfrage vom Computer. War sie in Verwendung, übernimmt wieder der integrierte Synthesizer.

Heruntergeladene Soundfonts liegen im Ordner `Soundfonts` der lokalen Euterpes-Daten, neben von dir hinzugefügten Kopien, und erscheinen ebenfalls unter *Deine Soundfonts*. **Soundfonts-Ordner öffnen** zeigt diesen Ordner, damit du die Dateien ansehen oder weitere von Hand hineinlegen kannst.

## Eine Soundfont hinzufügen

Jede beliebige SoundFont-2-Datei ist willkommen, unabhängig davon, woher du sie hast.

Öffne die Optionen und wähle „Klang“.

1. Klicke auf *Soundfont hinzufügen…* und wähle eine `.sf2`-Datei. Aktiviere vorher „Eine Kopie im eigenen Ordner des Programms behalten“, wenn die Datei nach `Soundfonts` im Ordner der lokalen Euterpes-Daten kopiert werden soll; andernfalls bleibt sie am bisherigen Ort und wird von dort gelesen.
2. Die Presets der Datei werden aufgelistet (Name, Bank, Programm). Das erste spielt die Musik sofort.
3. Wähle aus den Listen „Klang der Musik“ und „Klang des Stimmtons“ und klicke auf **Anwenden** oder **OK**. Der Stimmton übernimmt dasselbe Preset wie die Musik, wenn ein Soundfont hinzugefügt oder verwendet wird; wähle in seiner Liste ein anderes oder *Einfacher Stimmton*. Ein Preset mit gelooptem Sample hält den Ton beliebig lange; ein Einzelsample (etwa eine Trommel) klingt nur einmal.
4. Deine Soundfonts erscheinen unter „Deine Soundfonts“, jeweils mit **Verwenden** oder **In Verwendung** (die aktuelle ist fett) und **Löschen** oder **Aus Liste entfernen**. **Löschen** entfernt nach Rückfrage eine von Euterpes erstellte Kopie; **Aus Liste entfernen** vergisst eine Datei, die an ihrem Ort verwendet wird, und lässt die Datei dort. Deine Originaldatei wird nie gelöscht. „Integrierter Synthesizer“ in derselben Liste beendet die Verwendung einer Soundfont und behält die Datei.

Hinzufügen, **Verwenden**, **Löschen** und **Aus Liste entfernen** werden sofort wirksam, ohne auf **Anwenden** zu warten und ohne den Klang neu zu starten. Lässt sich die Datei nicht lesen (beschädigt, keine SoundFont-2-Datei, verschoben oder gelöscht), nennt „Optionen“ den Grund und der integrierte Synthesizer spielt weiter.

## Unterstützte Funktionen

Presets und Instrumente, Tasten- und Anschlagsstärkebereiche, Grundton und Stimmung, Schleifen, Lautstärkehüllkurve (Verzögerung, Anschlag, Halten, Abklingen, Sustain, Loslassen) und Dämpfung. Filter, Modulatoren, Effekte, Panorama und SoundFont-3-Dateien (komprimiert) werden nicht unterstützt. Samples werden beim ersten Abspielen aus der Datei gelesen, daher benötigt auch eine große Datei nur wenig Speicher.

## Exporte

WAV-, FLAC-, MP3- und Ogg-Vorbis-Export, das Audio eines zur Bibliothek hinzugefügten Stücks sowie `render --soundfont` an der Kommandozeile verwenden das gewählte Preset für die Musik (die Kommandozeile verwendet nur die benannte Datei). Der Klick des Metronoms stammt immer aus dem integrierten Synthesizer.

## Datenschutz

Nichts wird versendet. Der Pfad zu deiner Datei wird in den Einstellungen auf diesem Computer gespeichert. Ein Download durch das Installationsprogramm oder die Optionen – nur wenn du ihn auswählst – holt ausschließlich die Datei vom Veröffentlichungsort (GitHub für Light und Standard, das Spielzeugkeyboard und die Cartoon-Soundfont, den MuseScore-Mirror im OSU Open Source Lab für Best und das Internet Archive für die Chiptune-Soundfont).

## Unter Android

*Optionen ▸ Klang* auf dem Handy fügt jede SoundFont-2-Datei hinzu und lädt aus derselben Liste herunter, jede gegen ihre SHA-256-Prüfsumme geprüft. Die Partitur spielt im gewählten Klang, sobald das Handy sie berechnet hat; der Ton des Stimmgeräts bleibt der einfache. Siehe [Euterpes unter Android](android.md).

# Datenschutz

## Was deinen Computer verlässt

**Nichts – abgesehen von einer kleinen Update-Prüfung und den Downloads, die du anforderst.** Euterpes kennt keine Konten, Telemetrie oder Werbung und lädt während der Arbeit nichts aus dem Internet. Dies sind sämtliche möglichen Netzwerkanfragen:

| Zeitpunkt | Kontakt | Gesendet |
|---|---|---|
| Etwa 4 Sekunden nach dem Start (abschaltbar) | `https://dutrairs.github.io/Euterpes/version.json` | Eine HTTPS-Anfrage an diese Datei mit `User-Agent: Euterpes/<version>`. Keine Partituren, Einstellungen oder Kennungen. Fehler bleiben stumm. |
| Klick auf einen Weblink, **Spenden**, *Hilfe ▸ Dokumentation* oder **Herunterladen** im Updatehinweis | Dein Webbrowser öffnet die Seite | Nichts durch Euterpes. |
| **Auf GitHub melden…** im Fehlerfenster | Dein Browser öffnet ein neues, leeres Issue-Formular mit Titel | Nichts, bis du den Bericht selbst einfügst und absendest. |
| Während der Installation, wenn du auf der Seite „Sound“ des Installationsprogramms eine Soundfont gewählt hast | GitHub oder, für Best, der MuseScore-Mirror im OSU Open Source Lab | Ein HTTPS-Download dieser Datei. Nichts über dich oder deinen Computer. |
| **Herunterladen** neben einer kostenlosen Soundfont in *Optionen ▸ Klang* | Für die drei des Installationsprogramms dessen Adressen; GitHub oder das Internet Archive für die verspielten | Ein HTTPS-Download mit `User-Agent: Euterpes/<version>`; die Datei wird nur bei korrekter SHA-256-Prüfsumme behalten. Nichts über dich oder deinen Computer. |
| Du fügst einen LaTeX-Textblock hinzu, es wird kein LaTeX-Programm gefunden, und du stimmst dem Download von Tectonic zu (Windows) | GitHub, für eine feste Version von Tectonic | Ein HTTPS-Download, nur bei korrekter SHA-256-Prüfsumme behalten. Wenn Tectonic zum ersten Mal einen Block setzt, holt es die nötigen TeX-Pakete selbst aus dem Internet. |

Zum Abschalten entferne den Haken bei *Hilfe ▸ Beim Start nach Updates suchen* (oder dieselbe Option in den Optionen). Danach stellt Euterpes von sich aus keine Netzwerkanfrage mehr.

Unter Android gibt es keine Updateprüfung: Die App geht nur ins Internet, um eine Soundfont herunterzuladen, die du in *Optionen ▸ Klang* wählst, und ihre Weblinks öffnen sich in deinem Browser.

LilyPond, homr, seine Texterkennung, ein LaTeX-Programm und deine Soundfont werden **auf diesem Computer** ausgeführt oder gelesen. Ihre Arbeit wird nie hochgeladen.

## Das Mikrofon

Das Mikrofon wird nur geöffnet, während Stimmgerät, Üben (samt seinen Übungen) oder Aufnahme zuhören. Der eintreffende Ton wird sofort zur Tonhöhenbestimmung analysiert und **nie gesendet** oder protokolliert. Gespeichert wird er nur, wenn du auf der Übungsseite **Diesen Durchlauf aufnehmen** aktivierst und mit Mikrofon spielst. Die Aufnahme bleibt dann in `Documents\Euterpes\Recordings`, bis du sie unter *Aufnahmen…* oder von Hand löschst. Beim Aufnehmen ins Notenbild bleiben die gespielten Noten nur im Arbeitsspeicher; die daraus geschriebene Partitur kannst du speichern oder verwerfen.

Zwei Schalter in der unteren Leiste haben Vorrang: **Mikrofon** hält das Mikrofon unabhängig von allen Anfragen geschlossen; **Klang** schaltet das gesamte Programm stumm. Beide Zustände werden gespeichert.

## Speicherorte deiner Daten

| Inhalt | Ort |
|---|---|
| Deine Partituren | Wo immer du sie speicherst. |
| Unter Android: eine Partitur mit ungespeicherten Änderungen | Im privaten Speicher der App, von Backups ausgenommen, bis du sie speicherst oder verwirfst. |
| Bibliothek: LilyPond, MIDI, PDF, Audio und `metadata.json` pro Stück | Gewählter Ordner, standardmäßig *Documents\Euterpes\Library*. |
| Einstellungen und Fortschritt des Abenteuers | Registry unter `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| Vorschläge für die nächste Übung | `practice-progress.json` in `%LOCALAPPDATA%\Euterpes`; nur Zähler, nie gespielte Noten oder Stücknamen. Höchstens 200 Stücke. **Meinen Verlauf löschen** löscht die Datei. |
| Protokolle | `%LOCALAPPDATA%\Euterpes\Logs`, rotierend bei etwa 1 MB, vier Dateien. Sie enthalten Fehler, nicht deine Musik. |
| Heruntergeladene Soundfonts und Kopien derer, die du mit *Eine Kopie im eigenen Ordner des Programms behalten* hinzugefügt hast | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Tectonic, wenn du Euterpes es herunterladen lässt | `%LOCALAPPDATA%\Euterpes\Tools` |
| Kopie des Partiturtexts | In jeder exportierten Datei (PDF, Bilder, MIDI, MusicXML, Audio), damit sie sich ohne Verlust wieder öffnet. Empfänger erhalten diese Kopie samt Kommentaren ebenfalls; abschaltbar unter *Optionen ▸ Allgemein* ([Details](import-export.md#a-copy-of-the-score-in-every-file)). |

Das Fehlerfenster zeigt den vollständigen Traceback. **Bericht kopieren** legt ihn mit `~` statt deines Benutzerordners in der Zwischenablage ab, sodass dein Benutzername nicht geteilt wird.

## Sicherheit von Partiturdateien

Eine `.ly`-Datei kann Scheme-Code enthalten. Der eigene Leser von Euterpes führt ihn nie aus. LilyPond tut dies beim Satz mit deinem Computerzugriff (seit 2.23.12 gibt es keinen sicheren Modus). Daher fragt Euterpes vor dem Setzen einer Partitur mit `\include` oder Scheme nach und startet LilyPond mit Zeitbegrenzung in einem temporären Ordner. Siehe [Notensatz mit LilyPond](lilypond.md#safety).

## Alles entfernen

Ist das Programm entfernt, zeigt das Deinstallationsprogramm ein leeres Kästchen, **Delete the library, the settings, the logs and the caches** (das Deinstallationsprogramm ist nur englisch). Mit *OK* ohne Haken wird nur das Programm entfernt; mit Haken werden auch Bibliotheksordner, Einstellungen, Protokolle und lokale Daten gelöscht. Eine stille Deinstallation (`/VERYSILENT`) behält deine Daten, sofern du nicht `/DELETEDATA` ergänzt. Zum manuellen Löschen entferne den Bibliotheksordner, `%LOCALAPPDATA%\Euterpes` und den obigen Registry-Schlüssel.

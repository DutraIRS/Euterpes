# Datenschutz

## Was deinen Computer verlässt

**Nichts – abgesehen von einer kleinen Update-Prüfung und den Downloads, die du anforderst.** Euterpes kennt keine Konten, Telemetrie oder Werbung und lädt während der Arbeit nichts aus dem Internet. Dies sind sämtliche möglichen Netzwerkanfragen:

| Zeitpunkt | Kontakt | Gesendet |
|---|---|---|
| Etwa 4 Sekunden nach dem Start (abschaltbar) | `https://dutrairs.github.io/Euterpes/version.json` | Eine HTTPS-Anfrage an diese Datei mit `User-Agent: Euterpes/<version>`. Keine Partituren, Einstellungen oder Kennungen. Fehler bleiben stumm. |
| Klick auf einen Weblink, **Spenden**, *Hilfe ▸ Dokumentation* oder **Herunterladen** im Updatehinweis | Dein Webbrowser öffnet die Seite | Nichts durch Euterpes. |
| **Auf GitHub melden…** im Fehlerfenster | Dein Browser öffnet ein neues, leeres Issue-Formular mit Titel | Nichts, bis du den Bericht selbst einfügst und absendest. |
| Während der Installation, wenn du auf der Seite „Sound“ des Installationsprogramms eine Soundfont gewählt hast | GitHub oder, für Best, der MuseScore-Mirror im OSU Open Source Lab | Ein HTTPS-Download dieser Datei. Nichts über dich oder deinen Computer. |
| **Herunterladen** neben einer kostenlosen Soundfont in *Optionen ▸ Klang* | Dieselben Adressen wie im Installationsprogramm | Ein HTTPS-Download mit `User-Agent: Euterpes/<version>`; die Datei wird nur bei korrekter SHA-256-Prüfsumme behalten. Nichts über dich oder deinen Computer. |

Zum Abschalten entferne den Haken bei *Hilfe ▸ Beim Start nach Updates suchen* (oder dieselbe Option in den Optionen). Danach stellt Euterpes von sich aus keine Netzwerkanfrage mehr.

LilyPond, homr, seine Texterkennung und deine Soundfont werden **auf diesem Computer** ausgeführt oder gelesen. Ihre Arbeit wird nie hochgeladen.

## Das Mikrofon

Das Mikrofon wird nur geöffnet, während Stimmgerät, Übung oder Aufnahme zuhören. Der eintreffende Ton wird sofort zur Tonhöhenbestimmung analysiert und **nie gesendet** oder protokolliert. Gespeichert wird er nur, wenn du auf der Übungsseite **Diesen Durchlauf aufnehmen** aktivierst und mit Mikrofon spielst. Die Aufnahme bleibt dann in `Documents\Euterpes\Recordings`, bis du sie unter *Aufnahmen…* oder von Hand löschst. Beim Aufnehmen ins Notenbild bleiben die gespielten Noten nur bis zum Speichern der Partitur im Arbeitsspeicher.

Zwei Schalter in der unteren Leiste haben Vorrang: **Mikrofon** hält das Mikrofon unabhängig von allen Anfragen geschlossen; **Klang** schaltet das gesamte Programm stumm. Beide Zustände werden gespeichert.

## Speicherorte deiner Daten

| Inhalt | Ort |
|---|---|
| Deine Partituren | Wo immer du sie speicherst. |
| Bibliothek: LilyPond, MIDI, PDF, Audio und `metadata.json` pro Stück | Gewählter Ordner, standardmäßig *Documents\Euterpes\Library*. |
| Einstellungen und Fortschritt des Abenteuers | Registry unter `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| Vorschläge für die nächste Übung | `practice-progress.json` in `%LOCALAPPDATA%\Euterpes`; nur Zähler, nie gespielte Noten oder Stücknamen. Höchstens 200 Stücke. **Meinen Verlauf löschen** löscht die Datei. |
| Protokolle | `%LOCALAPPDATA%\Euterpes\Logs`, rotierend bei etwa 1 MB, vier Dateien. Sie enthalten Fehler, nicht deine Musik. |
| Kopien von Soundfonts, die du mit *Eine Kopie im eigenen Ordner des Programms behalten* hinzugefügt hast | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Kopie des Partiturtexts | In jeder exportierten Datei (PDF, Bilder, MIDI, MusicXML, Audio), damit sie sich ohne Verlust wieder öffnet. Empfänger erhalten diese Kopie samt Kommentaren ebenfalls; abschaltbar unter *Optionen ▸ Allgemein* ([Details](import-export.md#a-copy-of-the-score-in-every-file)). |

Das Fehlerfenster zeigt den vollständigen Traceback. **Bericht kopieren** legt ihn mit `~` statt deines Benutzerordners in der Zwischenablage ab, sodass dein Benutzername nicht geteilt wird.

## Sicherheit von Partiturdateien

Eine `.ly`-Datei kann Scheme-Code enthalten. Der eigene Leser von Euterpes führt ihn nie aus. LilyPond tut dies beim Satz mit deinem Computerzugriff (seit 2.23.12 gibt es keinen sicheren Modus). Daher fragt Euterpes vor dem Setzen einer Partitur mit `\include` oder Scheme nach und startet LilyPond mit Zeitbegrenzung in einem temporären Ordner. Siehe [Notensatz mit LilyPond](lilypond.md#safety).

## Alles entfernen

Ist das Programm entfernt, zeigt das Deinstallationsprogramm ein leeres Kästchen, **Delete the library, the settings, the logs and the caches** (das Deinstallationsprogramm ist nur englisch). Mit *OK* ohne Haken wird nur das Programm entfernt; mit Haken werden auch Bibliotheksordner, Einstellungen, Protokolle und lokale Daten gelöscht. Eine stille Deinstallation (`/VERYSILENT`) behält deine Daten, sofern du nicht `/DELETEDATA` ergänzt. Zum manuellen Löschen entferne den Bibliotheksordner, `%LOCALAPPDATA%\Euterpes` und den obigen Registry-Schlüssel.

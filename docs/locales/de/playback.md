# Wiedergabe und Metronom

Euterpes wandelt unterstützte Partiturereignisse in zeitlich festgelegte Noten für die Wiedergabe um. Notierte musikalische Positionen werden intern als exakte rationale Werte dargestellt; die Umrechnung in Sekunden erfolgt an der Audio-Grenze. Der Transport bietet grundlegende Wiedergabesteuerung und Timing, während das Metronom Klick-Zeitpläne und Tempowerkzeuge bereitstellt.

## Wiedergabe

Verbinde vor dem Start der Wiedergabe ein Audioausgabegerät. Die Anwendung plant synthetisierte Noten anhand der Uhr des Audiostreams, sodass hörbare Ausgabe und Partitur-Cursor dieselbe Zeitreferenz nutzen. Die verfügbaren Instrumentklänge werden synthetisiert; es handelt sich nicht um eine gesampelte Orchesterbibliothek.

Die aktuelle Implementierung unterliegt Einschränkungen des Partitur-Parsers und des Wiedergabemodells. Nicht unterstützte Partitursyntax, Artikulationen, Dynamik oder Instrumentdetails klingen möglicherweise nicht wie erwartet. Verwende die Quellpartitur und die LilyPond-Ausgabe als maßgebliche Notation, wenn die Live-Darstellung davon abweicht.

Tempowörter werden wiedergegeben: *rit.*, *rall.* und *ritardando* verlangsamen, *accel.* und
*stringendo* beschleunigen allmählich von ihrer Note bis zu *a tempo*, dem nächsten Tempowechsel
oder solchen Wort, einem Doppel-, Schluss- oder Wiederholungstaktstrich oder dem Ende. *poco*
macht die Änderung geringer, *molto* größer. Metronom und Üben folgen mit.

**Wiedergabe ▸ Solo** spielt nur ein Notensystem, etwa eine Hand eines Klavierstücks; **Alle
Stimmen** blendet die anderen wieder ein, ebenso wie das Öffnen eines anderen Stücks. Exportiertes
Audio enthält stets alle Notensysteme.

## Metronom

Das Metronom kann Klicks anhand des Partitur-Timings erzeugen oder unabhängig mit einem gewählten Tempo laufen. Die Timing-Engine verarbeitet metrumgerechte Schläge, gruppierte Schläge, Auftakte und Einzähl-Zeitpläne. Die in der aktuellen Anwendung verfügbaren Bedienelemente können weniger Möglichkeiten bieten als die Fähigkeiten der Core-Timing-Engine.

## Noch keine Übungsplattform

Die Bewertung von MIDI-Eingaben, Tonhöhenverfolgung per Mikrofon und eine Begleitung, die auf eine spielende Person wartet, sind geplante Funktionen. Es ist nicht davon auszugehen, dass sie in der aktuellen Anwendung verfügbar sind. Die [ROADMAP.md](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md) beschreibt die Projektausrichtung; die Versionshinweise dokumentieren implementierte Änderungen.

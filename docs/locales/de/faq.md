# Häufig gestellte Fragen

## Ist Euterpes für die tägliche Partiturbearbeitung bereit?

Nein. Es handelt sich um Prä-Alpha-Software. Bewahre Sicherungskopien der Quelldateien auf und rechne mit Einschränkungen des Parsers oder der Benutzeroberfläche. Es gibt noch keine stabile Veröffentlichung.

## Unterstützt Euterpes jede LilyPond-Datei?

Nein. Euterpes verarbeitet ein dokumentiertes, sich weiterentwickelndes Teilset. Nicht unterstützte Syntax kann im Text erhalten bleiben, während sie in der Live-Ansicht fehlt oder anders dargestellt wird. Für den vollständigen Notensatz bleibt LilyPond maßgeblich.

## Muss LilyPond installiert sein?

Nein, nicht für die integrierte interaktive Partituransicht. LilyPond ist optional und wird für die Integration von gesetzter Vorschau und Ausgabe verwendet. Vermeide es, nicht vertrauenswürdige `.ly`-Dateien zu kompilieren, da LilyPond ausführbares Scheme unterstützt.

## Warum ist die Wiedergabe stumm?

Prüfe, ob Windows ein aktives Ausgabegerät hat und ob Euterpes im Lautstärkemixer nicht stummgeschaltet ist. Audiohardware und Treiber unterscheiden sich; die Wiedergabe sollte auf dem Zielgerät getestet werden.

## Kann ich einen Scan oder eine MIDI-Datei importieren?

Die Importfunktionen befinden sich in Arbeit. Verlasse dich auf keinen bestimmten Importablauf, sofern er nicht in genau der von dir verwendeten Version enthalten und dokumentiert ist. Die Roadmap umfasst die Notenerkennung mit externen OMR-Engines und Konvertierungswege; das ist nicht gleichbedeutend mit einer ausgelieferten, stabilen OCR-Funktion.

## Kann ich mit einem Mikrofon oder MIDI-Keyboard üben?

Das sind geplante Entwicklungsrichtungen, keine derzeit unterstützten Versprechen an Endanwender. Siehe die [Roadmap](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md).

## Wo kann ich einen Fehler melden?

Nutze den [GitHub-Issue-Tracker](https://github.com/DutraIRS/Euterpes/issues). Gib Betriebssystem, Python-Version, Schritte zur Reproduktion und — sofern sicher teilbar — eine minimale Partiturdatei an.

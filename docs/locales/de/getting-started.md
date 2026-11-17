# Erste Schritte

Euterpes ist Desktop-Software in einem frühen Entwicklungsstadium. Derzeit wird es aus einer Python-Umgebung gestartet; es gibt noch keinen stabilen öffentlichen Installer. Speichere häufig und sichere deine Partiturdateien.

## Voraussetzungen

- Windows 10 oder neuer, 64-Bit.
- Python 3.12 oder neuer.
- Ein Audioausgabegerät für die Wiedergabe.
- LilyPond 2.24 oder neuer ist optional und nur für LilyPond-Notensatz/Vorschau erforderlich. Behandle Partiturdateien aus nicht vertrauenswürdigen Quellen vorsichtig: LilyPond-Dateien können ausführbare Scheme-Ausdrücke enthalten.

## Aus dem Quellcode starten

Erstelle in einem Repository-Checkout eine Umgebung und installiere die angegebenen Abhängigkeiten:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

Für die Tests stattdessen `.venv\Scripts\python -m pytest` ausführen. Befehle für Linting, Formatierung und Typprüfung stehen unter [Entwicklungsumgebung](development.md).

## Eine Partitur öffnen und bearbeiten

Öffne über den Befehl Open der Anwendung eine `.ly`-Datei oder beginne mit der mitgelieferten Willkommenspartitur. Der Texteditor ist maßgeblich: Die Partituransicht wird aus diesem Text geparst. Bearbeite die Quelle; nicht unterstützte LilyPond-Konstrukte erscheinen möglicherweise nicht korrekt in der Live-Ansicht. Siehe [Notentext](score-text.md).

Mit der Transportleiste kannst du die Wiedergabe starten, pausieren und dich durch die Partitur bewegen. Über die Metronom-Steuerung lässt sich ein Tempo einstellen oder eintippen. Das Audio-Backend hängt vom verfügbaren Systemgerät ab. Bei Stille prüfe zuerst das ausgewählte Windows-Ausgabegerät und die Anwendungslautstärke.

## Aktuelle Einschränkungen

Euterpes ist Prä-Alpha-Software. Die Kompatibilität beschränkt sich auf das dokumentierte Parser-Teilset. OCR/OMR-Konvertierung, vollständige Bearbeitung der LilyPond-Sprache, Tonhöhenerkennung per Mikrofon und ein geführter Übungsmodus sind geplante Arbeiten, keine Zusagen für diesen Build. Die Live-Partituransicht ersetzt nicht den druckreifen Notensatz von LilyPond.

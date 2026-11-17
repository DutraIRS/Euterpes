# Entwicklung

## Einrichtung

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(Unter Linux und macOS: `.venv/bin/pip`.)

Python 3.12 oder neuer. Alle Pakete werden in `.venv` installiert; nichts wird in der System-Python-Installation abgelegt.

## Starten

```
.venv\Scripts\python -m euterpes
```

## Prüfungen

Führe vor jedem Commit alle folgenden Prüfungen aus; CI führt genau dieselben aus.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest: Unit-, Property- (Hypothesis-), Golden-, Architektur- und Vertragstests mit Branch-Coverage (Schwelle: insgesamt 85 %, in `core` 90 %).
- ruff: Linting mit Docstring-Regeln und einer Komplexitätsgrenze von 10 pro Funktion.
- mypy: strict, für `euterpes/core` und `euterpes/services`.

Mit Markierungen versehene Tests: `lilypond`-Tests laufen nur, wenn LilyPond installiert ist; `hardware`-Tests benötigen ein echtes Gerät und werden nur bei Auswahl mit `-m hardware` ausgeführt.

Der Dokumentationsquelltext liegt in `docs/`; die statische Rational-Webseite wird aus diesen Markdown-Seiten generiert. Erzeuge sie mit `.venv\Scripts\python -m tools.build_site` neu; committe den resultierenden `website/`-Baum zusammen mit Dokumentations- oder Website-Änderungen. Bearbeite generiertes HTML nicht von Hand. Der Pages-Workflow veröffentlicht `website/` nach dem erneuten Build. Beiträge sollten Aussagen auf Funktionen beschränken, die durch Code und Tests bestätigt sind; der Projektplan ist keine Funktionsliste.
## Aufbau

Siehe [architecture.md](architecture.md). Die wichtigste Regel für neue Mitwirkende: `core/` verwendet ausschließlich die Standardbibliothek, und jede Schicht darf nur importieren, was `tests/test_architecture.py` erlaubt.

## Ein Rundgang durch ein Modul

Eine Funktionserweiterung berührt üblicherweise der Reihe nach:

1. `core/` — die Domänenlogik mit ihren Unit- und Property-Tests.
2. `services/` — den Anwendungsfall, der sie zusammensetzt, mit Fakes in den Tests.
3. `adapters/` — die echte Hardware oder das externe Programm, mit Vertragstests gegen das Fake.
4. `ui/` — die Widgets, offscreen getestet.
5. `docs/` und `CHANGELOG.md`.

## Windows-Pakete erstellen

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Erstellt den PyInstaller-Ordner, das portable ZIP-Archiv, den Inno-Setup-Installer und das MSIX-Paket; jedes wird mit `--self-test` des gepackten Programms geprüft.

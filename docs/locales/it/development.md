# Sviluppo

## Configurazione

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(Su Linux e macOS: `.venv/bin/pip`.)

È richiesto Python 3.12 o successivo. Tutto viene installato in `.venv`; nulla viene aggiunto a Python di sistema.

## Avvio

```
.venv\Scripts\python -m euterpes
```

## Controlli

Eseguire tutti questi controlli prima di ogni commit; CI esegue esattamente lo stesso insieme.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest: test unitari, di proprietà (Hypothesis), golden, architettura e contratto, con copertura dei rami (soglia: 85% complessiva, 90% in `core`).
- ruff: controllo statico con regole per le docstring e limite di complessità pari a 10 per funzione.
- mypy: modalità rigorosa su `euterpes/core` e `euterpes/services`.

I test contrassegnati `lilypond` vengono eseguiti solo dove LilyPond è installato; quelli `hardware` richiedono un dispositivo reale e si eseguono solo selezionando `-m hardware`.

La documentazione sorgente si trova in `docs/`; il sito statico Rational Web viene generato da queste pagine Markdown. Rigenerarlo con `.venv\Scripts\python -m tools.build_site`; includere nell'area di staging l'albero `website/` risultante insieme alle modifiche alla documentazione o al sito. Non modificare manualmente l'HTML generato. Il workflow Pages distribuisce `website/` dopo averlo ricostruito. I contributi devono limitare le affermazioni alle funzioni verificate nel codice e nei test; il piano del progetto non è un elenco di funzioni disponibili.
## Struttura

Vedere [architecture.md](architecture.md). La regola che sorprende più spesso chi inizia: `core/` usa solo la libreria standard e ogni livello può importare soltanto ciò che è consentito da `tests/test_architecture.py`.

## Percorso attraverso un modulo

L'aggiunta di una funzione coinvolge di solito, nell'ordine:

1. `core/` — logica di dominio con i relativi test unitari e di proprietà.
2. `services/` — caso d'uso che la compone, con implementazioni fittizie nei test.
3. `adapters/` — hardware reale o programma esterno, con test di contratto rispetto all'implementazione fittizia.
4. `ui/` — widget, testati in modalità offscreen.
5. `docs/` e `CHANGELOG.md`.

## Creazione dei pacchetti Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Genera la cartella PyInstaller, lo zip portabile, il programma di installazione Inno Setup e il pacchetto MSIX; ciascuno viene controllato con `--self-test` del programma pacchettizzato.

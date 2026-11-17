# Architettura

Euterpes è composto da cinque livelli; un test (`tests/test_architecture.py`) fa fallire la build se un import viola una regola.

```text
ui/         Widget Qt. È l'unico pacchetto che importa i widget PySide6.
services/   Casi d'uso senza Qt: documento aperto, riproduzione, esercizio, importazione.
adapters/   Hardware e programmi esterni: scheda audio, porte MIDI, LilyPond, motori OMR.
dsp/        Elaborazione del segnale con numpy: voci del sintetizzatore, clic, rilevamento dell'intonazione.
core/       Dominio in Python puro, solo libreria standard: sottoinsieme LilyPond, modello
            dello spartito, temporizzazione, impaginazione, logica di esercizio e porte.
```

- `core` importa solo la libreria standard.
- `dsp` importa numpy e `core`.
- `adapters` importano la rispettiva libreria di terze parti, `core` e `dsp`; mai Qt.
- `services` importa solo `core`. Riceve gli adapter come argomenti del costruttore.
- `ui` può importare tutto. Solo `app.py`, la radice di composizione, può importare `ui`.

Ogni dipendenza esterna — orologio, scheda audio, porta MIDI, sintetizzatore, incisore per la stampa e motori di riconoscimento — è definita da un piccolo `Protocol` in `core/ports.py`, con un'implementazione fittizia nei test. In questo modo è possibile testare l'intero programma senza hardware e adattarlo riscrivendo solo `adapters/` e `ui/`.

Le decisioni alla base di questa struttura sono documentate nei [decision records](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): stack (ADR 1), livelli (ADR 2), testo come unica fonte autorevole (ADR 3), due incisori (ADR 4) e un solo orologio (ADR 5).

## Moduli principali

| Modulo | Funzione |
|---|---|
| `core/pitch.py` | Note con grafia, intervalli, armature di chiave, numeri MIDI |
| `core/duration.py` | Durate notate come frazioni esatte di una semibreve |
| `core/model.py` | Modello dello spartito: eventi, voci, pentagrammi, battute, ritornelli |
| `core/bars.py` | Suddivisione del tempo scritto in battute |
| `core/timing.py` | Mappa del tempo, ordine di riproduzione, battute e movimenti |
| `core/playback.py` | Conversione dello spartito in note sonore temporizzate |
| `core/metronome.py` | Sequenze di clic, conteggio iniziale, tap tempo |
| `core/transport.py` | Riproduzione, pausa, spostamento, ciclo, scala del tempo, attesa |
| `core/midifile.py` | Scrittura minimale di file Standard MIDI |
| `core/lilypond/` | Analizzatore lessicale, parser, interprete, writer, modifiche, documento |
| `core/engraving/` | Impaginazione dell'incisore live |
| `core/practice/` | Note attese, follower, valutazione, segmentazione |

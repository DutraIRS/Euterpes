# Architettura

Euterpes è fatto di cinque livelli, e un test (`tests/test_architecture.py`) fa fallire la build quando un import viola una regola.

```text
ui/         Widget Qt. L'unico pacchetto che importa i widget di PySide6.
services/   Casi d'uso senza Qt: il documento aperto, riproduzione, pratica, registrazione, importazione.
adapters/   Hardware e programmi esterni: scheda audio, porte MIDI, LilyPond, homr, MP3, Ogg.
dsp/        Elaborazione del segnale con numpy: voci del sintetizzatore, soundfont, clic, rilevamento dell'altezza.
core/       Il dominio in Python puro, solo libreria standard: il sottoinsieme di LilyPond, il
            modello della partitura, la temporizzazione, l'impaginazione, la logica della pratica e le porte.
```

- `core` importa solo la libreria standard.
- `dsp` importa numpy e `core`.
- `adapters` importano la loro libreria di terze parti, `core` e `dsp`; mai Qt.
- `services` importano solo `core`. Ricevono gli adapter come argomenti del costruttore.
- `ui` può importare tutto. Nulla importa `ui` tranne `app.py`, la radice di composizione, `__main__.py`, e `cli.py` con `cli_tools.py`, che disegnano immagini fuori schermo con il painter dell'incisore.
- `mobile.py`, la facciata dell'app Android, e le sue parti `mobile_*.py` importano `core`, `dsp`, `services`, `paths` e `i18n`, `omr_worker` con homr per la scansione con la fotocamera, e latex2mathml per i blocchi LaTeX; mai Qt né `ui`.

Ogni dipendenza esterna (l'orologio, la scheda audio, la porta MIDI, il sintetizzatore, l'incisore per la stampa, i motori di riconoscimento, il codificatore MP3) è un piccolo `Protocol` in `core/ports.py`, con un'implementazione finta nei test. È questo che permette di testare l'intero programma senza hardware.

Tre regole danno forma al codice:

1. **Il testo fa fede.** Una partitura è un file `.ly`. Le modifiche fatte sul rigo sono funzioni pure che restituiscono modifiche al testo (`core/lilypond/note_edits.py`, `editing.py`); il modello della partitura non viene mai modificato per poi essere riscritto nel testo.
2. **Tempo esatto.** Le posizioni e le durate scritte sono `Fraction` di una semibreve. Diventano secondi in virgola mobile solo al confine.
3. **Porte, non hardware.** Una porta si aggiunge insieme al suo primo utilizzatore.

Le decisioni alla base sono nei [registri delle decisioni](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): lo stack (ADR 1), i livelli (ADR 2), il testo come unica fonte di verità (ADR 3), i due incisori (ADR 4), l'unico orologio (ADR 5), il formato della partitura che resta LilyPond (ADR 6), Android con Chaquopy (ADR 7), la riproduzione generata prima (ADR 8), lettura e modifica (ADR 9), le aggiunte al testo della partitura (ADR 10) e un solo core per ogni piattaforma (ADR 11).

## I moduli del core

| Modulo | Compito |
|---|---|
| `core/pitch.py`, `duration.py` | Altezze con la loro grafia, tonalità, intervalli; durate come frazioni esatte |
| `core/model.py` | Il modello della partitura: eventi, voci, righi, battute, ripetizioni |
| `core/lilypond/` | Analizzatore lessicale, parser, interprete, writer, modifiche al testo, documento |
| `core/editing/` | Gli strumenti del rigo come semplici dati, condivisi dal desktop e da Android: strumenti armati, selezioni, posizionamenti, azioni sulle battute |
| `core/bars.py`, `timing.py` | Taglio del tempo in battute; mappa del tempo, ordine di riproduzione |
| `core/playback.py` | Dalla partitura a note sonore temporizzate |
| `core/metronome.py`, `transport.py`, `looping.py` | Clic e conteggio; riproduzione, spostamento, tempo; ciclo e rampa di tempo |
| `core/engraving/`, `engraved.py` | L'impaginazione dell'incisore dal vivo; il risultato inciso da LilyPond |
| `core/practice/` | Note attese, inseguitori, giudizio, calibrazione, statistiche dei punti deboli, suggerimenti |
| `core/exercises/` | La musica degli esercizi (piani delle frasi, ritmi, melodie) e la correzione del dettato |
| `core/recording.py`, `transcription.py` | Note suonate dal vivo, trasformate in partitura; l'unica voce sentita in una registrazione, messa per iscritto |
| `core/importers/`, `core/exporters/` | MusicXML, MEI, ABC, MIDI e LaTeX in entrata, con le riparazioni di cui ha bisogno una pagina scansionata; MusicXML in uscita |
| `core/carrier.py` | La copia della partitura dentro ogni file esportato |
| `core/latex_page.py` | Un blocco LaTeX come pagina web con MathML, per un telefono senza TeX |
| `core/instruments.py`, `tuning.py` | Estensioni degli strumenti; matematica e corde dell'accordatore |
| `core/library.py` | I metadati dei pezzi della libreria |
| `core/midifile.py` | Uno scrittore minimale di Standard MIDI File |

## Gli altri livelli

| Livello | Esempi |
|---|---|
| `dsp/` | `synth.py` (voci integrate), `sf2.py` e `soundfont.py` (file SoundFont 2), `switching.py`, `offline.py` (generazione in campioni), `flac.py` (esportazione FLAC, solo numpy), `pitch.py` (YIN), `click.py`, `woodblock.py` (il suono del gioco del ritmo) |
| `adapters/` | `audio.py` (scheda audio), `midi.py`, `lilypond.py`, `omr.py` (homr, eseguito da `omr_worker.py` in un processo a sé; i moduli `omr_*.py` accanto al worker in `euterpes/`, un'ottantina, leggono o correggono ciascuno una cosa di una pagina, come le parole, le forcelle o il pedale), `mp3.py` (LAME), `ogg.py` (Ogg Vorbis, tramite soundfile), `sound_files.py` (registrazioni, tramite miniaudio), `updates.py`, `downloads.py` (soundfont e Tectonic, verificati con SHA-256) |
| `services/` | `session.py`, `player.py`, `render_playback.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (i collegamenti; `window_parts.py` ne costruisce le parti, i file `*_controller.py` ne contengono le funzionalità), le pagine, `exercises.py` (le schede degli esercizi), `staff_editor.py` (dai gesti sul rigo alle modifiche al testo), `score_view.py`, `theme.py`, `tutorial.py` |

Lo stato mutabile vive in pochi servizi; il modello in `core` è congelato (dataclass con `slots`).

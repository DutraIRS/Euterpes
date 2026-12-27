# Sviluppo

## Preparazione

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

(Su Linux e macOS: `.venv/bin/python`.) Python 3.12 o successivo. Tutto si installa dentro `.venv`; nulla finisce nel Python di sistema.

Per importare scansioni dai sorgenti, esegui una volta `.venv\Scripts\python tools\fetch_engines.py`: scarica in `engines/homr` i tre modelli con cui homr legge la musica e i tre con cui RapidOCR legge le parole, rifiutando ciascuno se il suo SHA-256 non corrisponde. Gli script di pacchettizzazione lo eseguono prima di compilare.

Su Linux vengono prima due pacchetti di sistema: gli header di ALSA, perché `python-rtmidi` non ha una wheel
per Linux e viene compilato durante l'installazione, e PortAudio per il suono (Debian e Ubuntu:
`sudo apt install libasound2-dev libportaudio2`). `bash packaging/build-linux.sh` costruisce la cartella
dell'app, il `.tar.gz` e il `.deb`; `packaging/make_appimage.sh` trasforma la cartella in un AppImage.

## Avvio

```
.venv\Scripts\python -m euterpes            # l'app
.venv\Scripts\python -m euterpes piece.ly   # apre un file
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test` controlla, senza finestra, che ogni parte si importi e funzioni. La build lo esegue sul programma impacchettato.

## I controlli

Esegui tutti questi prima di ogni commit; la CI esegue lo stesso insieme.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**: test unitari, di proprietà (Hypothesis), golden, di architettura e di contratto, con copertura dei rami (soglia: 85 per cento, e 90 per `euterpes/core`). I test rispecchiano il pacchetto: `tests/core/test_model.py` per `core/model.py`. I costruttori di partiture condivisi sono in `tests/builders.py`; le implementazioni finte delle porte sono in `tests/fakes.py`. I test dell'interfaccia girano fuori schermo.
- **ruff**: controllo statico con regole per le docstring (stile Google) e un limite di complessità di 10 per funzione.
- **mypy**: rigoroso, su `euterpes/core`, `euterpes/services` ed `euterpes/mobile.py`.

La CI controlla anche le dipendenze in cerca di vulnerabilità note (`pip-audit`), e compila l'app Android con i suoi test unitari Kotlin (vedi [Euterpes su Android](android.md#compilazione)).

Marcatori: `-m "not lilypond"` salta i test che richiedono LilyPond; `-m hardware` esegue solo i test che richiedono un dispositivo reale.

`tests/test_architecture.py` fa rispettare i livelli. Eseguilo dopo aver aggiunto qualsiasi import.

### Verifica nella finestra vera, non solo nei test

Una suite verde dimostra poco su ciò che vede una persona: molti test dell'interfaccia controllano numeri, non lo schermo. Una funzionalità conta come funzionante una volta che è stata usata nella finestra vera e guardata.

- **Screenshot leggibili fuori schermo** richiedono sia `QT_QPA_PLATFORM=offscreen` sia `QT_QPA_FONTDIR=C:/Windows/Fonts`; senza il secondo, ogni lettera è un riquadro vuoto.
- **Non toccare mai le tue preferenze:** imposta `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` e `LOCALAPPDATA=<scratch>/local` prima di importare Qt. La suite di test e `tools/screenshots.py` lo fanno già.
- **Usalo come farebbe una persona:** costruisci `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`, mostrala, e usa clic e tasti di `QTest` sui widget veri. Fai avanzare la riproduzione con `clock.advance(dt)` e `window._tick()`. Rileggi il testo della sessione e ciò che è stato chiesto di suonare a `RecordingSynth`, poi salva `window.grab()` e guardalo.
- **Prova i casi limite:** due righi, accordi, pause, legature di valore, gruppi irregolari, la prima e l'ultima nota, le modalità pagina, scorrimento e segui, l'ingrandimento, un altro tema, un pezzo grande della libreria, Annulla e Ripeti.

## Cosa c'è sul disco

Congelati alla 0.9.0, la prima beta: ogni versione successiva legge questi file, e una modifica richiede una migrazione.
`tests/test_formats.py` fallisce quando uno si rompe.

| Cosa | Dove | Versione |
|---|---|---|
| Una partitura | un file `.ly` | quella di LilyPond |
| Un pezzo della libreria | `metadata.json` accanto alla partitura, in una cartella che porta il nome del pezzo | `format`, 1 (un file senza è 1); i campi aggiunti da altri vengono conservati |
| Una prova registrata | `take.json` e `microphone.wav` | `format`, 1 |
| Cronologia della pratica | `practice-progress.json` | `version`, 1; il file di una versione successiva viene lasciato stare, uno illeggibile viene rinominato `.unreadable` |
| Preferenze | QSettings: le chiavi di `euterpes/settings.py` | nessuna chiave rimossa o cambiata di tipo |

Partiture, metadati e cronologia della pratica vengono scritti con `core.files.write_safely`: per intero o
per niente.

## Strumenti

| Strumento | Fa |
|---|---|
| `tools/screenshots.py <cartella>` | Disegna ogni pagina del programma vero, chiara e scura, in file PNG. |
| `tools/build_site.py` (`python -m tools.build_site`) | Genera `docs/` e il sito web in `website/`. |
| `tools/fetch_engines.py` | I modelli di homr e del suo lettore di testo, fissati con SHA-256, in `engines/`. |
| `tools/accuracy/benchmark.py train` (o `test --at COMMIT`) | Legge il banco di prova dell'importazione di musica stampata: un insieme di addestramento e uno di prova (`tools/accuracy/benchmark.json`), ciascuno fatto di scansioni di stampe reali, pezzi sintetici e PDF di Mutopia, gli ultimi due letti sia come scansione sia dai segni del PDF stesso. Ogni pezzo è letto in un processo a sé e conservato appena letto, così un'esecuzione interrotta riprende da dov'era. `--at COMMIT` legge con il programma di un commit, `--compare` affianca due colonne pezzo per pezzo. L'insieme di prova è chiuso: viene letto solo per una versione, con un programma registrato in un commit, e nessuno dei suoi pezzi è nominato. |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | Un pezzo o un tipo di pezzo dell'insieme di addestramento, con ciò che la lettura ha mancato o inventato. |
| `tools/accuracy/accuracy_table.py` | Stampa gli ultimi numeri di ogni colonna, conservati in `ACCURACY-TABLE.csv`: un'esecuzione di `benchmark.py` vi mette ogni colonna che legge. |
| `tools/accuracy/release_record.py VERSION RUN` | Pubblica ciò che una versione legge: `tools/accuracy/releases/VERSION.json` e `ACCURACY.md`. Rifiuta quando un numero è più basso che nella versione precedente. |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | Nuovi pezzi per il banco di prova: musica composta a caso da un seme e incisa da LilyPond, così che il lettore sia provato su pezzi su cui non è mai stato corretto. |
| `tools/i18n.py extract`, `check`, `merge`, `rename` | Raccoglie il testo dell'interfaccia in `messages.json`; segnala le traduzioni mancanti, superate e rotte; aggiunge le traduzioni di un file JSON; conserva le traduzioni di un testo riformulato. |
| `tools/make_icon.py`, `make_smufl_subset.py` | L'icona, e il sottoinsieme del font musicale. |

La documentazione sta in `docs/`; le traduzioni in `docs/locales/<codice>/`. Il sito è generato, e ricostruito da `docs/` ogni volta che `main` cambia (`.github/workflows/pages.yml`); finché la versione su `main` non è pubblicata aspetta, e viene ricostruito alla sua pubblicazione. Non modificare a mano l'HTML generato, e fai il commit della `website/` ricostruita insieme alle modifiche alla documentazione. Limita le affermazioni a ciò che mostrano il codice e i test.

## Costruire i pacchetti Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Esegue i test, costruisce la cartella PyInstaller, lo zip portatile (`dist\Euterpes-Portable.zip`) e il programma di installazione Inno Setup (`dist\Euterpes-Setup.exe`, richiede Inno Setup 6), ed esegue il `--self-test` del programma impacchettato. Include anche `euterpes-cli.exe` accanto a `Euterpes.exe`.

## Provare il programma di installazione

Dopo la build:

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

Lo script non tocca mai il tuo Euterpes. Costruisce un programma di installazione di prova da `dist\Euterpes` con un altro nome (*EuterpesProbe*: con la sua voce di disinstallazione, la sua chiave di impostazioni e la sua cartella dei dati), lo installa in silenzio in una cartella temporanea, esegue il self-test del programma installato con le impostazioni in quella cartella, controlla il collegamento nel menu Start e la voce di disinstallazione, disinstalla, e controlla che non resti nulla tranne ciò che doveva restare. Con `-DeleteData` il programma di disinstallazione elimina una libreria usa e getta, le impostazioni della prova e la sua cartella dei dati. Con `-Interactive` la disinstallazione passa per le finestre del programma di disinstallazione: `packaging\test_data_form.py` risponde a «rimuovere completamente?», controlla che il modulo dei dati si apra con la casella non spuntata, la spunta per `-DeleteData`, preme OK, salva l'immagine del modulo e chiude il messaggio finale. Invia messaggi alle finestre e non muove mai il mouse, anche se le finestre si vedono per un attimo. Alla fine lo script confronta le tue impostazioni vere con una copia presa all'inizio e fallisce se sono cambiate. Il log e l'immagine del modulo restano nella cartella temporanea. `-Soundfont light|standard|best` prova anche il download di un soundfont.

## I moduli, passo per passo

Aggiungere una funzionalità di solito tocca, nell'ordine:

1. `core/`: la logica di dominio, con test unitari e di proprietà.
2. `services/`: il caso d'uso che la compone, con implementazioni finte nei test.
3. `adapters/`: l'hardware o il programma vero, con test di contratto rispetto a quella finta.
4. `ui/`: i widget, testati fuori schermo.
5. `docs/` e `CHANGELOG.md`.

Vedi [Architettura](architecture.md).

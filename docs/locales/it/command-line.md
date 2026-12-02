# Riga di comando

`euterpes-cli` esegue senza finestra le stesse operazioni del programma. È installato accanto a `Euterpes.exe` (e come `euterpes-cli` con `pip install`) ed è pensato per script e operazioni in blocco: controllare una cartella di partiture, convertire molti file MusicXML o generare l'audio di una biblioteca.

```
euterpes-cli check piece.ly
euterpes-cli convert song.musicxml -o song.ly
euterpes-cli convert take.mp3 -o take.musicxml
euterpes-cli export piece.ly -o piece.pdf
euterpes-cli render piece.ly -o piece.mp3
euterpes-cli --json check *.ly
euterpes-cli info piece.ly
euterpes-cli transpose piece.ly --to Bb -o b.ly
euterpes-cli part piece.ly --staff cello -o c.ly
euterpes-cli library list
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## Comandi

- **check** legge ogni partitura ed elenca ciò che non comprende, con riga e colonna. Con `--left-out` elenca anche, come note che non fanno fallire il controllo, le impostazioni e i comandi conservati nel testo ma che la partitura né mostra né riproduce. Il contenuto conservato ma non disegnato non è un problema; un comando ignoto è un avviso, salvo quando un file incluso potrebbe definirlo.
- **convert** importa un altro formato e scrive testo LilyPond in `-o` o sullo standard output. Se `-o` indica un altro formato supportato, la conversione prosegue in quel formato. `--piece N` sceglie un frammento di un file LaTeX che ne contiene più d'uno. Le scansioni richiedono [Audiveris](https://audiveris.github.io/audiveris/); le registrazioni vengono trascritte come una sola voce. Un file esportato da Euterpes restituisce esattamente la partitura grazie alla [copia interna](import-export.md#una-copia-della-partitura-in-ogni-file).
- **export** scrive immagini, MIDI, audio, MusicXML o testo secondo l'estensione di `-o`. Salvo `--no-copy`, il file contiene una copia della partitura. I dati non supportati vengono segnalati sullo standard error (sotto `"loses"` con `--json`). Le immagini usano l'incisore interno; `--engraver lilypond` usa [LilyPond](lilypond.md). Per immagini multipagina vengono creati `nome-1`, `nome-2` e così via.
- **render** scrive WAV a 16 bit oppure MP3 mono a 192 kbit/s e 44,1 kHz. MP3 richiede `lameenc`, incluso nel programma. `--soundfont FILE.sf2` usa il [soundfont](soundfonts.md) indicato (`--preset BANCA:PROGRAMMA`, per impostazione predefinita il primo).
- **info** mostra titolo, compositore, numero di misure, metri, tonalità, indicazioni di tempo, durata, problemi e, per ogni rigo, nome, note estreme ed eventuali note fuori estensione.
- **transpose** trasporta `--to` una tonalità (`D`, `Bb`, `F#m`, `c minor`) oppure di un `--interval`, come `"up M3"`, `"down P5"`, `+m2` o `--interval=-A4`. Le armature cambiano; il resto del testo resta invariato.
- **part** elenca i righi oppure, con `--staff` e numero o nome, salva un rigo come partitura autonoma conservandone legature, testo e intestazione.
- **library** opera sulla [biblioteca](library.md). `list` elenca i brani; `add FILE` aggiunge un `.ly` o qualsiasi formato importabile, con PDF, MIDI e audio; `--folder`, `--title` e `--composer` ne modificano destinazione e metadati; `move` sposta brani o cartelle; `render-audio` rigenera l'audio.

`--version` mostra la versione. `--json` va prima del comando. I comandi restituiscono oggetti come `{"ok": true, "written": "piece.pdf"}`.

## Codici di uscita

| Codice | Significato |
|---|---|
| 0 | Tutto riuscito |
| 1 | Partitura con problemi, file mancante o impossibile da creare |
| 2 | Argomenti non validi |

Nulla viene inviato: la riga di comando legge e scrive solo i file indicati.

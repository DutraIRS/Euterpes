# Riga di comando

`euterpes-cli` fa senza finestra ciò che il programma fa con una. È installato accanto a
`Euterpes.exe` (e come `euterpes-cli` con `pip install`), ed è pensato per script e
lavori in blocco: controllare una cartella di partiture, convertire una pila di file MusicXML o generare
l'audio di una libreria.

```
euterpes-cli check piece.ly                      # problemi; codice di uscita 1 se ce ne sono
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MEI, ABC, MIDI, LaTeX, una scansione o una registrazione
euterpes-cli convert take.mp3 -o take.musicxml   # qualsiasi formato in qualsiasi altro, passando per LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .flac .mp3 .ogg .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # il suono (.wav, .flac, .mp3 o .ogg); aggiungi --soundfont your.sf2 per il tuo
euterpes-cli --json check *.ly                   # risposte in JSON, per gli script
euterpes-cli info piece.ly                       # titoli, metro, tonalità, tempo, durata, ogni rigo
euterpes-cli transpose piece.ly --to Bb -o b.ly  # in una tonalità, o --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # un rigo come partitura a sé; senza --staff li elenca
euterpes-cli library list                        # la libreria, sotto le sue cartelle
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## Comandi

- **check** legge ogni partitura ed elenca ciò che non ha capito, con riga e colonna. Con `--left-out` elenca anche, come note che non fanno fallire il controllo, le impostazioni e i comandi che il testo conserva ma che la partitura né mostra né suona.
  Le cose che il lettore conserva ma non disegna non sono problemi. Un comando che non conosce è un
  avviso, a meno che il file non faccia `\include` di un altro che potrebbe definirlo. La chiamata di uno dei [comandi muti](score-text.md#silent-commands) propri di Euterpes in un file senza il blocco che li definisce è un avviso: LilyPond non potrebbe eseguire quel file.
- **convert** importa un file di un altro tipo e scrive testo LilyPond, in `-o` o sullo standard
  output; quando `-o` indica un altro formato (`.musicxml`, `.mid`, `.pdf`, `.mp3`, qualsiasi cosa
  scriva `export`), la musica prosegue fino a quello. `--piece N` sceglie un frammento di un file LaTeX
  che ne contiene più d'uno, una melodia di una raccolta ABC, un pezzo di un file MEI o una parte di un PDF che ne stampa più d'una. Le scansioni (PDF, PNG, JPG, TIFF, SVG) vengono lette da
  [homr](https://github.com/liebharc/homr), che viene fornito con Euterpes; le registrazioni (WAV, MP3, FLAC,
  Ogg) vengono trascritte come una voce sola. Un file esportato da Euterpes restituisce esattamente la sua partitura
  ([la copia al suo interno](import-export.md#una-copia-della-partitura-in-ogni-file)). Di una scansione vengono indicate le battute da confrontare con la pagina (`doubtful_bars` con `--json`), le pagine da cui non è stata letta musica (`unread_pages`) e ciò che manca a una pagina quando il lettore delle sue parole o di uno dei suoi segni non ha funzionato (`left_out`: la pagina e ciò che manca), qualunque formato indichi `-o`; se indica un formato diverso da LilyPond, viene detto anche ciò che quel formato non può contenere (`loses`).
- **export** scrive un'immagine (`.pdf`, `.png`, `.jpg`, `.svg`), MIDI, audio (`.wav`, `.flac`,
  `.mp3`, `.ogg`), MusicXML (`.musicxml` o `.xml`) o una copia del testo, secondo l'estensione di `-o`. Il file porta una copia
  della partitura a meno che non si indichi `--no-copy`, e ciò che il formato non può contenere di questa partitura viene
  segnalato sullo standard error (sotto `"loses"` con `--json`).
  Un PDF contiene tutte le partiture di un `\book`, una dopo l'altra, sul foglio e con i margini
  fissati dal `\paper` del file; gli altri formati prendono la prima.
  Le immagini sono disegnate dall'incisore del programma; con `--engraver lilypond` un `.pdf`,
  `.png` o `.svg` viene invece inciso da [LilyPond](lilypond.md) (indica `--lilypond PERCORSO` quando
  non è nel PATH). Un'immagine di più pagine viene scritta come `nome-1`, `nome-2` e così via.
- **render** scrive l'esecuzione come file WAV a 16 bit, come file FLAC con gli stessi campioni
  in circa metà dello spazio quando `-o` finisce in `.flac`, come MP3 mono a 192 kbit/s a
  44,1 kHz quando `-o` finisce in `.mp3`, o come Ogg Vorbis quando finisce in `.ogg`. L'MP3 richiede il
  codificatore `lameenc` e l'Ogg il pacchetto `soundfile`, che sono inclusi nel
  programma; se uno manca, il comando lo dice ed esce con 1. `--soundfont FILE.sf2`
  la suona con il tuo [soundfont](soundfonts.md) (`--preset BANCO:PROGRAMMA`, di base il
  primo); un file inutilizzabile viene segnalato e il comando esce con 1.

- **info** dice cosa contiene una partitura: titolo e compositore, numero di battute, le indicazioni
  di tempo, la tonalità, le indicazioni di andamento, la durata in secondi, il numero di problemi nel testo, e per ogni rigo il nome, le note più gravi e più acute e, quando porta il nome di
  uno strumento, quante note escono dall'estensione di quello strumento.
- **transpose** scrive la partitura trasportata `--to` una tonalità (`D`, `Bb`, `F#m`, `c minor`) o di
  un `--interval`: qualità e numero, su o giù, come `"up M3"`, `"down P5"`, `+m2` o
  `--interval=-A4` (P giusta, M maggiore, m minore, A eccedente, d diminuita). Anche le armature
  di chiave si spostano; tutto il resto del testo resta come scritto.
- **part** elenca i righi di una partitura oppure, con `--staff` e il numero o il nome di un rigo,
  scrive quel rigo come partitura a sé: il testo senza gli altri righi, così le sue
  legature, i testi e l'intestazione vengono conservati, come fa *Estrai parte* della scheda Strumenti.
- **library** lavora sulla [libreria](library.md), quella del programma a meno che `--root CARTELLA`
  non ne indichi un'altra. `list` mostra ogni pezzo sotto le sue cartelle; `add FILE` aggiunge un file `.ly`, o
  qualsiasi cosa legga `convert`, con il suo PDF, MIDI e audio, con `--folder` che lo colloca
  (`romantic/chopin`, scritto in kebab-case) e `--title` e `--composer` che sostituiscono ciò che
  dice il file; `move PEZZO-O-CARTELLA DENTRO` sposta un pezzo (con il suo slug) o una cartella, dove `/`
  è la cima; `render-audio` rigenera l'audio di ogni pezzo.

`--version` stampa la versione ed esce. `--json` va prima del comando. Un comando che scrive un file risponde con un oggetto come `{"ok": true, "written": "piece.pdf"}`; `info`, `part` senza `--staff` e `library list` rispondono con ciò che hanno trovato, e `check` con i problemi di ogni file. Un errore è `{"ok": false, "error": "..."}`.

## Codici di uscita

| Codice | Significato |
|---|---|
| 0 | Tutto è andato bene. |
| 1 | Una partitura ha problemi, manca un file, o non è stato possibile creare un file. |
| 2 | Gli argomenti erano sbagliati. |

Nulla viene inviato da nessuna parte: la riga di comando legge e scrive solo i file che indichi.

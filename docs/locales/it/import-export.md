# Importare ed esportare

## Importare

Usa *File ▸ Importa…* (**Ctrl+I**) oppure **Importa**. Il risultato è una **nuova partitura non salvata**, come testo LilyPond. In presenza di modifiche non salvate viene chiesta prima conferma.

| Contenuto | Tipi | Note |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` | Lettura diretta |
| MIDI | `.mid`, `.midi` | Quantizzato in accordi, pause e legature sulle stanghette |
| LilyPond | `.ly`, `.ily` | Testo invariato, UTF-8 |
| LaTeX | `.tex`, `.lytex` | Estrae il LilyPond; chiede quale brano se ce ne sono diversi |
| Scansione o immagine | PDF, PNG, JPG, JPEG, TIF, TIFF, SVG | Tramite [Audiveris](https://audiveris.github.io/audiveris/) |
| Registrazione | WAV, MP3, FLAC, Ogg | Una sola voce; vedi sotto |

Un file esportato da Euterpes si riapre **senza perdita**, in qualsiasi formato, grazie alla copia incorporata.

### Scansioni e Audiveris (sperimentale)

Audiveris, software libero AGPL, legge la musica stampata insieme ai dati linguistici necessari. È incluso; nulla viene caricato. Dal sorgente, `python tools/fetch_engines.py` lo recupera; altrimenti viene usata un'installazione locale.

La finestra mostra l'avanzamento. **Continua in background** la sposta sulla barra inferiore; al termine **Apri** attende una tua scelta e non sostituisce la partitura aperta. Le pagine vengono lette in parallelo. Da PDF con testo si recuperano titolo, sottotitolo, compositore e numero di catalogo.

Il riconoscimento non è perfetto. Ogni misura è vincolata al metro, limitando gli errori alla misura: le eccedenze vengono omesse, le carenze diventano pause. Confronta il risultato con l'immagine, correggi il testo e ascoltalo.

### Registrazioni (sperimentale)

Euterpes rileva altezza, inizio e durata delle note di una voce. Deduce tempo, tonalità e metro da note e accentazioni; distingue attacchi ripetuti da suoni tenuti. Funziona meglio con un solo strumento o cantante: accordi e più strumenti diventano una linea. L'elaborazione resta sul computer; miniaudio decodifica MP3, FLAC e Ogg.

Puoi anche suonare direttamente la notazione: vedi [Registrare in notazione](recording.md).

## Esportare

Premi **Esporta** o *File ▸ Esporta*. I file vengono creati solo dove scegli.

| Voce | Risultato |
|---|---|
| PDF | Partitura incisa dall'incisore interno sulla carta scelta |
| PNG/JPEG/SVG | Immagine equivalente |
| MIDI | Esecuzione Standard MIDI con tempo e metro |
| WAV | Audio a 16 bit |
| MP3 | MP3 mono 192 kbit/s, 44,1 kHz |
| MusicXML | Partitura per altri programmi |
| Copia LilyPond | Testo invariato |

Con LilyPond installato sono disponibili anche esportazioni PDF, PNG, SVG e anteprima tramite [LilyPond](lilypond.md).

### Audio

WAV e MP3 sono renderizzati in background con il sintetizzatore o il [soundfont](soundfonts.md) scelto. MP3 usa LAME tramite `lameenc`.

### MusicXML e MIDI

MusicXML conserva note, legature, accordi, gruppi irregolari, abbellimenti, voci, righi di pianoforte, armature, chiavi, metri, tempo, dinamiche, forcelle, articolazioni, legature espressive, testo, pedali, stanghette, ritornelli, nomi e intestazioni. Non contiene paragrafi `\markup` o immagini.

MIDI conserva note, tempo, metro, tonalità, titolo, strumenti, timbri e testo; non legature espressive, chiavi, gruppi irregolari, abbellimenti o grafie delle note.

### Cosa contiene ogni formato

Prima di scrivere un formato limitato, Euterpes elenca ciò che andrebbe perso. Scegli **Esporta** o **Annulla**; **Non dirmelo più** può essere annullata da *Opzioni ▸ Generali*.

### Una copia della partitura in ogni file

Ogni file esportato incorpora il testo LilyPond dove il formato ammette dati privati: allegato `score.ly` nel PDF, blocco di testo in PNG, commenti in JPEG/MusicXML/SVG, traccia aggiuntiva MIDI, blocco WAV o etichetta MP3. All'importazione la partitura torna esattamente, anche dopo più conversioni.

La copia contiene un'impronta del resto del file. Se un altro programma lo modifica senza aggiornare la copia, Euterpes legge normalmente il file modificato. Il destinatario riceve anche la copia; disattivala in *Opzioni ▸ Generali* o con `--no-copy`.

Le stesse operazioni sono disponibili da [riga di comando](command-line.md).

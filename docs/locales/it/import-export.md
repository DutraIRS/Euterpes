# Importare ed esportare

## Importare

*File ▸ Importa…* (**Ctrl+I**) oppure **Importa** nella barra degli strumenti. Il risultato si apre come **nuova partitura non salvata**, in testo LilyPond. Salvala per conservarla. Se la partitura aperta ha modifiche non salvate, Euterpes chiede prima.

Puoi anche trascinare un file da Esplora file o da un gestore di file sulla finestra: un file LilyPond si apre, e qualsiasi altro file della tabella qui sotto viene importato.

| Cosa importi | Tipi di file | Note |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (compresso) | Letto direttamente. |
| MEI | `.mei`, o `.xml` | I righi, le note, gli accordi, le pause, le alterazioni, le legature di valore, le legature di portamento, i gruppi irregolari, le tonalità, le chiavi, i metri, il tempo, la dinamica, le forcelle, le articolazioni, le parole, i testi, le ripetizioni e i finali. Ogni `mdiv` è un brano a sé. |
| ABC | `.abc` | Ogni melodia di una raccolta: titoli, compositore, metro, durata unitaria, tempo, tonalità e modo, note, ritmo puntato, accordi, legature di valore, legature di portamento, gruppi irregolari, appoggiature, abbellimenti, ripetizioni con finali numerati, testi (`w:`) e voci (`V:`), ciascuna voce su un rigo a sé. Le sigle degli accordi e le sovrapposizioni di voci (`&`) vengono tralasciate. Se il file contiene più melodie, Euterpes chiede *Quale?* |
| MIDI | `.mid`, `.midi` | Trascritto quantizzando su una griglia: accordi, pause, legature di valore attraverso le linee di battuta. |
| LilyPond | `.ly`, `.ily` | Il testo del file, invariato. Deve essere in UTF-8. |
| LaTeX | `.tex`, `.lytex` | Il LilyPond contenuto nel documento. Se ne contiene più brani, Euterpes chiede *Quale?* |
| Un PDF fatto da un programma di musica | `.pdf` | Letto dai suoi stessi segni, in pochi secondi, quando è stato fatto da LilyPond, da Sibelius o da Euterpes. Un PDF che stampa più parti una dopo l'altra, ciascuna sotto il titolo, chiede *Quale?* Gli altri vengono letti come scansioni. |
| Una scansione o un'immagine di musica stampata | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Letta da [homr](https://github.com/liebharc/homr). |
| Una registrazione | `.wav`, `.mp3`, `.flac`, `.ogg` | Una voce trascritta; vedi [Registrazioni](#registrazioni-sperimentale). |

Un file esportato può contenere il testo della partitura per riaprirla: vedi [Una copia della partitura in ogni file](#una-copia-della-partitura-in-ogni-file). Le annotazioni separate non sono incluse in quella copia.

### Scansioni e homr (sperimentale)

La musica stampata viene letta da **homr**, un programma libero (AGPL) che viene fornito con Euterpes insieme ai modelli con cui legge: non c'è nulla da installare, e nulla viene caricato in rete. Legge le note e i segni. Un lettore di testo, fornito anch'esso (RapidOCR, Apache 2.0, con i suoi modelli; anche qui nulla da installare e nulla caricato in rete), legge le parole sopra il primo rigo della prima pagina: il titolo, il compositore, un numero di catalogo, un sottotitolo e l'indicazione di andamento (*Allegretto*). In ogni pagina legge anche le parole scritte sopra, sotto e tra i righi (*dolce*, *cresc.*, *poco rit.*, *a tempo*) e mette ciascuna alla nota da cui comincia. Euterpes trova anche le forcelle, di crescendo e di decrescendo, e mette ciascuna dalla nota da cui comincia alla nota in cui finisce, anche quando prosegue nel rigo successivo. Legge anche il pedale di risonanza: *Ped.* dove si abbassa e l'asterisco dove si rilascia. Legge anche le diteggiature, le cifre poste sopra e sotto le note, e dà ciascuna alla sua nota, sopra o sotto di essa; un numero di battuta o di pagina non viene preso per una diteggiatura. Le frasi stampate sotto la musica, le sue note a piè di pagina, sono messe dopo di essa come testo, e un'istruzione stampata sopra il primo rigo, prima: entrambe sono blocchi `\markup` nel file, fuori dal `\score`, come li stampa LilyPond. Il piè di pagina, la riga del copyright e il numero di lastra, viene tralasciato. Una pagina di un metodo che termina un esercizio e comincia il successivo è letta come due partiture, una dopo l'altra nel file come le stampa un libro, con il numero del nuovo esercizio e la sua istruzione tra di esse come blocchi `\markup`, il numero in grassetto e centrato, l'istruzione giustificata; la seconda partitura porta la tonalità, il tempo e le chiavi in vigore, e la sua prima riga sta dove la pagina la mette. Le righe della pagina sono conservate: ogni riga di musica dopo la prima comincia con un `\break`, e ogni pagina dopo la prima con un `\pageBreak`, così la partitura è disposta com'era la pagina. Anche i tipi di stanghetta sono letti dalla pagina: una doppia stanghetta, una stanghetta finale e le stanghette di un ritornello con i loro punti, ciascuna scritta dove una battuta finisce su di essa; homr legge i ritornelli e perde la maggior parte delle doppie stanghette. Viene letta anche l'impaginazione: il foglio e la dimensione del rigo dalla risoluzione dell'immagine (le pagine di un PDF sono disegnate a 300 dpi; un'immagine tua dichiara la sua risoluzione nel file, oppure non ne ha, e allora si conservano solo le distanze sulla pagina), i margini dai righi, dove sta ogni riga (`line-break-system-details`, con la distanza tra i righi di una riga) e dove stanno le sue stanghette (`\euterpes-bars`, vedi [score-text.md](score-text.md)), così che la partitura convertita sia incisa com'era la pagina. Il testo cantato e i nomi degli strumenti non vengono letti da un'immagine. (Avviando dal codice sorgente, `python tools/fetch_engines.py` scarica i modelli.)

Una finestra mostra a che punto è la lettura. **Continua in secondo piano** la sposta nella barra in basso, dove puoi fermarla, e dove **Apri** ti aspetta quando ha finito: la partitura che hai aperta non viene mai sostituita senza chiedere. Una pagina richiede dai quindici ai trenta secondi circa.

Da un PDF che contiene le sue parole come testo vengono letti anche titolo, sottotitolo, compositore e numero di catalogo, e una linea tratteggiata di *cresc.* o *dim.* letta come segni di tenuto viene rimessa a posto. A una parte intitolata a una chitarra viene data una chiave di violino con un piccolo 8, perché la musica per chitarra suona un'ottava sotto quella scritta.

Quando una pagina è stata letta, Euterpes nomina le battute da confrontare con essa: quelle in cui un rigo ha un momento senza nota né pausa, cosa che una pagina stampata non lascia mai, e quelle che contengono più di quanto dice l'indicazione di tempo. Qualcosa in esse è stato probabilmente letto male; anche una battuta non nominata può contenere un errore.

Lo stesso avviso nella barra in basso nomina le pagine che hanno dato meno di quanto contengono: *Nessuna musica è stata letta a pagina 2 di piece.pdf.* per una pagina tralasciata, e *La pagina 2 di piece.pdf è stata letta solo in parte: alcune delle sue parole o dei suoi segni possono mancare.* per una pagina su cui un lettore delle sue parole o dei suoi segni ha fallito.

Un PDF viene letto una pagina alla volta, e le pagine lette vengono unite: una pagina su cui homr non trova musica, come un frontespizio, viene tralasciata, e le altre vengono tenute. I punti di staccato vengono tenuti, tranne un punto isolato all'una o all'altra estremità di una legatura, che è la punta della legatura letta per errore come un punto; una fermata sotto una nota resta una fermata.

Il riconoscimento non è mai perfetto, meno che mai su pagine orchestrali complete. Ogni battuta è vincolata alla sua indicazione di tempo, così un valore letto male rovina la sua battuta e nessun'altra: ciò che sborda dalla battuta viene tolto e ciò che manca diventa una pausa. Quando la maggior parte delle battute di una sezione somma a un metro diverso da quello letto, si prende quel metro; una pagina stampata senza stanghette conserva intera ogni riga stampata, senza stanghette né indicazioni di tempo. Confronta il risultato con la pagina, correggi nel testo ciò che è sbagliato (vedi [Scrivere musica](writing.md)), e suonalo per sentire gli errori.

### Registrazioni (sperimentale)

Euterpes ascolta la registrazione, come l'accordatore ascolta il microfono, e trascrive l'unica voce che sente: l'altezza di ogni nota, dove inizia e quanto dura. Il tempo si ricava da dove cadono le note, e la tonalità dalle note; le battute sono in 3/4 quando le note lunghe e forti cadono ogni tre movimenti, altrimenti in 4/4, contate dalla prima nota (un brano che inizia in anacrusi richiede di spostare le battute). Una nota ribattuta si distingue da una tenuta per il suo attacco. Funziona meglio con un solo strumento o un solo cantante alla volta; accordi e più strumenti insieme escono come un'unica linea. Vengono trascritti i primi venti minuti. Il lavoro avviene su questo computer, nella stessa finestra di una scansione: mostra quanto è stato ascoltato, **Continua in secondo piano** lo sposta nella barra in basso e **Annulla** lo ferma. MP3, FLAC e Ogg vengono decodificati da miniaudio, che è incluso nel programma (MIT).

### Registrare in notazione

Puoi anche suonare un brano per scriverlo. Vedi [Registrare in notazione](recording.md).

## Esportare

Clicca **Esporta** nella barra degli strumenti, oppure apri *File ▸ Esporta*. Euterpes scrive il file solo dove scegli tu.

| Voce di menu | Ottieni |
|---|---|
| Esporta come PDF | La partitura, incisa dall'incisore di Euterpes, sul foglio fissato dal `\paper` del file, altrimenti sulla carta scelta nelle Opzioni. |
| Esporta come immagine PNG | La stessa cosa, come immagine. |
| Esporta come immagine JPEG | La stessa cosa, come immagine JPEG. |
| Esporta come immagine SVG | La stessa cosa, come disegno scalabile. |
| Esporta come MIDI | L'esecuzione come Standard MIDI File, con le indicazioni di andamento e le indicazioni di tempo della partitura, così un altro programma (o Euterpes, reimportandolo) ritrova il metro e le durate scritte. |
| Esporta come WAV | L'esecuzione come audio a 16 bit. |
| Esporta come FLAC | Gli stessi campioni, compressi senza perdita in circa metà dello spazio, dal codificatore del programma. |
| Esporta come MP3 | L'esecuzione come MP3 mono a 192 kbit/s, 44,1 kHz. |
| Esporta come Ogg Vorbis | L'esecuzione come Ogg Vorbis, un formato aperto e leggero che i lettori liberi leggono, a circa un sesto della dimensione del WAV. |
| Esporta come MusicXML | La partitura per altri programmi di notazione. |
| Salva una copia come LilyPond | Il testo così com'è. |

Quando LilyPond è installato, ci sono anche *Esporta come PDF/PNG/SVG con LilyPond* e un'anteprima di stampa. Vedi [Incisione con LilyPond](lilypond.md).

Di un file con più partiture (`\book`), l'app mostra ed esporta la prima;
[`euterpes-cli export`](command-line.md) le stampa tutte in un PDF.

Le normali esportazioni PDF, PNG, JPEG e SVG includono le annotazioni visibili. Le esportazioni e
l'anteprima di LilyPond no; Euterpes avvisa prima di lasciare fuori le annotazioni. Gli altri formati e la copia
incorporata della partitura non conservano le annotazioni. Conserva il file `.annotations.json` accanto alla partitura per
modificarle di nuovo. Su Android, l'avviso distingue anche le annotazioni visibili da quelle modificabili;
si può disattivare nelle opzioni di esportazione.

### Audio

WAV, FLAC, MP3 e Ogg Vorbis vengono generati in secondo piano, con una nota di avanzamento, usando il sintetizzatore integrato o il [soundfont](playback.md#il-tuo-soundfont) che hai scelto. Il FLAC è scritto dal programma stesso (solo numpy, mono a 16 bit, i campioni esattamente come li contiene il WAV). L'MP3 è codificato da LAME tramite `lameenc`, e l'Ogg Vorbis da libsndfile tramite `soundfile`; entrambi sono inclusi nel programma (LGPL, elencati in `THIRD_PARTY_NOTICES.md`), e se uno manca, la sua voce di menu lo dice.

### MusicXML

L'esportazione contiene note, legature di valore, accordi, gruppi irregolari, appoggiature, voci, righi di pianoforte, tonalità, chiavi, metri, tempo, dinamica, forcelle, articolazioni, legature di portamento, testi, parole sulle note, il pedale di risonanza, linee di battuta, ripetizioni con le loro parentesi di volta, i nomi dei righi e ogni campo dell'intestazione. Le parole messe sotto la musica (paragrafi `\markup`) e le immagini non hanno posto in MusicXML. Rilette da Euterpes, note e segni tornano come scritti: una dinamica o una forcella su una pausa invisibile (`s`, come i pianisti le scrivono tra le note) torna su una pausa invisibile, e le appoggiature mantengono le loro. Le ripetizioni tornano come `\repeat volta` con i loro finali `\alternative`, e suonano come scritte. Da un altro programma, un segno che sta dove non inizia nessuna nota viene messo su una pausa invisibile.

MIDI contiene le note, il tempo, il metro, la tonalità, il titolo, lo strumento e il suono di ogni rigo (`midiInstrument`) e i testi; non legature di portamento, chiavi, gruppi irregolari, appoggiature né come sono scritte le note.

### Cosa contiene ogni formato

Prima di scrivere un formato che non può contenere tutta la tua partitura, Euterpes elenca cosa perderebbe, per questa partitura: le parole sotto la musica per MusicXML, le legature di portamento e le chiavi per MIDI, tutto ciò che è scritto per una registrazione. Premi **Esporta** per proseguire, oppure **Annulla**. Spunta *Non avvisarmi più* per non vedere più l'elenco; *Opzioni ▸ Generale ▸ Di' cosa un formato non può contenere, prima di esportarvi* lo riporta.

### Una copia della partitura in ogni file

Ogni file che Euterpes esporta porta anche il testo LilyPond della tua partitura, dove il formato conserva dati privati e gli altri programmi li ignorano: un allegato chiamato `score.ly` in un PDF (i lettori PDF possono salvarlo), un blocco di testo in PNG, commenti in JPEG, MusicXML e SVG, una traccia in più in MIDI, un blocco in WAV, un commento in FLAC e Ogg Vorbis, e un tag in MP3. Importa un file così e riavrai la tua partitura esattamente, commenti compresi, anche attraverso una catena di formati (un MIDI esportato, aperto, esportato come MP3 e riaperto).

Su Android, le esportazioni PDF non portano il testo incorporato della partitura. La copia incorporata, su entrambe
le piattaforme, non contiene le annotazioni.

La copia porta un'impronta del resto del file. Se un altro programma modifica il file, la copia non corrisponde più ed Euterpes legge il file nel modo normale, così una modifica fatta altrove non viene mai annullata. Chiunque riceva il file da te riceve anche la copia; disattivala in *Opzioni ▸ Generale ▸ Conserva una copia della partitura dentro i file esportati*, oppure con `--no-copy` dalla riga di comando.

### Da script

Le stesse esportazioni, e importazioni, funzionano senza finestra: vedi [Riga di comando](command-line.md).

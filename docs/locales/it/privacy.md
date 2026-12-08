# Privacy

## Cosa lascia il computer

**Nulla, a parte un piccolo controllo degli aggiornamenti e i download che chiedi tu.** Euterpes non ha account, telemetria né pubblicità, e non carica nulla da internet mentre lavori. Queste sono tutte le richieste di rete che può fare:

| Quando | Euterpes contatta | Cosa viene inviato |
|---|---|---|
| Circa 4 secondi dopo l'avvio (si può disattivare) | `https://dutrairs.github.io/Euterpes/version.json` | Una richiesta HTTPS per quel file, con l'intestazione `User-Agent: Euterpes/<versione>`. Nessuna partitura, impostazione o identificativo. Gli errori sono silenziosi. |
| Clicchi un collegamento web, **Dona**, *Aiuto ▸ Documentazione*, oppure **Scarica** dell'avviso di aggiornamento | Il tuo browser apre la pagina | Nulla da Euterpes. |
| Scegli **Segnala su GitHub…** nella finestra d'errore | Il tuo browser apre un nuovo modulo di segnalazione vuoto, con un titolo | Nulla finché non incolli il rapporto e lo invii tu. |
| Durante l'installazione, se hai scelto un soundfont nella pagina Sound del programma di installazione | GitHub, oppure il mirror di MuseScore presso l'OSU Open Source Lab per quello migliore | Un download HTTPS di quel file. Nulla su di te o sul tuo computer. |
| Premi **Scarica** accanto a un soundfont gratuito in *Opzioni ▸ Suono* | Gli indirizzi del programma di installazione per i suoi tre; GitHub o l'Internet Archive per quelli giocosi | Un download HTTPS di quel file, con l'intestazione `User-Agent: Euterpes/<versione>`, conservato solo se il suo checksum SHA-256 è giusto. Nulla su di te o sul tuo computer. |
| Aggiungi un blocco di testo LaTeX, non viene trovato nessun programma LaTeX e accetti di scaricare Tectonic (Windows) | GitHub, per una versione fissa di Tectonic | Un download HTTPS, conservato solo se il suo checksum SHA-256 è giusto. La prima volta che Tectonic compone un blocco, scarica da sé da internet i pacchetti TeX di cui ha bisogno. |

Per fermare il controllo degli aggiornamenti, togli la spunta da *Aiuto ▸ Controlla gli aggiornamenti all'avvio* (o dalla stessa casella nelle Opzioni). Euterpes allora non fa nessuna richiesta di rete di sua iniziativa.

Su Android non c'è il controllo degli aggiornamenti: l'app va su internet solo per scaricare un soundfont che scegli in *Opzioni ▸ Suono*, e i suoi collegamenti web si aprono nel tuo browser.

LilyPond, homr, il suo lettore di testo, un programma LaTeX e il tuo soundfont girano o vengono letti **su questo computer**. Il loro lavoro non viene mai caricato in rete.

## Il microfono

Il microfono si apre solo mentre l'accordatore, la pratica (esercizi compresi) o la registrazione stanno ascoltando. Il suono viene analizzato mentre arriva, per trovarne l'altezza, e **non viene mai inviato**, né scritto nei log. Viene conservato in un solo caso: spunti **Registra questa prova** nella pagina Pratica e suoni con il microfono. La registrazione resta allora in `Documents\Euterpes\Recordings` finché non la elimini, in *Registrazioni…* o a mano. La registrazione in notazione tiene le note che hai suonato solo in memoria; sta a te salvare o scartare la partitura scritta a partire da esse.

Due interruttori nella barra in basso prevalgono su tutto: l'interruttore del **microfono** tiene il microfono chiuso qualunque cosa lo richieda, e quello del **suono** silenzia l'intero programma. Vengono ricordati.

## Dove sono i tuoi dati

| Cosa | Dove |
|---|---|
| Le tue partiture | Dove le salvi. |
| Su Android, una partitura con modifiche non salvate | La memoria privata dell'app, esclusa dai backup, finché non la salvi o la scarti. |
| La libreria: LilyPond, MIDI, PDF, audio e `metadata.json` per ogni pezzo | La cartella che hai scelto, di base *Documents\Euterpes\Library*. |
| Le preferenze e i progressi dell'avventura | Il registro di sistema, in `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| Cosa esercitare dopo | `practice-progress.json` in `%LOCALAPPDATA%\Euterpes`. Solo conteggi, mai le tue note o il nome del pezzo. Al massimo 200 pezzi. **Dimentica la mia cronologia** lo elimina. |
| Log | `%LOCALAPPDATA%\Euterpes\Logs`, ruotati a circa 1 MB, quattro file. Registrano gli errori, non la tua musica. |
| Soundfont scaricati, e copie di quelli aggiunti con *Conserva una copia* | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Tectonic, se lasci che Euterpes lo scarichi | `%LOCALAPPDATA%\Euterpes\Tools` |
| Una copia del testo della partitura | Dentro ogni file che esporti (PDF, immagini, MIDI, MusicXML, audio), così si riapre senza perdere nulla. Anche chi riceve il file da te la riceve, commenti compresi; disattivala in *Opzioni ▸ Generale* ([dettagli](import-export.md#una-copia-della-partitura-in-ogni-file)). |

La finestra d'errore mostra il traceback completo. **Copia il rapporto** lo copia negli appunti con la tua cartella home mostrata come `~`, così il tuo nome utente non viene condiviso.

## Sicurezza dei file di partitura

Un file `.ly` può contenere codice Scheme. Il lettore di Euterpes non lo esegue mai. LilyPond sì, quando incide, con il tuo accesso al computer (LilyPond non ha più una modalità sicura dalla versione 2.23.12), quindi Euterpes chiede prima di incidere una partitura che contiene `\include` o Scheme, e avvia LilyPond con un limite di tempo in una cartella temporanea. Vedi [Incisione con LilyPond](lilypond.md#sicurezza).

## Rimuovere tutto

Tolto il programma, il programma di disinstallazione mostra una casella non spuntata, **Delete the library, the settings, the logs and the caches** (è solo in inglese). Premi *OK* così com'è e se ne va solo il programma; spuntala prima e vengono eliminati anche la cartella della libreria, le impostazioni, i log e i dati locali. Una disinstallazione silenziosa (`/VERYSILENT`) conserva i tuoi dati a meno che tu non aggiunga `/DELETEDATA`. Per eliminare a mano, rimuovi la cartella della libreria, `%LOCALAPPDATA%\Euterpes` e la chiave di registro indicata sopra.

# I tuoi soundfont

Euterpes suona con un piccolo sintetizzatore integrato e non ha bisogno d'altro. Se vuoi un suono più
naturale, scarica uno dei soundfont gratuiti che offrono le Opzioni, oppure porta qualsiasi file SoundFont 2
(`.sf2`) che hai. Il programma non ne include nessuno e ne scarica uno solo quando lo chiedi tu.

## Dal programma di installazione

Il programma di installazione per Windows ha una pagina Sound che propone uno di tre soundfont General MIDI gratuiti,
oppure nessuno. La pagina Sound del programma di installazione è solo in inglese, quindi qui le sue scelte sono indicate come le mostra:

| Scelta | Soundfont | Dimensione | Licenza |
|---|---|---|---|
| None (nessuno) | sintetizzatore integrato | nessun download | |
| Light (leggero) | TimGM6mb | circa 6 MB | GPL 2 |
| Standard (consigliato) | GeneralUser GS 2.0.3 | circa 32 MB | licenza GeneralUser GS |
| Best (migliore) | MuseScore General | circa 216 MB | MIT |

Il file viene scaricato durante l'installazione, con una barra di avanzamento, da un indirizzo
fisso, e controllato con il checksum SHA-256 di una sua versione nota; un file che non
corrisponde viene rifiutato. Viene conservato nella cartella `Soundfonts` dei dati locali di Euterpes, scelto per la
musica e per il tono dell'accordatore (il suo pianoforte a coda), ed elencato in *I tuoi soundfont* nelle Opzioni.
Se il download non riesce o viene annullato, Euterpes viene installato con il suo sintetizzatore integrato.

Un'installazione silenziosa non scarica nulla se non le viene chiesto: `/SOUNDFONT=light`, `standard` o `best`.

## Scaricarne uno dalle Opzioni

Apri le Opzioni e trova Suono. In *Soundfont gratuiti da scaricare* ci sono i tre del programma di installazione
(Leggero, Standard e Migliore; nella tabella qui sopra Light, Standard e Best), ciascuno con dimensione e licenza. Sotto,
in *Solo per divertimento*, ci sono soundfont giocosi che il programma di installazione non propone:

| Soundfont | Dimensione | Licenza | Che cos'è |
|---|---|---|---|
| Chiptune: THV bChipFreak | circa 1 MB | CC BY 4.0, Jayvee Enaguas | stile 8 bit, ogni strumento General MIDI con onde quadre, a dente di sega e rumore (in lavorazione) |
| Toy keyboard: Hi-Fi Toy Keyboard | circa 9 MB | CC0 | un'arpa, fisarmonica, flauto, celesta giocattolo e altro |
| Cartoon: LibreAnimals | circa 1 MB | CC0 | una manciata di suoni da videogiochi a cartoni animati: pianoforte, marimba, arpa subacquea, coro |

Non sono adatti a ogni brano (quello a cartoni animati ha quattro strumenti, e gli altri omettono alcuni strumenti General MIDI, che suonano allora come pianoforte).

- **Scarica** lo scarica, con una barra di avanzamento e **Annulla**, da un indirizzo fisso (per i tre
  del programma di installazione, quello del programma stesso), e lo conserva solo se il suo checksum SHA-256 è giusto. Suona subito la musica
  (il suo pianoforte a coda); il pulsante dice poi *In uso*.
- **Usa** torna a uno scaricato in precedenza, senza scaricare nulla di nuovo. Cambiare non
  elimina mai gli altri.
- **Elimina** lo rimuove dal computer, dopo aver chiesto. Se stava suonando, subentra il sintetizzatore integrato.

I soundfont scaricati sono conservati nella cartella `Soundfonts` dei dati locali di Euterpes, accanto a qualsiasi
copia che hai aggiunto, e sono elencati anche in *I tuoi soundfont*. **Apri la cartella dei soundfont**
mostra quella cartella, per vedere i file o per metterne altri a mano.

## Aggiungerne uno

Qualsiasi file SoundFont 2 che hai è il benvenuto, da dovunque tu l'abbia preso.


Apri le Opzioni e trova Suono.

1. Premi *Aggiungi un soundfont…* e scegli un file `.sf2`. Spunta prima «Conserva una copia nella cartella di questo
   programma» se vuoi che il file venga copiato in `Soundfonts` nella cartella dei dati locali di Euterpes;
   altrimenti resta dov'è e viene letto da lì.
2. I preset del file vengono elencati (nome, banco, programma). Il primo suona subito la
   musica.
3. Scegli «Suono della musica» e «Suono del tono dell'accordatore» dagli elenchi, e premi
   **Applica** o **OK**. Il tono dell'accordatore prende lo stesso preset della musica quando un soundfont viene aggiunto o usato; scegline un altro, o *Tono puro*, dal suo elenco. Un preset con un campione in loop tiene il
   tono quanto vuoi; un campione singolo (una batteria, per esempio) suona una volta.
4. I tuoi soundfont sono elencati in «I tuoi soundfont», ciascuno con **Usa** o **In uso** (quello che suona è in grassetto) ed **Elimina** o **Rimuovi dall'elenco**. **Elimina** rimuove una copia fatta da Euterpes, dopo aver chiesto; **Rimuovi dall'elenco** dimentica un file usato dove si trova, e lascia lì il file. Il tuo file originale non viene mai eliminato. «Sintetizzatore integrato», nello stesso elenco, smette di usare un soundfont e conserva il file.

Aggiungere, **Usa**, **Elimina** e **Rimuovi dall'elenco** hanno effetto subito, senza aspettare
**Applica** e senza riavviare il suono. Se il file non si può leggere (danneggiato,
non è un file SoundFont 2, spostato o eliminato), le Opzioni dicono perché e suona il sintetizzatore integrato.

## Cosa è supportato

Preset e strumenti, intervalli di tasti e di velocity, nota base e accordatura, loop, l'inviluppo
del volume (delay, attack, hold, decay, sustain, release) e l'attenuazione. Filtri, modulatori,
effetti, panoramica e file SoundFont 3 (compressi) non sono supportati. I campioni vengono letti dal
file quando vengono suonati la prima volta, così un file grande costa poca memoria.

## Esportazioni

L'esportazione WAV, FLAC, MP3 e Ogg Vorbis, l'audio di un pezzo aggiunto alla libreria e il `render --soundfont`
della riga di comando usano tutti il preset scelto per la musica (la riga di comando usa solo il
file che indichi). Il clic del metronomo è sempre quello integrato.

## Privacy

Nulla viene inviato da nessuna parte. Il percorso del tuo file è conservato nelle tue preferenze su questo computer.
Un download, dal programma di installazione o dalle Opzioni e solo quando ne scegli uno, scarica soltanto il
file da dove è pubblicato
(GitHub per Light e Standard, la tastiera giocattolo e quello a cartoni animati, il mirror di MuseScore presso l'OSU Open Source Lab per
Best, e l'Internet Archive per quello chiptune).

## Su Android

*Opzioni ▸ Suono* del telefono aggiunge qualsiasi file SoundFont 2 e scarica lo stesso elenco, ciascuno
controllato con il suo SHA-256. La partitura suona con il suono scelto una volta che il telefono l'ha
generata; il tono dell'accordatore resta quello puro. Vedi [Euterpes su Android](android.md).

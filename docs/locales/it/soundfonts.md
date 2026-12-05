# I tuoi soundfont

Euterpes include un piccolo sintetizzatore e non richiede altro. Per un suono più naturale puoi scaricare uno dei tre soundfont gratuiti da Opzioni oppure usare qualsiasi file SoundFont 2 (`.sf2`). Il programma non ne distribuisce uno e scarica soltanto su richiesta.

## Dall'installatore

L'installatore Windows offre:

| Scelta | Soundfont | Dimensione | Licenza |
|---|---|---|---|
| Nessuno | sintetizzatore integrato | nessun download | |
| Leggero | TimGM6mb | circa 6 MB | GPL 2 |
| Standard (consigliato) | GeneralUser GS 2.0.3 | circa 32 MB | licenza GeneralUser GS |
| Migliore | MuseScore General | circa 216 MB | MIT |

Il file arriva da un indirizzo a versione fissa ed è verificato con SHA-256. Viene conservato in `Soundfonts`, usato per musica e tono dell'accordatore e elencato fra quelli installati. Se il download fallisce o viene annullato, resta il sintetizzatore integrato. Un'installazione silenziosa non scarica nulla salvo ` /SOUNDFONT=light`, `standard` o `best`.

## Scaricare da Opzioni

*Opzioni ▸ Audio* mostra le tre opzioni gratuite con dimensione e licenza.

Sotto, in *Solo per divertimento*, ci sono soundfont giocosi che l'installer non offre:

| Soundfont | Dimensione | Licenza | Che cos'è |
|---|---|---|---|
| Chiptune: THV bChipFreak | circa 1 MB | CC BY 4.0, Jayvee Enaguas | stile 8 bit, ogni strumento General MIDI con onde quadre, a dente di sega e rumore (in lavorazione) |
| Toy keyboard: Hi-Fi Toy Keyboard | circa 9 MB | CC0 | un'arpa, fisarmonica, flauto, celesta giocattolo e altro |
| Cartoon: LibreAnimals | circa 1 MB | CC0 | una manciata di suoni da giochi a cartoni: pianoforte, marimba, arpa subacquea, coro |

Non sono adatti a ogni brano (quello a cartoni ha quattro strumenti, e gli altri omettono alcuni strumenti General MIDI, che suonano allora come pianoforte).

- **Scarica** recupera il file con avanzamento e **Annulla**, lo accetta solo con checksum corretto e lo usa subito; il pulsante diventa *In uso*.
- **Usa** richiama uno già scaricato senza nuovo download.
- **Elimina** lo rimuove dopo conferma; se era in uso, torna il sintetizzatore.

I file restano nella cartella `Soundfonts`, raggiungibile con **Apri la cartella dei soundfont**.

## Aggiungerne uno

Qualsiasi file SoundFont 2 è accettato.

1. Premi **Aggiungi soundfont** e scegli `.sf2`; seleziona **Conserva una copia nella cartella del programma** se vuoi copiarlo.
2. Esamina preset, banca e programma; il primo viene riprodotto subito.
3. Scegli suoni per musica e tono dell'accordatore. Campioni ciclici mantengono il tono, quelli singoli suonano una sola volta.
4. Gestisci i tuoi soundfont con **Usa**, **In uso** ed **Elimina**. Un file esterno viene solo tolto dall'elenco; l'originale non è mai eliminato.

Le modifiche sono immediate. Se un file è danneggiato, spostato o eliminato, viene mostrato il motivo e il sintetizzatore interno prende il posto.

## Supporto

Sono supportati preset, strumenti, intervalli di tono e velocità, chiave di base, accordatura, cicli, inviluppo e attenuazione. Non sono supportati filtri, modulatori, effetti, panning e SoundFont 3 compressi. I campioni sono caricati al primo uso.

## Esportazioni

WAV, MP3, anteprima della biblioteca e `render --soundfont` usano il preset scelto. Il clic del metronomo resta quello integrato.

## Privacy

Nulla viene inviato. Il percorso del file resta nelle preferenze locali. I download avvengono solo su richiesta, da GitHub oppure dal mirror MuseScore OSU.

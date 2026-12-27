# Riproduzione e metronomo

![La barra in basso e la pagina del metronomo](../../../website/assets/screenshots/metronome-light.png)

## Riprodurre una partitura

Premi **Spazio** sulla partitura, **Ctrl+Spazio** ovunque, o il pulsante verde Riproduci. Il cursore segue la musica; premi di nuovo per mettere in pausa. Puoi scorrere mentre suona (la rotellina, le barre di scorrimento, il tasto centrale, le frecce di pagina): la vista resta dove l'hai messa, e torna a seguire il cursore quando il cursore torna in vista o dopo quattro secondi senza toccarla. **Ctrl+.** ferma e torna all'inizio.

Per partire da un altro punto, fai clic destro sulla musica e scegli *Riproduci da qui*, oppure, in Lettura, clicca una nota e premi Riproduci. La **striscia sopra la barra in basso** mostra l'intero pezzo e a che punto è, con le battute che si ripetono ombreggiate: appoggiaci il mouse per leggere quale battuta c'è lì, clicca per andare a quella battuta, o trascina per muoverti nel pezzo, anche mentre suona.

Il suono viene da un sintetizzatore integrato, che non è un'orchestra campionata. Per sentire altro, aggiungi [il tuo soundfont](#il-tuo-soundfont).

Dentro Euterpes le posizioni scritte sono frazioni esatte di una semibreve; diventano secondi solo alla scheda audio, così ripetizioni, gruppi irregolari e cambi di tempo restano allineati.

La partitura suona come la legge un musicista: le ripetizioni con i loro finali, e il primo *D.C.* (da capo) o *D.S.* (dal segno) scritto su una nota. Alla fine di quella battuta la musica torna all'inizio o al segno e prosegue senza le sue ripetizioni (ciascuna una volta, con il suo ultimo finale), fermandosi alla fine della battuta segnata *Fine* per *al Fine*, oppure saltando dal primo segno di coda al secondo per *al Coda*. Un *D.S.* senza segno nella partitura viene suonato come scritto.

La barra in basso contiene:

| Controllo | Cosa fa |
|---|---|
| Riproduci, Ferma | Avvia, mette in pausa e ferma. |
| Tempo | La velocità come percentuale del tempo scritto, da 25 a 400. La partitura non cambia. |
| Metronomo | Avvia e ferma il metronomo. La sua freccia apre la pagina Metronomo e imposta il conteggio. La sua icona, un piccolo pendolo, oscilla mentre il metronomo batte. |
| Ciclo | Ripete delle battute: quelle delle note selezionate, oppure quelle scelte con Alt e un trascinamento sulla partitura (o nel pannello Pratica). Sono ombreggiate, e il pulsante le nomina («Battute da 5 a 8»); un clic su di esso termina il ciclo. Vedi [Esercitarsi](practice.md#ciclo). |
| Velocità costante | Spazia le note in base al tempo, così il cursore si muove alla stessa velocità lungo ogni riga del pezzo. La battuta più fitta del pezzo fissa la velocità, così la musica densa si distribuisce su più righe invece di affollarsi; solo una battuta troppo lunga per una riga viene compressa. |
| Microfono | Tiene il microfono chiuso, qualsiasi cosa lo chieda. |
| Suono | Silenzia l'intero programma. |

Le parole che cambiano il tempo vengono suonate: *rit.*, *rall.* e *ritardando* rallentano, *accel.* e *stringendo* accelerano, gradualmente dalla loro nota fino ad *a tempo*, alla successiva indicazione di andamento o parola simile, a una linea di battuta doppia, finale o di ripetizione, oppure alla fine. *poco* rende il cambiamento più piccolo e *molto* più grande. Il metronomo e la pratica lo seguono.

Le note sotto una legatura si sentono unite: ciascuna suona brevemente dentro la successiva, come il legato di un musicista, e l'ultima nota sotto la legatura si stacca a tempo.

**Riproduzione ▸ Solo** suona un solo rigo, per esempio una mano di un brano per pianoforte; **Tutte le parti** riporta gli altri, e lo stesso fa l'apertura di un altro brano. Il suono esportato ha sempre tutti i righi.

Sintassi, articolazioni o dinamiche non supportate potrebbero non suonare come ti aspetti. Fa sempre fede il testo.

## Il metronomo

C'è un solo metronomo, con un solo interruttore: il pulsante **Metronomo** nella barra in basso, e **Avvia** e **Ferma** nella pagina **Metronomo** (**Ctrl+4**, o la freccia del pulsante), sono lo stesso interruttore. Spegnilo in un posto ed è spento ovunque. È spento ogni volta che Euterpes si avvia.

Quando è acceso, batte insieme alla partitura mentre la partitura suona, su ogni movimento con l'accento sul primo di ogni battuta, seguendo il metro, le anacrusi e i cambi di tempo della partitura. Quando la partitura arriva alla fine, continua da solo al tempo della pagina Metronomo. **Ferma** ferma insieme la partitura e il metronomo, e lo stesso fa la fine di una prova di esercitazione.

**La pagina Metronomo** ha un grande pendolo che oscilla, il tempo con il suo nome italiano, **−** (più lento) e **+** (più veloce), i movimenti per battuta e **Tocca** (tocca al tempo che vuoi, e il metronomo lo segue). Puoi anche afferrare l'asta: l'altezza a cui la trascini imposta il tempo (più in alto è più lento, come con il peso di un metronomo meccanico), e lasciandola avvii il metronomo a quel tempo, che oscilla dal lato in cui l'hai lasciata. Un clic sull'asta che oscilla la ferma. I tempi vanno da 30 a 250 al minuto. **Vista** mostra il movimento in un altro modo invece del pendolo: una **barra dei movimenti** (un segno per ogni movimento, che si riempie lungo la battuta), una **sfera oscillante** (raggiunge un'estremità a ogni clic), un **cerchio** (uno spicchio che cresce fino al cerchio intero lungo la battuta, una tacca per ogni movimento) o un **poligono** (una figura con un lato per ogni movimento: una sfera percorre un lato a ogni movimento e urta il successivo al clic, che si illumina; finita la battuta è di nuovo al punto di partenza). Il primo movimento di una battuta si illumina nel colore d'accento. La pagina ricorda la vista.

**Conteggio prima dell'avvio della partitura** (sulla pagina, oppure *Conteggio prima della riproduzione* nella freccia del pulsante della barra in basso) imposta quante battute, fino a quattro, il metronomo batte dopo che premi Riproduci e prima che la musica parta dall'inizio. Di base è *Spento*: la musica parte subito.

Mentre il metronomo batte, in qualunque pagina, il piccolo pendolo sul suo pulsante nella barra in basso oscilla. Puoi disattivare il piccolo pendolo nelle Opzioni.

Il metronomo può anche oscillare **dietro la partitura**, grande e pallido, così vedi il battito senza staccare gli occhi dalle note. Spunta *Mostralo dietro la partitura* nella freccia del pulsante nella barra in basso e regola lì la **dimensione**: si vede finché il menu è aperto, così vedi la dimensione mentre la scegli. Poi compare ogni volta che il metronomo batte, nella vista scelta nella pagina Metronomo. Le due scelte sono anche nelle Opzioni.

## Il tuo soundfont

*Opzioni ▸ Suono* ti permette di aggiungere un file SoundFont 2 (`.sf2`).

1. Scegli **Aggiungi un soundfont…** e seleziona il file.
2. Scegli sotto **Suono della musica** quale strumento suona, e sotto **Suono del tono dell'accordatore** quale lo suona (oppure lasciali su *Sintetizzatore integrato* e *Tono puro*).
3. **Conserva una copia nella cartella di questo programma** copia il file nella cartella dei dati di Euterpes. Altrimenti il file resta dov'è e viene letto da lì.
4. Sotto **I tuoi soundfont**, **Usa** accanto a *Sintetizzatore integrato* torna a quello, e **Usa** accanto a un file aggiunto prima riprende quel file. **Elimina** (per una copia) o **Rimuovi dall'elenco** toglie un file dall'elenco; il tuo file originale non viene toccato.

Un rigo che indica il proprio suono (il `midiInstrument` di LilyPond, che [dare uno strumento a un rigo](composition.md) scrive) suona quel suono General MIDI del tuo soundfont; ogni altro rigo, e un rigo il cui suono manca nel file, suona lo strumento che hai scelto. Il sintetizzatore integrato ha un solo suono per tutto.

I file WAV, FLAC, MP3 e Ogg Vorbis esportati usano il suono scelto. Senza soundfont, tutto funziona con il sintetizzatore integrato. Un file che non si può usare viene rifiutato, con il motivo.

## Esportare il suono

*Esporta come WAV*, *Esporta come FLAC*, *Esporta come MP3* ed *Esporta come Ogg Vorbis* generano l'esecuzione in secondo piano, con la barra in basso che mostra a che punto sono, e scrivono il file solo dove hai scelto. Vedi [Importare ed esportare](import-export.md#audio).

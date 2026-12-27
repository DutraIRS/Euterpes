# Euterpes su Android

Euterpes funziona su tablet e telefoni Android tramite **Chaquopy**, che integra Python in una normale app Android: schermate Kotlin e Jetpack Compose native, disposte come quelle desktop, usano lo stesso nucleo Python attraverso la facciata senza Qt [`euterpes.mobile`](../../../euterpes/mobile.py). Motivazione: [ADR 7](../../adr/007-android-with-chaquopy.md).

## Stato (alfa, prima i tablet, telefoni avviati)

Verificato il 23 novembre 2026 su emulatore tablet da 1280 × 800 dp, in orizzontale, con tema chiaro e scuro:

- **La finestra** come quella del desktop: la barra laterale delle pagine (Dona e Opzioni in fondo), la pagina,
  e la barra in basso (riproduci, ferma, ciclo, solo, tempo da 25 a 400 % a passi di 5, il metronomo, la battuta e il tempo trascorso, il suono).
- **Riprodurre**, come sul desktop: fuori da Modifica, un tocco sulla musica mette il cursore sulla nota
  che si trova lì, e Riproduci parte da essa. *Ciclo* ripete le battute delle note scelte, ombreggiate sulla
  partitura, finché non lo si disattiva; una modifica mantiene le stesse battute. *Solo* fa suonare un rigo da solo,
  oppure tutte le parti.
- **Soundfont**, come sul desktop (*Opzioni ▸ Suono*): aggiungi un qualsiasi file SoundFont 2 dal
  telefono, o scarica Leggero, Standard, Migliore o quelli giocosi dall'elenco del desktop (il
  download è verificato rispetto al file indicato dall'elenco, ed è l'unica volta in cui l'app va su
  internet, solo quando lo chiedi). La musica suona con il suono scelto, ogni rigo con il suo
  strumento quando il soundfont ce l'ha; anche le esportazioni WAV e MP3 lo usano. Il
  sintetizzatore di Android non può caricare un soundfont, quindi il telefono genera prima il suono
  della partitura, con il sintetizzatore del desktop, in un thread tutto suo: il suono integrato
  suona finché quello generato non è pronto (un messaggio mostra a che punto è), poi gli cede il
  posto nello stesso momento della musica. Il suono viene scritto man mano che viene generato,
  perciò una partitura lunga non richiede più memoria di una corta. Gli ultimi tre suoni generati
  vengono conservati, così riprodurre di nuovo la stessa cosa parte subito. Anche i tasti a
  schermo suonano con il suono scelto, nella pagina Pratica, durante la registrazione e mentre si
  scrive una nota: le loro note vengono generate una volta in background quando si sceglie il
  soundfont o il suo suono (mezzo minuto o più) e conservate, e fino ad allora suona il suono
  integrato.
- **Apri con e Condividi:** un file LilyPond, MusicXML, MEI, ABC, MIDI o LaTeX aperto da un gestore
  di file, o condiviso da un'altra app, si apre in Euterpes come nuova partitura. Una registrazione
  (WAV, MP3, FLAC, Ogg, Opus, M4A o AAC), condivisa da un'app di registrazione o scelta con *Importa*
  o *Aggiungi un pezzo…*, viene ascoltata sul telefono come il desktop ne ascolta una, e le note
  udite diventano la partitura: una sola melodia, cantata o suonata su un solo strumento, riesce
  meglio. I decodificatori di Android la trasformano in suono che il nucleo legge, e nulla lascia
  il telefono. Un file che contiene più
  pezzi, come può fare un documento LaTeX, chiede quale prendere, come il desktop; così anche
  *Importa* e *Aggiungi un pezzo…*. Un file LilyPond, aperto da un gestore di file o con
  *Importa*, si apre così com'è, con il suo testo invariato, e *Salva* scrive su di esso, come
  sul desktop, dove Android lascia scrivere Euterpes; altrove (un file condiviso da un'altra app,
  per esempio) *Salva* lo mette nella libreria. Un file fuori dalla libreria conserva il suo
  testo, non le sue annotazioni.
- **Partiture che includono file:** quando un file LilyPond aperto così ne legge altri con
  `\include`, Android permette a Euterpes di leggere solo il file scelto, quindi chiede la cartella
  della partitura, o i file stessi. Ne legge delle copie, conservate nella memoria privata dell'app,
  ricorda la cartella per la volta successiva e non scrive mai nei file inclusi. *Salva* nella
  libreria conserva il testo della partitura, senza di essi.
- **Scrivi:** il nastro (schede Scrivi, Segni, Partitura, Strumenti e Vista; Nuovo, Apri, Salva, Importa,
  Scansiona (quando l'app ha i suoi modelli), Registra ed Esporta alla sua destra), il testo LilyPond colorato come sul desktop con la sua linguetta (toccala per nascondere o mostrare il testo, trascinala di lato per allargarlo o restringerlo; la larghezza resta), e la
  partitura incisa dall'incisore di Euterpes su fogli A4 con margini di 2 cm: avvicina le dita per ingrandire, trascina per
  scorrere, Adatta, girare le pagine, e un cursore che segue la riproduzione. La partitura è chiara qualunque sia il
  tema del programma, come sul desktop. Un telefono non ha la scheda Vista: le sue viste sono nel
  menu ⋮, sotto *Vista*, dentro e fuori da Modifica.
- **Modifica, prima arma poi applica, come sul desktop** ([ADR 9](../../adr/009-read-and-edit.md)): un simbolo
  del nastro si arma e resta premuto, una riga sotto il nastro dice cosa è armato, e ogni tocco
  su una nota lo applica; lo stesso simbolo di nuovo, oppure *Ferma*, lo disarma. Un valore di nota scrive
  dove tocchi il rigo e cambia la durata di una nota che tocchi. Legature, forcelle e
  segni d'ottava richiedono due tocchi, la prima nota e l'ultima, come le ripetizioni per la prima e
  l'ultima nota delle loro battute. La scheda Scrivi comprende Sposta, gli strumenti Battute, valori di nota, pause,
  alterazioni e gli Appunti (con Elimina, che sul desktop è un tasto). Il desktop mette
  valori di nota, pause e alterazioni nella sua scheda Note separata. La scheda Segni
  ha articolazioni, ornamenti, dinamica, parole, ripetizioni e pedale; la scheda Partitura chiavi,
  tonalità (*Un'altra tonalità…* le elenca tutte e trenta) e metri. Una pressione lunga su un simbolo ne dice il nome. Un telefono
  mostra una sezione di una scheda alla volta, indicata in una riga sotto di essa, e Modifica si apre
  sui valori di nota.
- **Mirare con una nota:** con un valore di nota armato, un tocco scrive la nota sulla linea o nello
  spazio più vicino. Se invece tieni il dito sul rigo, la nota mostra dove verrà scritta, con il suo nome
  sopra il dito, e suona a ogni nuova altezza; muovi il dito per mirare (la nota sale e scende a metà
  della velocità del dito) e sollevalo per scriverla. Fuori dal rigo non viene scritto nulla.
- **Parole:** *Testi* o *Accordo* si arma; un tocco su una nota apre una casella sotto di essa, come sul
  desktop, e disarma lo strumento. Per i testi Spazio passa alla nota successiva e un trattino unisce la sillaba alla successiva; Fine o ✓ sulla tastiera scrive e chiude, ‹ e › vanno indietro e avanti (Maiusc+Tab e Tab su una tastiera collegata), ✕ chiude senza scrivere. Un telefono nasconde le sue
  barre mentre la casella è aperta.
- **Testo, emoji e tempo, come li chiede il desktop:** *Testo* chiede le parole sopra una nota,
  con un ☺ accanto alla casella che apre la griglia di simboli ed emoji del desktop (segni
  musicali, frecce, matematica, punteggiatura, lettere accentate, emoji): un tocco ne scrive uno
  dove si trova il cursore. Il ☺ della tavolozza apre la griglia sulle emoji, e quella toccata va
  sopra la nota. *Tempo* chiede una parola, scelta da Grave a Presto o scritta, e le semiminime
  al minuto, entrambe facoltative; scegliere una parola propone la sua velocità abituale.
- **Annotazioni**, nella sezione *Annotazioni* della scheda Scrivi: *Mano libera* con la penna (colore,
  spessore, opacità), *Blocco di testo*, *Blocco LaTeX* e *Sposta annot.* Un telefono non ha TeX, quindi
  disegna da sé un blocco LaTeX, le formule come MathML nella vista web del telefono e le parole
  con i comandi di testo comuni, e lo conserva come un'immagine grande quanto il blocco sul desktop; ciò che non
  sa disegnare è indicato nella finestra del blocco (vedi [Scrivere musica](writing.md#annotazioni)).
- **Scegliere le note:** senza nulla di armato un tocco sceglie una nota. Premi e rilascia per aggiungerne una
  alla selezione; premi, tieni e trascina per tracciare un riquadro (con uno strumento armato, il riquadro lo dà a ogni
  nota al suo interno). Solo Taglia, Copia, Incolla, Elimina e Duplica agiscono su ciò che è scelto, come i
  comandi di selezione del desktop: non armano mai. La sezione *Selezione* della scheda Scrivi, come i
  tasti del desktop, sceglie tutte le note e sposta le note scelte in su o in giù di un grado o di un'ottava.
- **Sposta:** la mano della scheda Scrivi si arma, e un dito appoggiato su una nota la trascina: in su o in giù per
  la sua altezza (nominata mentre si sposta), in orizzontale su un altro movimento della sua voce, oppure sull'altro rigo
  di un pianoforte. Una nota della selezione porta con sé tutta la selezione. Trascinare altrove continua a
  spostare la pagina.
- **Battute:** *Questo rigo* o *Tutti i righi* si arma e sulle linee di battuta compaiono segni ⊕: toccane uno per aggiungere lì una
  battuta, tocca una battuta per sceglierla (viene colorata; tieni premuto per estendere a un'altra), e trascina
  una battuta in orizzontale su un'altra per spostarla. Il menu *Azioni battuta* inserisce, duplica, elimina,
  svuota o sposta le battute scelte.
- Gli strumenti sono quelli del desktop (`euterpes/core/editing/`). Annulla e Ripeti restano in alto
  qualunque sia la scheda, e annullano anche le annotazioni (disegnate, scritte, spostate o rimosse),
  nell'ordine in cui è stata fatta ogni cosa. Anche il pannello del testo è modificabile: la partitura
  segue quando la digitazione si ferma. I suoi errori (su rosso) e avvisi (su ambra) sono segnati come
  li segna il desktop, e il pulsante di avviso della barra in basso, con il loro numero, mostra il
  prossimo: selezionato nel testo e spiegato in una finestra con la sua riga; *Problema successivo*
  passa a quello dopo. Il testo e la partitura seguono l'uno il cursore dell'altra, come sul
  desktop: una nota toccata sulla partitura viene selezionata nel testo, e il cursore posto su
  una nota del testo la sceglie sulla partitura e la porta in vista.
- **Strumenti**, la scheda che ha preso il posto della pagina Composizione, come sul desktop. *Strumenti…*
  apre la finestra del desktop: aggiungi un rigo per uno degli strumenti; scegli un rigo da spostare in su
  o in giù, rinominare, rimuovere o estrarre come parte a sé; e indica chi lo suona, così da controllarne
  l'estensione (una nota fuori estensione, toccata nell'elenco, viene scelta e portata in vista) prima che *Usa
  per questo rigo* gli dia nome, suono, chiave e trasposizione dello strumento. *Titoli* modifica
  dedica, titolo, sottotitolo, compositore e opus in un solo passo di Annulla. *Trasporta* sposta di un
  intervallo in su o in giù, o a una tonalità per la via più vicina, le note scelte o l'intera partitura.
- **Tre modi di mostrare la partitura**, come sul desktop, nella scheda Vista (su un telefono,
  ⋮ ▸ *Vista*): *Pagine* (fogli della carta scelta), *Scorrimento* (un'unica lunga striscia, con
  righe larghe quanto la vista all'ingrandimento che
  hai, reimpaginate quando ingrandisci) e *Segui* (un'unica riga infinita senza titoli, che
  scorre oltre il cursore tenuto fermo a un quinto della larghezza, con chiavi, tonalità e misura tenute ferme a
  sinistra sopra le battute che passano sotto). *Velocità costante*, nella barra in basso, distribuisce
  le note nel tempo così che il cursore proceda a velocità costante, in tutti e tre i modi. La scelta viene
  conservata. In *Pagine*, *Due pagine* mostra i fogli a due a due, come un libro aperto, e *Orizzontale*,
  su un tablet, gira i fogli in orizzontale, come sul desktop. La musica in vista resta in vista quando
  cambia il modo di mostrarla o lo schermo ruota.
- **Modificare o leggere:** *Modifica* (accanto ad Annulla) passa dalla modifica alla lettura della partitura: fuori da
  Modifica, un dito sposta la musica in ogni direzione e la lancia per inerzia, due dita la ingrandiscono, un doppio tocco ingrandisce
  o torna alla larghezza del foglio, e nulla viene scelto o armato. Un telefono mostra le schede del nastro
  solo in Modifica. L'*Indietro* di Android torna di un passo alla volta: da un'altra pagina a Scrivi,
  poi esce dallo strumento armato, dal testo e da Modifica, e solo allora dall'app.
- **Nuovo e Salva**, come sul desktop: Nuovo parte dalla breve melodia del desktop; un pezzo incluso
  si apre come copia, così il suo primo Salva chiede un titolo e lo conserva come pezzo tuo
  in *My Scores* nella libreria (con le sue immagini), e i salvataggi successivi scrivono lì. Un
  asterisco prima del titolo segna le modifiche non salvate, e Nuovo o l'apertura di un pezzo chiedono prima se
  salvarle. Una partitura registrata, scansionata o importata risulta non salvata fin dall'inizio.
- **Il lavoro non salvato resta.** Android può chiudere un'app in secondo piano, o ricrearne la
  finestra, in qualsiasi momento. Nel frattempo una partitura con modifiche non salvate viene
  conservata nella memoria privata dell'app, esclusa dai backup, e torna con il suo testo, le sue
  annotazioni e la destinazione in cui scrive Salva. La cronologia di Annulla, il tempo, il solo
  e il ciclo non vengono ripristinati.
- **Esporta**, l'elenco del desktop, ciascuno chiedendo dove con il selettore di file di Android: PDF sulla carta
  scelta con numeri di pagina e intestazione e piè di pagina correnti, un'unica immagine alta PNG, JPEG o SVG (l'SVG
  porta i glifi musicali come contorni e le immagini al suo interno, così non ha bisogno di font), MIDI, WAV (il
  soundfont scelto, o il suono integrato: il sintetizzatore additivo del desktop, portato in Kotlin in `Rendering.kt`), MP3 (lo stesso suono,
  a 192 kbit/s, tramite LAME: `lameenc`, che l'indice dei pacchetti di Chaquopy ha compilato per Android),
  MusicXML e una copia del testo LilyPond.
- **Registra**, come quello del desktop: suona un brano ed Euterpes lo scrive come nuova partitura, non
  ancora salvata. Scegli con cosa suonare (i tasti a schermo, una tastiera MIDI o il microfono, che sente una
  nota alla volta), il tempo in semiminime al minuto, l'indicazione di tempo, il valore di nota a cui
  arrotondare il ritmo e se il metronomo batte, con fino a quattro battute di conteggio; premi *Avvia*,
  suona dopo il conteggio, poi *Ferma e crea la partitura*. Le note sono scritte come le scrive il desktop,
  dal suo stesso registratore e dalla sua trascrizione (`euterpes/mobile_recording.py`): accordi, le due mani
  su due righi, legature attraverso le linee di battuta, pause e l'armatura di chiave dedotta. Il pianoforte
  della finestra si suona qualunque sia l'input, con due ottave su un telefono. Ogni nota è misurata rispetto
  ai clic così come li ha suonati l'altoparlante, meno il ritardo dell'input che *Calibra* misura nella
  Pratica. Il microfono è analizzato e mai registrato, le note che hai suonato restano solo in
  memoria, e una ripresa si ferma dopo venti minuti.
- **Scansiona**, accanto a Importa (nel menu ⋮ su un telefono): l'app della fotocamera fotografa una
  pagina, e homr ne legge la musica sul telefono, come il desktop legge una scansione, in un minuto o
  pochi (una barra mostra a che punto è, e Annulla interrompe la lettura). La partitura si apre come
  nuova, non ancora salvata. Importa e *Aggiungi un pezzo…* leggono allo stesso modo un'immagine PNG o
  JPEG, e anche una foto condivisa con Euterpes dalla galleria si apre così. Viene letto anche un PDF,
  scelto o condiviso: Android ne disegna le pagine, e homr le legge una dopo l'altra in un'unica
  partitura, quindi dieci pagine richiedono dieci volte tanto; intanto lo schermo resta acceso. Il
  desktop legge un PDF creato da un programma musicale a partire dai segni contenuti nel file, più in
  fretta e con meno errori; il telefono legge ogni PDF come una scansione. Il telefono legge in
  un'immagine ciò che vi legge il desktop, con
  gli stessi lettori (homr e RapidOCR): le note, i segni, il pedale e le parole (titolo, compositore,
  *dolce*, nomi degli accordi). Nulla lascia il telefono: l'immagine è eliminata appena letta, e l'app
  stessa non apre mai la fotocamera, quindi non chiede alcun permesso. I modelli di homr e quelli del
  lettore di testo arrivano con l'app da Google Play, in un pacchetto di risorse; ogni scansione li
  copia nella memoria dell'app (circa 205 MB) e rimuove le copie quando finisce, e anche la loro memoria viene restituita.
- **Libreria**, come quella del desktop: una casella di ricerca (titolo, compositore, numero o cartella), l'albero
  delle cartelle, i dettagli del pezzo scelto con *Apri questo pezzo*, e le sue pagine (fino a dodici, dal suo
  PDF, o incise dal core se non ne ha). Una pressione lunga crea, rinomina, sposta (*Sposta in…*, al
  posto del trascinamento) o rimuove categorie e pezzi; rimuovere un pezzo ne elimina i file, perché
  Android non ha un cestino. *Aggiungi un pezzo…* legge un file LilyPond, MusicXML, MEI, ABC, MIDI o LaTeX,
  una registrazione o (quando l'app ha i suoi modelli) un PDF o un'immagine PNG o JPEG di una
  pagina, e chiede i suoi dettagli. La libreria vive nello spazio dell'app: non se ne può scegliere la cartella. Un telefono
  mostra i dettagli sotto l'albero e le pagine a tutto schermo (*Anteprima*).
- **Pratica**, come quella del desktop: spunta la tua parte; *Aspettami* o *Mantieni il tempo*; ascolta anche la tua
  parte, fai suonare le note che suoni, qualsiasi ottava; ripeti in ciclo le battute, partendo più lento e accelerando; Avvia,
  Ferma e Riavvia (Riproduci della barra fa lo stesso); le note giudicate colorate sulla partitura, quelle
  attese nel colore d'accento; il risultato, l'ultima nota e *Cosa esercitare dopo*, conservati sul
  dispositivo. Si suona sul pianoforte a schermo, con tutti gli 88 tasti da A0 a C8 (cinque ottave
  visibili su un tablet, due su un telefono, con frecce per spostarsi), con il tempo della barra in basso e il conteggio del Metronomo. Il servizio
  di pratica del desktop la giudica (`euterpes/services/app_practice.py`) su un riproduttore silenzioso; l'app suona le parti
  da sentire da un file MIDI tenuto al passo con esso. L'input sono i tasti a schermo, una tastiera MIDI
  (USB o Bluetooth, tramite il servizio MIDI di Android) o il microfono, una voce; e
  *Calibra* misura il ritardo dell'input toccando a tempo con i clic. *Sulla partitura* mostra le
  note suonate come un'ombra, fa vibrare la nota al cursore e disegna le durate delle note come barre; le Opzioni
  contengono gli effetti di una nota colpita (tremolio, alone, bagliore, scintille, stelle, cuori, fuochi d'artificio), la loro
  palette, e l'aspetto del cursore (barra, punto, punto rimbalzante, emoji), come sul desktop. *Registra questa
  prova* conserva la prova sul dispositivo, con il suono del microfono quando è quello l'input;
  *Registrazioni…* la riproduce sulla partitura, ne elenca gli errori, rinomina, elimina ed esporta il suo
  suono come WAV o MP3. Non c'è l'esportazione video.
- **Ritmo** e **Lettura a prima vista**, schede in cima alla pagina Pratica, come i giochi del desktop:
  qualche battuta mai vista, a un livello (da 1 a 6), con il numero di battute, il tempo, la chiave per
  la lettura a prima vista e *Clic su ogni movimento*; *Ascolta* le suona dopo una battuta di clic,
  *Nuovo ritmo* o *Nuove battute* ne crea altre, e *Avvia* suona una battuta di clic, poi giudica ogni
  nota man mano che arriva. Il ritmo si batte sul riquadro *Tocca* (o su un tasto qualsiasi dell'input:
  l'altezza non conta mai), tenendo ogni nota per tutta la sua durata; nella lettura a prima vista le
  battute si suonano una volta sola, a tempo e all'altezza scritta, sul pianoforte a schermo o
  sull'input. Seguono il risultato, il conteggio di ogni tipo e i colori sul rigo. Le battute sono un
  documento a parte: il pezzo aperto non viene mai toccato, e le prove di un gioco non vengono né
  ricordate per *Cosa esercitare dopo* né registrate. I testi dei giochi sono quelli del desktop, nelle
  sue traduzioni.
- **Dettato**, la terza scheda, come quello del desktop: una breve melodia mai sentita, a un livello
  (da 1 a 6), con il numero di battute, la chiave e *Dai la prima nota*. *Riproduci* la suona dopo
  una battuta di conteggio, tutte le volte che vuoi, e *Nuova melodia* ne crea un'altra. La risposta
  si scrive su un rigo vuoto, proprio della scheda, con gli strumenti del dettato del desktop
  (valori di nota, il punto e la legatura di valore, pause, alterazioni, articolazioni e dinamica),
  scelti e toccati sul rigo come nella pagina Scrivi; le note scelte salgono o scendono di un grado
  o di un'ottava, o diventano pause con *Elimina*. Scrivere una nota non produce alcun suono.
  Annulla, Ripeti e *Cancella* agiscono solo sulla risposta. *Verifica* la valuta nelle sei parti
  del desktop, con la somma su 100 (toccare una parte dice cosa giudica), e mostra la melodia sotto
  la risposta, con le note in verde dove la risposta le ha all'altezza e nel momento giusti e in
  rosso dove no; poi *Riproduci la tua* suona la risposta. Un telefono tiene gli strumenti in
  sezioni sotto la risposta, e il livello, le battute, la chiave e la prima nota in *Opzioni*; un
  tablet li mette in barre sopra. Il pezzo aperto non viene mai toccato.
- **Strumenti:** l'Accordatore e il Metronomo in una sola pagina della barra laterale. Scorri a sinistra dall'Accordatore
  per raggiungere il Metronomo, a destra per tornare, oppure tocca i loro nomi nel titolo, che segna quello
  mostrato. L'asta del pendolo e la ruota dell'accordatore accettano i trascinamenti che iniziano su di esse.
- **Metronomo**, come sul desktop: trascina l'asta del pendolo per impostare il tempo (in silenzio mentre la tieni,
  batte da dove la lasci), toccala per fermarlo; da 30 a 250 al minuto, movimenti per battuta, accento,
  tempo battuto con Tocca, e un conteggio fino a quattro battute prima della partitura. È l'unico metronomo della
  barra in basso: mentre la partitura suona batte con i movimenti della partitura (wood block scritti nel
  file MIDI che viene suonato), altrimenti batte da solo.
- **Accordatore**, come sul desktop: la ruota delle note, girata trascinandola, toccando accanto alla finestrella
  o con i pulsanti di passo, con l'ago dei cent all'interno e *Ascolta* al centro; *Imposta come nota obiettivo*;
  A4 da 400 a 480 Hz; il tono di riferimento, tenuto o pizzicato, per le corde di ogni strumento o per qualsiasi
  nota; e il grafico e il riepilogo della sessione. Il rilevatore YIN (`euterpes/dsp/pitch.py`, portato in `Listening.kt`) ascolta da 40 a 4300 Hz; il nucleo conserva la sessione. Lasciare l'accordatore interrompe l'ascolto e il tono. Android chiede il microfono al primo uso e nulla di quanto ascoltato viene conservato.
- **La disattivazione globale del microfono** nella barra in basso, come sul desktop: disattivato, nulla ascolta.
- **Opzioni**, nelle pagine del desktop. *Generale*: nomi delle note (lettere, lettere tedesche o solfeggio), partire
  dall'ultimo pezzo (attivo se non lo disattivi), la copia della partitura conservata nei file
  esportati (non in un PDF) e l'avviso di ciò che un formato non può contenere, Dona, e il menu Aiuto
  del desktop (*Documentazione*, *Segnala un problema…*, entrambi nel browser). *Aspetto*: i
  temi, i colori d'accento, del testo e di selezione scelti da te, il tema della partitura, la
  dimensione e gli a capo dell'editor di testo. *Vista della partitura*:
  carta, orientamento, margini, dimensione della partitura stampata e spaziatura (i fogli di un tablet e il PDF; un telefono dispone la
  musica alla sua larghezza), e note colorate per leggerle. *Pratica*: la modalità della prova, l'input
  e gli interruttori, il ciclo lento, il ritardo dell'input, effetti e cursore. *Suono*: silenzio, la
  disattivazione del microfono, il conteggio, la frequenza dell'A4, i soundfont e il ritardo dell'immagine sul suono (da 0 a
  500 ms, regolato a orecchio con il metronomo che batte). La lingua, la cartella della libreria, il controllo degli
  aggiornamenti, il programma LaTeX, la scelta del microfono e la pagina Accessibilità del desktop qui non ci sono.
- **Dimensione della partitura stampata** è una percentuale della dimensione del rigo fissata dal file (`set-global-staff-size`), altrimenti di quella fisica automatica, separata dallo zoom dello schermo. Un valore maggiore può richiedere più pagine PDF; un sistema troppo alto per un foglio viene ridotto per entrare. Sul telefono il foglio sullo schermo è più stretto della carta scelta per il PDF.
- **La carta del file** prevale: il foglio e i margini del suo `\paper` sostituiscono quelli delle Opzioni, sui fogli di un tablet e nel PDF.
- I nomi degli strumenti seguono il file, come li stampa LilyPond: l'`instrumentName` di un rigo prima
  della prima riga, il suo `shortInstrumentName` prima delle successive e nulla se non ne ha.
  **Ripeti i nomi completi degli strumenti se manca il nome breve**, disattivato all'inizio, mette il nome
  completo prima di ogni riga di un rigo senza nome breve.
- **Decorazioni di pagina**, in *Opzioni ▸ Vista della partitura* e nella scheda Partitura della pagina Scrivi, valgono per la vista a pagine e l'esportazione PDF: posizione del numero di pagina o nessuno, se numerare la prima pagina e il primo numero. I modelli di intestazione e piè di pagina accettano `{title}`, `{composer}`, `{page}` e `{pages}`; l'intestazione inizia dalla seconda pagina.
- **Viaggio di Orfeo**, l'avventura del desktop, proposta una volta al primo avvio e conservata in
  *Opzioni ▸ Generale* (riprendi, ricomincia). La storia, l'ordine dei suoi undici capitoli e ciò che
  risolve ciascuno appartengono al core (`euterpes/core/quest.py`), condiviso con il desktop; l'app formula
  ogni compito per il tocco, evidenzia il controllo da usare e osserva quando il compito è fatto. La scheda
  di un telefono si riduce al suo compito appena vai oltre.
- **Viste del movimento**, come sul desktop: oltre al pendolo, una barra dei movimenti, una sfera
  oscillante, un cerchio e un poligono (Metronomo, *Vista*); un tocco su di esse avvia e ferma il metronomo.
- **Il metronomo dietro la partitura**, come sul desktop: *Mostralo dietro la partitura* nella pagina Metronomo, con la sua dimensione. Appare pallido dietro le note, nella vista scelta lì, mentre il metronomo batte. La carta, il metronomo e le note sono tre livelli, così un fotogramma della sua oscillazione non ridisegna nessuno degli altri due.
- **L'icona** è adattiva, ricavata dal disegno del desktop (`tools/lyre.svg`) da
  `tools/make_icon.py`: il launcher la ritaglia nella sua forma, e le icone a tema colorano la lira.
- **Telefoni** (un'unica app, che prende la disposizione da telefono su uno schermo più stretto di
  600 dp o più basso di 480 dp, e cambia subito quando un tablet ruota o un telefono si apre):
  Scrivi, Pratica, Strumenti, Libreria e Opzioni (≡) in basso, con scorciatoie per l'Accordatore
  e il Metronomo nella barra dei controlli; una sottile barra in alto con il nome della pagina (il titolo della partitura
  su Scrivi, con Modifica, Annulla, Ripeti, il testo e i comandi dei file; su Strumenti i due nomi per
  passare dall'uno all'altro);
  le schede del nastro in fondo a Scrivi, ciascuna che apre una riga delle sue sezioni (Segni:
  Articolazioni, Ornamenti, Dinamica e così via) e sopra di essa i simboli di quella scelta,
  con la partitura ancora in vista per toccarne le note; il testo al posto della partitura; e la partitura
  incisa su carta larga 100 mm, così il rigo mantiene una dimensione leggibile e la musica si ridispone
  sullo schermo. Riproduci, ferma, il punto in cui è la musica, l'Accordatore, il Metronomo, il tempo (il suo menu contiene
  l'interruttore del metronomo), il microfono e il suono restano in vista. La Libreria mette i dettagli
  sotto l'albero; i controlli del Metronomo vanno a capo, e le schede dell'Accordatore scorrono.
- **Un telefono di lato** ha le pagine lungo il lato sinistro, il titolo e i controlli di riproduzione
  in un'unica barra, e gli strumenti accanto alla musica anziché sotto: il nastro in Modifica, le scelte
  della Pratica e dei suoi giochi, i controlli del Metronomo accanto alla sua immagine, il tono e il
  grafico dell'Accordatore accanto alla sua ruota, i dettagli di un pezzo accanto all'albero della
  libreria. La partitura è impaginata per lo schermo largo.

Non ancora su Android: nella Pratica, scegliere le battute del ciclo sulla partitura ed esportare
una registrazione come video; le esportazioni FLAC e Ogg Vorbis; e il tono dell'accordatore in un
soundfont (è quello puro). L'ombra di una nota, che il desktop mostra al passaggio del mouse, qui
compare mentre si tiene un dito sul rigo.

## Compilazione

Il progetto Gradle è in `android/`.

- Installa l'SDK Android (API 36 e build-tools 36.0.0), l'NDK 30.0.16248370, JDK 17 o
  successivo, Python 3.13, Bash e GNU make. Prima costruisci i wheel LAME locali dalla radice del
  repository (sostituisci il percorso dell'NDK):
  `python android/build_lame_wheels.py --ndk "$ANDROID_HOME/ndk/30.0.16248370"`.
  Su Windows usa Git Bash e GNU make, e passa i percorsi dei loro eseguibili con `--bash`, `--shell`
  e `--make` se non sono nel PATH. Il percorso della shell deve avere un percorso breve senza spazi.
  Poi apri `android/` in Android Studio o esegui lì `gradlew assembleDebug`.
- La versione dell'app è quella del programma, letta da `euterpes/__init__.py`.
- Chaquopy installa `lameenc` e la libreria LAME ricostruita solo da `android/build/lame-wheels`;
  non può ripiegare in silenzio sulla vecchia libreria allineata a 4 KB dell'indice dei pacchetti. Il
  costruttore dei wheel verifica gli hash fissati del sorgente e dei wheel a monte, usa l'NDK per collegare LAME con
  l'allineamento a 16 KB e rimuove il vecchio eseguibile da riga di comando inutilizzato. Questi wheel sono privati
  di questa app: la libreria ricostruita punta all'API 26 anche se l'etichetta del wheel ereditata dice API 21;
  la build di Gradle impone l'API 26 o superiore. Il costruttore ha bisogno della rete per i suoi input fissati.
  Chaquopy ha bisogno di Python 3.13 sul computer, come nell'app. Se il `python` predefinito è
  un altro, imposta `euterpes.buildPython=<percorso di un python>` in `android/local.properties`.
- I wheel della scansione con la fotocamera (numpy e Pillow, con le librerie che collegano) vengono
  dall'indice dei pacchetti di Chaquopy, fissati per hash e verificati per l'allineamento a 16 KB:
  `python android/fetch_wheels.py`, una volta, prima della prima build.
- I sei modelli di homr e i tre del lettore di testo sono in un pacchetto di risorse installato con l'app
  (`android/models`), che Google Play installa con l'app: `python tools/fetch_engines.py` li mette in
  `engines/homr`, e la build li collega nel pacchetto (collegamenti fisici, o copie dove
  il disco non ne consente). Un APK non porta pacchetti di risorse, quindi un APK di `assembleDebug`
  ha invece i modelli tra le proprie risorse, e Scansiona funziona su qualsiasi dispositivo o emulatore
  in cui è installato.
- Altre impostazioni di `android/local.properties`: `euterpes.buildRoot=<folder>` compila ogni modulo
  lì (`<folder>/app`) invece che nel repository, per un disco con più spazio;
  `euterpes.x86=true` aggiunge x86_64 per l'emulatore, e `euterpes.x86=only` compila solo x86_64,
  un APK per emulatore di metà dimensione. Nessuna release contiene x86_64.
- Il sorgente della libreria di LAME 3.100 è LGPL versione 2 o successiva; il wheel `lameenc` 1.7.0 dichiara
  la LGPL versione 3. I loro file di licenza restano nei requisiti impacchettati. Il costruttore usa
  l'[archivio sorgente di LAME](https://downloads.sourceforge.net/project/lame/lame/3.100/lame-3.100.tar.gz)
  non modificato e il [wheel del codificatore di Chaquopy](https://chaquo.com/pypi-13.1/lameenc/), basato su
  [lameenc 1.7.0](https://github.com/chrisstaite/lameenc/tree/v1.7.0) con la
  [patch di build di Chaquopy](https://github.com/chaquo/chaquopy/blob/0438424bfc4cb582e4b214bbabfcd4bdf1152bb5/server/pypi/packages/lameenc/patches/chaquopy.patch).
  Il wheel del binding include il testo della LGPLv3 ma non quello della GPLv3 che essa incorpora.
  Chi distribuisce deve valutare i testi GPL/LGPL applicabili e i requisiti su sorgente, avvisi, sostituzione e
  installazione; conservare i soli file di licenza del wheel non basta a dimostrare la
  conformità.
- Il sorgente, gli hash dei wheel in ingresso, la revisione dell'NDK e i flag di build sono fissati. Le date
  nell'archivio del wheel ricostruito sono fisse; byte identici su host o toolchain diversi non sono
  garantiti.
- Dopo la build, esegui `python android/verify_16k.py android/app/build/outputs/apk/debug/app-debug.apk`
  (sotto la radice di build, se ne è impostata una) e lo stesso comando con `android/app/build/outputs/bundle/release/app-release.aab` dopo
  `bundleRelease`. Questi controllano i segmenti di caricamento ELF, compresi gli archivi annidati di Chaquopy, non
  l'allineamento ZIP. Controlla l'APK a parte con `zipalign -c -P 16 4 <apk>` dell'SDK. Un bundle di release
  richiede anche la firma, il controllo di allineamento degli APK generati da Play e una prova su un dispositivo
  o emulatore Android con pagine da 16 KB prima della pubblicazione.
- La build copia nell'app il pacchetto `euterpes` del repository, senza `ui/`, gli adapter del desktop
  e la riga di comando, e il font Bravura e l'icona come risorse Android.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` la mette su un dispositivo o
  un emulatore. Per provare una disposizione da tablet su un emulatore di telefono: `adb shell wm size 2560x1600` e
  `adb shell wm density 320` (annulla con `wm size reset` e `wm density reset`, che riporta
  la disposizione del telefono mentre l'app è in esecuzione).
- Le build di debug includono un autocontrollo (`app/src/debug`), che non viene mai distribuito in una release. Gira su
  file messi nella cartella dell'app con
  `adb exec-in run-as io.github.dutrairs.euterpes sh -c 'cat > files/NAME' < FILE`, e si avvia con
  `adb shell am start -n io.github.dutrairs.euterpes/.SelfCheckActivity`; il rapporto è in
  `adb logcat -s EuterpesCheck` e in `files/selfcheck.txt`.
  - `cv2_cases.json`, creato con `python android/make_cv2_cases.py cv2_cases.json`: le chiamate OpenCV
    che fa homr, rieseguite con il `cv2` dell'app (`app/src/main/python/cv2`) e confrontate
    con l'OpenCV del desktop.
  - `scan.png` con i sei modelli in `files/models/` (o la copia fatta dalla prima scansione
    dell'app): la pagina letta come l'app legge una fotografia; il risultato è scritto in
    `files/scan-read.json`, e il rapporto dà la memoria dell'app prima e dopo la pagina
    ed eventuali sessioni di modello ancora caricate.
  - `bench/<piece>/page<n>.png`, le pagine di un pezzo dell'insieme di prova dell'accuratezza, con i
    modelli: le pagine di ogni cartella lette in una sola esecuzione; il suo `read.musicxml` resta accanto a esse, da
    valutare sul computer con `tools/accuracy`, e il rapporto dà il tempo e la memoria
    prima, al massimo e dopo. Dai a ogni pagina una cartella propria: l'app legge una pagina alla
    volta, e due pagine in una sola esecuzione hanno superato un emulatore da 2.5 GB.

## Posizione del codice

| Parte | Posizione |
|---|---|
| La facciata che Kotlin chiama (libreria, incisione, MIDI, metronomo, accordatore) | `euterpes/mobile.py` |
| L'impaginazione condivisa con la vista a pagine del desktop | `euterpes/core/engraving/pages.py` |
| I percorsi Android (`IS_ANDROID`, la cartella privata dell'app) | `euterpes/paths.py` |
| La finestra: barra laterale, barra in basso, Opzioni; quale disposizione | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| La finestra di un telefono: barra in alto, pagine in basso, controlli | `Phone.kt` |
| Pagine | `WritePage.kt`, `LibraryPage.kt`, `ToolsPage.kt` |
| Le finestre della partitura: Strumenti, Titoli, Trasponi | `ScoreDialogs.kt` |
| Libreria | `LibraryDialogs.kt`, `LibraryPreview.kt` |
| Pratica | `PracticePage.kt`, `Practice.kt`, `Piano.kt`, `MidiKeys.kt`; `euterpes/services/app_practice.py` |
| Ritmo e Lettura a prima vista | `GamesPage.kt`, `Games.kt`; `euterpes/mobile_games.py`, `euterpes/core/exercises/` |
| Dettato | `DictationPage.kt`, `Dictation.kt`; `euterpes/mobile_games.py`, `euterpes/core/exercises/` |
| Registra | `Recorder.kt`, `RecordDialog.kt`; `euterpes/mobile_recording.py` |
| Scansione: i modelli, la finestra d'attesa; homr nel processo dell'app; il suo `cv2` e `onnxruntime` | `Scan.kt`; `euterpes/mobile_scan.py`; `android/app/src/main/python/`; il pacchetto dei modelli in `android/models/` |
| Strumenti | `MetronomePage.kt`, `BeatViews.kt`; `TunerPage.kt`, `TunerDial.kt`, `TunerChart.kt` |
| Il disegno della partitura e il cursore | `ScoreView.kt`, `Engraving.kt` |
| Lo stato e le chiamate a Python | `AppState.kt`, `Python.kt` |
| Suono: riproduzione, clic, il tono | `Player.kt`, `Sound.kt` |
| Soundfont: i file, i download, il suono generato | `SoundFonts.kt`, `euterpes/mobile_sound.py` |
| Ascolto: il microfono e il rilevatore d'altezza YIN | `Listening.kt` (test in `app/src/test/`) |
| Esportazione: disegno di PDF e PNG, contorni dei glifi per l'SVG; generazione del WAV | `Exports.kt`, `Rendering.kt` |
| Lo scrittore SVG (core condiviso) | `euterpes/core/engraving/svg.py` |
| L'avventura: storia e regole; le sue parole per il tocco; la sua scheda | `euterpes/core/quest.py`; `mobile.py`; `Quest.kt`, `QuestCard.kt` |
| Colori e widget copiati dal desktop | `Theme.kt`, `Widgets.kt` |
| Test della facciata | `tests/test_mobile*.py` |

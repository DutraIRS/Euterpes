# Opzioni

**Opzioni** (l'ingranaggio in fondo alla barra laterale, *Aiuto ▸ Opzioni…* o **Ctrl+,**) contiene tutte le preferenze di Euterpes. Come nelle finestre delle impostazioni di Windows, una modifica aspetta finché non premi **Applica** (grigio finché non è cambiato qualcosa) o **OK**, che applica e chiude; **Annulla**, Esc o il pulsante di chiusura della finestra dimenticano ciò che non è stato applicato. Così, cambiare un numero passo per passo, come la dimensione della partitura stampata, reimpagina una partitura grande una volta sola. I pulsanti che agiscono subito sui file, come aggiungere, scaricare o eliminare un soundfont o scegliere la cartella della libreria, hanno comunque effetto immediato. Le scelte che trovi anche altrove, come gli interruttori della pratica nel pannello di esercitazione o la modalità pagina nella scheda Vista, sono la stessa impostazione: cambiala in un posto e l'altro segue.

## Generale

- **Lingua** dell'interfaccia. Si applica dal prossimo avvio.
- **Nomi delle note**: **Lettere** (C D E F G A B), **Lettere tedesche** (C D E F G A H, con B per B♭) o **Solfeggio** (Do Re Mi Fa Sol La Si, con Do sempre uguale a C). Cambia i nomi che il programma mostra, come la nota che trascini, le tonalità nella finestra Trasporta, l'accordatore (compreso il suo A4) e gli elenchi delle note fuori estensione. Il testo della partitura conserva i nomi delle note di LilyPond.
- **Libreria**: dove sono conservati i tuoi pezzi. **Cambia…** la sposta in un'altra cartella (vedi [La libreria](library.md)).
- **Parti dal pezzo aperto l'ultima volta**, disattivato all'inizio; altrimenti il programma si apre sull'*Epitaffio di Seikilos*.
- **Controlla gli aggiornamenti all'avvio**: l'unica richiesta che Euterpes fa di sua iniziativa (vedi [Privacy](privacy.md)).
- **Conserva una copia della partitura dentro i file esportati**, attivo all'inizio: un file PDF, immagine, MIDI, MusicXML o audio si riapre poi qui senza perdere nulla ([Importare ed esportare](import-export.md#una-copia-della-partitura-in-ogni-file)). Anche chiunque riceva il file da te riceve la copia.
- **Di' cosa un formato non può contenere, prima di esportarvi**, attivo all'inizio ([Cosa contiene ogni formato](import-export.md#cosa-contiene-ogni-formato)).
- **Programma LaTeX (facoltativo)**: il programma che compone i blocchi di testo LaTeX (pdflatex, xelatex o tectonic), quando Euterpes non lo trova da sé.

## Aspetto

- **Tema** del programma: segui Windows (su Linux, segui il sistema), chiaro, scuro, seppia, mezzanotte, nero o contrasto elevato. **Nero** è il tema scuro su nero vero: su uno schermo OLED i pixel neri sono spenti, il che risparmia energia e appare più profondo in una stanza buia.
- **Colore d'accento**, **Colore del testo**, **Colore dei collegamenti** e **Colore di selezione**: i tuoi colori sopra qualunque tema sia scelto. Il colore dei collegamenti è per i collegamenti, come quelli sulle schede del tutorial; il colore di selezione è per il testo selezionato e per le note selezionate sulla partitura. Se non li scegli, i collegamenti e la selezione prendono il colore d'accento. Clicca il campione per scegliere un colore; il programma lo adotta con Applica e lo conserva, anche quando cambi tema. **Usa il colore del tema** rimette quello del tema. Il testo sul colore d'accento, e sulla selezione, diventa nero o bianco, quale si legge meglio.
- **Tema della partitura**: i colori della carta e dell'inchiostro della partitura, separati dal tema del programma.
- **Dimensione testo dell'editor**, e se le righe lunghe **vanno a capo al bordo della finestra**.

## Accessibilità

- **Dimensione del programma**, dal 100% al 200% a passi del 10%: l'intero programma, le sue finestre e i suoi testi, disegnato più grande o più piccolo. Viene usata dal prossimo avvio, come la lingua, e il programma si offre di riavviarsi quando ne scegli una. Una dimensione impostata con `QT_SCALE_FACTOR` nell'ambiente ha la precedenza su questa scelta, quindi il programma non chiede nulla finché ne è impostata una.
- **Movimento calmo**, un solo interruttore che ferma ogni movimento che il programma fa da sé: la nota sul cursore smette di vibrare, l'accordo che la musica aspetta nell'esercitazione mantiene la sua dimensione invece di respirare, le note che colpisci non tremano né scoppiano (niente alone, bagliore, scintille, stelle, cuori o fuochi d'artificio), un cursore rimbalzante resta fermo come un punto o un'emoji, e il contorno del riflettore del tutorial resta immobile invece di pulsare. Niente di ciò che fa la musica stessa viene toccato: il cursore segue ancora la musica, e il pendolo del metronomo ha il suo interruttore.
- **Colori del verdetto**: come l'esercitazione dice com'è andata una nota, sulla partitura e nei conteggi del pannello. I colori propri del tema dicono verde per a tempo, ambra per in anticipo o in ritardo, rosso per sbagliata e viola per mancata. L'altro insieme, per gli occhi che non distinguono il rosso dal verde, dice **blu** per a tempo, **giallo o ocra** per in anticipo o in ritardo e **arancione** per sbagliata: un insieme per i temi chiari e uno per quelli scuri. Una nota mancata mantiene il suo colore in entrambi.
- **Sotto il mouse: nomina la nota su cui si ferma il mouse**, attivo all'inizio: in Modifica, una piccola etichetta dice il nome della nota, la sua battuta e il suo movimento.

I temi sono nella pagina Aspetto, e i colori delle note, per leggerle, nella pagina Vista della partitura. Il controllo su cui agisce la tastiera è sempre visibile: pulsanti, caselle di controllo, righe degli elenchi e schede portano un anello quando hanno il focus, e i campi di testo mantengono la sottolineatura.

## Vista della partitura

- **Carta**, in orizzontale o no, oppure una dimensione **personalizzata**; i **margini pagina**; lo **spazio tra le righe di musica**, **tra i righi**, **tra titolo e sottotitolo** e **sopra il compositore**. La vista a pagine e un'esportazione PDF li seguono. Se un file fissa da sé lo spazio tra le righe o tra i righi, o il proprio foglio e i margini in `\paper`, valgono i suoi, sullo schermo come nel PDF.
- **Dimensione della partitura stampata** cambia la dimensione fisica della musica sulla carta e nel PDF, indipendentemente dall'ingrandimento sullo schermo. 100% usa la dimensione fissata dal file con `set-global-staff-size`, altrimenti quella automatica; una percentuale più grande può richiedere più pagine. Un sistema troppo alto per il foglio scelto viene ridotto per entrarci.
- **Numeri di pagina, intestazione e piè di pagina**: dove sta il numero di pagina (in alto a destra, in alto o in basso al centro, in basso a destra, o da nessuna parte), il numero della prima pagina e se quella pagina ne ha uno, un'**intestazione** per le pagine dopo la prima e un **piè di pagina** per ogni pagina. Nell'intestazione e nel piè di pagina, `{title}`, `{composer}` e `{page}` stanno per il titolo, il compositore della partitura e il numero della pagina. Ciò che il file fissa da sé prevale: `first-page-number` e `print-first-page-number`, il posto in cui il markup della sua intestazione o del suo piè di pagina mette il numero di pagina (nessuno, se ridefinisce le intestazioni senza), e le righe del suo `oddFooterMarkup`, che sostituiscono il piè di pagina scritto qui.
- I nomi degli strumenti seguono il file, come li stampa LilyPond: l'`instrumentName` di un rigo sta prima della prima riga, il suo `shortInstrumentName` (dal blocco `\with` o da un `\set Staff.shortInstrumentName` iniziale) prima delle successive, e nulla se non ne ha. La prima riga comincia rientrata dal margine dell'`indent` del blocco `\paper` del file, le altre di `short-indent`, quando il file le fissa; altrimenti ogni riga rientra di quanto richiedono i suoi nomi. **Ripeti i nomi completi degli strumenti se manca il nome breve**, disattivato all'inizio, mette il nome completo prima di ogni riga di un rigo senza nome breve.
- **Mostra la partitura come** un unico lungo scorrimento, pagine una alla volta, oppure una riga con la musica che scorre oltre il cursore.
- **Distribuisci le note nel tempo**, così il cursore procede a velocità costante.
- **Colora le note per leggerle**: *Colora diesis e bemolli* dipinge ogni nota alterata (la testa, il segno, il gambo, la coda, i punti e il suo tratto di travatura) nel colore dei diesis o dei bemolli; *Colora ogni nota per nome* dipinge ogni do, re e così via in un colore proprio. Una nota in un accordo tiene il suo colore sulla propria testa, a meno che tutte le note dell'accordo non lo condividano. Ogni colore si può cambiare con un campione.

## Pratica

- **Modalità pratica**: *Aspettami* (la partitura aspetta ogni nota giusta) o *Mantieni il tempo*.
- **Suona con**: i tasti a schermo e del computer, il microfono, o una tastiera MIDI scelta nel pannello di esercitazione.
- **Senti suonare anche la mia parte**, **fai suonare le note che suono**, **accetta una nota giusta in qualsiasi ottava**, **registra ogni prova di esercitazione, per rivederla**.
- Cosa mostra la partitura mentre suoni: le note che hai suonato come **ombre**, la nota al cursore che **vibra**, **quanto a lungo è stata tenuta ogni nota**.
- **Un ciclo inizia più lentamente, poi accelera**: dove inizia un ciclo lento e di quanto accelera ogni passaggio. Le battute del ciclo appartengono al pezzo e si scelgono nel pannello di esercitazione.
- **Tempistica**: il **ritardo dell'input** e il **pendolo** che oscilla con i clic, e il **metronomo dietro la partitura** con la sua dimensione.
- **La nota che hai colpito**: la sua testa **pulsa**; oppure **tutta la nota cresce e trema**, poi torna normale.
- **Schizzi da ogni nota che colpisci**: un alone in espansione, un'aura luminosa, scintille volanti, stelle scintillanti, cuori galleggianti. I **fuochi d'artificio** hanno un gruppo tutto loro.
- **Colori degli effetti**: l'alone e il bagliore prendono sempre il colore di com'è andata la nota; scintille, stelle, cuori e fuochi d'artificio prendono la **palette** che scegli: arcobaleno (ogni colore, che cambia da nota a nota), caldo, freddo, pastello, oro, oppure **i miei tre colori**, che scegli con dei campioni.
- **Il cursore**: il suo stile (una barra, un punto, un punto rimbalzante, un'emoji o un'emoji rimbalzante), la sua emoji e la sua dimensione.

## Suono

- **Silenzia l'intero programma**, e **tieni il microfono chiuso**, qualunque cosa lo richieda. I due pulsanti a destra della barra in basso fanno lo stesso.
- **Microfono**: quello che ascolta, oppure *Come nel sistema*. Un microfono collegato più tardi compare nell'elenco dopo che il programma si è riavviato.
- **Conteggio prima della riproduzione**, in battute: 0 fa partire subito la musica.
- **Frequenza dell'A4 per l'accordatore**, da 400 a 480 Hz.
- **Ritarda il cursore perché coincida col suono**: quanto il cursore, i pendoli e le altre viste del
  movimento aspettano che il suono si senta. Una scheda audio emette il suono un po' dopo averlo
  ricevuto, quindi senza questa impostazione il cursore passa una nota, o il pendolo raggiunge il suo lato, poco prima
  che tu la senta. **Automatico** aspetta quanto la scheda audio dice di impiegare; se il suono sembra ancora
  in ritardo, alzalo (fino a 500 ms) mentre la musica o il metronomo suonano, finché si incontrano.
  Non cambia nulla in quando suonano le note né in come viene giudicato il tuo modo di suonare nella pratica.
- **Soundfont** per la musica e per il tono dell'accordatore (vedi [I tuoi soundfont](soundfonts.md)), e dove si trova LilyPond (vedi [Incisione con LilyPond](lilypond.md)).

## Conservate dove le usi

Alcune scelte vengono ricordate dalla pagina che le usa e non sono ripetute nelle Opzioni: la dimensione e la posizione della finestra, i file recenti, l'ingrandimento, il testo accanto alla partitura e la sua larghezza, il nastro ripiegato, le scelte dietro Impostazioni nella scheda Pratica mostrate o ripiegate, le battute di un ciclo, le scelte di ogni esercizio nella pagina Pratica, il tempo e i movimenti della pagina Metronomo, lo strumento, la nota e il confronto della pagina Accordatore, e i progressi dell'avventura.

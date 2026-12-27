# Scrivere musica

In Euterpes una partitura è un file di testo LilyPond `.ly`. La scrivi in due modi, affiancati nella pagina **Scrivi**: nel testo e sul rigo. Entrambi modificano lo stesso testo, così puoi passare dall'uno all'altro quando vuoi.

![La pagina Scrivi](../../../website/assets/screenshots/write-light.png)

## Il testo fa fede

Euterpes non conserva mai una copia separata della musica da riscrivere poi nel file. Quando fai clic o trascini sul rigo, il programma calcola una piccola modifica al testo e la applica, come se l'avessi digitata tu. Tutto il resto del file rimane esattamente come l'hai scritto: commenti, spazi, comandi che Euterpes non conosce. Le annotazioni a mano libera e di testo sono un'eccezione: vengono conservate in un file separato accanto alla partitura.

Questo significa anche che **Ctrl+Z** annulla una modifica sul rigo come qualsiasi digitazione, un passo per ogni azione. Le frecce **Annulla** e **Ripeti** stanno all'estrema sinistra del nastro, prima delle sue schede, accanto a Nuovo, Apri e Salva, così ci sono qualunque scheda sia aperta; sono grigie finché non c'è nulla da annullare o ripetere. Appoggia il mouse su una di esse per leggere quale passo compie; la barra in basso dice cosa è stato annullato o ripristinato. Ciò che digiti subito dopo una modifica sul rigo è un passo a sé.

## Una nuova partitura

*File ▸ Nuovo* (**Ctrl+N**) offre una partitura vuota, o una **come quella aperta**: gli stessi righi, strumenti, chiavi, tonalità e tempo, con tante battute quante ne chiedi e una pausa in ciascuna.

## Scrivere nel testo

Digita LilyPond. Una partitura minima:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Smetti di digitare per un momento e il rigo segue. La barra in basso suona la musica che vedi.

**Problemi.** Ciò che Euterpes non riesce a leggere è sottolineato nel testo. Appoggia il mouse sulla sottolineatura per leggerne il motivo. Un segno nella barra in basso conta i problemi; cliccalo per andare al successivo, o tieni premuto **Maiusc** e clicca per andare al precedente. Una finestra dice cosa non va in quel punto e ha anche *Problema precedente* e *Problema successivo*. Un problema non impedisce al resto della partitura di essere mostrato e suonato. Le cose che il lettore conserva ma non disegna non sono problemi. [Testo della partitura](score-text.md) elenca ciò che viene capito.

**Testo e rigo insieme.** Clicca una nota sul rigo e il suo testo viene selezionato. Sposta il cursore del testo e la sua nota viene evidenziata. Ciò che una modifica sul rigo ha cambiato nel testo resta colorato finché non fai qualcos'altro.

**Trovare parole e battute.** **Ctrl+F** apre sotto il testo una barra che vi cerca le parole, e la partitura mostra ogni punto; **F3** va al successivo e **Maiusc+F3** al precedente. **Ctrl+H** inoltre le sostituisce, una o tutte; tutte insieme sono un solo passo per Annulla. **Ctrl+G** chiede il numero di una battuta e ci va, nel testo e sulla partitura. Tutti e tre sono nel menu *Modifica*.

**Nascondere il testo.** **Ctrl+T**, la linguetta sul divisore accanto al testo, o **Testo** nella scheda Vista fanno scorrere il testo via a sinistra e lo riportano, alla larghezza in cui l'avevi lasciato. *Visualizza ▸ Mostra il testo* fa lo stesso. Trascina il divisore per allargare o restringere il testo. La dimensione del testo si imposta in *Opzioni ▸ Aspetto ▸ Dimensione testo dell'editor*.

## Scrivere sul rigo

### Lettura e Modifica

Un brano si apre in **Lettura**: niente di ciò che fai sul rigo lo cambia, né un clic, né un trascinamento, né un
tasto. Un clic su una nota sposta il punto da cui parte Riproduci, così puoi ascoltare da lì. Premi **E**, o
*Modifica* nel gruppo **Mouse**, a sinistra nel nastro, per passare a **Modifica**, dove i clic selezionano e la palette, i tasti e
i trascinamenti cambiano la partitura, e di nuovo **E** (o *Vista*) per tornare a Lettura. Questo gruppo
resta lì in ogni scheda. In Modifica un clic non sposta mai il cursore di riproduzione,
così non è mai d'intralcio. In Lettura, se provi a fare una modifica, una piccola etichetta nel punto del clic e la barra in basso dicono
«Premi E per modificare la partitura»; cliccare uno strumento che si arma (un segno, un'alterazione, una durata, Sposta o una modalità
Battute) passa a Modifica e lo arma lì.

La barra in basso dice sempre che cosa fa ora un clic sulla partitura: Lettura o Modifica, lo strumento in mano, o
la nota che una legatura di portamento sta ancora aspettando.

In Modifica, appoggia il mouse su una nota per leggerne il nome, la battuta e il movimento («D5 · battuta 14, movimento 2»).
*Opzioni ▸ Accessibilità ▸ Sotto il mouse* lo disattiva.

**Fai clic destro** sulla partitura, o premi il tasto **Menu**, per ciò che si può fare lì: riprodurre da qui,
ripetere in ciclo da questa battuta o fino a questa; in Lettura anche esercitarti sul brano, e in Modifica trasportare, scrivere parole,
trasformare in pausa o duplicare. Mentre hai uno strumento in mano, un clic destro lo posa.

### Selezionare

- Clicca una nota o una pausa per selezionarla. Un clic su una nota la fa anche suonare.
- Trascina un rettangolo sul rigo per selezionare tutto ciò che tocca.
- **Maiusc** o **Ctrl** e clic aggiunge una nota alla selezione o la toglie.
- **Ctrl+A** seleziona tutte le note e le pause (*Modifica ▸ Seleziona tutte le note*).
- Clicca sul rigo vuoto, senza un valore di nota scelto nella palette, per deselezionare.

**Da dove parte Riproduci.** In **Lettura**, mentre la musica è ferma o in pausa, un clic su una nota o sul rigo vuoto sposta lì il cursore di riproduzione, e Riproduci parte da lì. In **Modifica** i clic selezionano e lasciano il cursore dov'è; lo spostano *Riproduci da qui*, nel menu di un clic destro, e la [striscia sopra la barra in basso](playback.md#riprodurre-una-partitura). Il puntatore mostra cosa farà un clic: una croce dove scrive una nota, la freccia normale ovunque altrove (su una nota seleziona; sul rigo vuoto, in Lettura, sposta il cursore di riproduzione). Il cursore del testo serve per il testo che digiti, mai per il rigo.

### Spostare

- Con lo strumento **Sposta** attivo (la mano nel gruppo **Mouse**), premi su una nota e trascinala in su o in giù. Si sposta per gradi lungo il rigo; quando la lasci, l'altezza cambia nel testo. Con più note selezionate, premi su una di esse per spostarle tutte.
- **Su** e **Giù** spostano la selezione di un grado. **Ctrl+Su** e **Ctrl+Giù** la spostano di un'ottava.
- Trascina una nota **in orizzontale** su un altro movimento della sua voce, e in su o in giù nello stesso gesto per cambiarne l'altezza. Quando è una di più note selezionate che si susseguono, si spostano insieme: prende il posto della nota o della pausa della stessa durata che si trova lì, e il suo vecchio posto diventa una pausa, così la battuta resta completa. Un solo Annulla la riporta indietro. Uno spostamento nel tempo richiede un trascinamento orizzontale più largo di una nota; uno che va soprattutto in su o in giù cambia solo l'altezza.

### La palette

La palette sta sopra il rigo, nelle schede del nastro:

- **Scrivi**: la modalità del mouse, le battute, le annotazioni, gli appunti e le parole (testi).
- **Note**: valori di nota, pause e alterazioni (su Android restano in Scrivi).
- **Segni**: tutto ciò che si scrive sulle note per essere suonato e letto: articolazioni, ornamenti, dinamica, archi e fiati, diteggiatura, ottava, espressione, tempo, ripetizioni e pedali.
- **Partitura**: come è impostato il pezzo: chiave, tonalità, misura e titoli.
- **Strumenti**: aggiungi il rigo di uno strumento, controlla le estensioni, estrai una parte e trasporta.
- **Vista**: ingrandimento, come è mostrata la partitura, le pagine e il testo.

Nuovo, Apri, Salva, Annulla e Ripeti stanno all'estrema sinistra, prima delle schede, e Importa, Registra ed Esporta all'estrema destra, in ogni scheda. **Taglia**, **Copia**, **Incolla**, **Duplica**, **Elimina** e **Trasporta** stanno dopo Annulla e Ripeti, grigi finché nessuna nota è selezionata. In una finestra stretta Importa, Registra ed Esporta mostrano solo le loro icone, e questi sei cedono il posto alle schede; li ha anche il menu *Modifica*.

### Annotazioni

Nella scheda **Scrivi**, scegli **Mano libera** in **Annotazioni** e trascina per disegnare,
oppure scegli **Blocco di testo** e clicca per inserire più righe. I blocchi di testo vanno a capo al margine destro
della pagina. **Blocco LaTeX** accetta un frammento di testo LaTeX, compresa la matematica come
`$x^2$`; per crearne o modificarne uno serve un programma LaTeX: quello indicato nelle Opzioni (Generale ▸
LaTeX), altrimenti `pdflatex` o `xelatex` se installati. Se non ce n'è nessuno, Euterpes su Windows propone di scaricarne
uno piccolo (Tectonic), solo se dici di sì; la prima volta, scarica da internet i pacchetti TeX di cui un blocco ha bisogno.
Armare uno strumento qui passa da Lettura a Modifica, e Annulla toglie un segno. Seleziona **Sposta annot.**
per trascinare un segno, fai doppio clic su un blocco di testo o LaTeX per modificarlo, oppure selezionalo e
premi Canc per rimuoverlo. Clic destro o Esc per disattivare lo strumento.

Scegli **Mano libera** per abilitare i controlli del colore, dello spessore (in spazi del rigo) e dell'opacità della penna in
**Scrivi ▸ Annotazioni**. Lo spessore predefinito è 0,2; le frecce cambiano lo spessore di 0,1 e l'opacità del 10%. Ogni tratto conserva le proprie
impostazioni, anche nelle esportazioni generate.

**Inchiostro in testo**, mostrato sotto il colore della penna finché **Mano libera** è scelto, legge tutto ciò che hai scritto da quando hai scelto la penna, e le parole sono mostrate perché tu le corregga; **OK** le mette come blocco di testo dov'era la scrittura, **Annulla** la lascia, e un solo Annulla riporta i tratti. La lettura avviene sul tuo computer, con il lettore di parole fornito con Euterpes. Legge lettere latine e greche, cinese e giapponese, non la scrittura cirillica, araba o coreana.

**Testo sulla nota** ed **Emoji sulla nota**, nello stesso gruppo, aggiungono segni sopra una nota invece di inserire liberamente blocchi nella pagina.

Su Android usa **Scrivi ▸ Annotazioni** per disegnare o inserire un blocco di testo o LaTeX. Scegli **Sposta annotazioni** per selezionare e trascinare un segno; usa i controlli di modifica ed eliminazione per il segno selezionato. La finestra **Penna** imposta colore, larghezza e opacità. Un telefono non ha un programma LaTeX, quindi disegna da sé un blocco LaTeX: le formule (`$…$`, `$$…$$`, `\[…\]`, `equation`, `align`, `gather`) come MathML tramite la vista web del telefono, e le parole con i comandi di testo comuni (`\textbf`, `\emph`, dimensioni, accenti, `\\`, elenchi). Il resto viene rifiutato dicendo cos'era, perché tu lo corregga. Il blocco è conservato come un'immagine della stessa grandezza di quella del desktop, quindi appare uguale su entrambi; le formule possono sembrare un po' diverse da quelle di TeX.

Le annotazioni vengono salvate separatamente accanto alla partitura come `<nome del file della partitura>.annotations.json`; conserva i due file insieme. Non sono testo LilyPond e non partecipano all'Annulla del testo della partitura. Vedi le [esportazioni](import-export.md#esportare) per sapere quali formati le includono. Sul desktop, un segno resta con la nota a esso più vicina quando si aggiunge o si toglie musica prima di quella nota.

Clicca un simbolo per armarlo, poi clicca le note su cui va, oppure trascinalo su una nota. Lo stesso segno, le stesse parole, la stessa emoji o la stessa lettera di chiamata una seconda volta lo tolgono. Un'alterazione cambia solo la nota dell'accordo che clicchi. **Testi** e **Accordo** funzionano allo stesso modo: clicca il pulsante, poi una nota, e digita. Una tonalità, una chiave o un metro si possono lasciare in qualsiasi punto di una battuta.

| Gruppo | Simboli |
|---|---|
| Valori di nota | semibreve, minima, semiminima, croma, semicroma, biscroma (tasti da 1 a 6) |
| Punto | punto (.), nel gruppo *Nota* dopo i valori: allunga la nota della metà del suo valore |
| Pause | una pausa della stessa durata (Canc); pause di semibreve, minima, semiminima, croma, semicroma e biscroma, che trasformano la selezione in una pausa di quel valore |
| Alterazioni | diesis (+), bemolle (-), bequadro (=), doppio diesis, doppio bemolle; l'alterazione stampata comunque (!), o tra parentesi come cortesia (?). Il bequadro su una nota che non ne ha stampa un bequadro di promemoria. |
| Articolazioni | legato: una legatura dalla prima nota su cui fai clic all'ultima (sopra note che hanno già una legatura, una legatura di frase, `\(` … `\)`); staccato, staccatissimo, accento, tenuto, marcato, portato; fermata, breve e lunga |
| Ornamenti | trillo, mordente, trillo prall, gruppetto, arpeggio e cesura. La riproduzione suona le note degli ornamenti. Un gruppetto scritto con alterazioni viene disegnato con esse. |
| Linea di trillo | **tr~** prende una prima nota e un'ultima (clicca la prima, poi l'ultima): *tr* sopra la prima e una linea ondulata fino all'ultima. |
| Archi e fiati | arco in giù, arco in su, armonico, pizzicato Bartók, chiuso, aperto e segno di respiro |
| Ottava | 8va e 8vb: clicca la prima nota, poi l'ultima. Le note suonano come prima e sono stampate un'ottava più in là; lo stesso segno di nuovo sulle stesse note lo toglie. |
| Dinamica | da ppp a fff, sfz e fp; crescendo e decrescendo, come forcelle o come *cresc.* e *dim.* con una linea tratteggiata. La riproduzione li segue. Con più note selezionate, una forcella va dalla prima all'ultima. Per *p* < *f*: seleziona le note, scegli crescendo, poi clicca la prima nota e scegli *p*, e l'ultima e scegli *f*. |
| Espressione | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, in corsivo sulla nota selezionata; **Testo sulla nota**, la *T* in Annotazioni, scrive qualsiasi altra parola; la sua casella, come quella dei Titoli, ha un pulsante **☺** che apre una griglia di simboli ed emoji (segni musicali, frecce, matematica e greco, lettere accentate, emoji) da cliccare nel testo |
| Tempo | un'indicazione di andamento sulla nota selezionata: una parola (Allegro, Andante… o una tua), semiminime al minuto, o entrambe, scritta `\tempo "Allegro" 4 = 132`; scegliendo una parola viene proposta la sua velocità abituale. *rit.*, *accel.* e *a tempo* in corsivo. |
| Ripetizioni | battute da ripetere, e ripetizione con due finali: si arma come una legatura di portamento, clicca la nota su cui inizia la ripetizione, poi quella su cui finisce (con due finali, la battuta di quell'ultima nota è il primo finale e la battuta dopo il secondo); segno; coda; *D.C. al Fine*, *D.S. al Coda* e *Fine* sulla nota selezionata |
| Pedale | premi il pedale di risonanza (*Ped.*), sollevalo (✱), cambialo (solleva e ripremi) sulla nota selezionata; lo stesso di nuovo lo toglie. Le note continuano a suonare finché il pedale non si solleva, e il pedale di un pianoforte tiene entrambe le mani. Il pedale **sostenuto** (*Sost. Ped.*, e il suo sollevamento) tiene solo le note che stanno già suonando quando si abbassa. **Una corda** e **tre corde** abbassano e sollevano il pedale una corda: le note suonate sotto di esso suonano più piano. Ogni pedale è separato: impostarne uno lascia gli altri. Lo strumento linea del pedale disegna il pedale come una linea dalla prima nota che clicchi all'ultima. |
| Tremolo tra due note | **a~b** prende due note della stessa durata che si susseguono (clicca la prima, poi la seconda) e le scrive come tremolo tra loro, `\repeat tremolo`; le stesse due note di nuovo lo tolgono. Viene disegnato come un tutt'uno, e suona alternando le due note. Se invece clicchi l'ultima nota di una serie più lunga, la serie viene presa a due a due, un tremolo per ogni coppia, come le parti degli archi scrivono un tremolo che si sposta. |
| Seconda voce | **2nd** divide in due voci la battuta della nota che clicchi: la battuta resta com'era, e una seconda voce, con i gambi in giù, contiene una pausa che puoi cliccare per scriverci dentro le note. |
| Terzine e appoggiature | **Terzina** divide una nota in una terzina della stessa durata. I due strumenti delle appoggiature ne scrivono una prima di una nota, un grado sopra. |
| Diteggiatura | numeri da 0 a 5 sopra una nota, impostati dal gruppo Diteggiatura della scheda Segni sulla nota cliccata; passano attraverso MusicXML |
| Glissando | una linea da una nota alla successiva, suonata come uno scivolamento attraverso i semitoni intermedi; si imposta dalla scheda Segni |
| Tremolo | tratti attraverso il gambo, suonati come la nota ripetuta; si imposta dalla scheda Segni in crome, semicrome o biscrome. Un tremolo tra due note è il tremolo tra due note descritto sopra. |
| Cesura e respiro | una cesura è disegnata attraverso la linea superiore e si sente come una pausa di un movimento; un segno di respiro si sente come un breve stacco prima della nota successiva. Entrambi sono nella scheda Segni. |
| Linee di battuta | linee di battuta doppie e finali, scritte alla fine della battuta della nota cliccata |
| Chiavi | violino, tenore, basso, contralto |
| Metri | 2/4, 3/4, 4/4, 6/8, 5/4, 7/8, e *Un altro metro…* per qualsiasi altro, come 3+2/8 |

Scegliere un valore di nota cambia a quel valore le note selezionate, e **le nuove note prendono quel valore**.

### Scrivere nuove note

- Con un valore di nota scelto, clicca un punto vuoto del rigo: lì viene scritta una nota, al posto di una pausa o dopo l'ultima nota. Sopra o sotto il rigo, i tagli addizionali di cui la nota avrebbe bisogno sono disegnati in trasparenza sotto il puntatore, così vedi dove cadrà prima di fare clic.
- Premi da **A** a **G** per aggiungere quella nota dopo la selezione, con il valore scelto.
- Trascina un valore di nota dalla palette sul rigo per scriverne una dove la lasci.

### Modificare più note

Seleziona, poi:

| Per | Fai |
|---|---|
| Copiare, tagliare, incollare | **Ctrl+C**, **Ctrl+X**, **Ctrl+V**. Le note vengono incollate dopo la nota selezionata. |
| Duplicare | **Ctrl+D** incolla una copia subito dopo la selezione. |
| Eliminare | **Canc** o **Backspace** trasforma le note in pause. |
| Trasportare | *Modifica ▸ Trasporta…* (**Ctrl+Shift+T**), di un intervallo, in su o in giù, oppure *A una tonalità*, per le note selezionate o per l'intera partitura. |
| Titoli | *Partitura ▸ Titoli*, oppure fai doppio clic sui titoli in testa alla pagina: dedica, titolo, sottotitolo, compositore e numero di catalogo (*Op.*, *BWV*), scritti nell'`\header`. Un'immagine sopra il nome del compositore resta. Un solo Annulla toglie la modifica. |

Ognuna è un solo passo per Annulla, e nessuna nota fuori dalla selezione cambia.

Tutte queste azioni sono anche nel menu *Modifica*.

## Battute intere

Arma uno strumento **Battute** (*Scrivi ▸ Battute*): **Tutti i righi**, oppure **Questo rigo** per spostare da sola la musica di un rigo. Sopra ogni linea di battuta compare un **⊕** (sopra ogni rigo con *Questo rigo*): cliccalo per scrivere lì una battuta vuota. **Trascina** una battuta su un'altra per spostarla in quel punto. Clicca una battuta per sceglierla; **Maiusc** e un clic su un'altra battuta sceglie tutte le battute in mezzo, e trascinarne una le sposta tutte. Poi usa *Azioni battuta* sotto i due strumenti, oppure i tasti:

| Per | Fai |
|---|---|
| Inserire una battuta vuota prima | **Ins** |
| Aggiungere una battuta vuota alla fine | *Azioni battuta ▸ Aggiungi una battuta vuota alla fine* |
| Duplicarla | **Ctrl+D** |
| Eliminarla | **Canc** |
| Svuotarla, lasciando pause | *Azioni battuta ▸ Svuotala: pause* |
| Spostarla prima o dopo | **Alt+Sinistra**, **Alt+Destra** |

Su un solo rigo, una battuta inserita, duplicata o eliminata sposta la musica successiva di quel rigo, e delle pause riempiono la fine del rigo che resta più corto. I segni scritti tra le battute, come un cambio di tonalità o un segno di ripetizione, restano dove sono quando le battute si spostano. Ognuna è un solo Annulla.

Ogni modifica viene controllata: se dopo la modifica una battuta di un rigo non contiene esattamente le sue note, nulla cambia e la barra in basso lo dice. Succede con certa musica scritta in modi insoliti, come voci che attraversano le linee di battuta o `\parallelMusic`, e quando uno spostamento metterebbe una battuta al posto di una di durata diversa. Modifica queste battute nel testo.

## Tonalità, metri e chiavi

Trascina una chiave o un metro dalla palette su una nota per mettere `\clef` o `\time` prima di essa. Per una nuova tonalità, scegline una nel gruppo **Tonalità** della scheda Partitura e clicca una nota (sette tonalità comuni, oppure *Un'altra tonalità…* per tutte e trenta); viene scritta come `\key d \major` all'inizio di quella battuta. Un cambio di tonalità o di misura va su ogni rigo della partitura, e il rigo di uno strumento traspositore riceve la tonalità che legge (re maggiore reale è mi maggiore per un clarinetto in si bemolle); una chiave cambia solo il proprio rigo. Aggiungi interi righi di strumenti con **Aggiungi strumento** della scheda Strumenti ([Composizione](composition.md)).

## Suonare mentre scrivi

Riproduci in qualsiasi momento: **Spazio** mentre lavori sulla partitura, **Ctrl+Spazio** ovunque, anche nel testo. I righi senza note in una riga vengono tolti da quella riga, come chiede il preludio di Rachmaninov, e i clic trovano comunque il rigo giusto.

Le righe della partitura sono spaziate in base a ciò che è disegnato: dove le note, i segni o le parole di un rigo toccano quelli del rigo sotto, quella riga viene ridisegnata con spazio tra loro. Il nome di uno strumento sta a sinistra della prima riga, e il nome breve, se il file lo dà, a sinistra delle successive, lontano dalle graffe; un nome di più parole va su due righe quando questo rende la sua colonna più stretta. Una parola che una legatura di portamento attraverserebbe viene spostata fuori dalla sua strada, e un segno d'ottava su più voci di uno stesso rigo viene disegnato una volta sola.

## Le pagine della partitura

La partitura può mostrare una pagina alla volta (**Visualizza ▸ Mostra una pagina alla volta**, Ctrl+Shift+P), girando le pagine con **Ctrl+Sinistra** e **Ctrl+Destra** accanto alle frecce di pagina sopra la partitura, oppure seguire il cursore lungo una riga di musica. Una pagina è un foglio di carta: *Opzioni ▸ Vista della partitura ▸ Carta* la sceglie (A3, A4, A5, Letter, Legal o Tabloid, un foglio misurato da te in millimetri, in verticale o in orizzontale) e le pagine vanno a capo alle linee di battuta, così una riga di musica non viene mai tagliata in due. La carta è A4 con margini di 2 cm finché non ne scegli un'altra; *Adatta alla finestra* dà invece alle pagine la dimensione della finestra.

*Visualizza ▸ Adatta alla larghezza* (**Ctrl+0**) regola l'ingrandimento in modo che le righe di una pagina riempiano la finestra da un lato all'altro, con i margini della pagina fuori dalla vista. Anche **Ctrl** e la rotellina ingrandiscono e riducono, e la nota sotto il puntatore resta dov'è.

La pagina a schermo è un'anteprima della stampa: *Esporta come PDF* dispone le sue pagine sulla stessa carta, alla stessa dimensione con cui la stamperebbe una stampante.

## Incisione di qualità da stampa

Il rigo che modifichi è l'incisione rapida di Euterpes. Se [LilyPond](https://lilypond.org/) è installato, *Esporta* offre anche PDF, PNG e SVG incisi da LilyPond, e un'anteprima di stampa. LilyPond viene cercato nei posti abituali; altrimenti, indica dov'è nelle Opzioni. Quando LilyPond non riesce a incidere una partitura, una finestra mostra cosa ha detto, con un pulsante **Vai alla riga**. Vedi [Incisione con LilyPond](lilypond.md).

## Sicurezza

I file LilyPond possono contenere programmi (Scheme). Il lettore di Euterpes non li esegue, ma LilyPond sì quando incide. Non incidere una partitura di qualcuno di cui non ti fidi senza averla letta.

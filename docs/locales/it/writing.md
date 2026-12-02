# Scrivere musica

In Euterpes una partitura è un file di testo LilyPond `.ly`. Puoi scriverla in due modi affiancati nella pagina **Scrivi**: nel testo e sul rigo. Entrambi modificano lo stesso testo.

![La pagina Scrivi](../website/assets/screenshots/write-light.png)

## Il testo fa fede

Euterpes non conserva una seconda versione della musica. Quando fai clic o trascini sul rigo, applica una piccola modifica al testo, come se l'avessi digitata. Commenti, spazi e comandi ignoti restano invariati. Le annotazioni a mano libera e di testo sono un'eccezione: vengono conservate in un file separato. **Ctrl+Z** annulla quindi una modifica grafica come una digitazione; **Ripeti** è accanto.

## Scrivere nel testo

Digita LilyPond, per esempio:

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

Dopo una breve pausa nella digitazione, il rigo segue. La barra inferiore riproduce ciò che vedi.

Le parti non leggibili sono sottolineate: passa il mouse per il motivo, oppure fai clic sul contatore dei problemi. Un problema non blocca il resto. Vedi [Il testo della partitura](score-text.md). Un clic su una nota seleziona il suo testo; spostando il cursore del testo si evidenzia la nota.

Il pannello si nasconde con **Ctrl+T**, con la scheda sul divisore o da *Vista ▸ Mostra il testo*.

## Scrivere sul rigo

### Leggi e Modifica

Un brano si apre in **Lettura**: clic, trascinamenti e tasti non lo cambiano; un clic sposta il punto iniziale della riproduzione. Premi **E** o la matita per passare a **Modifica**, dove puoi selezionare e cambiare note. Il cursore di riproduzione resta fermo in Modifica.

### Selezione

- Clic su nota o pausa per selezionare; una nota viene anche suonata.
- Trascina un rettangolo per selezionare più elementi.
- **Shift** o **Ctrl** + clic aggiunge o toglie alla selezione.
- **Ctrl+A** seleziona tutte le note e pause.
- Clic sul rigo vuoto deseleziona.

In Lettura, con musica ferma o in pausa, il clic sul rigo posiziona la riproduzione. In Modifica seleziona. Il puntatore distingue scrittura da selezione.

### Spostare

Trascina verticalmente per cambiare altezza; con più note selezionate si spostano insieme. **Su/Giù** cambiano di un grado, **Ctrl+Su/Giù** di un'ottava. Trascina lateralmente una nota su un altro battito della propria voce e nello stesso movimento in alto o in basso per cambiarne l'altezza. Se fa parte di più note selezionate consecutive, si spostano insieme: prendono il posto delle note o pause della stessa durata e il vecchio posto diventa una pausa, così la misura resta completa. Un solo Annulla ripristina tutto. Uno spostamento nel tempo richiede un trascinamento di più della larghezza di una nota; uno prevalentemente verticale cambia soltanto l'altezza.

### Tavolozza

La barra contiene le schede:

- **Scrivi**: modalità del mouse, misure, annotazioni, appunti e testo.
- **Note**: valori, pause e alterazioni (su Android restano in Scrivi).
- **Segni**: articolazioni, abbellimenti, dinamiche, espressione, tempo, ritornelli e pedali.
- **Partitura**: chiavi, armature, metro, misure e titoli.
- **Strumenti**: aggiunta righi, estensioni, parti e trasposizione.
- **Vista**: zoom, modalità pagina e pannello testo.

Nuovo, Apri, Salva, Annulla e Ripeti precedono Importa, Registra ed Esporta. Scegli un simbolo, poi fai clic o trascinalo sulle note; lo stesso segno ripetuto lo rimuove. Le alterazioni valgono per la singola nota dell'accordo cliccata. **Testo vocale** e **Accordo** aprono un campo dopo il clic.

### Annotazioni

Nella scheda **Scrivi** scegli **Mano libera** in **Annotazioni** e trascina per disegnare, oppure scegli **Blocco di testo** e fai clic per inserire più righe. I blocchi di testo vanno a capo al margine destro della pagina. **Blocco LaTeX** accetta un frammento di testo LaTeX, compresa matematica come `$x^2$`; per crearlo o modificarlo è necessario avere `pdflatex` installato localmente. Euterpes usa il programma LaTeX indicato in Opzioni (Generali ▸ LaTeX), altrimenti `pdflatex` o `xelatex` se installati; senza nessuno, su Windows Euterpes propone di scaricarne uno piccolo (Tectonic), solo se accetti, che la prima volta scarica da internet i pacchetti TeX necessari al blocco. Seleziona **Sposta annot.** per trascinare un segno, fai doppio clic su un blocco di testo o LaTeX per modificarlo, oppure selezionalo e premi Canc per rimuoverlo. Il clic destro o Esc disattiva lo strumento.

Scegli **Mano libera** per abilitare i controlli del colore, della larghezza (in spazi del rigo) e dell'opacità della penna in **Scrivi ▸ Annotazioni**. La larghezza predefinita è 0,2; le frecce cambiano la larghezza di 0,1 e l'opacità del 10%. Ogni tratto conserva le proprie impostazioni, anche nelle esportazioni renderizzate.

**Testo sulla nota** ed **Emoji sulla nota**, nello stesso gruppo, aggiungono segni sopra una nota invece di inserire liberamente blocchi nella pagina.

Su Android usa **Scrivi ▸ Annotazioni** per disegnare o inserire un blocco di testo. Scegli **Sposta annotazioni** per selezionare e trascinare un segno; usa i controlli di modifica ed eliminazione per il segno selezionato. La finestra **Penna** imposta colore, larghezza e opacità. I blocchi LaTeX esistenti vengono visualizzati ed esportati, ma crearli e modificarli è disponibile soltanto sul desktop.

Le annotazioni vengono salvate separatamente accanto alla partitura come `<nome del file della partitura>.annotations.json`; conserva i due file insieme. Non sono testo LilyPond e non partecipano all'Annulla del testo della partitura. Vedi le [esportazioni](import-export.md#esportare) per sapere quali formati le includono.

| Gruppo | Simboli |
|---|---|
| Valori | intera, mezza, quarto, ottavo, sedicesimo, trentaduesimo |
| Punti e legature | punto e legatura alla nota seguente |
| Pause | stessa durata o valore scelto |
| Alterazioni | diesis, bemolle, bequadro, doppi segni, forzate o di cortesia |
| Articolazioni | staccato, staccatissimo, accento, tenuto, marcato, portato, fermate |
| Abbellimenti | trillo, mordente, pralltriller, gruppetto, arpeggio e cesura. La riproduzione esegue le note degli abbellimenti. Un gruppetto scritto con alterazioni viene disegnato con tali alterazioni. |
| Linea di trillo | **tr~** richiede una prima e un'ultima nota (fai clic sulla prima, poi sull'ultima): *tr* sopra la prima e una linea ondulata fino all'ultima. |
| Archi/fiati | arcata su/giù, armonico, pizzicato secco, stoppato, aperto e respiro |
| Ottava | 8va e 8vb tra prima e ultima nota |
| Dinamiche | ppp–fff, sfz, fp e forcelle o indicazioni tratteggiate |
| Espressione | termini italiani, indicazioni libere, simboli ed emoji |
| Tempo | parole, pulsazioni al minuto o entrambi; *rit.*, *accel.*, *a tempo* |
| Ritornelli | ripetizioni, seconde volte, segno, coda, D.C., D.S. e Fine |
| Pedali | risonanza, cambio, sollevamento, sostenuto e una/tre corde. Lo strumento linea del pedale lo disegna dalla prima nota cliccata all'ultima. |
| Tremolo a due note | **a~b** richiede due note consecutive della stessa durata (fai clic sulla prima, poi sulla seconda) e le scrive come tremolo fra loro con `\repeat tremolo`; ripetendo su quelle due note lo rimuove. È disegnato come un solo elemento e riprodotto alternando le due note. |
| Seconda voce | **2ª** divide in due voci la misura della nota cliccata: la misura resta com'era e una seconda voce, con gambi verso il basso, contiene una pausa su cui puoi fare clic per scrivervi le note. |
| Gruppi/abbellimenti | terzina e note d'ornamento |
| Diteggiatura | numeri 0–5 |
| Glissando/tremolo | scivolo o ripetizioni rapide in crome, semicrome o biscrome. Il tremolo tra due note è quello a due note sopra descritto. |
| Cesura/respiro | silenzio e breve sollevamento |
| Stanghette | doppie e finali |
| Chiavi/metri | violino, tenore, basso, contralto; 2/4, 3/4, 4/4, 6/8 |

Scegliendo un valore lo assegni alla selezione e alle nuove note.

### Nuove e più note

Con un valore scelto, fai clic in un punto vuoto, premi **A–G** oppure trascina il valore dalla tavolozza.

| Operazione | Comando |
|---|---|
| Copia/taglia/incolla | Ctrl+C, Ctrl+X, Ctrl+V |
| Duplica | Ctrl+D |
| Elimina | Canc o Backspace |
| Trasponi | Ctrl+Shift+T |
| Titoli | *Partitura ▸ Titoli* o doppio clic sull'intestazione |

Le azioni sono singoli passaggi annullabili e non toccano note fuori selezione.

## Intere misure

Attiva lo strumento **Misura**, per **Tutti i righi** o **Questo rigo**. Il simbolo **⊕** aggiunge una misura vuota; trascinarne una la sposta, il clic la seleziona e **Shift** seleziona intervalli. Le azioni permettono inserimento, aggiunta finale, duplicazione, eliminazione, svuotamento e spostamento con **Alt+Sinistra/Destra**.

Le modifiche vengono convalidate: ogni misura deve contenere esattamente il proprio tempo, altrimenti nulla cambia. Le strutture insolite, come voci che attraversano le stanghette o `\parallelMusic`, vanno corrette nel testo.

## Chiavi, metri e armature

Trascina chiave o metro su una nota. Le armature si scelgono nella scheda Partitura e si applicano all'inizio della misura e a tutti i righi, con trasposizione automatica per gli strumenti; le chiavi valgono invece sul solo rigo.

## Riprodurre durante la scrittura

Premi **Ctrl+Spazio** in qualunque momento. I righi privi di note su una linea non vengono mostrati su quella linea.

Le linee della partitura vengono spaziate in base a ciò che è disegnato: dove note, segni o parole di un rigo toccano quelli del rigo sottostante, la linea viene impaginata di nuovo con lo spazio necessario. Il nome di uno strumento compare a sinistra di ogni linea, fuori dalle parentesi; un nome di più parole va su due righe quando ciò restringe la colonna. Una parola che sarebbe attraversata da una legatura di portamento viene spostata e un segno d'ottava su più voci dello stesso rigo viene disegnato una sola volta.

## Pagine della partitura

La partitura può essere mostrata una pagina alla volta (**Ctrl+Shift+P**, paginazione con Ctrl+frecce) oppure seguire il cursore su una linea. In Opzioni scegli formato, orientamento, dimensioni e margini; le interruzioni rispettano le stanghette. La pagina a schermo anticipa l'esportazione PDF.

## Incisione di qualità tipografica

Se [LilyPond](https://lilypond.org/) è installato, Esporta offre anche PDF, PNG, SVG e anteprima incisi da LilyPond. Gli errori mostrano **Vai alla riga**. Vedi [Incisione con LilyPond](lilypond.md).

## Sicurezza

I file LilyPond possono contenere programmi Scheme. Il lettore interno non li esegue; LilyPond sì, durante l'incisione. Non incidere file di origine non attendibile senza averli esaminati.

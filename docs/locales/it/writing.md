# Scrivere musica

In Euterpes una partitura è un file di testo LilyPond `.ly`. Puoi scriverla in due modi affiancati nella pagina **Scrivi**: nel testo e sul rigo. Entrambi modificano lo stesso testo.

![La pagina Scrivi](../website/assets/screenshots/write-light.png)

## Il testo fa fede

Euterpes non conserva una seconda versione. Quando fai clic o trascini sul rigo, applica una piccola modifica al testo, come se l'avessi digitata. Commenti, spazi e comandi ignoti restano invariati. **Ctrl+Z** annulla quindi una modifica grafica come una digitazione; **Ripeti** è accanto.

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

Trascina verticalmente per cambiare altezza; con più note selezionate si spostano insieme. **Su/Giù** cambiano di un grado, **Ctrl+Su/Giù** di un'ottava. Trascinare lateralmente porta una nota al posto di un elemento della stessa durata nella propria voce; il posto precedente diventa pausa. Un solo Annulla ripristina tutto.

### Tavolozza

La barra contiene le schede:

- **Scrivi**: modalità, valori, pause, alterazioni, appunti e testo.
- **Segni**: articolazioni, abbellimenti, dinamiche, espressione, tempo, ritornelli e pedali.
- **Partitura**: chiavi, armature, metro, misure e titoli.
- **Strumenti**: aggiunta righi, estensioni, parti e trasposizione.
- **Vista**: zoom, modalità pagina e pannello testo.

Nuovo, Apri, Salva, Annulla e Ripeti precedono Importa, Registra ed Esporta. Scegli un simbolo, poi fai clic o trascinalo sulle note; lo stesso segno ripetuto lo rimuove. Le alterazioni valgono per la singola nota dell'accordo cliccata. **Testo vocale** e **Accordo** aprono un campo dopo il clic.

| Gruppo | Simboli |
|---|---|
| Valori | intera, mezza, quarto, ottavo, sedicesimo, trentaduesimo |
| Punti e legature | punto e legatura alla nota seguente |
| Pause | stessa durata o valore scelto |
| Alterazioni | diesis, bemolle, bequadro, doppi segni, forzate o di cortesia |
| Articolazioni | staccato, staccatissimo, accento, tenuto, marcato, portato, fermate |
| Abbellimenti | trillo, mordente, pralltriller, gruppetto, arpeggio |
| Archi/fiati | arcata su/giù, armonico, pizzicato secco, stoppato, aperto |
| Ottava | 8va e 8vb tra prima e ultima nota |
| Dinamiche | ppp–fff, sfz, fp e forcelle o indicazioni tratteggiate |
| Espressione | termini italiani, indicazioni libere, simboli ed emoji |
| Tempo | parole, pulsazioni al minuto o entrambi; *rit.*, *accel.*, *a tempo* |
| Ritornelli | ripetizioni, seconde volte, segno, coda, D.C., D.S. e Fine |
| Pedali | risonanza, cambio, sollevamento, sostenuto e una/tre corde |
| Gruppi/abbellimenti | terzina e note d'ornamento |
| Diteggiatura | numeri 0–5 |
| Glissando/tremolo | scivolo o ripetizioni rapide |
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

## Pagine della partitura

La partitura può essere mostrata una pagina alla volta (**Ctrl+Shift+P**, paginazione con Ctrl+frecce) oppure seguire il cursore su una linea. In Opzioni scegli formato, orientamento, dimensioni e margini; le interruzioni rispettano le stanghette. La pagina a schermo anticipa l'esportazione PDF.

## Incisione di qualità tipografica

Se [LilyPond](https://lilypond.org/) è installato, Esporta offre anche PDF, PNG, SVG e anteprima incisi da LilyPond. Gli errori mostrano **Vai alla riga**. Vedi [Incisione con LilyPond](lilypond.md).

## Sicurezza

I file LilyPond possono contenere programmi Scheme. Il lettore interno non li esegue; LilyPond sì, durante l'incisione. Non incidere file di origine non attendibile senza averli esaminati.

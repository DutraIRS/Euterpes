# Esercitarsi

Apri **Pratica** (**Ctrl+2**). Euterpes suona il resto della musica mentre tu suoni la tua parte, e ti dice com'è andata.

![La pagina Pratica](../../../website/assets/screenshots/practice-light.png)

## Dove sono le cose

La scheda **Pratica** del nastro (compare solo in questa pagina, accanto a Vista) comincia con ciò che serve a ogni prova: **Inizia a esercitarti** e **Riavvia**, la tua **Parte** e il **Tempo**. Ciò che si imposta una volta sola è dietro il pulsante **Impostazioni**, che dice su cosa suoni le tue note: premilo per mostrare o ripiegare **Input** e **Sulla partitura**. Accanto a questa scheda ci sono tre esercizi, ciascuno una scheda a sé con il proprio rigo: il [gioco del ritmo](#gioco-del-ritmo), la [lettura a prima vista](#lettura-a-prima-vista) e il [dettato](#dettato). Nessuno di essi tocca il pezzo aperto, e le scelte di ciascuno vengono ricordate. Nell'[app Android](android.md), tutti e tre sono schede della pagina Pratica. Il pannello a sinistra, nel posto che il testo occupa nella pagina Scrivi, contiene **Com'è andata**, il **Ciclo**, **Registrazione** e, in fondo, **Cosa esercitare dopo**. La sua linguetta sul divisore lo ripiega e lo riporta fuori, e trascinando il divisore ne imposti la larghezza; entrambe le cose vengono ricordate.

## Avviare una prova

1. **Parte.** Scegli il rigo che suoni: *Mano destra*, *Mano sinistra*, oppure un rigo dal nome del suo strumento (*Flauto*, *Corno in fa*), o dal numero e dalla chiave se non ne ha. Spuntane più d'uno per suonarli insieme, come le due mani.
2. **Tempo.** Scegli come si comporta la musica:
   - **Aspettami** si ferma a ogni nota finché non la suoni. I tasti premuti prima che la musica arrivi a una nota non contano per quella nota, giusti o sbagliati: la musica aspetta a ogni nota, per quanti tasti tu prema in anticipo.
   - **Mantieni il tempo** prosegue al tempo impostato nella barra in basso. Ogni nota è giudicata *giusta*, *in anticipo*, *in ritardo*, *sbagliata* o *mancata*. Un tasto sbagliato suonato dove era attesa una nota è un solo errore: conta come sbagliata, non anche come mancata.
3. **Input**, dietro **Impostazioni**. Scegli su cosa suoni: *Tasti a schermo e tasti del computer*, una tastiera MIDI (elencata come *MIDI: nome*; **Cerca di nuovo le tastiere MIDI** aggiorna l'elenco) o *Microfono (una voce)*.
4. Premi **Inizia a esercitarti**, oppure Riproduci nella barra in basso (**Spazio** sulla partitura, **Ctrl+Spazio** ovunque): nella pagina Pratica avvia una prova. Ferma (**Ctrl+.**) la termina, e con lei il metronomo. **Riavvia**, accanto a *Inizia a esercitarti* (**Ctrl+R**), ricomincia la prova dall'inizio, o dall'inizio del ciclo, cancellando i segni; la prova non finita non viene contata nella tua cronologia.

**Dovresti vedere** il cursore spostarsi sulla tua prima nota. In Mantieni il tempo ogni nota viene segnata sulla partitura mentre suoni, e quando ti fermi un riepilogo dice quante delle note attese hai trovato e quale parte era a tempo.

Sempre nel gruppo **Input**:

- **Ascolta anche la mia parte** suona la tua parte insieme al resto.
- **Fai suonare le note che suono** fa sentire le note che suoni (attivo di base).
- **Contano tutte le ottave** accetta la nota giusta in qualsiasi ottava. Utile con il microfono, o per una voce a un'ottava di distanza.

### Quanto è tenuta ogni nota

In Mantieni il tempo, e nel gioco del ritmo e nella lettura a prima vista, una nota è giudicata anche quando finisce: lasciata ben prima della sua fine, è *troppo corta*; tenuta ben oltre, fin dentro la nota seguente o una pausa, è *tenuta troppo a lungo*. Ciascuno di questi è un secondo segno su una nota già trovata, nel colore delle note in anticipo e in ritardo, e contato sotto il riepilogo solo quando ce n'è uno. Una nota tenuta troppo poco o troppo a lungo conta come metà di una nota giusta nella grande cifra, e una prova è perfetta solo se ogni nota è tenuta per tutta la sua durata.

I tasti e una tastiera MIDI dicono sempre quando una nota viene lasciata, e il pedale di risonanza di una tastiera MIDI conta: un tasto lasciato mentre il pedale è abbassato resta tenuto finché il pedale non si alza. Il microfono sente la fine di una nota solo da uno strumento che mantiene il suono, come un flauto, un violino o una voce. Un pianoforte o una chitarra si spengono da soli, quindi con il microfono le loro durate non sono giudicate, e nemmeno le note dei giochi, che non indicano alcuno strumento.

### Tasti a schermo

Con *Tasti a schermo e tasti del computer* compare un pianoforte, con tutti gli 88 tasti, da A0 a C8. In una finestra bassa è ripiegato quando la pagina si apre; la sua linguetta lo rialza. Cliccalo, oppure suona con i tasti del computer: **A W S E D F T G Y H U J** sono un'ottava a partire da do, **K O L P ; '** la continuano, **Z** e **X** spostano di un'ottava in giù e in su. Vedi [Scorciatoie da tastiera](keyboard-shortcuts.md#tastiera-sullo-schermo).

### Microfono

Il microfono segue una voce alla volta. Si apre solo mentre la pratica (o l'accordatore) ascolta, e ciò che sente non viene mai conservato. Il pulsante del microfono nella barra in basso lo disattiva per tutto il programma. Vedi [Privacy](privacy.md).

## Ritardo dell'input

Ogni nota che suoni arriva al programma con qualche millisecondo di ritardo, e il ritardo cambia da un input all'altro.

1. Premi **Calibra** accanto all'elenco degli input.
2. Tocca una nota qualsiasi, o un tasto qualsiasi, a tempo con i clic.
3. La distanza mediana tra clic e tocco viene misurata e impostata come ritardo dell'input.

**Dovresti vedere** «Ritardo dell'input: n ms. È impostato per l'esercitazione.» Puoi anche impostarlo a mano in *Opzioni ▸ Pratica ▸ Ritardo dell'input durante l'esercitazione* (da 0 a 400 ms). Alzalo quando le note suonate a tempo contano come in ritardo.

## Ciclo

Ripeti le battute che trovi difficili.

**Il modo più rapido:** seleziona le note (clicca una nota, poi Maiusc+clic su un'altra), poi premi il pulsante **Ciclo** nella barra in basso. Le battute in cui si trovano quelle note si ripetono. Il pulsante le nomina, in ogni pagina, e un clic su di esso termina il ciclo.

**Altri modi:** fai clic destro su una battuta e scegli *Ripeti in ciclo da qui* o *Ripeti in ciclo fino a qui*. Oppure tieni premuto **Alt** e clicca o trascina sulle battute della partitura, oppure imposta *Dalla battuta* e *a* nel pannello a sinistra; poi premi **Ciclo**, o spunta **Ripeti battute**. Senza note selezionate, Ciclo ripete le battute scelte in questo modo (dalla 1 alla 4 se non ne hai mai scelte).

Le battute che si ripetono sono ombreggiate sulla partitura, e la riproduzione torna al loro inizio ogni volta che arriva alla loro fine, anche nella riproduzione normale.

Spunta **Parti più lentamente, poi accelera**: con *Inizia a* scegli una percentuale del tempo scritto e con *Accelera di* un passo *ogni volta*, fino al 100 per cento. La casella Tempo torna a valere quando il ciclo è spento.

In **Aspettami** la musica aspetta alle note del ciclo a ogni passaggio. In **Mantieni il tempo** ogni passaggio è giudicato a sé, e i segni mostrano il passaggio in corso. Solo le note dentro il ciclo contano per il risultato.

## Cosa mostra la partitura mentre suoni

In **Sulla partitura**, dietro **Impostazioni**, tre interruttori, ciascuno indipendente e ricordato:

- **Mostra quello che ho suonato, come un'ombra** cerchia in blu ogni nota che suoni, all'altezza e nel momento in cui l'hai suonata, con una sottile barra blu sotto, lunga quanto hai tenuto il tasto. Una nota suonata giusta è cerchiata attorno alla testa scritta, così vedi anche quella; le note in anticipo, in ritardo e sbagliate restano a parte. I tasti premuti durante un conteggio non lasciano ombra.
- **Fai vibrare la nota al cursore** la fa gonfiare e sgonfiare una volta. In Aspettami, l'accordo che la musica aspetta respira finché non lo suoni.
- **Mostra le durate delle note come barre** disegna dopo ogni nota una barra lunga quanto la nota, come un rullo di pianola, colorata secondo come l'hai suonata.

## Come un gioco ritmico

Per la sensazione di un gioco ritmico, scegli **Segui** nella scheda Vista del nastro (oppure *Visualizza ▸ Segui il cursore su una riga*): il pezzo diventa un'unica riga infinita al centro della vista, chiave, armatura e indicazione di tempo restano ferme a sinistra, e le battute scorrono verso un cursore immobile. Con il cursore **Punto rimbalzante** (*Opzioni ▸ Pratica ▸ Stile del cursore*) una pallina atterra su ogni nota al suo momento. Lo stile del cursore (una barra, un punto, il punto rimbalzante o un'emoji) si applica appena lo scegli, sia quando la partitura suona sia quando ti eserciti.

*Opzioni ▸ Pratica* sceglie anche gli **effetti**. Sulla nota che colpisci, **Fai pulsare la testa di ogni nota che colpisci** ne fa gonfiare la testa una volta, e **Fai crescere e tremare tutta la nota che colpisci** scuote la nota intera; la pulsazione della nota al cursore, mentre attende, è un interruttore a sé qui sopra: **Fai vibrare la nota al cursore**. Gli altri esplodono da ogni nota che colpisci: un alone in espansione, un'aura luminosa, scintille volanti, stelle scintillanti, cuori galleggianti o **fuochi d'artificio** (scintille che salgono, fanno un arco e ricadono), da soli o insieme. L'alone e l'aura dicono com'è andata la nota: verde quando era giusta e a tempo, ambra quando era giusta ma in anticipo o in ritardo (oppure i colori scelti in *Opzioni ▸ Accessibilità ▸ Colori del verdetto*). **Movimento calmo**, nella stessa pagina Accessibilità, ferma tutti questi movimenti in una volta. Scintille, stelle, cuori e fuochi d'artificio prendono la palette scelta in *Colori degli effetti*: tutti i colori, finché non ne scegli un'altra. Una nota sbagliata o mancata non esplode, e il suo colore sulla partitura dice cos'è successo.

## Gioco del ritmo

La scheda **Ritmo** mostra qualche battuta di ritmo da suonare a tempo. La musica è costruita come una frase: una battuta ritorna, un'altra le risponde, e l'ultima battuta chiude su una nota tenuta.

1. Scegli un **livello**: *1* ha semiminime e minime (in 3/4 l'ultima battuta chiude su una minima puntata); *2* aggiunge pause, minime puntate e semibrevi; *3* aggiunge crome; *4* aggiunge note puntate, pause di croma e il 6/8; *5* aggiunge semicrome, sincopi e il 5/4; *6* aggiunge note legate oltre la stanghetta, il 9/8 e il 12/8. Scegli quante **Battute** (da 1 a 8) e il **Tempo**, in battiti al minuto.
2. **Ascolta**, o Riproduci nella barra in basso, suona il ritmo dopo una battuta di clic, così senti come va.
3. Premi **Avvia**, o Spazio. Dopo una battuta di clic, suona il ritmo: premi un tasto qualsiasi del computer o il pulsante **Tocca**, oppure suona una nota qualsiasi sull'input scelto nella scheda Pratica, una tastiera MIDI o il microfono. Tieni ogni nota per tutta la sua durata: una minima si tiene per due movimenti (vedi [Quanto è tenuta ogni nota](#quanto-è-tenuta-ogni-nota)). L'altezza non conta mai. **Clic su ogni movimento** mantiene i clic mentre suoni. **Ferma**, o Esc, termina la prova.

**Dovresti vedere** ogni nota colorata sul rigo man mano che viene giudicata, come in Mantieni il tempo: a tempo, in anticipo, in ritardo o mancata, con la stessa tolleranza e lo stesso [ritardo dell'input](#ritardo-dellinput). Alla fine una grande cifra dà la parte a tempo, e una riga sotto conta ogni tipo. Premi **Avvia** per riprovare le stesse battute, o **Nuovo ritmo** per altre.

## Lettura a prima vista

La scheda **Lettura a prima vista** mostra qualche battuta che non hai mai visto, da suonare una volta, a prima vista, a tempo e all'altezza scritta.

1. Scegli un **livello** (lo stesso del dettato, sotto), quante **Battute**, una chiave e il **Tempo**. Ogni livello parte da un tempo lento tutto suo.
2. Leggi le battute. **Ascolta**, o Riproduci nella barra in basso, le suona, se vuoi sentirle prima; **Nuove battute** ne crea altre.
3. Premi **Avvia**, o Spazio. Dopo una battuta di clic, suona le battute una volta sull'input scelto nella scheda Pratica: una tastiera MIDI, il microfono o il pianoforte a schermo. **Ferma**, o Esc, termina la prova.

**Dovresti vedere** ogni nota colorata man mano che viene giudicata, l'altezza e il tempo insieme, come in una prova di esercitazione, e alla fine la percentuale di note giuste e una riga che conta ogni tipo.

## Dettato

La scheda **Dettato** suona una breve melodia da trascrivere, su un rigo a sé nella scheda. Gli strumenti di scrittura sono nel nastro della scheda, e il pezzo aperto non viene mai toccato.

1. Scegli un **livello**: *1* procede per grado in do, sol o fa maggiore, in semiminime e minime; *2* aggiunge terze, pause, re e si bemolle maggiore; *3* aggiunge salti fino alla quinta e crome; *4* aggiunge note puntate, il 6/8 e tonalità con tre diesis o bemolli; *5* aggiunge tonalità minori, legature di valore, articolazione e dinamica; *6* aggiunge salti ampi, semicrome e tonalità con quattro diesis o bemolli. Scegli quante **Battute** e una chiave. La tonalità e l'indicazione di tempo sono mostrate sopra il rigo. Come nel gioco del ritmo, una battuta ritorna, un'altra le risponde, e la melodia torna a casa sulla tonica.
2. **Riproduci** suona la melodia dopo una battuta di clic. Suonala tutte le volte che vuoi.
3. Scrivi ciò che senti sul rigo, che ha già la chiave, la tonalità e il tempo della melodia: scegli un valore sotto **Nota** e clicca sul rigo, come nella pagina Scrivi, anche se qui una nota non suona quando la metti, con **Pause**, **Alterazioni**, **Articolazioni** e **Dinamica** accanto. La legatura di valore (‿) sotto **Nota** lega la nota che clicchi alla successiva, per una nota tenuta oltre la stanghetta (livello 5). Con **Dai la prima nota**, il rigo comincia con la prima nota della melodia. **Annulla** (o Ctrl+Z) toglie l'ultima modifica, e **Cancella** ricomincia da capo.
4. Premi **Verifica**.

**Dovresti vedere** il totale su 100 e, sotto, sei voti, ciascuno giudicato a sé:

- **Intervalli** (20): i passi da ogni nota alla successiva. Una melodia scritta un tono troppo in alto ha tutti gli intervalli giusti.
- **Altezza** (20): le note stesse, nell'ottava giusta.
- **Ritmo** (20): dove comincia ogni nota e quanto dura (una legatura di valore unisce le sue note).
- **Articolazione** (15): staccato, accenti e gli altri segni.
- **Dinamica** (10): la dinamica su ogni nota.
- **Pause e legature** (15): le pause, dove sono e quanto durano, e le note legate.

Dove la melodia non ha segni di un tipo, quel tipo segue le note che hai al momento giusto, così un rigo vuoto non prende nulla. La melodia compare poi sotto la tua risposta così com'era scritta, ogni nota verde quando la tua risposta la ha all'altezza e nel momento giusti, e rossa quando no. **Riproduci** suona ancora la melodia, e **Riproduci la tua** suona la tua risposta così come è scritta, così senti dove le due si separano. **Nuova melodia** ne crea un'altra.

## Registrare una prova e rivederla

Spunta **Registra questa prova** nel pannello a sinistra, poi esercitati come al solito. Quando la prova finisce viene salvata, se hai suonato qualcosa. Riavviare una prova scarta la registrazione non finita. Una registrazione smette di crescere dopo 30 minuti.

**Registrazioni…** apre le prove salvate:

- Scegline una a sinistra. **Rinomina…** le dà un nome; **Elimina** la rimuove dal computer.
- **Riproduci** fa scorrere la partitura come è andata: il cursore, il colore di ogni nota come è stata giudicata, le note che hai suonato come ombre, e gli effetti che hai scelto. Trascina il cursore di scorrimento per andare a qualsiasi momento, oppure clicca la partitura per andare a quando la prova era lì.
- L'elenco sotto la partitura contiene ogni nota in anticipo, in ritardo, sbagliata o mancata, con il suo tempo e la sua battuta. Cliccane una per andare a un secondo prima.
- Senti gli altri righi e il metronomo come suonavano. Con il microfono senti la tua registrazione; con una tastiera, le note che hai suonato, nel suono del programma.
- **Esporta audio…** scrive quel mix come WAV o MP3. **Esporta video…** scrive un MP4 della partitura che scorre, con il suono. Richiede [ffmpeg](https://ffmpeg.org/) installato e nel PATH; Euterpes non lo scarica mai, e senza di esso il pulsante resta grigio.

Ogni registrazione è una cartella in `Documents\Euterpes\Recordings\<brano>`, con `take.json` (il testo della partitura com'era, le note, i segni) e, con il microfono, `microphone.wav`.

## Cosa esercitare dopo

Ogni prova finita si aggiunge a una piccola cronologia dei punti in cui le note sono andate storte. Il pannello la trasforma in fino a tre suggerimenti: una mano e delle battute che continuano ad andare storte (con un pulsante **Ripeti in ciclo queste battute**), una parte che va storta molto più spesso delle altre (esercitala prima da sola), l'abitudine di suonare in anticipo o in ritardo (esercitati con il metronomo), oppure un tipo di nota che va storto più del resto: salti di sesta o più, note con alterazioni, ritmi puntati o sincopati, passaggi veloci, note sui tagli addizionali, accordi, o un'armatura di chiave.

Le note in anticipo e in ritardo non contano come errori, solo quelle sbagliate e mancate; vengono contate a parte, per capire se tendi a correre o a trascinare (almeno 5 note in anticipo o in ritardo, un quarto di quelle suonate). Un singolo scivolone non è uno schema: un tipo di nota richiede almeno 8 tentativi e 3 errori, e una battuta deve essere andata storta in due prove. Finché i dati non bastano, il pannello dice «Continua a esercitarti e qui appariranno suggerimenti.»

Si conservano solo conteggi: mai le note che hai suonato né il nome del pezzo (un pezzo si distingue da un hash delle sue note). I vecchi conteggi sbiadiscono, e non si ricordano più di 200 pezzi. I conteggi sono in `practice-progress.json` nella cartella dei dati locali. **Dimentica la mia cronologia** elimina il file.

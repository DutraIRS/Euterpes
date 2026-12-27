# Tutorial: i tuoi primi 30 minuti

Un giro pratico. Ogni passo dice cosa fare e cosa dovresti vedere. I passi *facoltativi* richiedono una tastiera MIDI, un microfono o uno strumento; saltali se non li hai.

Preferisci un gioco? *Aiuto ▸ Viaggio di Orfeo* insegna le stesse abilità come breve avventura.

## 1. Installare e aprire la prima partitura

1. Scarica **Euterpes-Setup.exe** dall'[ultima versione](https://github.com/DutraIRS/Euterpes/releases/latest) ed eseguilo. Su Linux, prendi uno dei pacchetti Linux dalla stessa pagina; vedi [Per iniziare](getting-started.md#install).
2. Avvia Euterpes.

**Dovresti vedere** la pagina Scrivi con l'*Epitaffio di Seikilos*, il più antico canto completo conosciuto: testo LilyPond a sinistra, rigo a destra. Se una finestra chiede dove tenere la libreria, per ora accetta il suggerimento.

![La pagina Scrivi](../../../website/assets/screenshots/write-light.png)

## 2. Ascoltarla

Premi **Ctrl+Spazio** o il pulsante verde Riproduci in basso a sinistra.

**Dovresti vedere** un cursore scorrere sul rigo mentre la musica suona. **Ctrl+Spazio** di nuovo mette in pausa; **Ctrl+.** ferma e torna all'inizio. Mentre lavori sulla partitura, il tasto **Spazio** da solo fa lo stesso.

Prova la casella **Tempo** accanto a Riproduci: 50 suona a metà velocità. La partitura non cambia; solo la riproduzione è più lenta.

## 3. Tenere il tempo

Fai clic sul pulsante **Metronomo** nella barra in basso: il metronomo comincia a battere. Premi Riproduci: ora batte con la musica. Un altro clic lo ferma. La sua piccola freccia apre la pagina Metronomo e imposta il conteggio.

**Dovresti vedere** un piccolo pendolo oscillare sul pulsante Metronomo mentre batte, e sentire un clic a ogni movimento, accentato sul primo di ogni battuta.

## 4. Cambiare una nota nel testo

1. Nel testo trova una nota come `d4` e cambiala in `e4`.
2. Smetti di scrivere per un momento.

**Dovresti vedere** la nota spostarsi sul rigo. La partitura segue il testo un attimo dopo la pausa.

## 5. Rompere il testo e ripararlo

Scrivi `zz4` da qualche parte tra le note.

**Dovresti vedere** il testo non valido sottolineato. Appoggia il mouse sopra per leggere cosa non va. La barra in basso conta i problemi; fai clic sul suo segno per andare al successivo. Cancella `zz4` e la sottolineatura sparisce. Tutto il resto continua a suonare e a essere disegnato: Euterpes conserva ciò che non sa leggere e te lo dice.

## 6. Fare clic su una nota

Un brano si apre in **Lettura** (**Vista**, l'occhio nel gruppo *Mouse* della scheda Scrivi), dove un clic su una nota imposta soltanto il punto di avvio della riproduzione, così nulla viene modificato per caso. Premi **E**, oppure **Modifica**, la matita subito sotto, per passare a **Modifica**. Poi fai clic su una testa di nota del rigo.

**Dovresti vedere** la nota evidenziata e il suo testo selezionato nell'editor. Funziona anche al contrario: sposta il cursore del testo e la nota corrispondente si illumina.

## 7. Trascinare una nota

In Modifica scegli **Sposta**, la mano nella scheda Scrivi. Premi su una testa di nota e trascinala in su o in giù.

**Dovresti vedere** un'ombra della nota salire e scendere per gradi sul rigo. Rilascia: il testo cambia (un'altra lettera o un'altra ottava) e **Ctrl+Z** lo annulla in un passo. Nessun'altra nota del file cambia.

## 8. Usare la palette

Fai clic su un simbolo nel nastro sopra il rigo per armarlo: un altro valore di nota (nella scheda Note), una pausa, un punto, un diesis, un punto di staccato (Segni), *mf*. Resta premuto, il puntatore lo porta sopra la partitura, e la barra in basso dice cosa è armato. Poi fai clic su ogni nota su cui va, oppure trascina il simbolo su una nota. Lo stesso simbolo di nuovo, **Esc** o un clic destro lo disarma. Senza niente in mano, un clic destro apre un menu di ciò che si può fare lì.

Con un valore di nota armato, fai clic su un punto vuoto del rigo per scriverci una nota.

**Dovresti vedere** il testo cambiare di conseguenza. Prova anche la tastiera: con una nota selezionata, **Su** e **Giù** la spostano di un grado, **Ctrl+Su** di un'ottava, **3** la rende una semiminima, **.** aggiunge un punto, **+** un diesis, **Canc** la trasforma in pausa. Le lettere da **A** a **D**, **F** e **G** aggiungono una nota dopo di essa (**E** passa da Lettura a Modifica e viceversa). Vedi [Scrivere musica](writing.md).

## 9. Selezionare, copiare e trasporre

1. Trascina un rettangolo su più note del rigo. (Maiusc o Ctrl e clic aggiunge o toglie una nota; **Ctrl+A** seleziona tutto.)
2. Premi **Ctrl+C**, fai clic su una nota più avanti e premi **Ctrl+V**.
3. Scegli *Modifica ▸ Trasporta…*, poi *Per un intervallo*, *Su*, *Seconda maggiore*, e applicalo a *Le note selezionate*.

**Dovresti vedere** la copia incollata dopo la nota cliccata e le note selezionate un tono più alte. Ogni azione è un passo per Annulla.

## 10. Nascondere il testo

Premi **Ctrl+T**, fai clic sulla linguetta del divisore tra il testo e la partitura, oppure premi **Testo** nella scheda Vista.

**Dovresti vedere** il testo scivolare a sinistra e la partitura occupare tutta la pagina. **Ctrl+T** di nuovo lo riporta come l'avevi lasciato.

## 11. Salvare ed esportare

Premi **Ctrl+S** e dai un nome alla partitura. Poi fai clic su **Esporta**, all'estrema destra del nastro.

**Dovresti vedere** un menu: PDF, PNG, JPEG, SVG, MIDI, WAV, FLAC, MP3, Ogg Vorbis, MusicXML e una copia come LilyPond. Scegli *Esporta come PDF* e apri il file.

## 12. Esercitarsi

Apri **Pratica** (**Ctrl+2**). Nel nastro scegli la tua parte, per esempio *Mano destra*, lascia **Impostazioni** su *Tasti a schermo e tasti del computer* e premi **Inizia a esercitarti**.

![La pagina Pratica](../../../website/assets/screenshots/practice-light.png)

Suona la nota evidenziata sulla tastiera a schermo (o sulla fila A, S, D, F… del computer). Con *Aspettami* la musica aspetta finché non suoni la nota giusta.

**Dovresti vedere** la musica fermarsi a ogni nota e proseguire quando la suoni. Alla fine un riepilogo mostra quante note hai trovato e quante erano a tempo. Con una tastiera MIDI, premi **Impostazioni** e sceglila sotto *Input*.

## 13. Ripetere una battuta difficile

Tieni premuto **Alt** e trascina su due o tre battute della partitura, poi premi il pulsante Ciclo nella barra in basso. Spunta *Parti più lento, poi accelera* per iniziare al 60 per cento e guadagnare il 10 per cento a ogni passaggio.

**Dovresti vedere** le battute ombreggiate e la musica tornare al loro inizio ogni volta. Vedi [Esercitarsi](practice.md).

## 14. Accordare uno strumento (facoltativo)

Apri **Accordatore** (**Ctrl+3**). Scegli uno strumento, per esempio *Violino*, e premi **Nota tenuta** per sentire la nota di una corda. Oppure premi **Ascolta** e suona una corda.

![La pagina Accordatore](../../../website/assets/screenshots/tuner-light.png)

**Dovresti vedere** un ago che si centra quando la corda è accordata, con il nome della nota e i cent sopra o sotto.

## 15. Dare un'occhiata

- **Metronomo** (**Ctrl+4**): un clic autonomo, con il tempo da battere con Tocca.
- **Libreria** (**Ctrl+5**): i pezzi che conservi. *Apri questo pezzo* ne apre uno.
- **Ritmo**, **Lettura a prima vista** e **Dettato**, le schede accanto a Pratica nella pagina Pratica: suona un ritmo a tempo, suona qualche battuta a prima vista, o scrivi una melodia che senti. Vedi [Esercitarsi](practice.md).
- *Visualizza ▸ Tema del programma*: prova Scuro o Seppia.

## E poi?

- [Scrivere musica](writing.md) per tutto ciò che sa fare l'editor sul rigo.
- [Importare ed esportare](import-export.md) per importare un file MusicXML o MIDI.
- [Scorciatoie da tastiera](keyboard-shortcuts.md).

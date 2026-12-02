# Tutorial: i tuoi primi 30 minuti

Un giro pratico. Ogni passo dice cosa fare e cosa dovresti vedere. I passi *facoltativi* richiedono una tastiera MIDI, un microfono o uno strumento; saltali se non li hai.

Preferisci un gioco? *Aiuto ▸ Il viaggio di Orfeo* insegna le stesse abilità come breve avventura.

## 1. Installare e aprire la prima partitura

1. Scarica **Euterpes-Setup.exe** dall'[ultima versione](https://github.com/DutraIRS/Euterpes/releases/latest) ed eseguilo.
2. Avvia Euterpes.

**Dovresti vedere** la pagina Scrivi con il *Canto di Seikilo*, il più antico canto completo conosciuto: testo LilyPond a sinistra, pentagramma a destra. Se una finestra chiede dove tenere la libreria, accetta il suggerimento.

![La pagina Write](../../../website/assets/screenshots/write-light.png)

## 2. Ascoltarla

Premi **Ctrl+Spazio** o il pulsante verde Riproduci in basso a sinistra.

**Dovresti vedere** un cursore scorrere sul pentagramma mentre la musica suona. **Ctrl+Spazio** di nuovo mette in pausa; **Ctrl+.** ferma e torna all'inizio.

Prova la casella **Tempo** accanto a Riproduci: 50 suona a metà velocità. La partitura non cambia; solo la riproduzione è più lenta.

## 3. Tenere il tempo

Fai clic sul pulsante **Metronomo** nella barra in basso: il metronomo comincia a battere. Premi Riproduci: ora batte con la musica. Un altro clic lo ferma. La sua freccia apre la pagina del metronomo e il conteggio iniziale.

**Dovresti vedere** un piccolo pendolo oscillare accanto al pulsante Metronomo mentre batte, e sentire un clic a ogni battito, accentato sul primo di ogni battuta.

## 4. Cambiare una nota nel testo

1. Nel testo trova una nota come `d4` e cambiala in `e4`.
2. Smetti di scrivere per un momento.

**Dovresti vedere** la nota spostarsi sul pentagramma. La partitura segue il testo un attimo dopo la pausa.

## 5. Rompere il testo e ripararlo

Scrivi `zz4` da qualche parte tra le note.

**Dovresti vedere** il non-senso sottolineato nel testo. Ferma il mouse sopra per leggere cosa non va. La barra in basso conta i problemi; fai clic sul suo segno per andare al successivo. Cancella `zz4` e la linea sparisce. Tutto il resto ha continuato a suonare e a essere disegnato: Euterpes conserva ciò che non sa leggere e te lo dice.

## 6. Fare clic su una nota

Un brano si apre in **Lettura**, dove un clic su una nota imposta soltanto il punto di avvio della riproduzione, così nulla viene modificato per caso. Premi **E**, oppure il pulsante della matita accanto ad Annulla, per passare a **Modifica**. Poi fai clic su una testa di nota del pentagramma.

**Dovresti vedere** la nota evidenziata e il suo testo selezionato nell'editor. Funziona anche al contrario: sposta il cursore del testo e la nota corrispondente si illumina.

## 7. Trascinare una nota

In Modifica scegli **Sposta**, la mano nella scheda Scrivi. Premi su una testa di nota e trascinala in su o in giù.

**Dovresti vedere** un'ombra della nota salire e scendere sul pentagramma. Rilascia: il testo cambia (un'altra lettera o un'altra ottava) e **Ctrl+Z** lo annulla in un passo. Nessun'altra nota del file cambia.

## 8. Usare la tavolozza

Fai clic su un simbolo nella barra sopra il pentagramma per attivarlo: un altro valore (nella scheda Note), una pausa, un punto, un diesis, uno staccato (Segni), *mf*. Resta premuto e una riga sotto la barra indica ciò che è attivo. Poi fai clic su ogni nota a cui applicarlo oppure trascina il simbolo su una nota. Lo stesso simbolo una seconda volta, o **Ferma**, lo disattiva.

Con un valore attivo, fai clic su un punto vuoto del pentagramma per scriverci una nota.

**Dovresti vedere** il testo cambiare di conseguenza. Prova anche la tastiera: con una nota selezionata, **Su** e **Giù** la spostano di un grado, **Ctrl+Su** di un'ottava, **3** la rende una semiminima, **.** aggiunge un punto, **+** un diesis, **Canc** la trasforma in pausa. Le lettere da **A** a **G** aggiungono una nota dopo di essa. Vedi [Scrivere musica](writing.md).

## 9. Selezionare, copiare e trasporre

1. Trascina un rettangolo su più note. (Maiusc o Ctrl e clic aggiunge o toglie una nota; **Ctrl+A** seleziona tutto.)
2. Premi **Ctrl+C**, fai clic su una nota più avanti e premi **Ctrl+V**.
3. Scegli *Edit ▸ Transpose…*, poi *By an interval*, *Up*, *Major second* e applica a *The selected notes*.

**Dovresti vedere** la copia incollata dopo la nota cliccata e le note selezionate un tono più alte. Ogni azione è un passo per Annulla.

## 10. Nascondere il testo

Premi **Ctrl+T** o il primo pulsante della barra degli strumenti.

**Dovresti vedere** il testo scivolare a sinistra e la partitura occupare tutta la pagina. **Ctrl+T** di nuovo lo riporta come l'avevi lasciato.

## 11. Salvare ed esportare

Premi **Ctrl+S** e dai un nome alla partitura. Poi fai clic su **Export** nella barra degli strumenti.

**Dovresti vedere** un menu: PDF, PNG, SVG, MIDI, WAV, MP3, MusicXML e una copia come LilyPond. Scegli *Export as PDF* e apri il file.

## 12. Esercitarsi

Apri **Esercitati** (**Ctrl+2**). Scegli la tua parte, per esempio *Mano destra*, lascia l'ingresso su *Tasti a schermo e del computer* e premi **Inizia a esercitarti**.

![La pagina Practice](../../../website/assets/screenshots/practice-light.png)

Suona la nota evidenziata sulla tastiera a schermo (o sulla fila A, S, D, F… del computer). Con *Wait for me* la musica aspetta finché non suoni la nota giusta.

**Dovresti vedere** la musica fermarsi a ogni nota e proseguire quando la suoni. Alla fine un riepilogo mostra quante note hai trovato e quante erano a tempo. Con una tastiera MIDI, sceglila sotto *You play on*.

## 13. Ripetere una battuta difficile

Tieni premuto **Alt** e trascina su due o tre battute della partitura, poi premi il pulsante Loop nella barra in basso. Spunta *Start slower, then speed up* per iniziare al 60 per cento e guadagnare il 10 per cento a ogni passaggio.

**Dovresti vedere** le battute evidenziate e la musica tornare al loro inizio ogni volta. Vedi [Esercitarsi](practice.md).

## 14. Accordare uno strumento (facoltativo)

Apri **Accordatore** (**Ctrl+3**). Scegli uno strumento, per esempio *Violino*, e premi **Riproduci tono** per sentire la nota di una corda. Oppure premi **Ascolta** e suona una corda.

![La pagina Tuner](../../../website/assets/screenshots/tuner-light.png)

**Dovresti vedere** una lancetta che si centra quando la corda è accordata, con il nome della nota e i cent sopra o sotto.

## 15. Dare un'occhiata

- **Metronomo** (**Ctrl+4**): un clic autonomo con tap tempo.
- **Composition** (**Ctrl+5**): aggiungi un pentagramma per flauto, violoncello e altro.
- **Library** (**Ctrl+6**): i brani che conservi. *Open to practice* ne apre uno.
- *View ▸ Theme*: prova Dark o Sepia.

## E poi?

- [Scrivere musica](writing.md) per tutto ciò che fa l'editor del pentagramma.
- [Importare ed esportare](import-export.md) per portare un file MusicXML o MIDI.
- [Scorciatoie da tastiera](keyboard-shortcuts.md).

# Riproduzione e metronomo

Euterpes converte gli eventi supportati dello spartito in note temporizzate per la riproduzione. Le posizioni musicali scritte usano internamente valori razionali esatti; la conversione in secondi avviene al confine audio. Il trasporto offre controlli di riproduzione di base e gestione dei tempi, mentre il metronomo fornisce sequenze di clic e strumenti per il tempo.

## Riproduzione

Collegate un dispositivo di uscita audio prima di avviare la riproduzione. L'applicazione programma le note sintetizzate in base all'orologio del flusso audio, così che l'uscita udibile e il cursore dello spartito condividano lo stesso riferimento temporale. I suoni degli strumenti disponibili sono sintetizzati: non si tratta di una libreria orchestrale di campioni.

L'implementazione attuale eredita i limiti del parser dello spartito e del modello di riproduzione. Sintassi, articolazioni, dinamiche o dettagli strumentali non supportati potrebbero non suonare come previsto. Se la rappresentazione live è diversa, considerate autorevoli lo spartito sorgente e l'output di LilyPond.

Le indicazioni di tempo verbali vengono riprodotte: *rit.*, *rall.* e *ritardando* rallentano, mentre *accel.* e *stringendo* accelerano gradualmente dalla loro nota fino ad *a tempo*, alla successiva indicazione di tempo o di questo tipo, a una stanghetta doppia, finale o di ritornello, oppure alla fine. *poco* rende più piccola la variazione e *molto* più grande. Anche metronomo ed esercitazione seguono il cambiamento.

**Riproduzione ▸ Solo** riproduce un solo rigo, per esempio una sola mano di un brano pianistico; **Tutte le parti** ripristina gli altri, come anche l'apertura di un altro brano. L'audio esportato contiene sempre tutti i righi.

## Metronomo

Il metronomo può generare clic secondo il tempo dello spartito oppure funzionare autonomamente a un tempo scelto. Il motore temporale gestisce movimenti in base alla metrica, movimenti raggruppati, battute anacrusi e sequenze di conteggio iniziale. I controlli esposti dall'applicazione attuale potrebbero essere più limitati delle capacità del motore temporale.

## Non è ancora una piattaforma di esercitazione

La valutazione dell'ingresso MIDI, il rilevamento dell'intonazione tramite microfono e un accompagnamento che attende l'esecutore sono funzionalità pianificate. Non vanno considerate disponibili nell'applicazione attuale. Consultate [ROADMAP.md](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md) per la direzione del progetto e le note di rilascio per le modifiche effettivamente implementate.

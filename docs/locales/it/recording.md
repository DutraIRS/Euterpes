# Registrare in notazione

Suona un brano ed Euterpes lo trascrive. Apri **File ▸ Registra da tastiera o
microfono…** oppure premi **Registra** a destra del nastro.

1. **Suona con**: i tasti a schermo e del computer (A S D F… per i tasti bianchi, Z e X per
   spostare l'ottava), una tastiera MIDI (premi *Cerca tastiere* se la tua non è elencata), oppure
   il microfono, che sente una nota alla volta.
2. Scegli il **tempo**, l'**indicazione di tempo**, se il **metronomo** batte e quante
   battute di **conteggio** vengono prima, e in **Arrotonda il ritmo a** il valore di nota più breve
   che la partitura userà.
3. Premi **Avvia**, suona dopo il conteggio, e premi **Ferma e crea la partitura**.

Il risultato si apre come nuova partitura non ancora salvata: salvala per conservarla. Viene trascritta
allo stesso modo di un file MIDI importato. Le posizioni sono arrotondate alla griglia che hai scelto, le note
che iniziano insieme diventano accordi, un brano suonato a due mani va su due righi, le note lunghe
sono legate attraverso le linee di battuta, una nota lasciata un po' in anticipo (meno di una croma prima
della successiva, dopo tre quarti della sua durata) dura fino alla successiva, i vuoti più lunghi diventano pause, e l'armatura di chiave viene dedotta dalle
note. La partitura è semplice testo LilyPond, quindi puoi sistemare qualsiasi cosa a mano, o registrare di nuovo.

Senza il metronomo non c'è conteggio: la tua prima nota fa iniziare la prima battuta, e il
tempo che hai scelto resta quello su cui viene misurato il ritmo.

Anche l'app Android ha *Registra*, con le stesse scelte e la stessa notazione; vedi [Android](android.md).

## Privacy e limiti

Il suono del microfono viene analizzato mentre suoni e non viene mai registrato. Le note che suoni restano in
memoria solo finché non salvi la partitura. Una ripresa si ferma da sola dopo venti minuti, e la
partitura lo dice.

## Non ancora

Le terzine non sono proposte: verrebbero arrotondate alla semicroma più vicina.

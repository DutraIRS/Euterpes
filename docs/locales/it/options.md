# Opzioni

**Opzioni** (l'ingranaggio in fondo alla barra, *Aiuto ▸ Opzioni…* o **Ctrl+,**) raccoglie le preferenze. Ogni modifica è immediata e viene conservata; **Chiudi** chiude soltanto la finestra. Le stesse impostazioni presenti altrove, come quelle di esercizio, restano sincronizzate.

## Generali

- **Tema**: segui Windows, chiaro, scuro, seppia, notte, nero o contrasto elevato. **Nero** spegne i pixel neri sugli OLED.
- **Colori** di accento, testo, collegamenti e selezione. I collegamenti e la selezione usano l'accento finché non scegli altro; **Usa il colore del tema** ripristina il predefinito.
- **Lingua** dell'interfaccia, applicata al riavvio.
- **Nomi delle note**: lettere (`C D E F G A B`) o solmisazione (`Do Re Mi Fa Sol La Si`).
- **Biblioteca**: posizione dei brani; **Cambia…** la trasferisce ([La biblioteca](library.md)).
- **Dimensione del testo** e a capo automatico al bordo della finestra.
- **Controlla aggiornamenti all'avvio**, l'unico uso autonomo della rete ([Privacy](privacy.md)).
- **Conserva una copia della partitura nei file esportati**, attiva inizialmente, per ritrovare tutto anche dopo l'importazione.
- **Indica ciò che un formato non può conservare prima dell'esportazione**.

## Vista della partitura

- Tema indipendente della carta e dell'inchiostro.
- Formato carta, orientamento, dimensioni personalizzate e margini; spazio fra righe, righi musicali, titolo/sottotitolo e compositore.
- **Dimensione della partitura stampata**: cambia la dimensione reale della musica sulla carta e nel PDF, indipendentemente dallo zoom dello schermo. 100% è la dimensione automatica; una percentuale maggiore può richiedere più pagine. Un sistema troppo alto per il foglio scelto viene ridotto per entrare.
- **Numeri di pagina, intestazione e piè di pagina**: posizione del numero (in alto a destra, in alto o in basso al centro, in basso a destra, o nessuno), numero della prima pagina e se questa ne ha uno, un'**intestazione** per le pagine dopo la prima e un **piè di pagina** per tutte. Al loro interno `{title}`, `{composer}` e `{page}` stanno per titolo, compositore e numero della pagina.
- **Abbrevia i nomi degli strumenti dopo la prima pagina**, disattivato all'inizio: usa lo `shortInstrumentName` tra virgolette del blocco `\with` di un rigo o un `\set Staff.shortInstrumentName` iniziale nelle pagine successive, nella vista a pagine e nel PDF. Tutti i sistemi della prima pagina mantengono l'`instrumentName` completo, come un rigo senza nome breve.
- Vista a scorrimento, una pagina alla volta o una riga seguita dal cursore.
- **Spazia le note secondo il tempo**.
- **Colora le note per leggerle**: alterazioni oppure nomi delle note, con colori configurabili.

## Esercizio

- Modalità **Aspettami** o **Mantieni il tempo**.
- Ingresso da tastiera a schermo/computer, microfono o tastiera MIDI.
- Suono della propria parte, suono delle note eseguite e accettazione in qualsiasi ottava.
- Ombre delle note, pulsazione della nota corrente e durate a barre.
- Cicli più lenti che accelerano, ritardo d'ingresso e pendolo.
- Stile e dimensione del cursore; effetti e colori per note corrette o errate.

## Audio

- Disattivazione dell'audio e chiusura del microfono per tutto il programma.
- **Conteggio iniziale**, in misure.
- Altezza di **La4**, da 400 a 480 Hz.
- **Ritardo dell'immagine rispetto all'audio**, automatico o fino a 500 ms, per sincronizzare cursore e pendoli senza cambiare audio o valutazione.
- [Soundfont](soundfonts.md) per musica e accordatore e percorso di LilyPond.

## Impostazioni mantenute nel punto d'uso

Sono inoltre ricordati dimensioni e posizione della finestra, file recenti, zoom, pannello del testo e larghezza, barra degli strumenti raccolta, misure del ciclo, tempo e pulsazioni del metronomo, impostazioni dell'accordatore e avanzamento dell'avventura.

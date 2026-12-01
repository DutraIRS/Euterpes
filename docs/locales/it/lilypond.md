# Incisione con LilyPond

Euterpes disegna subito la partitura mentre scrivi. Per una pagina da stampare può anche affidarla a [LilyPond](https://lilypond.org), l'incisore per cui è stato concepito questo formato. LilyPond è facoltativo: Euterpes non lo scarica né lo installa e tutto il resto funziona senza.

## Risultato

Quando trova LilyPond, il menu **Esporta** aggiunge:

- **Esporta come PDF/PNG/SVG con LilyPond**.
- **Anteprima di stampa con LilyPond**: pagine scorrevoli con zoom e adattamento alla larghezza. Fai clic vicino a una nota per andare al testo corrispondente; la precisione migliora cliccando vicino alla testa della nota.

L'incisione procede in background e può richiedere da pochi secondi a un minuto. I file con più pagine si chiamano `nome-1.png`, `nome-2.png` e così via. In caso d'errore, una finestra mostra il messaggio e i punti interessati; **Vai alla riga** seleziona quello corretto.

Senza LilyPond queste voci sono nascoste, ma l'esportazione PDF, PNG e SVG interna resta disponibile. I file incisi contengono una copia completa della partitura, come gli altri [file esportati](import-export.md#una-copia-della-partitura-in-ogni-file).

## Indicare il percorso

Euterpes cerca, nell'ordine, il percorso scelto in **Opzioni**, il `PATH`, le normali cartelle di installazione Windows e `lilypond.exe` nella cartella selezionata. *Opzioni ▸ LilyPond* mostra il risultato, permette di scegliere file o cartella e offre **Cerca di nuovo**. Se indichi una posizione non valida, Euterpes non ne usa silenziosamente un'altra.

Da riga di comando: `euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`.

## Sicurezza

LilyPond esegue una partitura come programma: i file possono contenere `\include` e codice Scheme (`#( ... )`). Euterpes:

- chiede conferma prima di incidere una partitura con inclusioni o Scheme; conferma solo per contenuti scritti da te o attendibili;
- avvia LilyPond senza shell, con limite di tempo e in una cartella temporanea poi rimossa.

LilyPond non dispone più di modalità sicura dalla versione 2.23.12. Euterpes richiede `-dsafe` solo alle versioni precedenti che la supportano. Nulla viene inviato.

## Limiti

- Il clic sul testo usa i collegamenti presenti nell'SVG. `\pointAndClickOff` elimina tali collegamenti.
- L'anteprima è un'istantanea: dopo modifiche al testo va riaperta.

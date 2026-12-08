# Incisione con LilyPond

Euterpes disegna da sé la partitura, in tempo reale, mentre scrivi. Per una pagina da stampare può anche affidarla a [LilyPond](https://lilypond.org), l'incisore per cui è stato concepito questo formato. LilyPond è **facoltativo**: Euterpes non lo scarica né lo installa e tutto il resto funziona senza.

## Risultato

Quando Euterpes trova LilyPond, il menu **Esporta** si arricchisce di quattro voci:

- **Esporta come PDF con LilyPond**, e lo stesso come **PNG** e **SVG**.
- **Anteprima di stampa con LilyPond**: le pagine in una finestra scorrevole. Ingrandisci e riduci, o adatta alla larghezza. Fai clic vicino a una nota e l'editor salta al punto in cui è scritta. (LilyPond collega le note al testo; Euterpes trova il collegamento più vicino al tuo clic, quindi clicca vicino alla testa della nota.)

L'incisione richiede da qualche secondo a un minuto e procede in secondo piano. Un file viene scritto solo dove hai scelto. Un'immagine di più pagine viene scritta come `nome-1.png`, `nome-2.png` e così via.

Se LilyPond rifiuta la partitura, una finestra mostra cosa ha detto, con le righe che indica. **Vai alla riga** seleziona quel punto nel testo.

Senza LilyPond queste voci sono nascoste. L'esportazione PDF, PNG e SVG integrata c'è sempre.

Un file inciso da LilyPond conserva al suo interno una copia della partitura, come le esportazioni di Euterpes, così si riapre qui senza perdere nulla; vedi [Una copia della partitura in ogni file](import-export.md#una-copia-della-partitura-in-ogni-file).

## Indicare il percorso

Euterpes guarda, nell'ordine, il posto scelto nelle **Opzioni**, il tuo `PATH`, le normali cartelle di installazione di Windows (`Program Files\LilyPond*`, e `Programs\LilyPond*` nella cartella dei dati locali delle app) e `lilypond.exe` in una cartella che hai scelto. La parte **LilyPond** di *Opzioni ▸ Suono* mostra se è stato trovato e dove, ti permette di scegliere il file o la cartella, e ha **Trova di nuovo** per dopo che l'hai installato. Se hai scelto un posto e lì non c'è nulla, Euterpes non usa di nascosto un altro programma.

Da riga di comando: `euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`.

## Sicurezza

LilyPond esegue una partitura come un programma: i file possono includere altri file con `\include` e contenere codice Scheme
(`#( ... )`). Per questo Euterpes:

- ti chiede di confermare prima di incidere una partitura che contiene `\include` o Scheme, così una partitura
  scaricata non può eseguire codice senza avvisare. Rispondi sì solo per partiture scritte da te o di cui ti fidi: quel
  codice gira con lo stesso accesso al tuo computer che hai tu;
- avvia LilyPond senza shell, con un limite di tempo (il programma viene fermato se ci mette troppo),
  in una cartella temporanea che viene sempre rimossa dopo, con la partitura passata come
  file in quella cartella.

LilyPond non ha più una modalità sicura: i suoi sviluppatori l'hanno tolta nella versione 2.23.12 perché impossibile
da rendere sicura, e le versioni successive si fermano con un errore se viene richiesta. Euterpes chiede la modalità
sicura (`-dsafe`) solo a un LilyPond più vecchio che ce l'ha ancora.

Nulla viene inviato da nessuna parte.

## Limiti

- Il punta e clicca usa i collegamenti che LilyPond scrive nelle sue pagine SVG. Le partiture con
  `\pointAndClickOff` non danno collegamenti, e l'anteprima allora mostra solo le pagine.
- L'anteprima è un'istantanea: modifica il testo e riaprila.

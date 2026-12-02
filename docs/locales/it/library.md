# La biblioteca

La biblioteca è una cartella in cui Euterpes tiene insieme i tuoi brani.

![La pagina Biblioteca](../website/assets/screenshots/library-light.png)

## Scegliere la posizione

L'installatore Windows suggerisce *Documents\Euterpes\Library*, o la cartella usata in precedenza. La versione portatile e Linux chiedono **Dove deve essere salvata?** al primo avvio. Puoi cambiarla con **Cambia posizione della biblioteca…**; **Scegli una biblioteca…** compare se non ne esiste una.

Una biblioteca nuova contiene dieci brani ordinati per epoca e autore (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`):

- Seikilos, *L'epitaffio di Seikilos*
- Bach, *Polonaise in fa maggiore*
- Petzold, *Minuetto in sol*
- Mozart, *Minuetto KV 2*
- Beethoven, *Sonata per pianoforte n. 1, I. Allegro*
- Chopin, *Notturno op. 9 n. 2*
- Debussy, *Clair de lune*
- Rachmaninov, *Preludio op. 3 n. 2*
- Beethoven, *Sinfonia n. 5, I. Allegro con brio*, e *Concerto per pianoforte n. 3, I. Allegro con brio*: interi primi movimenti, partiture complete rispettivamente di dodici e diciassette righi, con strumenti traspositori e un suono per ciascuno, per provare impaginazione e riproduzione di un'orchestra. Sono ricavati dai sorgenti LilyPond del Mutopia Project, che Euterpes apre così come sono scritti.

In una biblioteca creata con una versione precedente vengono aggiunti una sola volta i brani distribuiti dalle versioni più recenti; un brano rimosso non viene aggiunto di nuovo.

Preparazione e audio vengono generati in background.

## Sfogliare e aprire

Apri **Biblioteca** (**Ctrl+5**). **Cerca** trova titolo, compositore, numero di catalogo, anno, carattere, fonte o cartella contenenti ogni parola digitata; maiuscole e accenti non contano. L'albero riproduce esattamente le cartelle sul disco. Fai clic su un brano per vedere i dettagli e, se presente, l'anteprima delle prime dodici pagine del PDF.

## Organizzare

Il menu contestuale di una cartella offre **Nuova categoria…**, **Rinomina categoria…** ed **Elimina categoria** (solo se vuota). Su un brano, **Rinomina brano…** rinomina anche cartella e file; **Elimina brano…** sposta il brano nel cestino. **Mostra nella cartella** apre il percorso. Trascina brani o categorie per spostarli.

Le modifiche avvengono anche sul disco. Puoi quindi organizzare le cartelle nel file manager; le modifiche compaiono dopo poco nell'app. Una biblioteca creata da versioni precedenti viene riorganizzata per epoca e autore al successivo avvio, senza spostare i brani collocati altrove.

**Apri per esercitarti** apre una copia **nuova e non salvata** nella pagina Scrivi. Il doppio clic fa lo stesso. La biblioteca non viene cambiata: salva la copia con **Ctrl+S** per conservarne le modifiche.

## Aggiungere un brano

Premi **Aggiungi un brano…**, o **Ctrl+Shift+I**, e scegli LilyPond, MusicXML, MIDI, LaTeX, una scansione o una registrazione. Controlla titolo e compositore dedotti, completa numero di catalogo, anno, carattere, fonte, licenza e cartella (per esempio `romantic/chopin`), quindi conferma. Euterpes crea PDF, MIDI e audio.

## Contenuto sul disco

Ogni brano ha una cartella contenente sorgente `.ly`, MIDI, PDF, audio WAV e `metadata.json`. Le cartelle superiori sono organizzabili liberamente. Una cartella con `metadata.json` rappresenta un brano; tutta la biblioteca può essere copiata, archiviata o sincronizzata normalmente.

L'audio creato da versioni precedenti viene rigenerato una volta. I brani inclusi sono di pubblico dominio o sotto licenze Creative Commons Attribution-ShareAlike; fonte e licenza compaiono nei dettagli.

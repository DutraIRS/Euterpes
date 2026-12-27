# La libreria

La libreria è una cartella in cui Euterpes tiene insieme i tuoi pezzi, come Calibre tiene i libri.

![La pagina Libreria](../../../website/assets/screenshots/library-light.png)

## Scegliere la posizione

Il programma di installazione per Windows lo chiede nella sua pagina *Library*; il suggerimento è *Documents\Euterpes\Library*, o la cartella che hai usato prima. Scegli una cartella qualsiasi. Installare di nuovo lascia la libreria dov'è e non vi aggiunge nulla. Con lo zip portatile e su Linux, dove nessun programma di installazione lo chiede, Euterpes chiede invece **Dove deve stare?** la prima volta. Puoi cambiarla in seguito con **Cambia la posizione della libreria…** nella pagina Libreria; **Scegli una libreria…** compare quando non ce n'è ancora una.

Una libreria nuova viene riempita con dieci pezzi da provare, ordinati in cartelle per epoca, poi per autore (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`):

- Seikilos, *L'epitaffio di Seikilos*, sotto *Antichità* (la partitura con cui Euterpes si apre, con il suo disegno di Seikilos)
- Bach, *Polacca in fa maggiore*
- Petzold, *Minuetto in sol* (le sue prime otto battute: la partitura con cui Euterpes si apriva prima)
- Mozart, *Menuet KV 2*
- Beethoven, *Sonata per pianoforte n. 1, I. Allegro*
- Chopin, *Notturno op. 9 n. 2*
- Debussy, *Clair de lune*
- Rachmaninov, *Preludio op. 3 n. 2*
- Beethoven, *Sinfonia n. 5, I. Allegro con brio*, e *Concerto per pianoforte n. 3, I. Allegro con brio*: interi primi movimenti, partiture complete rispettivamente di dodici e diciassette righi, con strumenti traspositori e un suono per ciascuno, per provare impaginazione e riproduzione di un'orchestra. Sono ricavati dai sorgenti LilyPond del Mutopia Project, che Euterpes apre così come sono scritti.

A una libreria creata da una versione precedente vengono dati i pezzi che le versioni più recenti includono, una volta ciascuno; un pezzo che rimuovi non viene aggiunto di nuovo.

La preparazione e la generazione dell'audio avvengono in secondo piano, e la pagina lo dice mentre sono in corso.

## Sfogliare e aprire

Apri **Libreria** (**Ctrl+5**). **Cerca**, sopra l'albero, tiene i pezzi il cui titolo, compositore, numero di catalogo, anno, carattere, fonte o cartella contiene ogni parola che digiti; maiuscole e accenti non contano. L'albero è esattamente l'albero delle cartelle della libreria: ogni cartella è una categoria, ogni pezzo una foglia. I nomi delle cartelle sono in kebab-case sul disco e mostrati con le iniziali maiuscole (`late-romantic` appare come *Late Romantic*); un pezzo mostra il suo titolo. Cliccane uno per vederne compositore, numero di catalogo, anno, carattere, fonte e licenza. Quando la cartella del pezzo contiene un PDF, le sue pagine compaiono accanto ai dettagli, le prime dodici, da scorrere.

## Organizzare

**Nuova categoria…**, accanto a *Aggiungi un pezzo…*, crea una categoria. Fai clic destro sull'albero anche per questo, e per **Rinomina categoria…** e **Rimuovi categoria** (solo se vuota). Su un pezzo, **Rinomina pezzo…** gli dà un nuovo titolo, e alla sua cartella e ai file che portano il suo nome (`.ly`, `.pdf`, `.wav`, `.mid`) il nome che va con il titolo; **Rimuovi pezzo…** chiede prima, poi sposta la sua cartella nel cestino, da cui si può ripristinare. **Mostra nella cartella** apre la cartella di un pezzo o di una categoria nel gestore dei file. Trascina un pezzo o una categoria su un'altra categoria per spostarlo lì, o nello spazio vuoto per spostarlo in cima. Ognuna di queste azioni fa subito lo stesso alle cartelle sul disco, così la cartella della libreria e la pagina non differiscono mai. Funziona anche al contrario: crea, rinomina, sposta o elimina cartelle nel gestore dei file, o modifica il `metadata.json` di un pezzo, e la pagina mostra il cambiamento un momento dopo. Una libreria creata da una versione precedente, con i pezzi direttamente sotto la cartella di un'epoca, viene riordinata per epoca e autore la volta successiva che si apre; i pezzi che hai messo altrove restano dove sono.

**Apri questo pezzo** apre il pezzo nella pagina Scrivi come partitura **nuova e non salvata**. Un doppio clic su un pezzo nell'albero lo apre subito, senza passare dal pulsante. La libreria non viene mai cambiata da ciò che fai alla copia. Salvala per conservare le tue modifiche (**Ctrl+S**).

## Aggiungere un pezzo

Premi **Aggiungi un pezzo…** nella pagina Libreria, oppure **Ctrl+Shift+I** (*File ▸ Aggiungi alla libreria…*), e scegli un file da portare dentro: un file LilyPond, MusicXML, MEI, ABC, MIDI, un file LaTeX, una scansione o una registrazione (vedi [Importare ed esportare](import-export.md)). Un file LilyPond entra così com'è scritto, con le immagini accanto che nomina. La partitura che hai aperta non viene mai toccata. Euterpes legge il file e deduce un titolo e un compositore. Controllali, compila *Numero di catalogo*, *Anno*, *Carattere*, *Fonte*, *Licenza* e *Cartella* (per esempio `romantic/chopin`), e conferma. Euterpes crea poi il PDF, il MIDI e l'audio del pezzo.

## Contenuto sul disco

Ogni pezzo ha una cartella, che porta il nome del pezzo, con dentro:

- il sorgente LilyPond (`.ly`),
- il suo file MIDI,
- il suo PDF inciso,
- il suo audio (WAV: un pezzo che aggiungi suona con il soundfont scelto nelle Opzioni; i pezzi inclusi in Euterpes, e l'audio generato di nuovo, usano il sintetizzatore integrato),
- `metadata.json`.

Le cartelle sopra quella di un pezzo sono tue da organizzare per compositore, epoca o qualsiasi altra cosa, profonde quanto vuoi, dalla pagina o nel gestore dei file. Una cartella con un `metadata.json` è un pezzo. Puoi copiare, fare il backup o sincronizzare la cartella della libreria come qualsiasi altra.

Una libreria il cui audio è stato creato da una versione precedente viene rigenerata una volta, in secondo piano.

I pezzi inclusi in Euterpes sono di pubblico dominio o sotto licenze Creative Commons Attribuzione-Condividi allo stesso modo; ognuno mostra la sua fonte e la sua licenza nei dettagli.

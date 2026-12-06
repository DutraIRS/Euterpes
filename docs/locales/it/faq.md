# Domande frequenti

### Euterpes è gratuito?

Sì. È gratuito e open source, rilasciato nel pubblico dominio con [la Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Puoi sostenerlo con **Dona** (Ko-fi) nel programma o sul [sito web](https://dutrairs.github.io/Euterpes/).

### È pronto per l'uso quotidiano?

Sì. Euterpes 1.0 è la versione stabile e i suoi test sono approfonditi. Conserva una copia delle partiture a cui tieni.

### Serve internet?

No. Tutto funziona offline. L'unica richiesta propria è un piccolo controllo degli aggiornamenti all'avvio, che puoi disattivare. Vedi [Privacy](privacy.md).

### Supporta ogni file LilyPond?

No. Euterpes legge la parte comune di LilyPond. Tutto il resto resta nel testo, non viene mai cancellato, ed è mostrato come problema. Vedi [Testo della partitura](score-text.md).

### Devo avere LilyPond installato?

No. Euterpes disegna, riproduce, esporta e modifica le partiture senza. LilyPond è facoltativo, per PDF, PNG e SVG di qualità tipografica e un'anteprima di stampa. Vedi [Incisione con LilyPond](lilypond.md).

### Perché la riproduzione è muta?

Controlla che Windows abbia un dispositivo di uscita attivo, che Euterpes non sia silenziato nel mixer del volume e che l'interruttore dell'**altoparlante** nella barra in basso non sia su muto (**Ctrl+Shift+K** lo attiva e disattiva).

### La partitura non segue ciò che scrivo

Segue un attimo dopo che smetti di scrivere. Se una riga è sottolineata, nel testo c'è un problema; appoggia il mouse sopra.

### Posso importare una scansione, un file MIDI o MusicXML?

Sì: *File ▸ Importa…*. MusicXML, MIDI e LaTeX vengono letti direttamente. Le scansioni (PDF, PNG, JPG, TIFF) vengono lette da [homr](https://github.com/liebharc/homr), che viene fornito con Euterpes; è una funzione sperimentale, quindi confronta il risultato con la pagina. Vedi [Importare ed esportare](import-export.md).

### Posso suonare un brano e ottenere la partitura?

Sì, con una tastiera MIDI, i tasti a schermo o un microfono: *File ▸ Registra da tastiera o microfono…*. Vedi [Registrare in notazione](recording.md).

### Posso esercitarmi con un microfono o una tastiera MIDI?

Sì. Nella pagina Pratica, in *Input*, scegli una tastiera MIDI o il microfono (una voce alla volta). Se le note suonate a tempo contano come in ritardo, misura il ritardo dell'input. Vedi [Esercitarsi](practice.md).

### Posso usare i miei suoni di strumenti?

Sì: *Opzioni ▸ Suono* aggiunge un file SoundFont 2 (`.sf2`). Vedi [Riproduzione e metronomo](playback.md#il-tuo-soundfont).

### Il mio microfono viene registrato?

No. Il microfono si apre solo mentre l'accordatore, la pratica o la registrazione ascoltano. Il suono viene analizzato appena arriva e non è mai conservato né inviato. Vedi [Privacy](privacy.md#il-microfono).

### Euterpes cerca aggiornamenti?

Sì, una volta all'avvio: una richiesta per un piccolo file sul sito del progetto, senza nulla su di te o sulle tue partiture. Una versione più recente produce un avviso, una volta. Disattivalo con *Aiuto ▸ Controlla gli aggiornamenti all'avvio*.

### Come lo disinstallo e che ne è dei miei file?

Usa *Impostazioni ▸ App*. Il programma di disinstallazione chiede se eliminare la tua libreria e tutti i dati di Euterpes; per impostazione predefinita si conservano. Le partiture salvate altrove sono sempre conservate. Vedi [Per iniziare](getting-started.md#disinstallare).

### Che lingue parla?

Il programma e la sua documentazione sono disponibili in arabo, tedesco, inglese, spagnolo, francese, italiano, giapponese, coreano, portoghese del Brasile, russo e cinese semplificato. Il programma segue la lingua del sistema, e le *Opzioni* ti permettono di sceglierne un'altra.

### Dove segnalo un difetto?

*Aiuto ▸ Segnala un problema…* apre il modulo nel [tracker delle segnalazioni di GitHub](https://github.com/DutraIRS/Euterpes/issues), e *Aiuto ▸ Apri la cartella dei log* mostra il log del programma, conservato solo sul tuo computer. Se compare una finestra di errore, **Segnala su GitHub…** copia un rapporto da incollare nella segnalazione. Includi i passaggi per riprodurlo e, quando puoi condividerla, una piccola partitura.
